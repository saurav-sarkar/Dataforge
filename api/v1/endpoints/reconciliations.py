"""
Reconciliation API Endpoints
Manages Oracle load reconciliation, approval, and discrepancy tracking
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_platform_db
from services.reconciliation_service import ReconciliationService
from schemas.reconciliation_schemas import (
    TriggerReconciliationRequest,
    TriggerReconciliationResponse,
    ReconciliationResponse,
    ReconciliationList,
    ReconciliationStatusResponse,
    ApproveReconciliationRequest,
    ApproveReconciliationResponse,
    RejectReconciliationRequest,
    RejectReconciliationResponse,
    ReconciliationDiscrepancyResponse,
    DiscrepancyList,
    ResolveDiscrepancyRequest,
    ResolveDiscrepancyResponse,
    ReconciliationReportResponse,
    ReconciliationStatsResponse,
    BatchReconciliationRequest,
    BatchReconciliationResponse
)

router = APIRouter(prefix="/reconciliations", tags=["Reconciliation"])


# ============================================================================
# Trigger Reconciliation
# ============================================================================

@router.post(
    "/trigger",
    response_model=TriggerReconciliationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Trigger Reconciliation",
    description="Start reconciliation process for a completed load job"
)
def trigger_reconciliation(
    request: TriggerReconciliationRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Trigger reconciliation for a completed Oracle load job.
    
    **Reconciliation Types:**
    - **COUNT**: Compare record counts only (fastest)
    - **DETAIL**: Count + check for missing records
    - **FULL**: Complete field-level comparison (comprehensive)
    
    **Process:**
    1. Validates load job is completed
    2. Compares source data vs Oracle data
    3. Identifies discrepancies
    4. Generates reconciliation report
    5. Auto-approves if configured and 100% match
    
    **Use Cases:**
    - Verify all records loaded successfully
    - Identify data quality issues
    - Audit trail for compliance
    - Business sign-off workflows
    
    **Parameters:**
    - **load_job_id**: Job to reconcile (must be COMPLETED)
    - **reconciliation_type**: COUNT, DETAIL, or FULL
    - **download_oracle_data**: Fetch data from Oracle for comparison
    - **compare_fields**: Specific fields to compare (optional)
    - **auto_approve**: Auto-approve if 100% match
    
    **Returns:**
    - Reconciliation ID for tracking
    - Status and execution details
    """
    recon = ReconciliationService.trigger_reconciliation(
        db=db,
        load_job_id=request.load_job_id,
        reconciliation_type=request.reconciliation_type,
        download_oracle_data=request.download_oracle_data,
        compare_fields=request.compare_fields,
        auto_approve=request.auto_approve,
        user_id="admin"
    )
    
    return TriggerReconciliationResponse(
        reconciliation_id=recon.id,
        status=recon.status.value,
        message=f"Reconciliation triggered successfully. Match: {recon.match_percentage}%",
        started_at=recon.started_at
    )


# ============================================================================
# List & Get Reconciliations
# ============================================================================

@router.get(
    "",
    response_model=ReconciliationList,
    summary="List Reconciliations",
    description="List all reconciliations with filtering and pagination"
)
def list_reconciliations(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum records to return"),
    load_job_id: Optional[UUID] = Query(None, description="Filter by load job"),
    status: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_platform_db)
):
    """
    List all reconciliations with optional filtering.
    
    **Filters:**
    - **load_job_id**: Show reconciliations for specific load job
    - **status**: Filter by status (PENDING, IN_PROGRESS, COMPLETED, etc.)
    
    **Returns:**
    - List of reconciliations
    - Total count
    - Pagination info
    """
    reconciliations, total = ReconciliationService.list_reconciliations(
        db=db,
        skip=skip,
        limit=limit,
        load_job_id=load_job_id,
        status=status
    )
    
    return ReconciliationList(
        reconciliations=reconciliations,
        total=total,
        skip=skip,
        limit=limit
    )


@router.get(
    "/{reconciliation_id}",
    response_model=ReconciliationResponse,
    summary="Get Reconciliation",
    description="Get detailed information about a reconciliation"
)
def get_reconciliation(
    reconciliation_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Get detailed reconciliation information.
    
    **Returns:**
    - Complete reconciliation details
    - Count comparisons
    - Match percentage
    - Approval status
    - Execution details
    """
    return ReconciliationService.get_reconciliation_or_404(db, reconciliation_id)


@router.get(
    "/{reconciliation_id}/status",
    response_model=ReconciliationStatusResponse,
    summary="Get Reconciliation Status",
    description="Get current status of a reconciliation"
)
def get_reconciliation_status(
    reconciliation_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Get current reconciliation status.
    
    **Use for:**
    - Monitoring reconciliation progress
    - Quick status checks
    - Dashboard displays
    
    **Returns:**
    - Current status
    - Progress indicators
    - Count summaries
    - Match percentage
    """
    recon = ReconciliationService.get_reconciliation_or_404(db, reconciliation_id)
    
    return ReconciliationStatusResponse(
        reconciliation_id=recon.id,
        status=recon.status.value,
        progress=f"{recon.match_percentage}% matched" if recon.match_percentage else None,
        source_record_count=recon.source_record_count,
        oracle_record_count=recon.oracle_record_count,
        matched_record_count=recon.matched_record_count,
        discrepancy_count=recon.discrepancy_count,
        match_percentage=float(recon.match_percentage) if recon.match_percentage else None,
        started_at=recon.started_at,
        completed_at=recon.completed_at,
        error_message=recon.error_message
    )


# ============================================================================
# Approval & Rejection
# ============================================================================

@router.post(
    "/{reconciliation_id}/approve",
    response_model=ApproveReconciliationResponse,
    summary="Approve Reconciliation",
    description="Approve reconciliation results for production use"
)
def approve_reconciliation(
    reconciliation_id: UUID,
    request: ApproveReconciliationRequest = ApproveReconciliationRequest(),
    db: Session = Depends(get_platform_db)
):
    """
    Approve reconciliation results.
    
    **Requirements:**
    - Reconciliation must be COMPLETED
    - User must have approval permissions
    
    **Effect:**
    - Marks reconciliation as APPROVED
    - Records approver and timestamp
    - Enables production use of loaded data
    
    **Use Cases:**
    - Business sign-off on loaded data
    - Compliance approval
    - Quality assurance approval
    
    **Parameters:**
    - **comments**: Optional approval notes
    
    **Returns:**
    - Approval confirmation
    - Approver details
    - Timestamp
    """
    recon = ReconciliationService.approve_reconciliation(
        db=db,
        reconciliation_id=reconciliation_id,
        user_id="admin",
        comments=request.comments
    )
    
    return ApproveReconciliationResponse(
        reconciliation_id=recon.id,
        approved=recon.approved,
        approved_by=recon.approved_by,
        approved_at=recon.approved_at,
        status=recon.status.value,
        message="Reconciliation approved successfully"
    )


@router.post(
    "/{reconciliation_id}/reject",
    response_model=RejectReconciliationResponse,
    summary="Reject Reconciliation",
    description="Reject reconciliation results due to discrepancies or errors"
)
def reject_reconciliation(
    reconciliation_id: UUID,
    request: RejectReconciliationRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Reject reconciliation results.
    
    **Requirements:**
    - Reconciliation must be COMPLETED
    - Rejection reason is mandatory
    
    **Effect:**
    - Marks reconciliation as REJECTED
    - Records rejector and reason
    - Triggers corrective action workflow
    
    **Use Cases:**
    - Too many discrepancies found
    - Data quality issues detected
    - Business rules violations
    
    **Parameters:**
    - **reason**: Rejection reason (required, min 10 chars)
    
    **Next Steps After Rejection:**
    1. Fix source data issues
    2. Re-run load job
    3. Trigger new reconciliation
    
    **Returns:**
    - Rejection confirmation
    - Rejector details
    - Rejection reason
    """
    recon = ReconciliationService.reject_reconciliation(
        db=db,
        reconciliation_id=reconciliation_id,
        user_id="admin",
        reason=request.reason
    )
    
    return RejectReconciliationResponse(
        reconciliation_id=recon.id,
        rejected=recon.rejected,
        rejected_by=recon.rejected_by,
        rejected_at=recon.rejected_at,
        status=recon.status.value,
        message="Reconciliation rejected"
    )


# ============================================================================
# Discrepancies
# ============================================================================

@router.get(
    "/{reconciliation_id}/discrepancies",
    response_model=DiscrepancyList,
    summary="Get Discrepancies",
    description="List all discrepancies found during reconciliation"
)
def get_discrepancies(
    reconciliation_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status_filter: Optional[str] = Query(None, description="Filter by status"),
    type_filter: Optional[str] = Query(None, description="Filter by type"),
    db: Session = Depends(get_platform_db)
):
    """
    Get all discrepancies for a reconciliation.
    
    **Discrepancy Types:**
    - **COUNT_MISMATCH**: Source vs Oracle count differs
    - **MISSING_IN_ORACLE**: Record not loaded to Oracle
    - **MISSING_IN_SOURCE**: Record in Oracle but not in source
    - **FIELD_VALUE_MISMATCH**: Field values don't match
    
    **Filters:**
    - **status_filter**: OPEN, INVESTIGATING, RESOLVED, etc.
    - **type_filter**: Specific discrepancy type
    
    **Returns:**
    - List of discrepancies
    - Source and Oracle values
    - Severity levels
    - Resolution status
    """
    discrepancies, total = ReconciliationService.get_discrepancies(
        db=db,
        reconciliation_id=reconciliation_id,
        skip=skip,
        limit=limit,
        status_filter=status_filter,
        type_filter=type_filter
    )
    
    return DiscrepancyList(
        discrepancies=discrepancies,
        total=total,
        skip=skip,
        limit=limit
    )


@router.post(
    "/discrepancies/{discrepancy_id}/resolve",
    response_model=ResolveDiscrepancyResponse,
    summary="Resolve Discrepancy",
    description="Mark a discrepancy as resolved with resolution notes"
)
def resolve_discrepancy(
    discrepancy_id: UUID,
    request: ResolveDiscrepancyRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Resolve a discrepancy.
    
    **Resolution Process:**
    1. Investigate the discrepancy
    2. Take corrective action (fix data, update rules, etc.)
    3. Document resolution
    4. Mark as resolved
    
    **Parameters:**
    - **resolution_notes**: Detailed explanation of resolution (required)
    
    **Returns:**
    - Resolution confirmation
    - Resolver details
    - Resolution timestamp
    """
    discrepancy = ReconciliationService.resolve_discrepancy(
        db=db,
        discrepancy_id=discrepancy_id,
        resolution_notes=request.resolution_notes,
        user_id="admin"
    )
    
    return ResolveDiscrepancyResponse(
        discrepancy_id=discrepancy.id,
        status=discrepancy.status.value,
        resolved_by=discrepancy.resolved_by,
        resolved_at=discrepancy.resolved_at,
        message="Discrepancy resolved successfully"
    )


# ============================================================================
# Reports & Statistics
# ============================================================================

@router.get(
    "/{reconciliation_id}/report",
    response_model=ReconciliationReportResponse,
    summary="Get Reconciliation Report",
    description="Generate comprehensive reconciliation report"
)
def get_reconciliation_report(
    reconciliation_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Generate comprehensive reconciliation report.
    
    **Report Includes:**
    - Executive summary
    - Count comparisons
    - Match percentage
    - Discrepancy breakdown by type and severity
    - Resolution status
    - Approval details
    - Execution timeline
    
    **Use Cases:**
    - Business reporting
    - Audit documentation
    - Stakeholder communication
    - Quality metrics
    
    **Returns:**
    - Complete reconciliation report with all details
    """
    return ReconciliationService.get_reconciliation_report(db, reconciliation_id)


@router.get(
    "/stats",
    response_model=ReconciliationStatsResponse,
    summary="Get Reconciliation Statistics",
    description="Get overall reconciliation statistics across all jobs"
)
def get_reconciliation_stats(
    db: Session = Depends(get_platform_db)
):
    """
    Get overall reconciliation statistics.
    
    **Statistics Include:**
    - Total reconciliations run
    - Breakdown by status
    - Approval/rejection counts
    - Average match percentage
    
    **Use Cases:**
    - Dashboard metrics
    - Quality trends
    - Performance monitoring
    - Executive reporting
    
    **Returns:**
    - Comprehensive statistics across all reconciliations
    """
    return ReconciliationService.get_reconciliation_stats(db)


# ============================================================================
# Batch Operations
# ============================================================================

@router.post(
    "/batch",
    response_model=BatchReconciliationResponse,
    summary="Batch Reconciliation",
    description="Trigger reconciliation for multiple load jobs"
)
def batch_reconciliation(
    request: BatchReconciliationRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Trigger reconciliation for multiple load jobs.
    
    **Use Cases:**
    - Reconcile entire wave of loads
    - Batch processing for efficiency
    - Automated reconciliation workflows
    
    **Parameters:**
    - **load_job_ids**: List of job IDs to reconcile (max 50)
    - **reconciliation_type**: COUNT, DETAIL, or FULL
    - **auto_approve**: Auto-approve 100% matches
    
    **Process:**
    - Validates all jobs are completed
    - Triggers reconciliation for each job
    - Returns success/failure details
    
    **Returns:**
    - Count of reconciliations created
    - List of reconciliation IDs
    - Any failed jobs with error details
    """
    created_reconciliations = []
    failed_jobs = []
    
    for job_id in request.load_job_ids:
        try:
            recon = ReconciliationService.trigger_reconciliation(
                db=db,
                load_job_id=job_id,
                reconciliation_type=request.reconciliation_type,
                auto_approve=request.auto_approve,
                user_id="admin"
            )
            created_reconciliations.append(recon.id)
        except Exception as e:
            failed_jobs.append({
                "load_job_id": str(job_id),
                "error": str(e)
            })
    
    return BatchReconciliationResponse(
        total_jobs=len(request.load_job_ids),
        reconciliations_created=len(created_reconciliations),
        reconciliation_ids=created_reconciliations,
        failed_jobs=failed_jobs,
        message=f"Created {len(created_reconciliations)} reconciliations, {len(failed_jobs)} failed"
    )
