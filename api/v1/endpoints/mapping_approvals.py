"""
Mapping Approvals API Endpoints (Phase 3 Enhanced)

REST endpoints for managing mapping approvals:
- Initiate approval workflows
- Approve/reject approvals
- Get pending approvals
- Manage approval rules

Location: api/v1/endpoints/mapping_approvals.py
"""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from src.core.database import get_db
from api.dependencies import get_client_data_session
from api.dependencies.auth import get_current_user
from src.models.user_models import User
from services.mapping_approval_service import MappingApprovalService
from services.user_service import UserService
from schemas.mapping_governance_schemas import (
    MappingApprovalResponse,
    ApprovalActionRequest,
    RejectActionRequest,
    ApprovalStatusResponse,
    InitiateApprovalRequest,
    InitiateApprovalResponse,
    PendingApprovalsForUser,
    MappingApprovalRuleCreate,
    MappingApprovalRuleUpdate,
    MappingApprovalRuleResponse,
)

import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Mapping Approvals"])


# =============================================================================
# HELPER: Get user roles
# =============================================================================

def _get_user_roles(db: Session, user: User) -> List[str]:
    """Get role codes for a user."""
    try:
        user_service = UserService(db)
        user_with_roles = user_service.get_user_with_roles(user.id)
        if user_with_roles and hasattr(user_with_roles, 'active_roles'):
            return [
                ur.role.role_code for ur in user_with_roles.active_roles
                if ur.role and ur.role.is_active
            ]
    except Exception as e:
        logger.warning("failed_to_get_user_roles", user_id=str(user.id), error=str(e))
    return ['USER']


# =============================================================================
# WORKFLOW OPERATIONS
# =============================================================================

@router.post(
    "/initiate",
    response_model=InitiateApprovalResponse,
    summary="Initiate approval workflow",
    description="Start an approval workflow for a mapping version.",
)
def initiate_workflow(
    request: InitiateApprovalRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Initiate an approval workflow for a version.
    
    - Finds the best matching approval rule based on mapping's scope
    - Creates approval records for each step in the workflow
    - Sets version status to 'pending_approval'
    
    If no matching rule is found, the version is auto-approved.
    """
    service = MappingApprovalService(db, clientdata_db=clientdata_db)
    
    try:
        result = service.initiate_approval_workflow(
            version_id=request.version_id,
            initiated_by=current_user.username,
        )
        
        return result
        
    except Exception as e:
        logger.error("initiate_workflow_error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initiate workflow: {str(e)}",
        )


@router.post(
    "/{approval_id}/approve",
    response_model=MappingApprovalResponse,
    summary="Approve an approval",
    description="Approve a pending approval step.",
)
def approve(
    approval_id: UUID,
    request: ApprovalActionRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Approve a pending approval.
    
    - Validates user has the required role
    - Updates approval status to 'approved'
    - Activates next step if workflow is sequential
    - Auto-baselines version if all approvals complete and configured
    """
    service = MappingApprovalService(db, clientdata_db=clientdata_db)
    user_roles = _get_user_roles(db, current_user)
    
    try:
        approval = service.approve(
            approval_id=approval_id,
            approver_user_id=current_user.id,
            approver_username=current_user.username,
            approver_role_code=user_roles[0] if user_roles else 'USER',
            request=request,
        )
        
        return MappingApprovalResponse.model_validate(approval)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post(
    "/{approval_id}/reject",
    response_model=MappingApprovalResponse,
    summary="Reject an approval",
    description="Reject a pending approval step.",
)
def reject(
    approval_id: UUID,
    request: RejectActionRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Reject an approval.
    
    - Updates approval status to 'rejected'
    - Sets version status to 'rejected'
    - Stops the approval workflow
    
    Requires a rejection reason (min 10 characters).
    """
    service = MappingApprovalService(db, clientdata_db=clientdata_db)
    user_roles = _get_user_roles(db, current_user)
    
    try:
        approval = service.reject(
            approval_id=approval_id,
            rejector_user_id=current_user.id,
            rejector_username=current_user.username,
            rejector_role_code=user_roles[0] if user_roles else 'USER',
            request=request,
        )
        
        return MappingApprovalResponse.model_validate(approval)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


# =============================================================================
# STATUS QUERIES
# =============================================================================

@router.get(
    "/version/{version_id}/status",
    response_model=ApprovalStatusResponse,
    summary="Get approval status",
    description="Get overall approval status for a version.",
)
def get_approval_status(
    version_id: UUID,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Get the overall approval status for a version.
    
    Returns:
    - Total steps
    - Approved count
    - Pending count
    - Whether all are approved
    - Details of each step
    """
    service = MappingApprovalService(db, clientdata_db=clientdata_db)
    
    result = service.get_approval_status(version_id)
    return result


@router.get(
    "/mapping/{mapping_id}",
    response_model=List[MappingApprovalResponse],
    summary="Get approvals for mapping",
    description="Get all approvals for a mapping.",
)
def get_approvals_for_mapping(
    mapping_id: UUID,
    version_id: Optional[UUID] = Query(None, description="Filter by version"),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Get all approvals for a mapping, optionally filtered by version."""
    service = MappingApprovalService(db, clientdata_db=clientdata_db)
    
    approvals = service.get_approvals_for_mapping(
        mapping_id=mapping_id,
        version_id=version_id,
    )
    
    return [MappingApprovalResponse.model_validate(a) for a in approvals]


@router.get(
    "/pending",
    response_model=PendingApprovalsForUser,
    summary="Get pending approvals for current user",
    description="Get all approvals pending for the current user based on their roles.",
)
def get_pending_approvals(
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Get all pending approvals for the current user.
    
    Matches approvals based on user's roles.
    """
    service = MappingApprovalService(db, clientdata_db=clientdata_db)
    user_roles = _get_user_roles(db, current_user)
    
    result = service.get_pending_for_user(
        user_id=current_user.id,
        username=current_user.username,
        user_roles=user_roles,
        project_id=project_id,
        limit=limit,
    )
    
    return result


# =============================================================================
# APPROVAL RULES
# =============================================================================

@router.post(
    "/rules",
    response_model=MappingApprovalRuleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create approval rule",
    description="Create a new approval rule.",
)
def create_rule(
    request: MappingApprovalRuleCreate,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Create a new approval rule.
    
    Rules define which roles are required to approve mappings based on:
    - Entity type
    - ERP module
    - Operating company
    
    Higher priority rules are checked first.
    Set applies_to_all=True for catch-all rules.
    """
    service = MappingApprovalService(db, clientdata_db=clientdata_db)
    
    try:
        rule = service.create_rule(
            rule_data=request.model_dump(),
            created_by=current_user.username,
        )
        
        return MappingApprovalRuleResponse.model_validate(rule)
        
    except Exception as e:
        logger.error("create_rule_error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create rule: {str(e)}",
        )


@router.get(
    "/rules",
    response_model=List[MappingApprovalRuleResponse],
    summary="List approval rules",
    description="List all approval rules.",
)
def list_rules(
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    include_global: bool = Query(True, description="Include global rules"),
    active_only: bool = Query(True, description="Only active rules"),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """List approval rules, optionally filtered by project."""
    service = MappingApprovalService(db, clientdata_db=clientdata_db)
    
    rules = service.list_rules(
        project_id=project_id,
        include_global=include_global,
        active_only=active_only,
    )
    
    return [MappingApprovalRuleResponse.model_validate(r) for r in rules]


@router.get(
    "/rules/{rule_id}",
    response_model=MappingApprovalRuleResponse,
    summary="Get approval rule",
    description="Get a specific approval rule.",
)
def get_rule(
    rule_id: UUID,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Get a specific approval rule by ID."""
    service = MappingApprovalService(db, clientdata_db=clientdata_db)
    
    rule = service.get_rule(rule_id)
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rule {rule_id} not found",
        )
    
    return MappingApprovalRuleResponse.model_validate(rule)


@router.patch(
    "/rules/{rule_id}",
    response_model=MappingApprovalRuleResponse,
    summary="Update approval rule",
    description="Update an approval rule.",
)
def update_rule(
    rule_id: UUID,
    request: MappingApprovalRuleUpdate,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Update an approval rule."""
    service = MappingApprovalService(db, clientdata_db=clientdata_db)
    
    rule = service.update_rule(
        rule_id=rule_id,
        updates=request.model_dump(exclude_unset=True),
    )
    
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rule {rule_id} not found",
        )
    
    return MappingApprovalRuleResponse.model_validate(rule)


@router.delete(
    "/rules/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete approval rule",
    description="Soft delete an approval rule.",
)
def delete_rule(
    rule_id: UUID,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Soft delete an approval rule (sets is_active=False)."""
    service = MappingApprovalService(db, clientdata_db=clientdata_db)
    
    success = service.delete_rule(rule_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rule {rule_id} not found",
        )
