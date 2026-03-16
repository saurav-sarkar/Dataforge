"""
DFSecure — Access Review (Recertification) Endpoints
Create review campaigns, export worksheets, import sign-off.
"""
import io

from fastapi import APIRouter, Depends, UploadFile, File, Query
from fastapi.responses import StreamingResponse

from src.core.database import get_db
from src.services.access_review_service import AccessReviewService
from src.services.audit_service import AuditService
from src.schemas.access_review import (
    AccessReviewResponse,
    AccessReviewListResponse,
    AccessReviewCreateRequest,
    ImportSignoffResponse,
)

router = APIRouter(prefix="/access-reviews", tags=["access-reviews"])


@router.get("", response_model=AccessReviewListResponse)
def list_access_reviews(
    connection_id: str | None = None,
    status: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db=Depends(get_db),
):
    svc = AccessReviewService(db)
    items, total = svc.list_reviews(connection_id, status, skip, limit)
    return {"items": items, "total": total}


@router.get("/{review_id}", response_model=AccessReviewResponse)
def get_access_review(review_id: str, db=Depends(get_db)):
    svc = AccessReviewService(db)
    review = svc.get(review_id)
    if not review:
        from fastapi import HTTPException
        raise HTTPException(404, "Access review not found")
    return review


@router.post("", response_model=AccessReviewResponse, status_code=201)
def create_access_review(
    req: AccessReviewCreateRequest,
    user_id: str = Query("system"),
    db=Depends(get_db),
):
    svc = AccessReviewService(db)
    review = svc.create(
        connection_id=req.connection_id,
        name=req.name,
        user_id=user_id,
        review_type=req.review_type,
        target_modules=req.target_modules,
        target_user_ids=req.target_user_ids,
        due_date=req.due_date,
        notes=req.notes,
    )
    AuditService(db).log(
        user_id=user_id,
        action="ACCESS_REVIEW_CREATED",
        resource_type="access_review",
        resource_id=review.id,
        connection_id=req.connection_id,
        detail={"name": req.name, "review_type": req.review_type},
    )
    db.commit()
    return review


@router.get("/{review_id}/export")
def export_worksheet(review_id: str, user_id: str = Query("system"), db=Depends(get_db)):
    """Export recertification worksheet as XLSX."""
    svc = AccessReviewService(db)
    xlsx_bytes = svc.export_worksheet(review_id)

    AuditService(db).log(
        user_id=user_id,
        action="ACCESS_REVIEW_EXPORTED",
        resource_type="access_review",
        resource_id=review_id,
    )
    db.commit()

    return StreamingResponse(
        io.BytesIO(xlsx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=access_review_{review_id[:8]}.xlsx"},
    )


@router.post("/{review_id}/import", response_model=ImportSignoffResponse)
async def import_signoff(
    review_id: str,
    file: UploadFile = File(...),
    user_id: str = Query("system"),
    db=Depends(get_db),
):
    """Import completed recertification worksheet."""
    content = await file.read()
    svc = AccessReviewService(db)
    result = svc.import_signoff(review_id, content)

    AuditService(db).log(
        user_id=user_id,
        action="ACCESS_REVIEW_IMPORTED",
        resource_type="access_review",
        resource_id=review_id,
        detail=result,
    )
    db.commit()
    return result
