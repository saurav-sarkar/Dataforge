"""
Pydantic schemas for transformation endpoints
Following the pattern from data_cleaning_schemas.py
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID


# ============================================================================
# REQUEST SCHEMAS
# ============================================================================

class ApplyTransformationRequest(BaseModel):
    """Request to apply Rules Engine transformation to a file"""
    
    file_id: UUID = Field(
        ...,
        description="UUID of the file to transform (from file_catalog)"
    )
    
    entity_types: Optional[List[str]] = Field(
        default=None,
        description="Entity types to process (ADDRESS, CUSTOMER, SUPPLIER, EMPLOYEE). If None, auto-detect.",
        example=["ADDRESS", "CUSTOMER"]
    )
    
    use_project_ruleset: bool = Field(
        default=True,
        description="Use project-specific ruleset (locked). If False, use global rules."
    )
    
    ruleset_version: Optional[str] = Field(
        default=None,
        description="Specific ruleset version to use. If None, use latest."
    )
    
    source_file_stage: str = Field(
        default="cleaned",
        description="Which file version to transform: 'raw' or 'cleaned'",
        pattern="^(raw|cleaned)$"
    )
    
    skip_quality_calculation: bool = Field(
        default=False,
        description="Skip quality score calculation (faster processing)"
    )
    
    # Advanced options
    priority: Optional[int] = Field(
        default=None,
        ge=1,
        le=10,
        description="Celery task priority (1=lowest, 10=highest)"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "entity_types": ["ADDRESS", "CUSTOMER"],
                "use_project_ruleset": True,
                "source_file_stage": "cleaned"
            }
        }
    )


# ============================================================================
# RESPONSE SCHEMAS
# ============================================================================

class TransformationTaskResponse(BaseModel):
    """Response when transformation task is queued"""
    
    task_id: str = Field(
        ...,
        description="Celery task ID for tracking"
    )
    
    file_id: UUID = Field(
        ...,
        description="File being transformed"
    )
    
    status: str = Field(
        ...,
        description="Initial status: 'queued'"
    )
    
    message: str = Field(
        ...,
        description="Human-readable message"
    )
    
    estimated_duration_seconds: Optional[int] = Field(
        default=None,
        description="Estimated completion time in seconds"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "task_id": "abc123-def456-ghi789",
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "status": "queued",
                "message": "Transformation task queued successfully",
                "estimated_duration_seconds": 120
            }
        }
    )


class TransformationStatusResponse(BaseModel):
    """Response for transformation status check"""
    
    task_id: str = Field(..., description="Celery task ID")
    file_id: UUID = Field(..., description="File being transformed")
    status: str = Field(..., description="Current status: queued, running, completed, failed")
    
    # Progress tracking
    progress_percent: Optional[int] = Field(
        default=None,
        ge=0,
        le=100,
        description="Completion percentage (0-100)"
    )
    
    current_phase: Optional[str] = Field(
        default=None,
        description="Current processing phase"
    )
    
    # Execution details
    started_at: Optional[datetime] = Field(
        default=None,
        description="When transformation started"
    )
    
    completed_at: Optional[datetime] = Field(
        default=None,
        description="When transformation completed"
    )
    
    duration_seconds: Optional[float] = Field(
        default=None,
        description="Total execution time in seconds"
    )
    
    # Results (when completed)
    records_processed: Optional[int] = Field(
        default=None,
        description="Number of records processed"
    )
    
    records_modified: Optional[int] = Field(
        default=None,
        description="Number of records modified"
    )
    
    rules_applied: Optional[int] = Field(
        default=None,
        description="Number of distinct rules applied"
    )
    
    quality_improvement: Optional[float] = Field(
        default=None,
        description="Overall quality improvement"
    )
    
    # Timing details (enhanced)
    slowest_rule: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Details of the slowest rule"
    )
    
    # Error details (if failed)
    error_message: Optional[str] = Field(
        default=None,
        description="Error message if transformation failed"
    )
    
    error_details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Detailed error information"
    )
    
    # File paths
    transformed_file_path: Optional[str] = Field(
        default=None,
        description="MinIO path to transformed file"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "task_id": "abc123",
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "status": "completed",
                "progress_percent": 100,
                "started_at": "2026-01-18T10:00:00Z",
                "completed_at": "2026-01-18T10:02:00Z",
                "duration_seconds": 120.5,
                "records_processed": 10000,
                "records_modified": 7500,
                "rules_applied": 8,
                "quality_improvement": 0.17,
                "transformed_file_path": "/transformed/file-uuid/data.xlsx"
            }
        }
    )


class TransformationDownloadResponse(BaseModel):
    """Response containing download URL for transformed file"""
    
    file_id: UUID = Field(..., description="File ID")
    original_filename: str = Field(..., description="Original filename")
    transformed_filename: str = Field(..., description="Transformed filename")
    
    download_url: str = Field(
        ...,
        description="Presigned URL for downloading transformed file (valid 1 hour)"
    )
    
    file_size_bytes: Optional[int] = Field(
        default=None,
        description="Size of transformed file in bytes"
    )
    
    transformation_summary: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Summary of transformation results"
    )
    
    expires_at: datetime = Field(
        ...,
        description="When the download URL expires"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "original_filename": "customer_data.xlsx",
                "transformed_filename": "customer_data_transformed.xlsx",
                "download_url": "https://minio:9000/...",
                "file_size_bytes": 2048576,
                "expires_at": "2026-01-18T11:00:00Z",
                "transformation_summary": {
                    "records_modified": 7500,
                    "quality_improvement": 0.17
                }
            }
        }
    )


class TransformationResultsListResponse(BaseModel):
    """Response listing all transformation executions for a file"""

    file_id: UUID = Field(..., description="File ID")
    total_executions: int = Field(..., description="Total number of transformations")

    results: List[Dict[str, Any]] = Field(
        ...,
        description="List of transformation execution records"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "total_executions": 3,
                "results": [
                    {
                        "execution_id": "abc123",
                        "execution_timestamp": "2026-01-18T10:00:00Z",
                        "status": "completed",
                        "records_modified": 7500,
                        "duration_ms": 120500
                    }
                ]
            }
        }
    )


# ============================================================================
# ITERATION-BASED SCHEMAS (Source Table → Transformation Table)
# ============================================================================

class ApplySourceTableTransformationRequest(BaseModel):
    """Request to create a transformation iteration from a source table."""

    source_table_id: UUID = Field(
        ...,
        description="Source table UUID (from source_table_definitions)"
    )
    project_id: UUID = Field(
        ...,
        description="Project UUID"
    )
    entity_type: str = Field(
        default="CUSTOMER",
        description="Entity type code for rule lookup (e.g. SUPPLIER, CUSTOMER)"
    )
    entity_type_id: Optional[UUID] = Field(
        default=None,
        description="Entity type UUID for registration"
    )
    rule_codes: Optional[List[str]] = Field(
        default=None,
        description="Specific rule codes to execute (None = all active rules)"
    )

    model_config = ConfigDict(from_attributes=True)


class TransformationIterationResponse(BaseModel):
    """Single transformation iteration summary."""

    id: str = Field(..., description="Iteration UUID")
    source_table_id: str = Field(..., description="Source table UUID")
    table_name: str = Field(..., description="Physical trn_* table name")
    display_name: Optional[str] = None
    iteration_number: int = Field(..., description="Version: 1, 2, 3...")
    previous_iteration_id: Optional[str] = None
    row_count: Optional[int] = None
    records_modified: Optional[int] = None
    rules_applied: Optional[int] = None
    quality_score_before: Optional[float] = None
    quality_score_after: Optional[float] = None
    status: str = Field(..., description="pending | copying | transforming | completed | failed")
    error_message: Optional[str] = None
    is_latest: bool = False
    duration_seconds: Optional[float] = None
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class TransformationIterationListResponse(BaseModel):
    """List of transformation iterations for a source table."""

    source_table_id: str
    iterations: List[TransformationIterationResponse]
    total: int

    model_config = ConfigDict(from_attributes=True)


class TransformationDataPreviewResponse(BaseModel):
    """Paginated data preview from a trn_* physical table."""

    iteration_id: str
    table_name: str
    columns: List[str]
    rows: List[Dict[str, Any]]
    total_rows: int
    skip: int
    limit: int

    model_config = ConfigDict(from_attributes=True)


class TransformationIterationTaskResponse(BaseModel):
    """Response when transformation iteration task is queued."""

    task_id: str = Field(..., description="Celery task ID for tracking")
    source_table_id: str
    status: str = Field(default="queued")
    message: str

    model_config = ConfigDict(from_attributes=True)
