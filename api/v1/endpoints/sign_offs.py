"""
Sign-off Workflow API Endpoints
Multi-stage business approval workflows with gating logic
"""
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_platform_db
from services.sign_off_service import SignOffService
from schemas.reporting_schemas import (
    SignOffCreate,
    ApproveSignOffRequest,
    RejectSignOffRequest,
    SignOffResponse,
    SignOffList,
    StageGateCheckResponse,
    AllStagesProgressResponse,
    BatchCreateSignOffsRequest,
    BatchCreateSignOffsResponse
)

router = APIRouter(prefix="/sign-offs", tags=["Sign-offs & Approvals"])


# ============================================================================
# Sign-off Creation
# ============================================================================

@router.post(
    "",
    response_model=SignOffResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Sign-off",
    description="Create a sign-off request for a specific stage and role"
)
def create_sign_off(
    request: SignOffCreate,
    db: Session = Depends(get_platform_db)
):
    """
    Create a sign-off request.
    
    **Workflow Stages:**
    1. **DATA_MAPPING**: Data mapping completed and validated
    2. **LOAD_PREPARATION**: Load templates and data prepared
    3. **SAMPLE_LOAD**: Sample data (5-10 rows) loaded successfully
    4. **FULL_LOAD**: Full production data load
    5. **POST_LOAD_VALIDATION**: Post-load reconciliation complete
    6. **PRODUCTION_RELEASE**: Final production release approval
    
    **Roles:**
    - PROJECT_MANAGER: Overall project approval
    - FUNCTIONAL_CONSULTANT: Functional validation
    - BUSINESS_OWNER: Business acceptance
    - DATA_STEWARD: Data quality approval
    - TECHNICAL_LEAD: Technical validation
    - COMPLIANCE_OFFICER: Compliance approval
    
    **Prerequisites:**
    - System automatically checks prerequisites
    - Blocks creation if prerequisites not met
    - Returns current prerequisite status
    
    **Returns:**
    - Sign-off record with current status
    - Prerequisites met flag
    - Can proceed flag (for gating)
    """
    return SignOffService.create_sign_off(
        db=db,
        project_id=request.project_id,
        stage=request.stage,
        role=request.role,
        wave_id=request.wave_id,
        dataset_id=request.dataset_id,
        load_job_id=request.load_job_id,
        reconciliation_id=request.reconciliation_id,
        user_id="admin"
    )


# ============================================================================
# List & Get Sign-offs
# ============================================================================

@router.get(
    "",
    response_model=SignOffList,
    summary="List Sign-offs",
    description="List all sign-offs with filtering"
)
def list_sign_offs(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    wave_id: Optional[UUID] = Query(None, description="Filter by wave"),
    stage: Optional[str] = Query(None, description="Filter by stage"),
    role: Optional[str] = Query(None, description="Filter by role"),
    status_filter: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_platform_db)
):
    """
    List sign-offs with filtering.
    
    **Filters:**
    - project_id: Specific project
    - wave_id: Specific wave
    - stage: Specific workflow stage
    - role: Specific approver role
    - status_filter: PENDING, APPROVED, REJECTED
    
    **Use Cases:**
    - View all sign-offs for a project
    - Find pending approvals
    - Check stage completion
    - Audit approval history
    """
    sign_offs, total = SignOffService.list_sign_offs(
        db=db,
        skip=skip,
        limit=limit,
        project_id=project_id,
        wave_id=wave_id,
        stage=stage,
        role=role,
        status_filter=status_filter
    )
    
    return SignOffList(
        sign_offs=sign_offs,
        total=total,
        skip=skip,
        limit=limit
    )


@router.get(
    "/{sign_off_id}",
    response_model=SignOffResponse,
    summary="Get Sign-off",
    description="Get detailed sign-off information"
)
def get_sign_off(
    sign_off_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Get detailed sign-off information.
    
    **Includes:**
    - Complete sign-off details
    - Approval/rejection information
    - Evidence and metrics
    - Prerequisites status
    - Gating information
    """
    return SignOffService.get_sign_off_or_404(db, sign_off_id)


@router.get(
    "/pending/list",
    response_model=SignOffList,
    summary="Get Pending Sign-offs",
    description="Get all pending sign-offs requiring action"
)
def get_pending_sign_offs(
    project_id: Optional[UUID] = Query(None),
    wave_id: Optional[UUID] = Query(None),
    user_role: Optional[str] = Query(None, description="Filter by user's role"),
    db: Session = Depends(get_platform_db)
):
    """
    Get pending sign-offs.
    
    **Use Cases:**
    - User's pending action items
    - Project pending approvals
    - Wave-specific pending items
    - Role-based task list
    
    **Returns:**
    - All sign-offs in PENDING status
    - Ordered by creation date
    - Filtered by role if specified
    """
    pending = SignOffService.get_pending_sign_offs(
        db=db,
        project_id=project_id,
        wave_id=wave_id,
        user_role=user_role
    )
    
    return SignOffList(
        sign_offs=pending,
        total=len(pending),
        skip=0,
        limit=len(pending)
    )


# ============================================================================
# Approve & Reject
# ============================================================================

@router.post(
    "/{sign_off_id}/approve",
    response_model=SignOffResponse,
    summary="Approve Sign-off",
    description="Approve a sign-off with evidence and metrics"
)
def approve_sign_off(
    sign_off_id: UUID,
    request: ApproveSignOffRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Approve a sign-off.
    
    **Requirements:**
    - Sign-off must be in PENDING status
    - Prerequisites must be met
    - Valid user credentials
    
    **For SAMPLE_LOAD Stage:**
    - Must provide metrics
    - metrics.records_tested must be ≤10
    - metrics.success_rate recommended
    
    **Effect:**
    - Marks sign-off as APPROVED
    - Records approver and timestamp
    - Updates gating logic
    - May unblock next stage
    
    **Evidence:**
    - Attach screenshots, documents
    - Link to test results
    - Reference reconciliation reports
    
    **Returns:**
    - Updated sign-off
    - can_proceed flag indicates if stage is complete
    """
    return SignOffService.approve_sign_off(
        db=db,
        sign_off_id=sign_off_id,
        user_id=request.user_id,
        user_email=request.user_email,
        comments=request.comments,
        evidence=request.evidence,
        metrics=request.metrics
    )


@router.post(
    "/{sign_off_id}/reject",
    response_model=SignOffResponse,
    summary="Reject Sign-off",
    description="Reject a sign-off with reason"
)
def reject_sign_off(
    sign_off_id: UUID,
    request: RejectSignOffRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Reject a sign-off.
    
    **Requirements:**
    - Sign-off must be in PENDING status
    - Rejection reason mandatory (min 10 chars)
    
    **Effect:**
    - Marks sign-off as REJECTED
    - Blocks progression to next stage
    - Triggers corrective action workflow
    
    **Next Steps:**
    - Resolve issues identified
    - Create new sign-off request
    - Re-validate prerequisites
    
    **Returns:**
    - Updated sign-off with rejection details
    - can_proceed will be False
    """
    return SignOffService.reject_sign_off(
        db=db,
        sign_off_id=sign_off_id,
        user_id=request.user_id,
        user_email=request.user_email,
        rejection_reason=request.rejection_reason,
        comments=request.comments
    )


# ============================================================================
# Stage Gating & Progress
# ============================================================================

@router.get(
    "/stage-gate/{target_stage}",
    response_model=StageGateCheckResponse,
    summary="Check Stage Gate",
    description="Check if project can proceed to target stage"
)
def check_stage_gate(
    target_stage: str,
    project_id: UUID = Query(..., description="Project ID"),
    wave_id: Optional[UUID] = Query(None, description="Wave ID"),
    db: Session = Depends(get_platform_db)
):
    """
    Check stage gate status.
    
    **Stage Gates:**
    - DATA_MAPPING → LOAD_PREPARATION
    - LOAD_PREPARATION → SAMPLE_LOAD
    - SAMPLE_LOAD → FULL_LOAD (blocked until sample approved)
    - FULL_LOAD → POST_LOAD_VALIDATION
    - POST_LOAD_VALIDATION → PRODUCTION_RELEASE
    
    **Returns:**
    - can_proceed: Boolean gate status
    - blockers: List of missing prerequisites
    - required_roles: Roles needed for this stage
    - min_approvals: Minimum approvals required
    
    **Use Cases:**
    - Pre-flight checks before stage transition
    - UI button enable/disable logic
    - Workflow automation decisions
    - User guidance on next steps
    """
    return SignOffService.can_proceed_to_stage(
        db=db,
        project_id=project_id,
        target_stage=target_stage,
        wave_id=wave_id
    )


@router.get(
    "/progress/{project_id}",
    response_model=AllStagesProgressResponse,
    summary="Get Stage Progress",
    description="Get progress through all approval stages"
)
def get_stage_progress(
    project_id: UUID,
    wave_id: Optional[UUID] = Query(None),
    db: Session = Depends(get_platform_db)
):
    """
    Get progress through all stages.
    
    **For Each Stage:**
    - Required approvals count
    - Current approval status
    - Approved/rejected/pending counts
    - Stage completion status
    - Required roles list
    
    **Use Cases:**
    - Project status dashboard
    - Progress visualization
    - Bottleneck identification
    - Planning and forecasting
    
    **Returns:**
    - Complete stage-by-stage breakdown
    - Overall project approval status
    """
    progress = SignOffService.get_stage_progress(
        db=db,
        project_id=project_id,
        wave_id=wave_id
    )
    
    return AllStagesProgressResponse(stages=progress)


# ============================================================================
# Batch Operations
# ============================================================================

@router.post(
    "/batch/create",
    response_model=BatchCreateSignOffsResponse,
    summary="Batch Create Sign-offs",
    description="Create sign-offs for multiple stages at once"
)
def batch_create_sign_offs(
    request: BatchCreateSignOffsRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Batch create sign-offs.
    
    **Use Cases:**
    - Initialize project approval workflow
    - Set up wave-specific approvals
    - Bulk sign-off creation
    
    **Process:**
    - Creates sign-offs for all specified stages
    - Creates for all required roles per stage
    - Validates prerequisites
    - Returns success/failure per stage
    
    **Returns:**
    - Count of successfully created sign-offs
    - List of sign-off IDs
    - List of failed creations with reasons
    """
    from src.models.sign_off_models import SignOffStage
    
    created = []
    failed = []
    
    for stage_name in request.stages:
        stage_enum = SignOffStage[stage_name]
        
        # Get required roles for this stage
        requirements = SignOffService.STAGE_REQUIREMENTS.get(stage_enum, {})
        required_roles = requirements.get("required_roles", [])
        
        for role in required_roles:
            try:
                sign_off = SignOffService.create_sign_off(
                    db=db,
                    project_id=request.project_id,
                    stage=stage_name,
                    role=role.value,
                    wave_id=request.wave_id,
                    user_id="admin"
                )
                created.append(sign_off.id)
            except Exception as e:
                failed.append({
                    "stage": stage_name,
                    "role": role.value,
                    "error": str(e)
                })
    
    return BatchCreateSignOffsResponse(
        created_count=len(created),
        sign_off_ids=created,
        failed=failed
    )
