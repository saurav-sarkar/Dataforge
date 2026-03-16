"""
DFMiner — Query Execution & History Endpoints
Supports both synchronous and background (Celery) execution.
All query executions are audit-logged.
Per-user rate limiting enforced via Redis.
"""
import io

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.schemas.query import (
    QueryExecuteRequest,
    QueryExecuteResponse,
    QueryHistoryDetail,
    QueryHistoryListResponse,
    QueryStatusResponse,
    ValidateSQLServerRequest,
    ValidateSQLServerResponse,
)
from src.core.perf import perf_timer
from src.services.audit_service import AuditService
from src.services.query_service import QueryService
from src.services.rate_limiter import rate_limiter

router = APIRouter(tags=["queries"])


@router.post("/execute", response_model=QueryExecuteResponse)
async def execute_query(
    req: QueryExecuteRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Execute a SQL query against Oracle Fusion Cloud.

    - **background=false** (default): Synchronous — blocks until results are ready.
    - **background=true**: Asynchronous — returns immediately with query_id.
      Poll GET /execute/{query_id}/status for progress.
      Fetch results via GET /history/{query_id} when status=completed.

    Rate limited to DFMINER_RATE_LIMIT_PER_HOUR (default 120) queries per user per hour.
    """
    # ─── Rate limit check ─────────────────────────────────────────────────
    rl = rate_limiter.check(user_id)
    if not rl["allowed"]:
        return JSONResponse(
            status_code=429,
            content={
                "detail": f"Rate limit exceeded. Max {rl['limit']} queries per hour.",
                "retry_after": rl["retry_after"],
            },
            headers={
                "Retry-After": str(rl["retry_after"]),
                "X-RateLimit-Limit": str(rl["limit"]),
                "X-RateLimit-Remaining": "0",
            },
        )

    svc = QueryService(db)

    if req.background:
        result = svc.execute_async(req, user_id)
        status_text = "queued"
    else:
        with perf_timer(f"query_execute[sync,max_rows={req.max_rows}]"):
            result = svc.execute(req, user_id)
        status_text = "success" if result.status == "completed" else "failed"

    AuditService(db).log(
        user_id=user_id,
        action="query.execute",
        resource_type="query",
        resource_id=result.query_id,
        connection_id=req.connection_id,
        details={
            "sql": req.sql[:500],
            "max_rows": req.max_rows,
            "background": req.background,
            "row_count": result.row_count,
            "duration_ms": result.duration_ms,
            "truncated": result.truncated,
            "celery_task_id": result.celery_task_id,
        },
        request=request,
        status=status_text,
        error_message=result.error_message,
    )

    return result


@router.get("/execute/{query_id}/status", response_model=QueryStatusResponse)
async def get_query_status(
    query_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Poll the status of a background query.
    Returns lightweight status info (no result data).
    Use GET /history/{query_id} to fetch full results when status=completed.
    """
    svc = QueryService(db)
    return svc.get_query_status(query_id, user_id)


@router.post("/execute/{query_id}/cancel", response_model=QueryStatusResponse)
async def cancel_query(
    query_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Cancel a pending or running background query."""
    svc = QueryService(db)
    result = svc.cancel_query(query_id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="query.cancel",
        resource_type="query",
        resource_id=query_id,
        details={"celery_task_id": result.celery_task_id},
        request=request,
        status="cancelled",
    )

    return result


@router.post("/queries/validate", response_model=ValidateSQLServerResponse)
async def validate_sql_server(
    req: ValidateSQLServerRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Validate SQL server-side by asking the database to parse without executing.
    Uses EXPLAIN PLAN (Oracle DB/PostgreSQL/MySQL/DB2) or SET PARSEONLY (MSSQL).
    Oracle Fusion (BIP) connections are skipped since BIP doesn't support EXPLAIN.
    """
    svc = QueryService(db)
    result = svc.validate_sql_server_side(
        connection_id=req.connection_id,
        sql=req.sql,
        user_id=user_id,
    )

    AuditService(db).log(
        user_id=user_id,
        action="query.validate_server",
        resource_type="query",
        resource_id=None,
        connection_id=req.connection_id,
        details={
            "valid": result["valid"],
            "method": result["method"],
        },
        request=request,
        status="success" if result["valid"] else "failed",
    )

    return ValidateSQLServerResponse(**result)


@router.get("/history", response_model=QueryHistoryListResponse)
async def get_history(
    connection_id: str | None = Query(None),
    search: str | None = Query(None, min_length=2, max_length=200),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List query history. Optional full-text search on SQL text."""
    svc = QueryService(db)
    return svc.get_history(user_id, connection_id=connection_id, search=search, skip=skip, limit=limit)


@router.get("/history/{query_id}", response_model=QueryHistoryDetail)
async def get_history_detail(
    query_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = QueryService(db)
    return svc.get_history_detail(query_id, user_id)


@router.get("/history/{query_id}/export")
async def export_query_result(
    query_id: str,
    request: Request,
    format: str = Query("xlsx", pattern="^(xlsx|csv)$"),
    pgp: bool = Query(False, description="Encrypt the exported file with the user's PGP key"),
    pgp_key_id: str | None = Query(None, description="Specific PGP key ID to use (defaults to user's default key)"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Export query results as Excel (.xlsx) or CSV.
    Optionally PGP-encrypt the file (pgp=true) — uses the user's default PGP key
    or a specific key if pgp_key_id is provided.
    """
    svc = QueryService(db)
    detail = svc.get_history_detail(query_id, user_id)

    if not detail.result_data:
        raise HTTPException(status_code=404, detail="No result data for this query")

    columns = detail.result_data.get("columns", [])
    rows = detail.result_data.get("rows", [])

    base_filename = f"dfminer-export-{query_id[:8]}"

    if format == "xlsx":
        from openpyxl import Workbook
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        ws = wb.active
        ws.title = "DFMiner Export"

        # Header row (bold)
        for col_idx, col_name in enumerate(columns, 1):
            cell = ws.cell(row=1, column=col_idx, value=col_name)
            cell.font = cell.font.copy(bold=True)

        # Data rows
        for row_idx, row in enumerate(rows, 2):
            for col_idx, value in enumerate(row, 1):
                ws.cell(row=row_idx, column=col_idx, value=value)

        # Auto-width columns (capped at 50)
        for col_idx in range(1, len(columns) + 1):
            max_len = len(str(columns[col_idx - 1]))
            for row in ws.iter_rows(min_row=2, max_row=min(102, ws.max_row), min_col=col_idx, max_col=col_idx):
                for cell in row:
                    if cell.value is not None:
                        max_len = max(max_len, len(str(cell.value)))
            ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 2, 50)

        buffer = io.BytesIO()
        wb.save(buffer)
        file_bytes = buffer.getvalue()
        filename = f"{base_filename}.xlsx"
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    else:
        # CSV format
        import csv

        str_buffer = io.StringIO()
        writer = csv.writer(str_buffer)
        writer.writerow(columns)
        writer.writerows(rows)
        file_bytes = str_buffer.getvalue().encode("utf-8")
        filename = f"{base_filename}.csv"
        media_type = "text/csv"

    # ─── PGP encryption (optional) ────────────────────────────────────────
    pgp_encrypted = False
    if pgp:
        from src.services.pgp_service import PGPEncryptionService
        from src.models.pgp_key import DFMinerPGPKey

        if pgp_key_id:
            raw = db.query(DFMinerPGPKey).filter(
                DFMinerPGPKey.id == pgp_key_id,
                DFMinerPGPKey.user_id == user_id,
            ).first()
            if not raw:
                raise HTTPException(status_code=404, detail="PGP key not found")
            public_key_armor = raw.public_key_armor
        else:
            raw = db.query(DFMinerPGPKey).filter(
                DFMinerPGPKey.user_id == user_id,
                DFMinerPGPKey.is_default == True,
                DFMinerPGPKey.is_active == True,
            ).first()
            if not raw:
                raise HTTPException(
                    status_code=400,
                    detail="No default PGP key configured. Upload or generate a key first.",
                )
            public_key_armor = raw.public_key_armor

        file_bytes = PGPEncryptionService.encrypt_bytes(file_bytes, public_key_armor, filename)
        filename += ".pgp"
        media_type = "application/pgp-encrypted"
        pgp_encrypted = True

    AuditService(db).log(
        user_id=user_id,
        action="query.export",
        resource_type="query",
        resource_id=query_id,
        details={
            "format": format,
            "row_count": len(rows),
            "pgp_encrypted": pgp_encrypted,
        },
        request=request,
        status="success",
    )

    return StreamingResponse(
        io.BytesIO(file_bytes) if isinstance(file_bytes, bytes) else iter([file_bytes]),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
