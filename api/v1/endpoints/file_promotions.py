"""
File Promotion API Endpoints.

NO prefix here — router.py adds /file-promotions.

Endpoints:
  GET    /recommend/{file_id}    Get promotion recommendation (no side effects)
  POST   /promote                User-approved: initiate promotion
  GET    /status/{file_id}       Get promotion status for a file
  GET    /                       List promotions (filter by project/status)
  GET    /{id}                   Get promotion detail
  GET    /settings/threshold     Get promotion threshold
  PUT    /settings/threshold     Update promotion threshold
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_client_data_session
from schemas.file_promotion_schemas import (
    PromotionRecommendation,
    PromoteFileRequest,
    FilePromotionResponse,
    FilePromotionListResponse,
    PromotionTaskProgressResponse,
    PromotionThresholdResponse,
    PromotionThresholdUpdate,
)

router = APIRouter(tags=["File Promotions"])


# ============================================================================
# Recommendation (read-only)
# ============================================================================

@router.get(
    "/recommend/{file_id}",
    response_model=PromotionRecommendation,
    summary="Get promotion recommendation for a file",
)
async def get_recommendation(
    file_id: str,
    db: Session = Depends(get_db),
):
    """Check if file qualifies for promotion. No side effects."""
    from services.file_promotion_service import FilePromotionService
    svc = FilePromotionService(db)
    result = svc.get_promotion_recommendation(UUID(file_id))
    return PromotionRecommendation(**result)


# ============================================================================
# Promote (user-approved action)
# ============================================================================

@router.post(
    "/promote",
    response_model=FilePromotionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Initiate file promotion (async via Celery)",
)
async def promote_file(
    req: PromoteFileRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    """
    User-approved promotion. Queues a Celery task to create the source table.
    Returns the FilePromotion record with celery_task_id for polling.
    """
    from src.models.file_model import FileCatalog
    from src.models.file_promotion_model import FilePromotion
    from uuid import uuid4
    from datetime import datetime, timezone

    # Verify file exists
    file_rec = db.query(FileCatalog).filter(
        FileCatalog.file_id == req.file_id,
        FileCatalog.is_deleted == False,
    ).first()
    if not file_rec:
        raise HTTPException(status_code=404, detail=f"File {req.file_id} not found")

    # Concurrency guard
    if file_rec.promotion_status == 'in_progress':
        raise HTTPException(status_code=409, detail="Promotion already in progress")
    if file_rec.promotion_status == 'completed':
        raise HTTPException(status_code=409, detail="File already promoted")

    # Get qualification score for metadata
    from src.models.qualification_models import QualificationScore
    score = db.query(QualificationScore).filter(
        QualificationScore.file_id == str(req.file_id)
    ).first()

    # Create pending promotion record
    promotion = FilePromotion(
        id=uuid4(),
        file_id=req.file_id,
        project_id=req.project_id,
        entity_type_id=file_rec.entity_type_id,
        qualification_score_id=UUID(str(score.id)) if score else None,
        readiness_score=score.readiness_score if score else None,
        qualification_decision=(score.decision_override or score.decision) if score else None,
        original_filename=file_rec.original_filename,
        file_size_bytes=file_rec.file_size_bytes,
        promotion_status='pending',
        promotion_trigger='manual',
        promoted_by=req.promoted_by,
    )
    db.add(promotion)
    file_rec.promotion_status = 'pending'
    db.commit()

    # Queue Celery task — pass promotion_id so task works on existing record
    from src.workers.tasks.promotion.promotion_tasks import promote_file_task
    task = promote_file_task.delay(
        promotion_id=str(promotion.id),
        file_id=str(req.file_id),
        project_id=str(req.project_id),
        entity_name=req.entity_name,
        table_name_override=req.table_name_override,
        version=req.version,
        promoted_by=req.promoted_by,
    )

    # Store celery task ID
    promotion.celery_task_id = task.id
    promotion.promotion_status = 'in_progress'
    file_rec.promotion_status = 'in_progress'
    db.commit()
    db.refresh(promotion)

    return FilePromotionResponse.model_validate(promotion)


# ============================================================================
# Task Progress Polling (real-time Celery progress)
# ============================================================================

@router.get(
    "/task-progress/{task_id}",
    response_model=PromotionTaskProgressResponse,
    summary="Poll Celery promotion task progress",
)
async def get_task_progress(task_id: str):
    """Check real-time progress of a promotion task (rows loaded, ETA, etc.)."""
    from celery.result import AsyncResult

    result = AsyncResult(task_id)

    response = PromotionTaskProgressResponse(
        task_id=task_id,
        status=result.status,
    )

    if result.status == 'PROGRESS':
        meta = result.info or {}
        response.progress = meta.get('progress', 0)
        response.step = meta.get('step', '')
        response.rows_loaded = meta.get('rows_loaded')
        response.total_rows = meta.get('total_rows')
        response.elapsed_secs = meta.get('elapsed_secs')
        response.estimated_remaining_secs = meta.get('estimated_remaining_secs')
    elif result.status == 'SUCCESS':
        response.progress = 100
        response.result = result.result if isinstance(result.result, dict) else None
    elif result.status == 'FAILURE':
        response.error = str(result.result) if result.result else 'Unknown error'

    return response


# ============================================================================
# Status & Listing
# ============================================================================

@router.get(
    "/status/{file_id}",
    response_model=FilePromotionResponse,
    summary="Get latest promotion status for a file",
)
async def get_promotion_status(
    file_id: str,
    db: Session = Depends(get_db),
):
    from services.file_promotion_service import FilePromotionService
    svc = FilePromotionService(db)
    promotion = svc.get_promotion_status(UUID(file_id))
    if not promotion:
        raise HTTPException(status_code=404, detail=f"No promotion for file {file_id}")
    return FilePromotionResponse.model_validate(promotion)


@router.get(
    "",
    response_model=FilePromotionListResponse,
    summary="List promotions with filters",
)
async def list_promotions(
    project_id: str = Query(None),
    promotion_status: str = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    from services.file_promotion_service import FilePromotionService
    svc = FilePromotionService(db)
    result = svc.list_promotions(
        project_id=UUID(project_id) if project_id else None,
        status=promotion_status,
        skip=skip,
        limit=limit,
    )
    return FilePromotionListResponse(
        items=[FilePromotionResponse.model_validate(p) for p in result['items']],
        total=result['total'],
        skip=result['skip'],
        limit=result['limit'],
    )


@router.get(
    "/{promotion_id}",
    response_model=FilePromotionResponse,
    summary="Get promotion detail by ID",
)
async def get_promotion(
    promotion_id: str,
    db: Session = Depends(get_db),
):
    from services.file_promotion_service import FilePromotionService
    svc = FilePromotionService(db)
    promotion = svc.get_promotion(UUID(promotion_id))
    if not promotion:
        raise HTTPException(status_code=404, detail=f"Promotion {promotion_id} not found")
    return FilePromotionResponse.model_validate(promotion)


# ============================================================================
# Threshold Settings
# ============================================================================

@router.get(
    "/settings/threshold",
    response_model=PromotionThresholdResponse,
    summary="Get promotion threshold",
)
async def get_threshold(db: Session = Depends(get_db)):
    from services.file_promotion_service import FilePromotionService
    svc = FilePromotionService(db)
    return PromotionThresholdResponse(threshold=svc.get_promotion_threshold())


@router.put(
    "/settings/threshold",
    response_model=PromotionThresholdResponse,
    summary="Update promotion threshold",
)
async def update_threshold(
    data: PromotionThresholdUpdate,
    db: Session = Depends(get_db),
):
    from services.file_promotion_service import FilePromotionService
    svc = FilePromotionService(db)
    new_val = svc.update_promotion_threshold(data.threshold)
    return PromotionThresholdResponse(threshold=new_val)


# ============================================================================
# Delete Promotion (for cleanup / re-runs)
# ============================================================================

@router.delete(
    "/{promotion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a promotion record",
)
async def delete_promotion(
    promotion_id: str,
    db: Session = Depends(get_db),
):
    """Delete a promotion record and reset the file's promotion status."""
    from src.models.file_promotion_model import FilePromotion
    from src.models.file_model import FileCatalog

    promo = db.query(FilePromotion).filter(
        FilePromotion.id == promotion_id
    ).first()
    if not promo:
        raise HTTPException(status_code=404, detail=f"Promotion {promotion_id} not found")

    # Reset file's promotion columns
    file_rec = db.query(FileCatalog).filter(
        FileCatalog.file_id == promo.file_id
    ).first()
    if file_rec:
        file_rec.promotion_status = None
        file_rec.promotion_source_table_name = None
        file_rec.promoted_at = None

    db.delete(promo)
    db.commit()
