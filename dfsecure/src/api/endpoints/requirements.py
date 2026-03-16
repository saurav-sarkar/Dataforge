"""
DFSecure — Entity-Role Requirements Endpoints
Browse and seed the entity-role requirements matrix.
"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.schemas.requirement import (
    RequirementResponse,
    RequirementListResponse,
    RequirementCreateRequest,
    RequirementUpdateRequest,
    RequirementSummary,
    RequirementSummaryResponse,
    ModuleSummary,
    ModuleSummaryResponse,
    RequirementSeedResponse,
)
from src.services.requirement_seed_service import RequirementService
from src.services.audit_service import AuditService

router = APIRouter(prefix="/requirements", tags=["requirements"])


def _get_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown").split(",")[0].strip()


@router.get("", response_model=RequirementListResponse)
def list_requirements(
    module: str | None = None,
    entity_code: str | None = None,
    operation_type: str | None = None,
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RequirementService(db)
    items, total = svc.list(module=module, entity_code=entity_code, operation_type=operation_type, skip=skip, limit=limit)
    return RequirementListResponse(
        items=[RequirementResponse.model_validate(r) for r in items],
        total=total,
    )


@router.get("/summary", response_model=RequirementSummaryResponse)
def requirements_summary(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RequirementService(db)
    data = svc.summary()
    return RequirementSummaryResponse(
        items=[RequirementSummary(**d) for d in data],
        total=len(data),
    )


@router.get("/modules", response_model=ModuleSummaryResponse)
def requirements_modules(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RequirementService(db)
    data = svc.modules()
    return ModuleSummaryResponse(items=[ModuleSummary(**d) for d in data])


@router.post("/seed", response_model=RequirementSeedResponse)
def seed_requirements(
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Seed both role catalog and entity-role requirements from built-in data."""
    svc = RequirementService(db)
    stats = svc.seed_all()

    AuditService(db).log(
        user_id=user_id,
        action="SEED_REQUIREMENTS",
        resource_type="entity_role_requirements",
        detail=stats,
        ip_address=_get_ip(request),
    )

    return RequirementSeedResponse(**stats)


@router.post("", response_model=RequirementResponse, status_code=201)
def create_requirement(
    data: RequirementCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Create a new entity-role requirement."""
    svc = RequirementService(db)
    req = svc.create(data.model_dump())

    AuditService(db).log(
        user_id=user_id,
        action="CREATE_REQUIREMENT",
        resource_type="entity_role_requirements",
        resource_id=str(req.id),
        detail={"entity_code": req.entity_code, "role_code": req.role_code, "operation_type": req.operation_type},
        ip_address=_get_ip(request),
    )

    return RequirementResponse.model_validate(req)


@router.patch("/{requirement_id}", response_model=RequirementResponse)
def update_requirement(
    requirement_id: str,
    data: RequirementUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Update an existing entity-role requirement."""
    svc = RequirementService(db)
    updates = {k: v for k, v in data.model_dump().items() if v is not None}
    req = svc.update(requirement_id, updates)

    AuditService(db).log(
        user_id=user_id,
        action="UPDATE_REQUIREMENT",
        resource_type="entity_role_requirements",
        resource_id=requirement_id,
        detail=updates,
        ip_address=_get_ip(request),
    )

    return RequirementResponse.model_validate(req)


@router.delete("/{requirement_id}", status_code=204)
def delete_requirement(
    requirement_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Delete an entity-role requirement."""
    svc = RequirementService(db)
    req = svc.get_by_id(requirement_id)
    detail = {"entity_code": req.entity_code, "role_code": req.role_code}
    svc.delete(requirement_id)

    AuditService(db).log(
        user_id=user_id,
        action="DELETE_REQUIREMENT",
        resource_type="entity_role_requirements",
        resource_id=requirement_id,
        detail=detail,
        ip_address=_get_ip(request),
    )


@router.get("/{entity_code}/roles", response_model=RequirementListResponse)
def get_entity_roles(
    entity_code: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RequirementService(db)
    items = svc.get_roles_for_entity(entity_code)
    return RequirementListResponse(
        items=[RequirementResponse.model_validate(r) for r in items],
        total=len(items),
    )
