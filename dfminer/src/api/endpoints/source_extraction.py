"""
DFMiner -- Source Extraction Endpoints
Extract data from source systems and create source tables.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db, get_client_data_db
from src.models.extraction_job import DFMinerExtractionJob
from src.schemas.extraction import (
    ExtractionJobListResponse,
    ExtractionJobResponse,
    ExtractionPreviewRequest,
    ExtractionPreviewResponse,
    ExtractToSourceTableRequest,
    ExtractToSourceTableResponse,
)
from src.services.audit_service import AuditService
from src.services.source_extraction_service import SourceExtractionService

router = APIRouter(prefix="/extract", tags=["extraction"])


@router.post("/to-source-table", response_model=ExtractToSourceTableResponse)
async def extract_to_source_table(
    req: ExtractToSourceTableRequest,
    request: Request,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Extract data from a source system and create a source table.

    If background=true (default), submits a Celery task and returns immediately.
    If background=false, runs synchronously.
    """
    if req.background:
        # Submit Celery task
        from src.workers.celery_app import celery_app
        from uuid import uuid4

        job_id = str(uuid4())
        job = DFMinerExtractionJob(
            id=job_id,
            connector_id=req.connector_id,
            project_id=req.project_id,
            entity_type_id=req.entity_type_id,
            entity_code=req.entity_code,
            extraction_type="query" if req.extraction_query else "entity_extract",
            source_object=req.source_object,
            extraction_query=req.extraction_query,
            extraction_filters=req.extraction_filters,
            seed_pack_mapping_id=req.seed_pack_mapping_id,
            status="pending",
            progress_pct=0,
            progress_detail="Queued for extraction",
            is_background=True,
            created_by=user_id,
            updated_by=user_id,
        )
        db.add(job)
        db.flush()

        task = celery_app.send_task(
            "dfminer.extract_source_table",
            kwargs={
                "extraction_job_id": job_id,
                "connector_id": req.connector_id,
                "project_id": req.project_id,
                "entity_type_id": req.entity_type_id,
                "entity_code": req.entity_code,
                "user_id": user_id,
                "extraction_query": req.extraction_query,
                "source_object": req.source_object,
                "extraction_filters": req.extraction_filters,
                "seed_pack_mapping_id": req.seed_pack_mapping_id,
                "table_name_override": req.table_name_override,
                "max_rows": req.max_rows,
            },
            queue="dfminer",
        )

        job.celery_task_id = task.id
        db.flush()

        AuditService(db).log(
            user_id=user_id,
            action="extraction.submit",
            resource_type="extraction_job",
            resource_id=job_id,
            details={
                "connector_id": req.connector_id,
                "entity_code": req.entity_code,
                "background": True,
            },
            request=request,
            status="success",
        )

        return ExtractToSourceTableResponse(
            success=True,
            job_id=job_id,
            celery_task_id=task.id,
            is_background=True,
            message="Extraction job submitted",
        )

    # Synchronous extraction
    svc = SourceExtractionService(db, clientdata_db)
    result = svc.extract_to_source_table(
        connector_id=req.connector_id,
        project_id=req.project_id,
        entity_type_id=req.entity_type_id,
        entity_code=req.entity_code,
        user_id=user_id,
        extraction_query=req.extraction_query,
        source_object=req.source_object,
        extraction_filters=req.extraction_filters,
        seed_pack_mapping_id=req.seed_pack_mapping_id,
        table_name_override=req.table_name_override,
        max_rows=req.max_rows,
    )

    AuditService(db).log(
        user_id=user_id,
        action="extraction.complete",
        resource_type="extraction_job",
        resource_id=result.get("job_id"),
        details={
            "table_name": result.get("table_name"),
            "row_count": result.get("row_count"),
            "duration_ms": result.get("duration_ms"),
        },
        request=request,
        status="success",
    )

    return ExtractToSourceTableResponse(**result)


@router.get("/{job_id}/status", response_model=ExtractionJobResponse)
async def get_job_status(
    job_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Get extraction job status (for polling)."""
    job = db.query(DFMinerExtractionJob).filter(DFMinerExtractionJob.id == job_id).first()
    if not job:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Extraction job not found")
    return ExtractionJobResponse.model_validate(job)


@router.post("/{job_id}/cancel")
async def cancel_extraction(
    job_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Cancel a running extraction job."""
    job = db.query(DFMinerExtractionJob).filter(DFMinerExtractionJob.id == job_id).first()
    if not job:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Extraction job not found")

    if job.status in ("completed", "failed", "cancelled"):
        return {"success": False, "message": f"Job already {job.status}"}

    # Revoke Celery task if running
    if job.celery_task_id:
        from src.workers.celery_app import celery_app
        celery_app.control.revoke(job.celery_task_id, terminate=True)

    job.status = "cancelled"
    job.progress_detail = "Cancelled by user"
    db.flush()

    AuditService(db).log(
        user_id=user_id,
        action="extraction.cancel",
        resource_type="extraction_job",
        resource_id=job_id,
        details={},
        request=request,
        status="success",
    )

    return {"success": True, "message": "Extraction cancelled"}


@router.get("/jobs", response_model=ExtractionJobListResponse)
async def list_jobs(
    project_id: str | None = Query(None),
    connector_id: str | None = Query(None),
    status_filter: str | None = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List extraction jobs."""
    q = db.query(DFMinerExtractionJob)
    if project_id:
        q = q.filter(DFMinerExtractionJob.project_id == project_id)
    if connector_id:
        q = q.filter(DFMinerExtractionJob.connector_id == connector_id)
    if status_filter:
        q = q.filter(DFMinerExtractionJob.status == status_filter)
    total = q.count()
    items = q.order_by(DFMinerExtractionJob.created_at.desc()).offset(skip).limit(limit).all()
    return ExtractionJobListResponse(
        items=[ExtractionJobResponse.model_validate(j) for j in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post("/preview", response_model=ExtractionPreviewResponse)
async def preview_extraction(
    req: ExtractionPreviewRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Preview extraction (dry run with sample data)."""
    from src.adapters import get_adapter
    from src.services.source_connector_service import SourceConnectorService

    svc = SourceConnectorService(db)
    conn = svc.get(req.connector_id)
    params = svc._build_adapter_params(conn)
    adapter = get_adapter(conn.connector_type, params)

    try:
        if req.extraction_query:
            result = adapter.execute_query(req.extraction_query, max_rows=req.max_rows)
        elif req.source_object:
            result = adapter.extract_table(req.source_object, max_rows=req.max_rows)
        else:
            return ExtractionPreviewResponse(
                success=False,
                message="Either extraction_query or source_object is required",
            )

        return ExtractionPreviewResponse(
            success=True,
            columns=result.columns,
            sample_rows=result.rows[:req.max_rows],
            row_count=result.row_count,
            message=f"Preview: {result.row_count} rows sampled",
        )
    except Exception as e:
        return ExtractionPreviewResponse(success=False, message=str(e))
    finally:
        adapter.close()
