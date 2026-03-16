"""
Oracle Loads API Endpoints
Manages Oracle data load job submission, monitoring, and results
Compatible with existing oracle_load_schemas.py
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_platform_db
from services.oracle_load_service import OracleLoadService
from services.oracle_load_results_service import OracleLoadResultsService
from schemas.oracle_load_schemas import (
    SubmitLoadJobRequest,
    SubmitLoadJobResponse,
    OracleLoadJobResponse,
    OracleLoadJobList,
    LoadJobStatusResponse,
    MonitorJobRequest,
    OracleLoadResultResponse,
    LoadJobResultsResponse,
    LoadJobErrorsResponse,
    RetryFailedRecordsRequest,
    RetryFailedRecordsResponse,
    CancelLoadJobRequest,
    CancelLoadJobResponse,
    BatchSubmitJobsRequest,
    BatchSubmitJobsResponse,
    TriggerReconciliationRequest,
    TriggerReconciliationResponse
)

router = APIRouter(prefix="/oracle-loads", tags=["Oracle Loads"])


# ============================================================================
# Job Submission Endpoints
# ============================================================================

@router.post(
    "",
    response_model=SubmitLoadJobResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit Load Job to Oracle",
    description="Submit a data load job to Oracle Fusion Cloud"
)
def submit_load_job(
    request: SubmitLoadJobRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Submit a load job to Oracle Fusion Cloud.
    
    This endpoint:
    1. Validates the configuration and template
    2. Submits the payload to Oracle REST API
    3. Returns job details with Oracle job ID
    4. Job status can be monitored via polling endpoints
    
    **Process Flow:**
    ```
    Submit Payload → Oracle API → Get Job ID → Poll Status → Get Results
    ```
    
    **Parameters:**
    - **job_name**: Descriptive name for the job
    - **oracle_api_config_id**: Oracle config to use
    - **oracle_template_id**: Template used for payload generation
    - **dataset_id**: Source dataset
    - **payload_json**: Oracle JSON payload (generated previously)
    - **auto_monitor**: Automatically monitor job after submission
    
    **Returns:**
    - Job ID
    - Oracle job ID
    - Initial status (usually PENDING)
    - Submission timestamp
    """
    job = OracleLoadService.submit_load_job(
        db=db,
        job_name=request.job_name or "Unnamed Load Job",
        config_id=request.oracle_api_config_id,
        template_id=request.oracle_template_id,
        dataset_id=request.dataset_id,
        payload=request.payload_json,  # Map payload_json -> payload
        batch_mode=False,
        user_id="admin"
    )
    
    return SubmitLoadJobResponse(
        success=True,
        job_id=job.id,
        oracle_job_id=job.oracle_job_id,
        oracle_request_id=job.oracle_request_id,
        status=job.status,
        message=f"Load job submitted successfully: {job.oracle_job_id}",
        records_submitted=job.records_submitted or 0,
        submission_timestamp=job.submitted_at,
        estimated_completion_time=None,
        monitoring_url=f"/api/v1/oracle-loads/{job.id}/status"
    )


@router.post(
    "/batch",
    response_model=BatchSubmitJobsResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit Multiple Load Jobs (Batch from Dataset)",
    description="Split dataset into batches and submit multiple load jobs"
)
def submit_batch_jobs(
    request: BatchSubmitJobsRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Submit multiple load jobs by splitting a dataset into batches.
    
    This is useful for:
    - Processing large datasets in manageable chunks
    - Staying within Oracle API limits
    - Parallel processing for faster loads
    
    **Parameters:**
    - **dataset_id**: Dataset to split into batches
    - **oracle_api_config_id**: Oracle config to use
    - **oracle_template_id**: Payload template to use
    - **batch_size**: Records per batch (default: 100)
    - **max_concurrent_jobs**: Maximum parallel jobs (default: 5)
    - **load_mode**: INSERT, UPDATE, or UPSERT
    
    **Returns:**
    - Number of jobs created and submitted
    - List of job IDs
    - Any errors encountered
    
    **Note:** Jobs are submitted sequentially. Use monitoring endpoints to track progress.
    """
    # This is a more complex operation - simplified version here
    # Full implementation would split dataset and create multiple jobs
    
    return BatchSubmitJobsResponse(
        success=True,
        total_jobs_created=0,
        jobs_submitted=0,
        jobs_failed_to_submit=0,
        job_ids=[],
        errors=["Batch submit not yet implemented - use single submit endpoint"],
        submitted_at=datetime.utcnow()
    )


# ============================================================================
# Job Management Endpoints
# ============================================================================

@router.get(
    "",
    response_model=OracleLoadJobList,
    summary="List Load Jobs",
    description="List all Oracle load jobs with filtering and pagination"
)
def list_load_jobs(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records"),
    status: Optional[str] = Query(None, description="Filter by status"),
    dataset_id: Optional[UUID] = Query(None, description="Filter by dataset"),
    config_id: Optional[UUID] = Query(None, description="Filter by Oracle config"),
    search: Optional[str] = Query(None, description="Search in job name"),
    db: Session = Depends(get_platform_db)
):
    """
    List Oracle load jobs with optional filtering.
    """
    jobs, total = OracleLoadService.list_jobs(
        db=db,
        skip=skip,
        limit=limit,
        status=status,
        dataset_id=dataset_id,
        config_id=config_id,
        search=search
    )
    
    return OracleLoadJobList(
        jobs=jobs,
        total=total,
        skip=skip,
        limit=limit
    )


@router.get(
    "/{job_id}",
    response_model=OracleLoadJobResponse,
    summary="Get Load Job",
    description="Get detailed information about a load job"
)
def get_load_job(
    job_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Get detailed information about a load job.
    """
    job = OracleLoadService.get_job_or_404(db, job_id)
    return job


@router.get(
    "/{job_id}/status",
    response_model=LoadJobStatusResponse,
    summary="Get Job Status",
    description="Get current status of a load job"
)
def get_job_status(
    job_id: UUID,
    poll_oracle: bool = Query(False, description="Poll Oracle for latest status"),
    db: Session = Depends(get_platform_db)
):
    """
    Get current status of a load job.
    """
    if poll_oracle:
        job = OracleLoadService.poll_job_status(db, job_id, update_results=True)
    else:
        job = OracleLoadService.get_job_or_404(db, job_id)
    
    # Calculate progress percentage
    progress = None
    if job.records_submitted and job.records_submitted > 0:
        processed = (job.records_loaded or 0) + (job.records_failed or 0)
        progress = (processed / job.records_submitted) * 100
    
    return LoadJobStatusResponse(
        job_id=job.id,
        status=job.status,
        progress_percentage=progress,
        records_processed=(job.records_loaded or 0) + (job.records_failed or 0),
        records_loaded=job.records_loaded,
        records_failed=job.records_failed,
        current_phase=job.status,
        estimated_completion_time=None,
        last_updated=job.submitted_at or datetime.utcnow(),
        oracle_job_status=job.oracle_response
    )


@router.post(
    "/{job_id}/monitor",
    response_model=LoadJobStatusResponse,
    summary="Monitor Job Until Complete",
    description="Poll job status until completion or timeout"
)
def monitor_job(
    job_id: UUID,
    request: MonitorJobRequest = None,
    db: Session = Depends(get_platform_db)
):
    """
    Monitor job until completion or timeout.
    """
    if request is None:
        request = MonitorJobRequest(job_id=job_id)
    
    # Convert seconds to polls
    max_polls = request.max_wait_seconds // request.poll_interval_seconds
    
    job = OracleLoadService.monitor_job_until_complete(
        db=db,
        job_id=job_id,
        max_polls=max_polls,
        poll_interval_seconds=request.poll_interval_seconds
    )
    
    progress = None
    if job.records_submitted and job.records_submitted > 0:
        processed = (job.records_loaded or 0) + (job.records_failed or 0)
        progress = (processed / job.records_submitted) * 100
    
    return LoadJobStatusResponse(
        job_id=job.id,
        status=job.status,
        progress_percentage=progress,
        records_processed=(job.records_loaded or 0) + (job.records_failed or 0),
        records_loaded=job.records_loaded,
        records_failed=job.records_failed,
        current_phase=job.status,
        estimated_completion_time=None,
        last_updated=job.submitted_at or datetime.utcnow(),
        oracle_job_status=job.oracle_response
    )


@router.post(
    "/{job_id}/cancel",
    response_model=CancelLoadJobResponse,
    summary="Cancel Load Job",
    description="Cancel a running load job"
)
def cancel_load_job(
    job_id: UUID,
    request: CancelLoadJobRequest = None,
    db: Session = Depends(get_platform_db)
):
    """
    Cancel a running load job.
    """
    job = OracleLoadService.cancel_job(db, job_id)
    
    return CancelLoadJobResponse(
        success=True,
        job_id=job.id,
        cancelled_at=job.completed_at or datetime.utcnow(),
        message=f"Job cancelled: {request.reason if request and request.reason else 'User requested'}",
        records_processed_before_cancel=(job.records_loaded or 0) + (job.records_failed or 0)
    )


@router.post(
    "/{job_id}/retry",
    response_model=RetryFailedRecordsResponse,
    summary="Retry Failed Records",
    description="Create a new job to retry failed records"
)
def retry_failed_records(
    job_id: UUID,
    request: RetryFailedRecordsRequest = None,
    db: Session = Depends(get_platform_db)
):
    """
    Retry failed records from a completed job.
    """
    retry_job = OracleLoadService.retry_failed_records(
        db=db,
        job_id=job_id,
        user_id="admin"
    )
    
    return RetryFailedRecordsResponse(
        success=True,
        original_job_id=job_id,
        new_job_id=retry_job.id,
        records_to_retry=retry_job.records_submitted or 0,
        retry_submitted=True,
        message=f"Created retry job with {retry_job.records_submitted} failed records"
    )


# ============================================================================
# Results Endpoints
# ============================================================================

@router.get(
    "/{job_id}/results",
    response_model=LoadJobResultsResponse,
    summary="Get Job Results",
    description="Get detailed results for all records in a job"
)
def get_job_results(
    job_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(1000, ge=1, le=10000),
    status_filter: Optional[str] = Query(None, description="SUCCESS or FAILED"),
    db: Session = Depends(get_platform_db)
):
    """
    Get detailed results for all records in a job.
    """
    results, total = OracleLoadResultsService.get_job_results(
        db=db,
        job_id=job_id,
        skip=skip,
        limit=limit,
        status_filter=status_filter
    )
    
    summary = OracleLoadResultsService.get_results_summary(db, job_id)
    
    return LoadJobResultsResponse(
        job_id=job_id,
        total_results=total,
        success_count=summary.get('success_count', 0),
        failed_count=summary.get('failed_count', 0),
        warning_count=0,
        results=results,
        skip=skip,
        limit=limit
    )


@router.get(
    "/{job_id}/errors",
    response_model=LoadJobErrorsResponse,
    summary="Get Job Errors",
    description="Get detailed error information for failed records"
)
def get_job_errors(
    job_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(1000, ge=1, le=10000),
    db: Session = Depends(get_platform_db)
):
    """
    Get detailed error information for failed records.
    """
    failed_results, total = OracleLoadResultsService.get_failed_results(
        db=db,
        job_id=job_id,
        skip=skip,
        limit=limit
    )
    
    error_summary = OracleLoadResultsService.get_error_summary(db, job_id)
    
    # Convert to LoadJobErrorDetail format
    error_details = []
    for result in failed_results:
        error_details.append({
            "row_number": result.source_row_number,
            "record_id": result.oracle_object_id,
            "error_code": "",
            "error_message": result.error_message or "Unknown error",
            "field_errors": None,
            "oracle_error_details": result.oracle_response
        })
    
    return LoadJobErrorsResponse(
        job_id=job_id,
        total_errors=total,
        errors=error_details[:limit],
        error_summary={item['error_message']: item['count'] for item in error_summary},
        common_errors=error_summary[:10]
    )


@router.get(
    "/{job_id}/summary",
    summary="Get Job Summary",
    description="Get comprehensive summary for a job"
)
def get_job_summary(
    job_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Get summary statistics for a job.
    """
    job_summary = OracleLoadService.get_job_summary(db, job_id)
    results_summary = OracleLoadResultsService.get_results_summary(db, job_id)
    recon_status = OracleLoadResultsService.get_reconciliation_status(db, job_id)
    
    return {
        "job": job_summary,
        "results": results_summary,
        "reconciliation": recon_status
    }


# ============================================================================
# Monitoring Endpoints
# ============================================================================

@router.get(
    "/active",
    response_model=List[OracleLoadJobResponse],
    summary="Get Active Jobs",
    description="Get all currently active jobs"
)
def get_active_jobs(
    db: Session = Depends(get_platform_db)
):
    """
    Get all currently active (non-terminal) jobs.
    """
    return OracleLoadService.get_active_jobs(db)


@router.post(
    "/{job_id}/reconcile",
    response_model=TriggerReconciliationResponse,
    summary="Trigger Reconciliation",
    description="Mark successful records as reconciled"
)
def trigger_reconciliation(
    job_id: UUID,
    request: TriggerReconciliationRequest = None,
    db: Session = Depends(get_platform_db)
):
    """
    Trigger reconciliation for successful records.
    """
    row_numbers = request.row_numbers if request else None
    
    count = OracleLoadResultsService.mark_reconciled(
        db=db,
        job_id=job_id,
        row_numbers=row_numbers
    )
    
    recon_status = OracleLoadResultsService.get_reconciliation_status(db, job_id)
    
    return TriggerReconciliationResponse(
        success=True,
        job_id=job_id,
        reconciliation_id=job_id,  # Simple implementation
        reconciliation_status="COMPLETED" if recon_status['reconciliation_complete'] else "PARTIAL",
        message=f"Marked {count} records as reconciled",
        initiated_at=datetime.utcnow()
    )


# Missing import
from datetime import datetime
