"""
Oracle Load Job Schemas
Pydantic models for Oracle load job submission and monitoring
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List, Literal
from datetime import datetime
from uuid import UUID


# ============================================================================
# Oracle Load Job Schemas
# ============================================================================

class OracleLoadJobBase(BaseModel):
    """Base schema for Oracle Load Job"""
    job_name: Optional[str] = Field(None, max_length=200, description="Job name")
    project_id: Optional[UUID] = Field(None, description="Project ID")
    wave_id: Optional[UUID] = Field(None, description="Wave ID")
    dataset_id: Optional[UUID] = Field(None, description="Dataset ID")
    oracle_api_config_id: UUID = Field(..., description="Oracle API Config ID")
    oracle_template_id: Optional[UUID] = Field(None, description="Payload Template ID")
    
    # Job Details
    job_type: Optional[str] = Field(None, max_length=50, description="SUPPLIER, CUSTOMER, ITEM, etc.")
    load_mode: Optional[Literal["INSERT", "UPDATE", "UPSERT"]] = Field(None, description="Load mode")
    batch_number: Optional[int] = Field(None, ge=1, description="Batch number")


class SubmitLoadJobRequest(OracleLoadJobBase):
    """Schema for submitting Oracle load job"""
    payload_json: Dict[str, Any] = Field(..., description="Payload to submit to Oracle")
    auto_monitor: Optional[bool] = Field(True, description="Automatically monitor job after submission")
    notification_email: Optional[str] = Field(None, description="Email for job completion notification")


class OracleLoadJobCreate(OracleLoadJobBase):
    """Schema for creating Oracle load job"""
    payload_json: Optional[Dict[str, Any]] = None
    payload_size_kb: Optional[int] = None
    record_count: Optional[int] = None
    status: Optional[str] = Field("PENDING", description="Job status")


class OracleLoadJobUpdate(BaseModel):
    """Schema for updating Oracle load job"""
    job_name: Optional[str] = Field(None, max_length=200)
    status: Optional[str] = None
    oracle_job_id: Optional[str] = Field(None, max_length=200)
    oracle_request_id: Optional[str] = Field(None, max_length=200)
    oracle_response: Optional[Dict[str, Any]] = None
    records_submitted: Optional[int] = None
    records_loaded: Optional[int] = None
    records_failed: Optional[int] = None
    error_count: Optional[int] = None
    error_details: Optional[Dict[str, Any]] = None
    completed_at: Optional[datetime] = None


class OracleLoadJobResponse(OracleLoadJobBase):
    """Schema for Oracle load job response"""
    id: UUID
    
    # Payload
    payload_size_kb: Optional[int] = None
    record_count: Optional[int] = None
    
    # Execution
    status: str
    submitted_at: Optional[datetime] = None
    submitted_by: Optional[str] = None
    completed_at: Optional[datetime] = None
    
    # Oracle Response
    oracle_job_id: Optional[str] = None
    oracle_request_id: Optional[str] = None
    
    # Results
    records_submitted: Optional[int] = None
    records_loaded: Optional[int] = None
    records_failed: Optional[int] = None
    error_count: Optional[int] = None
    
    # Audit
    created_at: datetime
    created_by: str
    
    # Computed fields
    success_rate: Optional[float] = Field(None, description="Percentage of successfully loaded records")
    duration_seconds: Optional[int] = Field(None, description="Job duration in seconds")
    
    class Config:
        from_attributes = True


class OracleLoadJobList(BaseModel):
    """Schema for list of Oracle load jobs"""
    jobs: List[OracleLoadJobResponse]
    total: int
    skip: int
    limit: int


# ============================================================================
# Load Job Submission Response
# ============================================================================

class SubmitLoadJobResponse(BaseModel):
    """Schema for load job submission result"""
    success: bool
    job_id: UUID
    oracle_job_id: Optional[str] = None
    oracle_request_id: Optional[str] = None
    status: str
    message: str
    records_submitted: int
    submission_timestamp: datetime
    estimated_completion_time: Optional[datetime] = None
    monitoring_url: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None


# ============================================================================
# Load Job Status Schemas
# ============================================================================

class LoadJobStatusResponse(BaseModel):
    """Schema for load job status"""
    job_id: UUID
    status: str  # PENDING, IN_PROGRESS, SUCCESS, FAILED, CANCELLED
    progress_percentage: Optional[float] = Field(None, ge=0, le=100)
    records_processed: Optional[int] = None
    records_loaded: Optional[int] = None
    records_failed: Optional[int] = None
    current_phase: Optional[str] = None
    estimated_completion_time: Optional[datetime] = None
    last_updated: datetime
    oracle_job_status: Optional[Dict[str, Any]] = None


class MonitorJobRequest(BaseModel):
    """Schema for monitoring Oracle job"""
    job_id: UUID
    poll_interval_seconds: Optional[int] = Field(30, ge=5, le=300, description="Polling interval")
    max_wait_seconds: Optional[int] = Field(3600, ge=60, le=7200, description="Maximum wait time")


# ============================================================================
# Load Job Results Schemas
# ============================================================================

class OracleLoadResultBase(BaseModel):
    """Base schema for Oracle Load Result"""
    load_job_id: UUID
    source_row_number: Optional[int] = None
    source_record_id: Optional[str] = Field(None, max_length=200)
    entity_type: Optional[str] = Field(None, max_length=100)
    
    # Oracle Details
    oracle_object_id: Optional[str] = Field(None, max_length=200)
    oracle_object_number: Optional[str] = Field(None, max_length=200)
    
    # Status
    load_status: Optional[Literal["SUCCESS", "FAILED", "WARNING"]] = None
    error_message: Optional[str] = None
    error_code: Optional[str] = Field(None, max_length=50)


class OracleLoadResultCreate(OracleLoadResultBase):
    """Schema for creating Oracle load result"""
    pass


class OracleLoadResultResponse(OracleLoadResultBase):
    """Schema for Oracle load result response"""
    id: UUID
    reconciled: bool
    reconciled_at: Optional[datetime] = None
    reconciled_by: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class LoadJobResultsResponse(BaseModel):
    """Schema for load job results list"""
    job_id: UUID
    total_results: int
    success_count: int
    failed_count: int
    warning_count: int
    results: List[OracleLoadResultResponse]
    skip: int
    limit: int


# ============================================================================
# Load Job Error Details Schemas
# ============================================================================

class LoadJobErrorDetail(BaseModel):
    """Schema for load job error detail"""
    row_number: Optional[int] = None
    record_id: Optional[str] = None
    error_code: str
    error_message: str
    field_errors: Optional[Dict[str, str]] = None
    oracle_error_details: Optional[Dict[str, Any]] = None


class LoadJobErrorsResponse(BaseModel):
    """Schema for load job errors"""
    job_id: UUID
    total_errors: int
    errors: List[LoadJobErrorDetail]
    error_summary: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of each error type"
    )
    common_errors: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Most common errors"
    )


# ============================================================================
# Retry Failed Records Schemas
# ============================================================================

class RetryFailedRecordsRequest(BaseModel):
    """Schema for retrying failed records"""
    job_id: UUID
    retry_all: Optional[bool] = Field(True, description="Retry all failed records")
    specific_row_numbers: Optional[List[int]] = Field(None, description="Specific rows to retry")
    fix_errors_automatically: Optional[bool] = Field(False, description="Attempt automatic error fixing")
    create_new_job: Optional[bool] = Field(True, description="Create new job for retry")


class RetryFailedRecordsResponse(BaseModel):
    """Schema for retry operation result"""
    success: bool
    original_job_id: UUID
    new_job_id: Optional[UUID] = None
    records_to_retry: int
    retry_submitted: bool
    message: str
    error_details: Optional[Dict[str, Any]] = None


# ============================================================================
# Cancel Job Schemas
# ============================================================================

class CancelLoadJobRequest(BaseModel):
    """Schema for cancelling load job"""
    job_id: UUID
    reason: Optional[str] = Field(None, description="Cancellation reason")
    force_cancel: Optional[bool] = Field(False, description="Force cancellation even if in progress")


class CancelLoadJobResponse(BaseModel):
    """Schema for cancel operation result"""
    success: bool
    job_id: UUID
    cancelled_at: datetime
    message: str
    records_processed_before_cancel: Optional[int] = None


# ============================================================================
# Batch Submit Schemas
# ============================================================================

class BatchSubmitJobsRequest(BaseModel):
    """Schema for submitting multiple load jobs"""
    dataset_id: UUID
    oracle_api_config_id: UUID
    oracle_template_id: UUID
    batch_size: int = Field(100, ge=1, le=1000, description="Records per job")
    max_concurrent_jobs: Optional[int] = Field(5, ge=1, le=20)
    load_mode: Optional[Literal["INSERT", "UPDATE", "UPSERT"]] = "INSERT"


class BatchSubmitJobsResponse(BaseModel):
    """Schema for batch submit result"""
    success: bool
    total_jobs_created: int
    jobs_submitted: int
    jobs_failed_to_submit: int
    job_ids: List[UUID]
    errors: List[str] = Field(default_factory=list)
    submitted_at: datetime


# ============================================================================
# Oracle Job Status Polling
# ============================================================================

class OracleJobStatusRequest(BaseModel):
    """Schema for fetching Oracle job status"""
    job_id: UUID
    include_details: Optional[bool] = Field(True, description="Include detailed Oracle response")


class OracleJobStatusResponse(BaseModel):
    """Schema for Oracle job status from Oracle API"""
    job_id: UUID
    oracle_job_id: str
    oracle_status: str
    oracle_phase: Optional[str] = None
    records_total: Optional[int] = None
    records_processed: Optional[int] = None
    records_loaded: Optional[int] = None
    records_failed: Optional[int] = None
    error_count: Optional[int] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    oracle_response_raw: Optional[Dict[str, Any]] = None
    last_checked: datetime


# ============================================================================
# Download Results Schemas
# ============================================================================

class DownloadLoadResultsRequest(BaseModel):
    """Schema for downloading load results"""
    job_id: UUID
    format: Optional[Literal["csv", "json", "excel"]] = "csv"
    include_successful: Optional[bool] = Field(True, description="Include successful records")
    include_failed: Optional[bool] = Field(True, description="Include failed records")
    include_oracle_response: Optional[bool] = Field(False, description="Include Oracle response details")


class DownloadLoadResultsResponse(BaseModel):
    """Schema for download results response"""
    filename: str
    file_size_kb: int
    format: str
    total_records: int
    download_url: Optional[str] = None
    generated_at: datetime


# ============================================================================
# Reconciliation Trigger Schema
# ============================================================================

class TriggerReconciliationRequest(BaseModel):
    """Schema for triggering reconciliation"""
    job_id: UUID
    download_from_oracle: Optional[bool] = Field(True, description="Download data from Oracle for comparison")
    reconciliation_type: Optional[Literal["COUNT", "DETAIL", "FULL"]] = "FULL"
    auto_mark_reconciled: Optional[bool] = Field(False, description="Auto-mark matching records as reconciled")


class TriggerReconciliationResponse(BaseModel):
    """Schema for reconciliation trigger result"""
    success: bool
    job_id: UUID
    reconciliation_id: UUID
    reconciliation_status: str
    message: str
    initiated_at: datetime
