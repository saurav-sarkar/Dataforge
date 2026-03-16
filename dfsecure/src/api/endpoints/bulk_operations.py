"""
DFSecure — Bulk Operations Endpoints
Upload XLSX, preview, confirm, and track bulk role assignment operations.
Includes SSE progress streaming (7.12).
"""
import asyncio
import json
import logging

from fastapi import APIRouter, Depends, UploadFile, File, Query, HTTPException
from fastapi.responses import StreamingResponse
import io

from src.core.database import get_db
from src.services.bulk_operation_service import BulkOperationService
from src.services.audit_service import AuditService
from src.schemas.bulk_operation import (
    BulkOperationResponse,
    BulkOperationListResponse,
    BulkOperationDetailResponse,
    BulkOperationItemResponse,
    BulkUploadPreviewResponse,
    BulkUploadPreviewRow,
    BulkUploadConfirmRequest,
)

router = APIRouter(prefix="/bulk-operations", tags=["bulk-operations"])
logger = logging.getLogger(__name__)


@router.get("", response_model=BulkOperationListResponse)
def list_bulk_operations(
    connection_id: str | None = None,
    status: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db=Depends(get_db),
):
    svc = BulkOperationService(db)
    items, total = svc.list_operations(connection_id, status, skip, limit)
    return {"items": items, "total": total}


@router.get("/template")
def download_template():
    """Download a blank XLSX template for bulk role assignments."""
    xlsx_bytes = BulkOperationService.generate_template()
    return StreamingResponse(
        io.BytesIO(xlsx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=dfsecure_bulk_assignment_template.xlsx"},
    )


@router.post("/preview", response_model=BulkUploadPreviewResponse)
async def preview_upload(
    connection_id: str = Query(...),
    file: UploadFile = File(...),
    db=Depends(get_db),
):
    """Upload an XLSX file and preview validated rows before confirming."""
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xls")):
        return {"file_name": file.filename or "", "total_rows": 0, "valid_rows": 0, "invalid_rows": 0, "rows": []}

    content = await file.read()
    svc = BulkOperationService(db)

    parsed = svc.parse_xlsx(content, file.filename)
    validated = svc.validate_rows(parsed, connection_id)

    valid_count = sum(1 for r in validated if r["valid"])
    return {
        "file_name": file.filename,
        "total_rows": len(validated),
        "valid_rows": valid_count,
        "invalid_rows": len(validated) - valid_count,
        "rows": [
            BulkUploadPreviewRow(
                row_number=r["row_number"],
                username=r["username"],
                role_code=r["role_code"],
                action=r["action"],
                valid=r["valid"],
                error=r.get("error"),
            )
            for r in validated
        ],
    }


@router.post("/confirm", response_model=BulkOperationResponse, status_code=201)
def confirm_upload(
    req: BulkUploadConfirmRequest,
    user_id: str = Query("system"),
    db=Depends(get_db),
):
    """Confirm a previewed upload and start processing via Celery."""
    svc = BulkOperationService(db)
    op = svc.create_from_validated_rows(
        connection_id=req.connection_id,
        file_name=req.file_name,
        validated_rows=req.rows,
        user_id=user_id,
    )
    db.commit()

    # Dispatch Celery task
    from src.workers.tasks import process_bulk_operation_task
    process_bulk_operation_task.delay(op.id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="BULK_OPERATION_CREATED",
        resource_type="bulk_operation",
        resource_id=op.id,
        detail={"file_name": req.file_name, "total_items": op.total_items},
    )
    db.commit()

    return op


@router.get("/{operation_id}", response_model=BulkOperationDetailResponse)
def get_bulk_operation(operation_id: str, db=Depends(get_db)):
    svc = BulkOperationService(db)
    op = svc.get(operation_id)
    if not op:
        raise HTTPException(404, "Bulk operation not found")
    items = svc.get_items(operation_id)
    return BulkOperationDetailResponse(
        **BulkOperationResponse.model_validate(op).model_dump(),
        items=[BulkOperationItemResponse.model_validate(i) for i in items],
    )


@router.get("/{operation_id}/progress")
async def bulk_operation_progress_sse(operation_id: str, db=Depends(get_db)):
    """
    7.12 — SSE endpoint for real-time bulk operation progress.
    Streams progress events every 2 seconds until the operation completes.
    """
    svc = BulkOperationService(db)
    op = svc.get(operation_id)
    if not op:
        raise HTTPException(404, "Bulk operation not found")

    async def event_stream():
        while True:
            # Refresh from DB
            db.expire_all()
            op_fresh = svc.get(operation_id)
            if not op_fresh:
                yield _sse_event("error", {"message": "Operation not found"})
                break

            progress_data = {
                "status": op_fresh.status,
                "total_items": op_fresh.total_items,
                "items_processed": op_fresh.items_processed,
                "items_succeeded": op_fresh.items_succeeded,
                "items_failed": op_fresh.items_failed,
                "percent": round(
                    (op_fresh.items_processed / op_fresh.total_items * 100)
                    if op_fresh.total_items > 0 else 0,
                    1,
                ),
            }

            if op_fresh.status in ("COMPLETED", "FAILED", "CANCELLED"):
                progress_data["result_summary"] = op_fresh.result_summary
                yield _sse_event("complete", progress_data)
                break

            yield _sse_event("progress", progress_data)
            await asyncio.sleep(2)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


def _sse_event(event: str, data: dict) -> str:
    """Format a Server-Sent Event string."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"
