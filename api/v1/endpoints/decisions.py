"""
Decisions API Endpoints
FastAPI router for decision management, approval workflows, and CSV export
"""
import csv
import io
from datetime import datetime
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from starlette import status as http_status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from services.decision_service import DecisionService
from services.project_service import ProjectService
from schemas.governance_schemas import (
    DecisionCreate,
    DecisionUpdate,
    DecisionResponse,
    DecisionListResponse,
    DecisionApproval,
    DecisionStatistics,
    DecisionStatus,
    DecisionType,
    DecisionImpact,
)


router = APIRouter(prefix="/decisions", tags=["Decisions"])


# ============================================================================
# POST /api/v1/decisions - Create Decision
# ============================================================================

@router.post(
    "",
    response_model=DecisionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new decision",
    description="Propose a new decision for approval and implementation"
)
async def create_decision(
    decision_data: DecisionCreate,
    db: Session = Depends(get_db)
) -> DecisionResponse:
    """
    Create a new decision.
    
    **Decision Lifecycle:**
    1. Proposed (draft)
    2. Review (pending_approval)
    3. Approval (approved/rejected)
    4. Implementation (implemented)
    5. Archive (superseded)
    
    **Required Information:**
    - Project association
    - Title and description
    - Decision type and impact
    - User who proposed the decision
    - Rationale
    
    **Optional Context:**
    - Wave or dataset association
    - Related issue
    - Alternative options considered
    - Client approval requirement
    - Supporting evidence
    
    **Use Cases:**
    - Data mapping decisions
    - Business rule definitions
    - Validation logic choices
    - Scope change approvals
    - Technical architecture decisions
    """
    try:
        # Validate project exists
        project = ProjectService.get_project(db, decision_data.project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {decision_data.project_id} not found"
            )
        
        # Create decision
        decision_service = DecisionService(db)
        decision = decision_service.create_decision(
            project_id=decision_data.project_id,
            wave_id=decision_data.wave_id,
            dataset_id=decision_data.dataset_id,
            issue_id=decision_data.issue_id,
            title=decision_data.title,
            description=decision_data.description,
            decision_type=decision_data.decision_type,
            impact=decision_data.impact,
            proposed_by=decision_data.proposed_by,
            rationale=decision_data.rationale,
            alternatives_considered=decision_data.alternatives_considered,
            requires_client_approval=decision_data.requires_client_approval,
            evidence=decision_data.evidence,
            metadata=decision_data.metadata
        )
        
        return DecisionResponse.model_validate(decision)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create decision: {str(e)}"
        )


# ============================================================================
# GET /api/v1/decisions - List Decisions
# ============================================================================

@router.get(
    "",
    response_model=DecisionListResponse,
    summary="List decisions",
    description="Get paginated list of decisions with optional filters"
)
async def list_decisions(
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Records per page"),
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    wave_id: Optional[UUID] = Query(None, description="Filter by wave"),
    dataset_id: Optional[UUID] = Query(None, description="Filter by dataset"),
    issue_id: Optional[UUID] = Query(None, description="Filter by related issue"),
    decision_type: Optional[DecisionType] = Query(None, description="Filter by type"),
    impact: Optional[DecisionImpact] = Query(None, description="Filter by impact"),
    decision_status: Optional[DecisionStatus] = Query(None, alias="status", description="Filter by status"),
    proposed_by: Optional[str] = Query(None, description="Filter by proposer"),
    requires_client_approval: Optional[bool] = Query(None, description="Filter by client approval requirement"),
    operating_company_id: Optional[UUID] = Query(None, description="Filter by operating company"),
    erp_system_id: Optional[UUID] = Query(None, description="Filter by ERP system"),
    erp_module_id: Optional[UUID] = Query(None, description="Filter by ERP module"),
    entity_type_id: Optional[UUID] = Query(None, description="Filter by entity type"),
    sub_entity_type_id: Optional[UUID] = Query(None, description="Filter by sub-entity type"),
    db: Session = Depends(get_db)
) -> DecisionListResponse:
    """
    List decisions with comprehensive filtering.
    
    **Filter Options:**
    - **project_id**: Decisions for specific project
    - **wave_id**: Decisions for specific wave
    - **dataset_id**: Decisions for specific dataset
    - **issue_id**: Decisions related to specific issue
    - **decision_type**: By category (data_mapping, business_rule, etc.)
    - **impact**: By level (critical, high, medium, low)
    - **status**: By status (draft, pending_approval, approved, etc.)
    - **proposed_by**: By user who proposed the decision
    - **requires_client_approval**: By client approval requirement
    
    **Sorting:** Most recent first
    
    **Use Cases:**
    - Project decision tracking
    - Approval workflow management
    - Audit reporting
    - Implementation monitoring
    - Knowledge base building
    """
    try:
        decision_service = DecisionService(db)
        
        # Build filters
        filters = {}
        if project_id:
            filters['project_id'] = project_id
        if wave_id:
            filters['wave_id'] = wave_id
        if dataset_id:
            filters['dataset_id'] = dataset_id
        if issue_id:
            filters['issue_id'] = issue_id
        if decision_type:
            filters['decision_type'] = decision_type.value
        if impact:
            filters['impact'] = impact.value
        if decision_status:
            filters['status'] = decision_status.value
        if proposed_by:
            filters['proposed_by'] = proposed_by
        if requires_client_approval is not None:
            filters['requires_client_approval'] = requires_client_approval
        if operating_company_id:
            filters['operating_company_id'] = operating_company_id
        if erp_system_id:
            filters['erp_system_id'] = erp_system_id
        if erp_module_id:
            filters['erp_module_id'] = erp_module_id
        if entity_type_id:
            filters['entity_type_id'] = entity_type_id
        if sub_entity_type_id:
            filters['sub_entity_type_id'] = sub_entity_type_id

        # Get decisions
        decisions = decision_service.list_decisions(
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        # Get total count
        total = decision_service.count_decisions(filters=filters)
        
        # Calculate pagination
        pages = (total + limit - 1) // limit if limit > 0 else 0
        page = (skip // limit) + 1 if limit > 0 else 1
        
        return DecisionListResponse(
            items=[DecisionResponse.model_validate(d) for d in decisions],
            total=total,
            page=page,
            page_size=limit,
            pages=pages
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list decisions: {str(e)}"
        )


# ============================================================================
# GET /api/v1/decisions/{id} - Get Decision
# ============================================================================

@router.get(
    "/{decision_id}",
    response_model=DecisionResponse,
    summary="Get decision details",
    description="Get detailed information about a specific decision"
)
async def get_decision(
    decision_id: UUID,
    db: Session = Depends(get_db)
) -> DecisionResponse:
    """
    Get detailed decision information.
    
    **Returns:**
    - Complete decision details
    - Related entity information
    - Approval history
    - Implementation status
    - Evidence and metadata
    - Audit trail
    
    **Use Cases:**
    - Decision review
    - Approval processing
    - Implementation tracking
    - Audit documentation
    - Knowledge reference
    """
    try:
        decision_service = DecisionService(db)
        
        decision = decision_service.get_decision(decision_id)
        if not decision:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Decision {decision_id} not found"
            )
        
        # Get detailed information with relationships
        decision_detail = decision_service.get_decision_detail(decision_id)
        
        return DecisionResponse.model_validate(decision_detail)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get decision: {str(e)}"
        )


# ============================================================================
# PUT /api/v1/decisions/{id} - Update Decision
# ============================================================================

@router.put(
    "/{decision_id}",
    response_model=DecisionResponse,
    summary="Update decision",
    description="Update an existing decision's details or status"
)
async def update_decision(
    decision_id: UUID,
    update_data: DecisionUpdate,
    db: Session = Depends(get_db)
) -> DecisionResponse:
    """
    Update a decision.
    
    **Updatable Fields:**
    - title: Decision title
    - description: Decision details
    - decision_type: Category
    - impact: Impact level
    - status: Current status
    - rationale: Decision rationale
    - alternatives_considered: Other options
    - requires_client_approval: Approval requirement
    - approved_by: Approver
    - approval_notes: Approval comments
    - evidence: Supporting data
    - metadata: Additional info
    
    **Status Transitions:**
    - draft → pending_approval → approved → implemented
    - Any status → rejected
    - approved → superseded (when replaced)
    
    **Use Cases:**
    - Refine decision details
    - Update rationale
    - Record approval
    - Change status
    - Add evidence
    """
    try:
        decision_service = DecisionService(db)
        
        # Verify decision exists
        decision = decision_service.get_decision(decision_id)
        if not decision:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Decision {decision_id} not found"
            )
        
        # Update decision
        updated_decision = decision_service.update_decision(
            decision_id=decision_id,
            title=update_data.title,
            description=update_data.description,
            decision_type=update_data.decision_type,
            impact=update_data.impact,
            status=update_data.status,
            rationale=update_data.rationale,
            alternatives_considered=update_data.alternatives_considered,
            requires_client_approval=update_data.requires_client_approval,
            approved_by=update_data.approved_by,
            approval_notes=update_data.approval_notes,
            evidence=update_data.evidence,
            metadata=update_data.metadata
        )
        
        return DecisionResponse.model_validate(updated_decision)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update decision: {str(e)}"
        )


# ============================================================================
# DELETE /api/v1/decisions/{id} - Delete Decision
# ============================================================================

@router.delete(
    "/{decision_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete decision",
    description="Delete a decision (soft delete for audit trail)"
)
async def delete_decision(
    decision_id: UUID,
    db: Session = Depends(get_db)
) -> None:
    """
    Delete a decision (soft delete).
    
    **Important:**
    - Soft delete preserves audit trail
    - Decision remains in database but marked as deleted
    - Can be restored if needed
    - Maintains referential integrity
    - Related implementations may be affected
    
    **Use Cases:**
    - Remove draft decisions
    - Clean up duplicate entries
    - Archive obsolete decisions
    
    **Note:** Consider superseding rather than deleting for audit purposes.
    """
    try:
        decision_service = DecisionService(db)
        
        # Verify decision exists
        decision = decision_service.get_decision(decision_id)
        if not decision:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Decision {decision_id} not found"
            )
        
        # Prevent deletion of implemented decisions
        if decision.status == 'implemented':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete implemented decision. Consider superseding instead."
            )
        
        # Delete decision
        success = decision_service.delete_decision(decision_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete decision"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete decision: {str(e)}"
        )


# ============================================================================
# GET /api/v1/decisions/statistics - Get Decision Statistics
# ============================================================================

@router.get(
    "/statistics/summary",
    response_model=DecisionStatistics,
    summary="Get decision statistics",
    description="Get aggregated decision statistics and metrics"
)
async def get_decision_statistics(
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    wave_id: Optional[UUID] = Query(None, description="Filter by wave"),
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    db: Session = Depends(get_db)
) -> DecisionStatistics:
    """
    Get decision statistics and metrics.
    
    **Metrics:**
    - Total decisions
    - Distribution by status
    - Distribution by type
    - Distribution by impact
    - Pending approvals count
    - Approved decisions count
    - Implemented decisions count
    - Requiring client approval count
    - Average approval time
    
    **Filters:**
    - By project
    - By wave
    - By time period
    
    **Use Cases:**
    - Dashboard displays
    - Governance metrics
    - Project velocity monitoring
    - Approval workflow analysis
    - Decision-making trends
    """
    try:
        decision_service = DecisionService(db)
        
        # Build filters
        filters = {}
        if project_id:
            filters['project_id'] = project_id
        if wave_id:
            filters['wave_id'] = wave_id
        
        stats = decision_service.get_decision_statistics(
            filters=filters,
            days=days
        )
        
        return DecisionStatistics(**stats)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get statistics: {str(e)}"
        )


# ============================================================================
# POST /api/v1/decisions/{id}/approve - Approve Decision
# ============================================================================

@router.post(
    "/{decision_id}/approve",
    response_model=DecisionResponse,
    summary="Approve or reject decision",
    description="Approve or reject a pending decision"
)
async def approve_decision(
    decision_id: UUID,
    approval_data: DecisionApproval,
    db: Session = Depends(get_db)
) -> DecisionResponse:
    """
    Approve or reject a decision.
    
    **Process:**
    1. Validates decision exists and is pending approval
    2. Records approval/rejection
    3. Updates status accordingly
    4. Timestamps approval
    5. Records approver and notes
    
    **Requirements:**
    - Decision must be in 'pending_approval' status
    - Approver identification required
    - Approval notes optional but recommended
    
    **Approval Types:**
    - Internal approval (team/lead)
    - Client approval (when required)
    
    **Status Changes:**
    - Approved → 'approved' status
    - Rejected → 'rejected' status
    """
    try:
        decision_service = DecisionService(db)
        
        # Get decision
        decision = decision_service.get_decision(decision_id)
        if not decision:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Decision {decision_id} not found"
            )
        
        # Verify decision can be approved
        if decision.status != 'pending_approval':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot approve decision in status: {decision.status}"
            )
        
        # Approve or reject decision
        approved_decision = decision_service.approve_decision(
            decision_id=decision_id,
            approved=approval_data.approved,
            approved_by=approval_data.approved_by,
            approval_notes=approval_data.approval_notes,
            client_approval=approval_data.client_approval
        )
        
        return DecisionResponse.model_validate(approved_decision)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to approve decision: {str(e)}"
        )


# ============================================================================
# POST /api/v1/decisions/{id}/submit - Submit for Approval
# ============================================================================

@router.post(
    "/{decision_id}/submit",
    response_model=DecisionResponse,
    summary="Submit decision for approval",
    description="Submit a draft decision for approval review"
)
async def submit_decision_for_approval(
    decision_id: UUID,
    submitted_by: str = Query(..., description="User submitting for approval"),
    db: Session = Depends(get_db)
) -> DecisionResponse:
    """
    Submit a decision for approval.
    
    **Process:**
    1. Validates decision exists and is in draft
    2. Validates required fields are complete
    3. Changes status to pending_approval
    4. Triggers approval workflow
    
    **Requirements:**
    - Decision must be in 'draft' status
    - All required fields must be populated
    - Rationale must be provided
    """
    try:
        decision_service = DecisionService(db)
        
        # Get decision
        decision = decision_service.get_decision(decision_id)
        if not decision:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Decision {decision_id} not found"
            )
        
        # Verify decision can be submitted
        if decision.status != 'draft':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot submit decision in status: {decision.status}"
            )
        
        # Validate required fields
        if not decision.rationale:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Rationale is required before submitting for approval"
            )
        
        # Submit for approval
        submitted_decision = decision_service.submit_for_approval(
            decision_id=decision_id,
            submitted_by=submitted_by
        )
        
        return DecisionResponse.model_validate(submitted_decision)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit decision: {str(e)}"
        )


# ============================================================================
# POST /api/v1/decisions/{id}/implement - Mark as Implemented
# ============================================================================

@router.post(
    "/{decision_id}/implement",
    response_model=DecisionResponse,
    summary="Mark decision as implemented",
    description="Mark an approved decision as implemented"
)
async def implement_decision(
    decision_id: UUID,
    implemented_by: str = Query(..., description="User who implemented the decision"),
    implementation_notes: Optional[str] = Query(None, description="Implementation details"),
    db: Session = Depends(get_db)
) -> DecisionResponse:
    """
    Mark a decision as implemented.
    
    **Process:**
    1. Validates decision exists and is approved
    2. Records implementation details
    3. Updates status to 'implemented'
    4. Timestamps implementation
    
    **Requirements:**
    - Decision must be in 'approved' status
    - Implementer identification required
    - Implementation notes optional but recommended
    """
    try:
        decision_service = DecisionService(db)
        
        # Get decision
        decision = decision_service.get_decision(decision_id)
        if not decision:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Decision {decision_id} not found"
            )
        
        # Verify decision can be implemented
        if decision.status != 'approved':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot implement decision in status: {decision.status}. Must be approved first."
            )
        
        # Mark as implemented
        # Service layer enforces 24-hour cooling-off for project deletion decisions.
        # PermissionError → 409 Conflict (cooling-off active)
        # ValueError → 400 Bad Request (validation failure)
        implemented_decision = decision_service.implement_decision(
            decision_id=decision_id,
            implemented_by=implemented_by,
            implementation_notes=implementation_notes
        )
        
        return DecisionResponse.model_validate(implemented_decision)
    
    except PermissionError as e:
        # 24-hour cooling-off period violation
        error_msg = str(e)
        remaining_info = {}
        if "COOLING_OFF_ACTIVE" in error_msg:
            remaining_info = {"error_code": "COOLING_OFF_ACTIVE"}
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": error_msg.replace("COOLING_OFF_ACTIVE: ", ""),
                **remaining_info
            }
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to mark decision as implemented: {str(e)}"
        )


# ============================================================================
# CSV EXPORT
# ============================================================================

@router.get(
    "/export/csv",
    summary="Export decisions as CSV",
    description="Export filtered decisions as a CSV file",
)
async def export_decisions_csv(
    project_id: Optional[UUID] = Query(None),
    wave_id: Optional[UUID] = Query(None),
    decision_type: Optional[DecisionType] = Query(None),
    impact: Optional[DecisionImpact] = Query(None),
    decision_status: Optional[DecisionStatus] = Query(None, alias="status"),
    proposed_by: Optional[str] = Query(None),
    operating_company_id: Optional[UUID] = Query(None),
    erp_system_id: Optional[UUID] = Query(None),
    entity_type_id: Optional[UUID] = Query(None),
    db: Session = Depends(get_db),
):
    """Export decisions matching filters as a downloadable CSV."""
    try:
        decision_service = DecisionService(db)

        filters = {}
        if project_id:
            filters['project_id'] = project_id
        if wave_id:
            filters['wave_id'] = wave_id
        if decision_type:
            filters['decision_type'] = decision_type.value
        if impact:
            filters['impact'] = impact.value
        if decision_status:
            filters['status'] = decision_status.value
        if proposed_by:
            filters['proposed_by'] = proposed_by
        if operating_company_id:
            filters['operating_company_id'] = operating_company_id
        if erp_system_id:
            filters['erp_system_id'] = erp_system_id
        if entity_type_id:
            filters['entity_type_id'] = entity_type_id

        decisions = decision_service.list_decisions(skip=0, limit=10000, filters=filters)

        def generate_csv():
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                "Decision Number", "Title", "Type", "Impact", "Status",
                "Proposed By", "Assigned To", "Due Date",
                "Requires Client Approval", "Created At", "Updated At",
            ])
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)

            for d in decisions:
                writer.writerow([
                    d.decision_number,
                    d.title,
                    d.decision_type.value if d.decision_type else "",
                    d.impact.value if d.impact else "",
                    d.status.value if d.status else "",
                    d.proposed_by or "",
                    d.assigned_to or "",
                    str(d.due_date) if d.due_date else "",
                    str(d.requires_client_approval),
                    str(d.created_at) if d.created_at else "",
                    str(d.updated_at) if d.updated_at else "",
                ])
                yield output.getvalue()
                output.seek(0)
                output.truncate(0)

        filename = f"decisions_export_{datetime.utcnow().strftime('%Y%m%d')}.csv"
        return StreamingResponse(
            generate_csv(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export decisions: {str(e)}",
        )
