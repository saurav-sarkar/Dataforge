"""
DFSecure — Compliance Tags Endpoints
SOX/ITGC/GDPR/HIPAA/ISO27001 compliance framework tagging CRUD + seed.
"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.schemas.compliance_tag import (
    ComplianceTagResponse,
    ComplianceTagListResponse,
    ComplianceTagCreateRequest,
    ComplianceTagUpdateRequest,
    ComplianceTagBulkRequest,
    ComplianceTagSeedResponse,
)
from src.services.compliance_tag_service import ComplianceTagService
from src.services.audit_service import AuditService

router = APIRouter(prefix="/compliance-tags", tags=["compliance-tags"])


def _get_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown").split(",")[0].strip()


@router.get("", response_model=ComplianceTagListResponse)
def list_tags(
    framework: str | None = None,
    resource_type: str | None = None,
    resource_id: str | None = None,
    is_active: bool | None = None,
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ComplianceTagService(db)
    items, total = svc.list_tags(
        framework=framework, resource_type=resource_type,
        resource_id=resource_id, is_active=is_active,
        skip=skip, limit=limit,
    )
    return ComplianceTagListResponse(
        items=[ComplianceTagResponse.model_validate(t) for t in items],
        total=total,
    )


@router.get("/resource/{resource_type}/{resource_id}")
def get_tags_for_resource(
    resource_type: str,
    resource_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ComplianceTagService(db)
    tags = svc.get_tags_for_resource(resource_type, resource_id)
    return {
        "items": [ComplianceTagResponse.model_validate(t) for t in tags],
        "total": len(tags),
    }


@router.post("", response_model=ComplianceTagResponse, status_code=201)
def create_tag(
    data: ComplianceTagCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ComplianceTagService(db)
    tag_data = data.model_dump()
    tag_data["created_by"] = user_id
    tag = svc.create_tag(tag_data)

    AuditService(db).log(
        user_id=user_id,
        action="CREATE_COMPLIANCE_TAG",
        resource_type="compliance_tags",
        resource_id=str(tag.id),
        detail={"framework": tag.framework, "control_id": tag.control_id},
        ip_address=_get_ip(request),
    )

    return ComplianceTagResponse.model_validate(tag)


@router.patch("/{tag_id}", response_model=ComplianceTagResponse)
def update_tag(
    tag_id: str,
    data: ComplianceTagUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ComplianceTagService(db)
    updates = {k: v for k, v in data.model_dump().items() if v is not None}
    tag = svc.update_tag(tag_id, updates)

    AuditService(db).log(
        user_id=user_id,
        action="UPDATE_COMPLIANCE_TAG",
        resource_type="compliance_tags",
        resource_id=tag_id,
        detail=updates,
        ip_address=_get_ip(request),
    )

    return ComplianceTagResponse.model_validate(tag)


@router.delete("/{tag_id}", status_code=204)
def delete_tag(
    tag_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ComplianceTagService(db)
    tag = svc.get_tag(tag_id)
    detail = {"framework": tag.framework, "control_id": tag.control_id}
    svc.delete_tag(tag_id)

    AuditService(db).log(
        user_id=user_id,
        action="DELETE_COMPLIANCE_TAG",
        resource_type="compliance_tags",
        resource_id=tag_id,
        detail=detail,
        ip_address=_get_ip(request),
    )


@router.post("/bulk", status_code=201)
def bulk_tag_resource(
    data: ComplianceTagBulkRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ComplianceTagService(db)
    tags = svc.bulk_tag(data.resource_type, data.resource_id, data.tag_ids)

    AuditService(db).log(
        user_id=user_id,
        action="BULK_TAG_RESOURCE",
        resource_type="compliance_tags",
        detail={"resource_type": data.resource_type, "resource_id": data.resource_id, "count": len(tags)},
        ip_address=_get_ip(request),
    )

    return {
        "items": [ComplianceTagResponse.model_validate(t) for t in tags],
        "total": len(tags),
    }


@router.post("/seed", response_model=ComplianceTagSeedResponse)
def seed_tags(
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ComplianceTagService(db)
    stats = svc.seed()

    AuditService(db).log(
        user_id=user_id,
        action="SEED_COMPLIANCE_TAGS",
        resource_type="compliance_tags",
        detail=stats,
        ip_address=_get_ip(request),
    )

    return ComplianceTagSeedResponse(**stats)
