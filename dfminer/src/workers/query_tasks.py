"""
DFMiner — Celery Task for Background Query Execution
Mirrors QueryService.execute() logic but runs in a Celery worker process.
"""
import logging
import time
from typing import Any

from celery import Task
from sqlalchemy.orm import Session

from src.core.encryption import decrypt_value
from src.models.connection import DFMinerConnection
from src.models.query_history import DFMinerQueryHistory
from src.services.bip_adapter import (
    execute_sql,
    get_session_or_authenticate,
    BIPAuthError,
    BIPQueryError,
    BIPAdapterError,
)
from src.services.bip_session import session_manager
from src.services.dml_guard import validate_sql, DMLGuardError
from src.services.table_access_service import TableAccessService
from src.services.data_masking_service import DataMaskingService
from src.services.proxy_handler import resolve_proxy_config
from src.services.oauth_handler import (
    exchange_client_credentials,
    build_oauth_auth_header,
)
from src.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


def _get_session() -> Session:
    """Create a fresh Platform DB session for the worker task."""
    from src.core.database import SessionLocal
    return SessionLocal()


class QueryTask(Task):
    """Base task with error handling and DB cleanup."""

    abstract = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(
            "DFMiner query task %s failed: %s", task_id, exc, exc_info=einfo
        )

    def on_success(self, retval, task_id, args, kwargs):
        logger.info("DFMiner query task %s completed", task_id)


@celery_app.task(
    bind=True,
    base=QueryTask,
    name="dfminer.execute_query",
    max_retries=1,
    default_retry_delay=10,
    acks_late=True,
)
def execute_query_task(
    self,
    query_id: str,
    connection_id: str,
    sql: str,
    max_rows: int,
    user_id: str,
) -> dict[str, Any]:
    """
    Execute a SQL query against Oracle Fusion Cloud via BIP.

    This task is the async equivalent of QueryService.execute().
    The query history record is already created by the API endpoint
    with status='pending' and celery_task_id set.

    Args:
        query_id: UUID of the dfminer_query_history record
        connection_id: UUID of the dfminer_connection
        sql: SQL query to execute
        max_rows: Maximum rows to return
        user_id: UUID of the requesting user

    Returns:
        Dict with query results (status, row_count, duration_ms, error)
    """
    session = _get_session()
    try:
        return _execute(self, session, query_id, connection_id, sql, max_rows, user_id)
    except Exception as exc:
        # Catch-all: mark the history record as failed
        try:
            history = session.query(DFMinerQueryHistory).get(query_id)
            if history and history.status not in ("completed", "cancelled"):
                history.status = "failed"
                history.error_message = f"Worker error: {exc}"
                session.commit()
        except Exception:
            logger.exception("Failed to update history on error")
        raise
    finally:
        session.close()


def _execute(
    task: Task,
    session: Session,
    query_id: str,
    connection_id: str,
    sql: str,
    max_rows: int,
    user_id: str,
) -> dict[str, Any]:
    """Core execution logic, separated for testability."""

    # 1. Load history record
    history = session.query(DFMinerQueryHistory).get(query_id)
    if not history:
        logger.error("Query history record %s not found", query_id)
        return {"status": "failed", "error_message": "Query record not found"}

    # Check for cancellation before starting
    if history.status == "cancelled":
        logger.info("Query %s was cancelled before execution started", query_id)
        return {"status": "cancelled"}

    # Mark as running
    history.status = "running"
    session.commit()

    # 2. DML Guard
    try:
        validate_sql(sql)
    except DMLGuardError as e:
        history.status = "failed"
        history.error_message = str(e)
        session.commit()
        return {"status": "failed", "error_message": str(e)}

    # 2b. Table access validation
    access_svc = TableAccessService(session)
    access_result = access_svc.validate_sql(connection_id, sql)
    if not access_result.allowed:
        msg = f"Blocked tables: {', '.join(access_result.blocked_tables)}"
        history.status = "failed"
        history.error_message = msg
        session.commit()
        return {"status": "failed", "error_message": msg}

    # 3. Get connection
    conn = (
        session.query(DFMinerConnection)
        .filter(DFMinerConnection.id == connection_id)
        .filter(DFMinerConnection.created_by == user_id)
        .filter(DFMinerConnection.is_active.is_(True))
        .first()
    )
    if not conn:
        history.status = "failed"
        history.error_message = "Connection not found or inactive"
        session.commit()
        return {"status": "failed", "error_message": "Connection not found or inactive"}

    # 4. Resolve proxy + authenticate
    proxy = resolve_proxy_config(
        proxy_url=conn.proxy_url,
        proxy_username_encrypted=conn.proxy_username_encrypted,
        proxy_password_encrypted=conn.proxy_password_encrypted,
        proxy_no_verify_ssl=conn.proxy_no_verify_ssl,
    )
    password = decrypt_value(conn.password_encrypted)
    try:
        token = _get_auth_token(conn, password, proxy)
    except BIPAuthError as e:
        history.status = "failed"
        history.error_message = f"Authentication failed: {e}"
        session.commit()
        return {"status": "failed", "error_message": str(e)}

    # 5. Execute SQL
    report_path = conn.bip_report_path or "/Custom/DFMiner/DFMiner_SQL.xdo"
    start_time = time.time()

    try:
        columns, rows, duration_ms = execute_sql(
            pod_url=conn.pod_url,
            session_token=token,
            sql=sql,
            max_rows=max_rows,
            timeout=conn.query_timeout_seconds,
            api_base_path=conn.api_base_path,
            rest_api_version=conn.rest_api_version,
            report_path=report_path,
            proxy=proxy,
        )
    except BIPAuthError:
        # Session expired — retry with fresh credentials
        session_manager.invalidate(conn.id)
        try:
            token = _get_auth_token(conn, password, proxy)
            columns, rows, duration_ms = execute_sql(
                pod_url=conn.pod_url,
                session_token=token,
                sql=sql,
                max_rows=max_rows,
                timeout=conn.query_timeout_seconds,
                api_base_path=conn.api_base_path,
                rest_api_version=conn.rest_api_version,
                report_path=report_path,
                proxy=proxy,
            )
        except BIPAdapterError as e:
            history.status = "failed"
            history.error_message = str(e)
            history.duration_ms = int((time.time() - start_time) * 1000)
            session.commit()
            return {"status": "failed", "error_message": str(e)}
    except (BIPQueryError, BIPAdapterError) as e:
        history.status = "failed"
        history.error_message = str(e)
        history.duration_ms = int((time.time() - start_time) * 1000)
        session.commit()
        try:
            from src.core.event_bus import publish_event
            publish_event(user_id, {
                "type": "query_complete",
                "query_id": query_id,
                "status": "failed",
                "error_message": str(e),
            })
        except Exception:
            pass
        return {"status": "failed", "error_message": str(e)}

    # 6. Check for cancellation after execution
    session.refresh(history)
    if history.status == "cancelled":
        logger.info("Query %s cancelled during execution", query_id)
        return {"status": "cancelled"}

    # 6b. Apply data masking
    masking_svc = DataMaskingService(session)
    rows = masking_svc.apply_masking(conn.id, sql, columns, rows)

    # 7. Store results
    truncated = len(rows) >= max_rows
    history.status = "completed"
    history.column_names = columns
    history.row_count = len(rows)
    history.duration_ms = duration_ms
    history.result_data = {"columns": columns, "rows": rows}
    session.commit()

    logger.info(
        "Query %s completed: %d rows in %dms (truncated=%s)",
        query_id, len(rows), duration_ms, truncated,
    )

    # Notify via SSE event bus
    try:
        from src.core.event_bus import publish_event
        publish_event(user_id, {
            "type": "query_complete",
            "query_id": query_id,
            "status": "completed",
            "row_count": len(rows),
            "duration_ms": duration_ms,
            "truncated": truncated,
        })
    except Exception as e:
        logger.debug("Event publish skipped: %s", e)

    return {
        "status": "completed",
        "query_id": query_id,
        "row_count": len(rows),
        "duration_ms": duration_ms,
        "truncated": truncated,
    }


def _get_auth_token(conn, password: str, proxy=None) -> str:
    """Get auth token — supports OAuth2 and Basic Auth (mirrors QueryService)."""
    if conn.auth_type == "OAUTH" and conn.oauth_token_url and conn.oauth_client_id_encrypted:
        cached = session_manager.get(conn.id)
        if cached:
            return cached
        oauth_token = exchange_client_credentials(
            token_url=conn.oauth_token_url,
            client_id_encrypted=conn.oauth_client_id_encrypted,
            client_secret_encrypted=conn.oauth_client_secret_encrypted or "",
            scope=conn.oauth_scope,
            proxy=proxy,
        )
        token = build_oauth_auth_header(oauth_token)
        session_manager.put(
            conn.id, token, conn.pod_url, conn.username,
            token_type="bearer", expires_at=oauth_token.expires_at,
        )
        return token

    return get_session_or_authenticate(
        conn.id, conn.pod_url, conn.username, password, proxy=proxy,
    )
