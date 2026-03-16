"""
DFMiner — Query Service
Executes SQL via adapters (BIP for Oracle Fusion, direct DB for others).
Records history, enforces DML guard.
Supports both synchronous and background (Celery) execution.
"""
import logging

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.core.encryption import decrypt_value
from src.models.connection import DFMinerConnection
from src.models.query_history import DFMinerQueryHistory
from src.schemas.query import (
    QueryExecuteRequest,
    QueryExecuteResponse,
    QueryHistoryItem,
    QueryHistoryDetail,
    QueryHistoryListResponse,
    QueryStatusResponse,
)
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
from src.services.proxy_handler import ProxyConfig, resolve_proxy_config
from src.services.oauth_handler import (
    exchange_client_credentials,
    build_oauth_auth_header,
)

logger = logging.getLogger(__name__)

# Connector types that use Oracle Fusion BIP flow
_ORACLE_FUSION_TYPES = {"ORACLE_FUSION"}


class QueryService:
    def __init__(self, db: Session):
        self.db = db

    # ─── Synchronous Execution ─────────────────────────────────────────────

    def execute(
        self, req: QueryExecuteRequest, user_id: str
    ) -> QueryExecuteResponse:
        """Execute SQL synchronously (blocks until complete)."""
        # 1. Get connection (needed for dialect-aware DML guard)
        conn = self._get_connection(req.connection_id, user_id)

        # 2. DML Guard (dialect-aware)
        try:
            validate_sql(req.sql, connector_type=conn.connector_type)
        except DMLGuardError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )

        # 3. Table access validation
        access_svc = TableAccessService(self.db)
        access_result = access_svc.validate_sql(req.connection_id, req.sql)
        if not access_result.allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Blocked tables: {', '.join(access_result.blocked_tables)}",
            )
        max_rows = req.max_rows or conn.max_rows

        # 4. Create history record (running)
        history = DFMinerQueryHistory(
            connection_id=conn.id,
            sql_text=req.sql,
            status="running",
            executed_by=user_id,
            is_background=False,
        )
        self.db.add(history)
        self.db.flush()

        # 5. Route to Oracle Fusion BIP or universal adapter
        if conn.connector_type in _ORACLE_FUSION_TYPES:
            return self._execute_oracle_fusion(conn, req, history, max_rows, user_id)
        else:
            return self._execute_via_adapter(conn, req, history, max_rows, user_id)

    def _execute_oracle_fusion(
        self,
        conn: DFMinerConnection,
        req: QueryExecuteRequest,
        history: DFMinerQueryHistory,
        max_rows: int,
        user_id: str,
    ) -> QueryExecuteResponse:
        """Execute via Oracle Fusion BIP (existing flow)."""
        # Resolve proxy config (per-connection → global fallback)
        proxy = resolve_proxy_config(
            proxy_url=conn.proxy_url,
            proxy_username_encrypted=conn.proxy_username_encrypted,
            proxy_password_encrypted=conn.proxy_password_encrypted,
            proxy_no_verify_ssl=conn.proxy_no_verify_ssl,
        )

        # Get auth token (OAuth2 or Basic)
        password = decrypt_value(conn.password_encrypted)
        try:
            token = self._get_auth_token(conn, password, proxy)
        except BIPAuthError as e:
            history.status = "failed"
            history.error_message = str(e)
            self.db.flush()
            return QueryExecuteResponse(
                query_id=history.id,
                status="failed",
                error_message=str(e),
            )

        # Execute SQL via BIP
        report_path = conn.bip_report_path or "/Custom/DFMiner/DFMiner_SQL.xdo"
        try:
            columns, rows, duration_ms = execute_sql(
                pod_url=conn.pod_url,
                session_token=token,
                sql=req.sql,
                max_rows=max_rows,
                timeout=conn.query_timeout_seconds,
                api_base_path=conn.api_base_path,
                rest_api_version=conn.rest_api_version,
                report_path=report_path,
                proxy=proxy,
            )
        except BIPAuthError:
            # Session expired — invalidate and retry once
            session_manager.invalidate(conn.id)
            try:
                token = self._get_auth_token(conn, password, proxy)
                columns, rows, duration_ms = execute_sql(
                    pod_url=conn.pod_url,
                    session_token=token,
                    sql=req.sql,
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
                self.db.flush()
                return QueryExecuteResponse(
                    query_id=history.id,
                    status="failed",
                    error_message=str(e),
                )
        except BIPQueryError as e:
            history.status = "failed"
            history.error_message = str(e)
            self.db.flush()
            return QueryExecuteResponse(
                query_id=history.id,
                status="failed",
                error_message=str(e),
            )

        # Apply data masking
        masking_svc = DataMaskingService(self.db)
        rows = masking_svc.apply_masking(conn.id, req.sql, columns, rows)

        # Store results
        truncated = len(rows) >= max_rows
        history.status = "completed"
        history.column_names = columns
        history.row_count = len(rows)
        history.duration_ms = duration_ms
        history.result_data = {"columns": columns, "rows": rows}
        self.db.flush()

        return QueryExecuteResponse(
            query_id=history.id,
            status="completed",
            column_names=columns,
            rows=rows,
            row_count=len(rows),
            duration_ms=duration_ms,
            truncated=truncated,
        )

    def _execute_via_adapter(
        self,
        conn: DFMinerConnection,
        req: QueryExecuteRequest,
        history: DFMinerQueryHistory,
        max_rows: int,
        user_id: str,
    ) -> QueryExecuteResponse:
        """Execute via universal adapter (PostgreSQL, MSSQL, MySQL, etc.)."""
        try:
            from src.services.connection_service import ConnectionService
            from src.adapters import get_adapter

            svc = ConnectionService(self.db)
            params = svc.build_adapter_params(conn)
            adapter = get_adapter(conn.connector_type, params)

            result = adapter.execute_query(req.sql, max_rows=max_rows)
            adapter.close()

            columns = result.columns
            rows = result.rows
            duration_ms = result.duration_ms

        except KeyError as e:
            history.status = "failed"
            history.error_message = str(e)
            self.db.flush()
            return QueryExecuteResponse(
                query_id=history.id,
                status="failed",
                error_message=str(e),
            )
        except Exception as e:
            history.status = "failed"
            history.error_message = str(e)[:2000]
            self.db.flush()
            return QueryExecuteResponse(
                query_id=history.id,
                status="failed",
                error_message=str(e),
            )

        # Apply data masking
        masking_svc = DataMaskingService(self.db)
        rows = masking_svc.apply_masking(conn.id, req.sql, columns, rows)

        # Store results
        truncated = result.truncated
        history.status = "completed"
        history.column_names = columns
        history.row_count = len(rows)
        history.duration_ms = duration_ms
        history.result_data = {"columns": columns, "rows": rows}
        self.db.flush()

        return QueryExecuteResponse(
            query_id=history.id,
            status="completed",
            column_names=columns,
            rows=rows,
            row_count=len(rows),
            duration_ms=duration_ms,
            truncated=truncated,
        )

    # ─── Background (Async) Execution ──────────────────────────────────────

    def execute_async(
        self, req: QueryExecuteRequest, user_id: str
    ) -> QueryExecuteResponse:
        """
        Submit SQL for background execution via Celery worker.
        Returns immediately with query_id + celery_task_id for polling.
        """
        # 1. Validate connection exists (needed for dialect-aware DML guard)
        conn = self._get_connection(req.connection_id, user_id)

        # 2. DML Guard (dialect-aware, validate before queuing)
        try:
            validate_sql(req.sql, connector_type=conn.connector_type)
        except DMLGuardError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )
        max_rows = req.max_rows or conn.max_rows

        # 3. Create history record (pending — worker will move to running)
        history = DFMinerQueryHistory(
            connection_id=conn.id,
            sql_text=req.sql,
            status="pending",
            executed_by=user_id,
            is_background=True,
        )
        self.db.add(history)
        self.db.flush()

        # 4. Submit Celery task
        from src.workers.query_tasks import execute_query_task

        task = execute_query_task.delay(
            query_id=history.id,
            connection_id=conn.id,
            sql=req.sql,
            max_rows=max_rows,
            user_id=user_id,
        )

        # 5. Store Celery task ID on history record
        history.celery_task_id = task.id
        self.db.flush()

        logger.info(
            "Query %s submitted to Celery (task_id=%s, sql=%s)",
            history.id, task.id, req.sql[:200],
        )

        return QueryExecuteResponse(
            query_id=history.id,
            status="pending",
            is_background=True,
            celery_task_id=task.id,
        )

    # ─── Query Status (for polling) ───────────────────────────────────────

    def get_query_status(
        self, query_id: str, user_id: str
    ) -> QueryStatusResponse:
        """Get current status of a background query (lightweight polling)."""
        record = (
            self.db.query(DFMinerQueryHistory)
            .filter(DFMinerQueryHistory.id == query_id)
            .filter(DFMinerQueryHistory.executed_by == user_id)
            .first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Query not found",
            )

        truncated = False
        if record.status == "completed" and record.result_data:
            rows = record.result_data.get("rows", [])
            # Check if result was capped (we stored max_rows in connection)
            truncated = bool(rows and record.row_count and record.row_count >= 100000)

        return QueryStatusResponse(
            query_id=record.id,
            status=record.status,
            row_count=record.row_count,
            duration_ms=record.duration_ms,
            error_message=record.error_message,
            truncated=truncated,
            is_background=record.is_background,
            celery_task_id=record.celery_task_id,
        )

    # ─── Cancel Query ─────────────────────────────────────────────────────

    def cancel_query(
        self, query_id: str, user_id: str
    ) -> QueryStatusResponse:
        """Cancel a pending or running background query."""
        record = (
            self.db.query(DFMinerQueryHistory)
            .filter(DFMinerQueryHistory.id == query_id)
            .filter(DFMinerQueryHistory.executed_by == user_id)
            .first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Query not found",
            )

        if record.status in ("completed", "failed", "cancelled"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot cancel query in '{record.status}' state",
            )

        # Revoke Celery task if it has one
        if record.celery_task_id:
            try:
                from src.workers.celery_app import celery_app
                celery_app.control.revoke(
                    record.celery_task_id, terminate=True, signal="SIGTERM"
                )
                logger.info(
                    "Revoked Celery task %s for query %s",
                    record.celery_task_id, query_id,
                )
            except Exception as e:
                logger.warning("Failed to revoke task %s: %s", record.celery_task_id, e)

        record.status = "cancelled"
        self.db.flush()

        return QueryStatusResponse(
            query_id=record.id,
            status="cancelled",
            row_count=record.row_count,
            duration_ms=record.duration_ms,
            is_background=record.is_background,
            celery_task_id=record.celery_task_id,
        )

    # ─── History ──────────────────────────────────────────────────────────

    def get_history(
        self,
        user_id: str,
        connection_id: str | None = None,
        search: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> QueryHistoryListResponse:
        q = self.db.query(DFMinerQueryHistory).filter(
            DFMinerQueryHistory.executed_by == user_id
        )
        if connection_id:
            q = q.filter(DFMinerQueryHistory.connection_id == connection_id)
        if search:
            q = q.filter(DFMinerQueryHistory.sql_text.ilike(f"%{search}%"))

        total = q.count()
        items = (
            q.order_by(DFMinerQueryHistory.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

        return QueryHistoryListResponse(
            items=[QueryHistoryItem.model_validate(item) for item in items],
            total=total,
            skip=skip,
            limit=limit,
        )

    def get_history_detail(
        self, query_id: str, user_id: str
    ) -> QueryHistoryDetail:
        record = (
            self.db.query(DFMinerQueryHistory)
            .filter(DFMinerQueryHistory.id == query_id)
            .filter(DFMinerQueryHistory.executed_by == user_id)
            .first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Query not found",
            )
        return QueryHistoryDetail.model_validate(record)

    # ─── Server-Side SQL Validation ─────────────────────────────────────

    def validate_sql_server_side(
        self,
        connection_id: str,
        sql: str,
        user_id: str,
    ) -> dict:
        """
        Validate SQL by asking the database to parse without executing.
        Uses EXPLAIN PLAN (Oracle/PostgreSQL/MySQL/DB2) or SET PARSEONLY (MSSQL).
        Oracle Fusion (BIP) is skipped since BIP doesn't support EXPLAIN PLAN.
        """
        conn = self._get_connection(connection_id, user_id)
        ct = conn.connector_type or "ORACLE_FUSION"

        # Oracle Fusion via BIP — can't validate server-side
        if ct in _ORACLE_FUSION_TYPES:
            return {"valid": True, "method": "skipped", "message": "BIP connections don't support server-side validation"}

        # For direct DB connections, use the adapter
        try:
            from src.services.connection_service import ConnectionService
            from src.adapters import get_adapter

            svc = ConnectionService(self.db)
            params = svc.build_adapter_params(conn)
            adapter = get_adapter(ct, params)

            if ct == "ORACLE_DB" or ct == "ORACLE_EBS":
                validate_sql_str = f"EXPLAIN PLAN FOR {sql}"
            elif ct == "POSTGRESQL":
                validate_sql_str = f"EXPLAIN {sql}"
            elif ct == "MYSQL":
                validate_sql_str = f"EXPLAIN {sql}"
            elif ct == "MSSQL":
                validate_sql_str = f"SET PARSEONLY ON; {sql}; SET PARSEONLY OFF;"
            elif ct == "DB2":
                validate_sql_str = f"EXPLAIN PLAN FOR {sql}"
            else:
                adapter.close()
                return {"valid": True, "method": "skipped", "message": f"Unsupported dialect: {ct}"}

            adapter.execute_query(validate_sql_str, max_rows=1)
            adapter.close()

            return {"valid": True, "method": "explain", "message": "SQL syntax is valid"}

        except Exception as e:
            error_msg = str(e)[:500]
            # Classify error type
            error_type = "syntax_error"
            if "does not exist" in error_msg.lower() or "ORA-00942" in error_msg:
                error_type = "table_not_found"
            elif "column" in error_msg.lower() and ("not found" in error_msg.lower() or "ORA-00904" in error_msg):
                error_type = "column_not_found"

            return {
                "valid": False,
                "method": "explain",
                "message": error_msg,
                "error_type": error_type,
            }

    # ─── Helpers ──────────────────────────────────────────────────────────

    def _get_connection(self, connection_id: str, user_id: str) -> DFMinerConnection:
        """Get and validate a connection (ownership + active check)."""
        conn = (
            self.db.query(DFMinerConnection)
            .filter(DFMinerConnection.id == connection_id)
            .filter(DFMinerConnection.created_by == user_id)
            .filter(DFMinerConnection.is_active.is_(True))
            .first()
        )
        if not conn:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection not found or inactive",
            )
        return conn

    def _get_auth_token(
        self,
        conn: DFMinerConnection,
        password: str,
        proxy: ProxyConfig | None = None,
    ) -> str:
        """
        Get auth token for an Oracle Fusion connection.
        Supports OAuth2 Client Credentials and Basic Auth (with session cache).
        """
        # OAuth2 Client Credentials flow
        if conn.auth_type == "OAUTH" and conn.oauth_token_url and conn.oauth_client_id_encrypted:
            # Check cache first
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

        # Basic Auth (default)
        return get_session_or_authenticate(
            conn.id, conn.pod_url, conn.username, password, proxy=proxy,
        )
