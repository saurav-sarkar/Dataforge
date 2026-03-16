"""
DFSecure — Role Profile Endpoints
CRUD, seed, and apply-to-user for reusable role profiles.
"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.schemas.role_profile import (
    RoleProfileResponse,
    RoleProfileListResponse,
    RoleProfileCreateRequest,
    RoleProfileUpdateRequest,
    ApplyProfileRequest,
    ApplyProfileResponse,
    RoleProfileSeedResponse,
)
from src.services.role_profile_service import RoleProfileService
from src.services.audit_service import AuditService

router = APIRouter(prefix="/role-profiles", tags=["role-profiles"])


def _get_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown").split(",")[0].strip()


@router.get("", response_model=RoleProfileListResponse)
def list_profiles(
    module: str | None = None,
    is_active: bool | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RoleProfileService(db)
    items, total = svc.list(module=module, is_active=is_active, skip=skip, limit=limit)
    return RoleProfileListResponse(
        items=[RoleProfileResponse.model_validate(p) for p in items],
        total=total,
    )


@router.get("/{profile_id}", response_model=RoleProfileResponse)
def get_profile(
    profile_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RoleProfileService(db)
    profile = svc.get_by_id(profile_id)
    return RoleProfileResponse.model_validate(profile)


@router.post("", response_model=RoleProfileResponse, status_code=201)
def create_profile(
    data: RoleProfileCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RoleProfileService(db)
    profile = svc.create(data.model_dump(), user_id=user_id)

    AuditService(db).log(
        user_id=user_id,
        action="CREATE_ROLE_PROFILE",
        resource_type="role_profiles",
        resource_id=str(profile.id),
        detail={"name": profile.name, "module": profile.module, "roles": len(profile.items)},
        ip_address=_get_ip(request),
    )

    return RoleProfileResponse.model_validate(profile)


@router.patch("/{profile_id}", response_model=RoleProfileResponse)
def update_profile(
    profile_id: str,
    data: RoleProfileUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RoleProfileService(db)
    updates = {k: v for k, v in data.model_dump().items() if v is not None}
    profile = svc.update(profile_id, updates)

    AuditService(db).log(
        user_id=user_id,
        action="UPDATE_ROLE_PROFILE",
        resource_type="role_profiles",
        resource_id=profile_id,
        detail={"fields_updated": list(updates.keys())},
        ip_address=_get_ip(request),
    )

    return RoleProfileResponse.model_validate(profile)


@router.delete("/{profile_id}", status_code=204)
def delete_profile(
    profile_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RoleProfileService(db)
    profile = svc.get_by_id(profile_id)
    name = profile.name
    svc.delete(profile_id)

    AuditService(db).log(
        user_id=user_id,
        action="DELETE_ROLE_PROFILE",
        resource_type="role_profiles",
        resource_id=profile_id,
        detail={"name": name},
        ip_address=_get_ip(request),
    )


@router.post("/apply", response_model=ApplyProfileResponse)
def apply_profile(
    data: ApplyProfileRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Apply a role profile to a user — submits all roles through Railguard."""
    svc = RoleProfileService(db)
    result = svc.apply_to_user(
        profile_id=data.profile_id,
        connection_id=data.connection_id,
        fusion_user_id=data.fusion_user_id,
        security_values=data.security_values,
        justification=data.justification,
        user_id=user_id,
    )

    AuditService(db).log(
        user_id=user_id,
        action="APPLY_ROLE_PROFILE",
        resource_type="role_profiles",
        resource_id=data.profile_id,
        detail={"fusion_user_id": data.fusion_user_id, "roles_submitted": result["roles_submitted"]},
        ip_address=_get_ip(request),
        connection_id=data.connection_id,
    )

    return ApplyProfileResponse(**result)


@router.post("/seed", response_model=RoleProfileSeedResponse)
def seed_profiles(
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Seed role profiles from built-in data."""
    svc = RoleProfileService(db)
    stats = svc.seed()

    AuditService(db).log(
        user_id=user_id,
        action="SEED_ROLE_PROFILES",
        resource_type="role_profiles",
        detail=stats,
        ip_address=_get_ip(request),
    )

    return RoleProfileSeedResponse(**stats)
