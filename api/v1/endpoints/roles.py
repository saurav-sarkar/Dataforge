"""
Role Management API Endpoints
Handles role CRUD, user-role assignments, and RACI matrix

ROUTE ORDER FIX: Specific paths (/statistics/overview, /assignments, /raci/*, 
/sign-off-authority/*, /code/*) MUST be defined BEFORE /{role_id} catch-all,
otherwise FastAPI tries to parse path segments like "assignments" as UUID and returns 422.
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from src.core.database import get_platform_db as get_db
from services.role_service import RoleService
from schemas.user_schemas import (
    RoleCreate, RoleUpdate, RoleResponse, RoleListResponse,
    UserRoleCreate, UserRoleUpdate, UserRoleResponse, UserRoleListResponse,
    BulkUserRoleAssign, BulkUserRoleRevoke,
    RoleStatistics, ActivityRACIMatrix
)
from api.dependencies.auth import (
    get_current_user, get_current_superuser,
    require_permission
)
from src.models.user_models import User


router = APIRouter(prefix="/roles", tags=["Roles"])


# ============================================================================
# Role Collection Endpoints (no path params)
# ============================================================================

@router.post("", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
def create_role(
    role_data: RoleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Create a new role (admin only)
    """
    service = RoleService(db)
    role = service.create_role(role_data, created_by=current_user.username)
    
    return RoleResponse.model_validate(role)


@router.get("", response_model=RoleListResponse)
def get_roles(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    is_active: Optional[bool] = None,
    can_sign_off: Optional[bool] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get list of roles with pagination and filters
    """
    service = RoleService(db)
    roles, total = service.get_roles(
        skip=skip,
        limit=limit,
        is_active=is_active,
        can_sign_off=can_sign_off,
        search=search
    )
    
    pages = (total + limit - 1) // limit if limit > 0 else 0
    page = (skip // limit) + 1 if limit > 0 else 1
    
    return RoleListResponse(
        items=[RoleResponse.model_validate(r) for r in roles],
        total=total,
        page=page,
        page_size=limit,
        pages=pages
    )


# ============================================================================
# Statistics (MUST be before /{role_id})
# ============================================================================

@router.get("/statistics/overview", response_model=RoleStatistics)
def get_role_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get role statistics
    """
    service = RoleService(db)
    stats = service.get_role_statistics()
    
    return stats


# ============================================================================
# Sign-off Authority (MUST be before /{role_id})
# ============================================================================

@router.get("/sign-off-authority/{scope}", response_model=List[RoleResponse])
def get_roles_by_sign_off_scope(
    scope: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all roles that have sign-off authority for a specific scope
    Scopes: global, project_governance, dcv_cycles, domain, technical, environment,
            test_readiness, volume_acceptance, cutover, financial, hypercare_exit
    """
    service = RoleService(db)
    roles, _ = service.get_roles(is_active=True, can_sign_off=True)
    
    # Filter by scope
    roles_with_scope = [r for r in roles if r.sign_off_scope == scope]
    
    return [RoleResponse.model_validate(r) for r in roles_with_scope]


# ============================================================================
# RACI Matrix Endpoints (MUST be before /{role_id})
# ============================================================================

@router.get("/raci/activity/{activity_id}", response_model=ActivityRACIMatrix)
def get_activity_raci_matrix(
    activity_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get RACI matrix for a specific activity (e.g., DCV-01)
    Shows which roles are R (Responsible), A (Accountable), C (Consulted), I (Informed), S (Sign-off)
    """
    service = RoleService(db)
    raci_matrix = service.get_activity_raci_matrix(activity_id)
    
    return raci_matrix


# ============================================================================
# User-Role Assignment Endpoints (MUST be before /{role_id})
# ============================================================================

@router.post("/assignments", response_model=UserRoleResponse, status_code=status.HTTP_201_CREATED)
def assign_role_to_user(
    assignment: UserRoleCreate,
    db: Session = Depends(get_db),
    current_user: User = require_permission("user_roles", "create")
):
    """
    Assign a role to a user (with optional project/wave context)
    """
    service = RoleService(db)
    user_role = service.assign_role_to_user(assignment, assigned_by_id=current_user.id)
    
    return UserRoleResponse.model_validate(user_role)


@router.get("/assignments", response_model=UserRoleListResponse)
def get_user_role_assignments(
    user_id: Optional[UUID] = None,
    role_id: Optional[UUID] = None,
    project_id: Optional[UUID] = None,
    wave_id: Optional[UUID] = None,
    is_valid_now: bool = False,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get user-role assignments with filters
    """
    service = RoleService(db)
    assignments, total = service.get_user_roles(
        user_id=user_id,
        role_id=role_id,
        project_id=project_id,
        wave_id=wave_id,
        is_valid_now=is_valid_now,
        skip=skip,
        limit=limit
    )
    
    pages = (total + limit - 1) // limit if limit > 0 else 0
    page = (skip // limit) + 1 if limit > 0 else 1
    
    return UserRoleListResponse(
        items=[UserRoleResponse.model_validate(a) for a in assignments],
        total=total,
        page=page,
        page_size=limit,
        pages=pages
    )


@router.get("/assignments/{assignment_id}", response_model=UserRoleResponse)
def get_user_role_assignment(
    assignment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get user-role assignment by ID
    """
    service = RoleService(db)
    assignment = service.get_user_role(assignment_id)
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User-role assignment {assignment_id} not found"
        )
    
    return UserRoleResponse.model_validate(assignment)


@router.put("/assignments/{assignment_id}", response_model=UserRoleResponse)
def update_user_role_assignment(
    assignment_id: UUID,
    update_data: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = require_permission("user_roles", "update")
):
    """
    Update user-role assignment
    """
    service = RoleService(db)
    assignment = service.update_user_role(assignment_id, update_data)
    
    return UserRoleResponse.model_validate(assignment)


@router.delete("/assignments/{assignment_id}", status_code=status.HTTP_200_OK)
def revoke_role_from_user(
    assignment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = require_permission("user_roles", "revoke")
):
    """
    Revoke role from user (delete assignment)
    """
    service = RoleService(db)
    service.revoke_role_from_user(assignment_id)
    
    return {"message": f"Role assignment {assignment_id} revoked successfully"}


# ============================================================================
# Bulk Assignment Operations (MUST be before /{role_id})
# ============================================================================

@router.post("/assignments/bulk/assign", status_code=status.HTTP_201_CREATED)
def bulk_assign_role(
    bulk_assign: BulkUserRoleAssign,
    db: Session = Depends(get_db),
    current_user: User = require_permission("user_roles", "create")
):
    """
    Assign role to multiple users
    """
    service = RoleService(db)
    assignments = service.bulk_assign_role(bulk_assign, assigned_by_id=current_user.id)
    
    return {
        "message": f"Assigned role to {len(assignments)} users",
        "assignments": [UserRoleResponse.model_validate(a) for a in assignments]
    }


@router.post("/assignments/bulk/revoke", status_code=status.HTTP_200_OK)
def bulk_revoke_role(
    bulk_revoke: BulkUserRoleRevoke,
    db: Session = Depends(get_db),
    current_user: User = require_permission("user_roles", "revoke")
):
    """
    Revoke role from multiple users
    """
    service = RoleService(db)
    count = service.bulk_revoke_role(bulk_revoke)
    
    return {"message": f"Revoked role from {count} users"}


# ============================================================================
# Role by Code (MUST be before /{role_id})
# ============================================================================

@router.get("/code/{role_code}", response_model=RoleResponse)
def get_role_by_code(
    role_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get role by code (e.g., PM, DC_LEAD, etc.)
    """
    service = RoleService(db)
    role = service.get_role_by_code(role_code)
    
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with code '{role_code}' not found"
        )
    
    return RoleResponse.model_validate(role)


# ============================================================================
# Dynamic {role_id} Routes (MUST be LAST — catches any UUID path segment)
# ============================================================================

@router.get("/{role_id}", response_model=RoleResponse)
def get_role(
    role_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get role by ID
    """
    service = RoleService(db)
    role = service.get_role(role_id)
    
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role {role_id} not found"
        )
    
    return RoleResponse.model_validate(role)


@router.put("/{role_id}", response_model=RoleResponse)
def update_role(
    role_id: UUID,
    role_data: RoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Update role (admin only, limited updates for system roles)
    """
    service = RoleService(db)
    role = service.update_role(role_id, role_data, updated_by=current_user.username)
    
    return RoleResponse.model_validate(role)


@router.delete("/{role_id}", status_code=status.HTTP_200_OK)
def delete_role(
    role_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Delete role (admin only, cannot delete system roles)
    """
    service = RoleService(db)
    service.delete_role(role_id)
    
    return {"message": f"Role {role_id} deleted successfully"}


@router.get("/{role_id}/activities", response_model=dict)
def get_role_activities(
    role_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all activities for a role, grouped by RACI type
    Returns: {"R": [...], "A": [...], "C": [...], "I": [...], "S": [...]}
    """
    service = RoleService(db)
    activities = service.get_role_activities(role_id)
    
    return activities
