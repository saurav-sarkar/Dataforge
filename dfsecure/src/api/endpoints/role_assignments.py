"""
DFSecure — Role Assignment Endpoints
All mutating operations go through Railguard.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.services.role_assignment_service import RoleAssignmentService
from src.services.audit_service import AuditService
from src.schemas.role_assignment import (
    RoleAssignRequest,
    BulkRoleAssignRequest,
    ProvisionForEntityRequest,
    CopyRolesRequest,
    RoleAssignmentResponse,
    RoleAssignmentListResponse,
    ProvisionForEntityResponse,
    CopyRolesResponse,
    DormantAssignmentResponse,
    DormantAssignmentListResponse,
    DormantBulkRemoveRequest,
    DormantBulkRemoveResponse,
    DormantCountResponse,
)
from src.services.dormant_detection_service import DormantDetectionService

router = APIRouter(prefix="/role-assignments", tags=["role-assignments"])


def _get_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown").split(",")[0].strip()


@router.get("", response_model=RoleAssignmentListResponse)
def list_assignments(
    connection_id: str | None = None,
    fusion_user_id: str | None = None,
    status: str | None = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RoleAssignmentService(db)
    items, total = svc.list_assignments(
        connection_id=connection_id, fusion_user_id=fusion_user_id, status=status, skip=skip, limit=limit,
    )
    return RoleAssignmentListResponse(
        items=[RoleAssignmentResponse.model_validate(a) for a in items],
        total=total,
    )


@router.post("")
def assign_role(
    data: RoleAssignRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RoleAssignmentService(db)
    result = svc.request_assign(
        connection_id=data.connection_id,
        fusion_user_id=data.fusion_user_id,
        role_code=data.role_code,
        user_id=user_id,
        justification=data.justification,
        expires_at=data.expires_at,
        expiry_action=data.expiry_action,
    )
    if result["status"] == "BLOCKED":
        sod_conflicts = result.get("sod_conflicts")
        detail = result["message"]
        if sod_conflicts:
            detail = f"{detail} — SoD conflicts detected: {len(sod_conflicts)} rule(s)"
        raise HTTPException(status_code=409 if sod_conflicts else 403, detail=detail)
    AuditService(db).log(
        user_id=user_id, action="ROLE_ASSIGNMENT_REQUESTED",
        resource_type="role_assignment", resource_id=result.get("assignment_id"),
        connection_id=data.connection_id,
        detail={"role_code": data.role_code, "railguard_action": result["status"]},
        ip_address=_get_ip(request),
    )
    db.commit()
    return result


@router.post("/bulk")
def bulk_assign(
    data: BulkRoleAssignRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RoleAssignmentService(db)
    results = []
    for item in data.assignments:
        r = svc.request_assign(
            connection_id=data.connection_id,
            fusion_user_id=item["fusion_user_id"],
            role_code=item["role_code"],
            user_id=user_id,
            justification=data.justification,
            expires_at=data.expires_at,
            expiry_action=data.expiry_action,
        )
        results.append(r)
    AuditService(db).log(
        user_id=user_id, action="BULK_ROLE_ASSIGNMENT_REQUESTED",
        resource_type="role_assignment", connection_id=data.connection_id,
        detail={"count": len(data.assignments)},
        ip_address=_get_ip(request),
    )
    db.commit()
    return {"results": results, "total": len(results)}


@router.delete("/{assignment_id}")
def remove_role(
    assignment_id: str,
    request: Request,
    justification: str | None = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RoleAssignmentService(db)
    result = svc.request_remove(assignment_id, user_id, justification)
    if result["status"] == "ERROR":
        raise HTTPException(status_code=404, detail=result["message"])
    if result["status"] == "BLOCKED":
        raise HTTPException(status_code=403, detail=result["message"])
    AuditService(db).log(
        user_id=user_id, action="ROLE_REMOVAL_REQUESTED",
        resource_type="role_assignment", resource_id=assignment_id,
        detail={"railguard_action": result["status"]},
        ip_address=_get_ip(request),
    )
    db.commit()
    return result


@router.post("/copy-from-user", response_model=CopyRolesResponse)
def copy_roles_from_user(
    data: CopyRolesRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Copy all assigned roles from one user to another."""
    svc = RoleAssignmentService(db)
    result = svc.copy_roles_from_user(
        connection_id=data.connection_id,
        source_fusion_user_id=data.source_fusion_user_id,
        target_fusion_user_id=data.target_fusion_user_id,
        user_id=user_id,
        justification=data.justification,
        expires_at=data.expires_at,
        expiry_action=data.expiry_action,
    )
    if result.get("status") == "ERROR":
        raise HTTPException(status_code=400, detail=result["message"])
    AuditService(db).log(
        user_id=user_id, action="COPY_ROLES_FROM_USER",
        resource_type="role_assignment", connection_id=data.connection_id,
        detail={
            "source_user_id": data.source_fusion_user_id,
            "target_user_id": data.target_fusion_user_id,
            "roles_copied": result["roles_copied"],
        },
        ip_address=_get_ip(request),
    )
    db.commit()
    return result


@router.post("/provision-for-entity")
def provision_for_entity(
    data: ProvisionForEntityRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RoleAssignmentService(db)
    result = svc.request_provision_for_entity(
        connection_id=data.connection_id,
        fusion_user_id=data.fusion_user_id,
        entity_code=data.entity_code,
        user_id=user_id,
        justification=data.justification,
        expires_at=data.expires_at,
        expiry_action=data.expiry_action,
    )
    if result["status"] == "ERROR":
        raise HTTPException(status_code=400, detail=result["message"])
    if result["status"] == "BLOCKED":
        raise HTTPException(status_code=403, detail=result["message"])
    AuditService(db).log(
        user_id=user_id, action="PROVISION_FOR_ENTITY_REQUESTED",
        resource_type="role_assignment", connection_id=data.connection_id,
        detail={"entity_code": data.entity_code, "roles_requested": result["roles_requested"]},
        ip_address=_get_ip(request),
    )
    db.commit()
    return result


# ── Dormant Role Detection (Phase 2 Break 2) ──────────────────────


@router.get("/dormant", response_model=DormantAssignmentListResponse)
def list_dormant_assignments(
    connection_id: str | None = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List all dormant role assignments."""
    svc = DormantDetectionService(db)
    items, total = svc.list_dormant(connection_id=connection_id, skip=skip, limit=limit)
    return DormantAssignmentListResponse(
        items=[DormantAssignmentResponse.model_validate(a) for a in items],
        total=total,
    )


@router.get("/dormant/count", response_model=DormantCountResponse)
def get_dormant_count(
    connection_id: str | None = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Get count of dormant assignments."""
    svc = DormantDetectionService(db)
    count = svc.get_dormant_count(connection_id=connection_id)
    return DormantCountResponse(count=count)


@router.post("/dormant/bulk-remove", response_model=DormantBulkRemoveResponse)
def bulk_remove_dormant(
    data: DormantBulkRemoveRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Bulk request removal of dormant role assignments via Railguard."""
    svc = DormantDetectionService(db)
    result = svc.bulk_request_removal(data.assignment_ids, user_id)
    AuditService(db).log(
        user_id=user_id,
        action="DORMANT_BULK_REMOVAL_REQUESTED",
        resource_type="role_assignment",
        detail={
            "assignment_ids": data.assignment_ids,
            "submitted": result["submitted"],
            "skipped": result["skipped"],
        },
        ip_address=_get_ip(request),
    )
    db.commit()
    return result
