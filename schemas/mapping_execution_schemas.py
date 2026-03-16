"""
Pydantic Schemas for Phase 5: Mapping Execution Engine

Request/Response schemas for mapping execution API endpoints.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any, Union
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict, field_validator


# =============================================================================
# ENUMS
# =============================================================================

class MappingExecutionStatusEnum(str, Enum):
    """Status values for mapping execution jobs"""
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RecordExecutionStatusEnum(str, Enum):
    """Status values for individual record execution"""
    PENDING = "pending"
    TRANSFORMING = "transforming"
    VALIDATING = "validating"
    TRANSFORMED = "transformed"
    SKIPPED = "skipped"
    FAILED = "failed"


class ExecutionModeEnum(str, Enum):
    """Execution mode for mapping jobs"""
    FULL = "full"
    INCREMENTAL = "incremental"
    RETRY_FAILED = "retry_failed"
    PREVIEW = "preview"


class ErrorSeverityEnum(str, Enum):
    """Severity levels for execution errors"""
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ErrorCategoryEnum(str, Enum):
    """Categories for execution errors"""
    TRANSFORM_ERROR = "transform_error"
    LOOKUP_ERROR = "lookup_error"
    VALIDATION_ERROR = "validation_error"
    DATA_TYPE_ERROR = "data_type_error"
    REQUIRED_FIELD_MISSING = "required_field_missing"
    REFERENCE_NOT_FOUND = "reference_not_found"
    CONSTRAINT_VIOLATION = "constraint_violation"
    SYSTEM_ERROR = "system_error"


# =============================================================================
# REQUEST SCHEMAS
# =============================================================================

class ExecuteMappingRequest(BaseModel):
    """Request to start a mapping execution"""
    mapping_id: UUID = Field(..., description="ID of the source-to-load mapping to execute")
    mapping_version_id: Optional[UUID] = Field(None, description="Specific version to execute (optional, uses active version if not specified)")
    execution_name: Optional[str] = Field(None, max_length=200, description="Optional name for this execution")
    
    # Execution mode
    execution_mode: ExecutionModeEnum = Field(default=ExecutionModeEnum.FULL, description="Execution mode")
    
    # Filtering (for partial execution)
    source_filter: Optional[Dict[str, Any]] = Field(None, description="Filter to apply to source records (WHERE conditions)")
    source_record_ids: Optional[List[UUID]] = Field(None, description="Specific source record IDs to process")
    
    # Processing options
    batch_size: int = Field(default=1000, ge=1, le=10000, description="Number of records per batch")
    max_errors_before_abort: Optional[int] = Field(100, ge=0, description="Stop execution after this many errors (0 = never abort)")
    
    # Options
    validate_only: bool = Field(default=False, description="Only validate, don't write to load table")
    skip_lookups: bool = Field(default=False, description="Skip reference data lookups")
    dry_run: bool = Field(default=False, description="Preview mode - don't persist changes")
    
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "mapping_id": "123e4567-e89b-12d3-a456-426614174000",
            "execution_mode": "full",
            "batch_size": 1000,
            "max_errors_before_abort": 100
        }
    })


class PreviewMappingRequest(BaseModel):
    """Request to preview mapping transformation results"""
    mapping_id: UUID = Field(..., description="ID of the mapping to preview")
    mapping_version_id: Optional[UUID] = Field(None, description="Specific version to preview")
    sample_size: int = Field(default=10, ge=1, le=100, description="Number of sample records to transform")
    source_record_ids: Optional[List[UUID]] = Field(None, description="Specific records to preview")
    include_lookup_results: bool = Field(default=True, description="Include reference lookup results")


class ValidateMappingRequest(BaseModel):
    """Request to validate a mapping configuration"""
    mapping_id: UUID = Field(..., description="ID of the mapping to validate")
    mapping_version_id: Optional[UUID] = Field(None, description="Specific version to validate")
    validation_level: str = Field(default="full", description="Validation level: basic, standard, full")
    sample_size: int = Field(default=100, ge=10, le=1000, description="Sample size for data validation")


class RetryFailedRecordsRequest(BaseModel):
    """Request to retry failed records from an execution"""
    execution_id: UUID = Field(..., description="ID of the execution to retry")
    record_ids: Optional[List[UUID]] = Field(None, description="Specific record IDs to retry (all failed if not specified)")
    clear_errors: bool = Field(default=True, description="Clear previous errors before retry")


class CancelExecutionRequest(BaseModel):
    """Request to cancel a running execution"""
    reason: Optional[str] = Field(None, max_length=500, description="Reason for cancellation")


class ResolveErrorRequest(BaseModel):
    """Request to mark an error as resolved"""
    resolution_action: str = Field(..., description="Action taken: manual_fix, skipped, ignored")
    resolution_notes: Optional[str] = Field(None, description="Notes about the resolution")


class BulkResolveErrorsRequest(BaseModel):
    """Request to bulk resolve errors"""
    error_ids: List[UUID] = Field(..., description="IDs of errors to resolve")
    resolution_action: str = Field(..., description="Action taken for all")
    resolution_notes: Optional[str] = Field(None, description="Notes")


# =============================================================================
# RESPONSE SCHEMAS
# =============================================================================

class ExecutionProgressResponse(BaseModel):
    """Progress information for a mapping execution"""
    execution_id: UUID
    status: MappingExecutionStatusEnum
    status_message: Optional[str] = None
    
    # Progress
    total_source_records: Optional[int] = None
    records_processed: int = 0
    records_transformed: int = 0
    records_skipped: int = 0
    records_failed: int = 0
    progress_percent: float = 0.0
    
    # Batches
    current_batch: int = 0
    total_batches: Optional[int] = None
    
    # Timing
    started_at: Optional[datetime] = None
    estimated_completion: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    records_per_second: Optional[float] = None
    
    model_config = ConfigDict(from_attributes=True)


class ExecutionSummaryResponse(BaseModel):
    """Summary of a completed mapping execution"""
    execution_id: UUID
    mapping_id: UUID
    mapping_name: str
    status: MappingExecutionStatusEnum
    
    # Counts
    total_source_records: int
    records_transformed: int
    records_skipped: int
    records_failed: int
    success_rate: float
    
    # Timing
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    
    # Performance
    records_per_second: Optional[float] = None
    avg_transform_time_ms: Optional[float] = None
    
    # Errors
    error_count: int = 0
    error_categories: Optional[Dict[str, int]] = None
    
    # Output
    output_load_table: Optional[str] = None
    output_row_count: Optional[int] = None
    
    model_config = ConfigDict(from_attributes=True)


class MappingExecutionResponse(BaseModel):
    """Full details of a mapping execution"""
    id: UUID
    mapping_id: UUID
    mapping_version_id: Optional[UUID] = None
    project_id: UUID
    source_table_id: UUID
    load_table_id: UUID
    
    # Identity
    execution_name: Optional[str] = None
    execution_code: Optional[str] = None
    batch_id: Optional[str] = None
    celery_task_id: Optional[str] = None
    
    # Status
    status: MappingExecutionStatusEnum
    status_message: Optional[str] = None
    execution_mode: str
    
    # Progress
    total_source_records: Optional[int] = None
    records_processed: int = 0
    records_transformed: int = 0
    records_skipped: int = 0
    records_failed: int = 0
    progress_percent: float = 0.0
    current_batch: int = 0
    total_batches: Optional[int] = None
    
    # Timing
    queued_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    estimated_completion: Optional[datetime] = None
    
    # Performance
    records_per_second: Optional[float] = None
    avg_transform_time_ms: Optional[float] = None
    avg_lookup_time_ms: Optional[float] = None
    
    # Errors
    error_summary: Optional[Dict[str, Any]] = None
    last_error: Optional[str] = None
    error_categories: Optional[Dict[str, int]] = None
    
    # Output
    output_load_table: Optional[str] = None
    output_row_count: Optional[int] = None
    
    # Audit
    initiated_by: Optional[str] = None
    initiated_by_email: Optional[str] = None
    cancelled_by: Optional[str] = None
    cancelled_at: Optional[datetime] = None
    cancellation_reason: Optional[str] = None
    
    # Timestamps
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class MappingExecutionRecordResponse(BaseModel):
    """Details of a single execution record"""
    id: UUID
    execution_id: UUID
    
    # Source
    source_table_name: str
    source_record_id: Optional[UUID] = None
    source_row_number: Optional[int] = None
    
    # Status
    status: RecordExecutionStatusEnum
    status_message: Optional[str] = None
    
    # Processing
    batch_number: Optional[int] = None
    processing_order: Optional[int] = None
    
    # Data (optional, can be large)
    source_data: Optional[Dict[str, Any]] = None
    transformed_data: Optional[Dict[str, Any]] = None
    lookup_results: Optional[Dict[str, Any]] = None
    
    # Output
    load_table_name: Optional[str] = None
    load_record_id: Optional[UUID] = None
    
    # Validation
    validation_passed: Optional[bool] = None
    validation_warnings: Optional[Dict[str, Any]] = None
    validation_errors: Optional[Dict[str, Any]] = None
    
    # Timing
    transform_duration_ms: Optional[float] = None
    lookup_duration_ms: Optional[float] = None
    
    # Errors
    error_count: int = 0
    has_errors: bool = False
    
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class MappingExecutionErrorResponse(BaseModel):
    """Details of an execution error"""
    id: UUID
    execution_id: UUID
    record_id: Optional[UUID] = None
    
    # Classification
    error_category: str
    error_code: Optional[str] = None
    error_severity: str
    
    # Details
    error_message: str
    error_detail: Optional[str] = None
    error_hint: Optional[str] = None
    
    # Context
    source_field: Optional[str] = None
    target_field: Optional[str] = None
    source_value: Optional[str] = None
    source_row_number: Optional[int] = None
    batch_number: Optional[int] = None
    
    # Transform context
    transform_rule_name: Optional[str] = None
    lookup_table: Optional[str] = None
    lookup_key: Optional[str] = None
    
    # Resolution
    is_resolved: bool = False
    resolved_by: Optional[str] = None
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None
    resolution_action: Optional[str] = None
    
    occurred_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class ExecutionErrorSummary(BaseModel):
    """Summary of errors for an execution"""
    execution_id: UUID
    total_errors: int
    unresolved_errors: int
    resolved_errors: int
    
    by_category: Dict[str, int]
    by_severity: Dict[str, int]
    by_field: Dict[str, int]
    
    most_common_errors: List[Dict[str, Any]]
    
    model_config = ConfigDict(from_attributes=True)


class PreviewTransformResult(BaseModel):
    """Result of transforming a single record in preview mode"""
    source_row_number: int
    source_record_id: Optional[UUID] = None
    
    source_data: Dict[str, Any]
    transformed_data: Dict[str, Any]
    lookup_results: Optional[Dict[str, Any]] = None
    applied_transforms: Optional[List[Dict[str, Any]]] = None
    applied_defaults: Optional[Dict[str, Any]] = None
    
    validation_passed: bool
    validation_warnings: Optional[List[str]] = None
    validation_errors: Optional[List[str]] = None
    
    transform_duration_ms: Optional[float] = None


class PreviewMappingResponse(BaseModel):
    """Response for mapping preview request"""
    mapping_id: UUID
    mapping_name: str
    source_table_name: str
    load_table_name: str
    
    sample_count: int
    successful_transforms: int
    failed_transforms: int
    
    results: List[PreviewTransformResult]
    
    # Summary
    field_coverage: Dict[str, float]  # target_field -> % of records with value
    unmapped_source_fields: List[str]
    unmapped_required_targets: List[str]
    
    warnings: Optional[List[str]] = None
    
    model_config = ConfigDict(from_attributes=True)


class ValidationResult(BaseModel):
    """Result of a single validation check"""
    check_name: str
    check_type: str  # schema, data, reference, constraint
    passed: bool
    severity: str  # warning, error, critical
    message: str
    details: Optional[Dict[str, Any]] = None
    affected_records: Optional[int] = None
    sample_values: Optional[List[Any]] = None


class ValidateMappingResponse(BaseModel):
    """Response for mapping validation request"""
    mapping_id: UUID
    mapping_name: str
    is_valid: bool
    
    validation_level: str
    checks_performed: int
    checks_passed: int
    checks_failed: int
    
    results: List[ValidationResult]
    
    # Summary by category
    schema_validation: Dict[str, Any]
    data_validation: Dict[str, Any]
    reference_validation: Dict[str, Any]
    
    recommendations: Optional[List[str]] = None
    
    model_config = ConfigDict(from_attributes=True)


class StartExecutionResponse(BaseModel):
    """Response when starting a mapping execution"""
    success: bool
    execution_id: UUID
    celery_task_id: Optional[str] = None
    status: MappingExecutionStatusEnum
    message: str
    
    # Quick stats
    source_table: str
    load_table: str
    estimated_records: Optional[int] = None
    
    model_config = ConfigDict(from_attributes=True)


class ExecutionListResponse(BaseModel):
    """Paginated list of executions"""
    items: List[MappingExecutionResponse]
    total: int
    skip: int = 0
    limit: int = 20


class ExecutionRecordListResponse(BaseModel):
    """Paginated list of execution records"""
    items: List[MappingExecutionRecordResponse]
    total: int
    skip: int = 0
    limit: int = 20
    
    # Summary counts
    by_status: Dict[str, int]


class ExecutionErrorListResponse(BaseModel):
    """Paginated list of execution errors"""
    items: List[MappingExecutionErrorResponse]
    total: int
    page: int
    page_size: int
    pages: int
    
    # Summary
    by_category: Dict[str, int]
    by_severity: Dict[str, int]
    unresolved_count: int
