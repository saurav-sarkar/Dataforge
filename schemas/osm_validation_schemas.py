"""
Pydantic schemas for OSM validation endpoints
Following the pattern from data_cleaning_schemas.py

UPDATED (2026-01-25):
- Added AddressColumnMapping for explicit column specification
- Added address_columns, auto_detect_columns, detection_strictness parameters
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID


# ============================================================================
# ADDRESS COLUMN MAPPING
# ============================================================================

class AddressColumnMapping(BaseModel):
    """
    Explicit mapping of address columns for validation.
    Use this to specify exactly which columns contain address data.
    """
    
    address1: str = Field(
        ...,
        description="Column name for primary address line (street address)",
        example="address1_original"
    )
    
    address2: Optional[str] = Field(
        default=None,
        description="Column name for secondary address line (apt, suite, etc.)",
        example="address2_original"
    )
    
    city: str = Field(
        ...,
        description="Column name for city",
        example="city_original"
    )
    
    state: str = Field(
        ...,
        description="Column name for state/province",
        example="state_original"
    )
    
    zip: str = Field(
        ...,
        description="Column name for postal/ZIP code",
        example="zip_original"
    )
    
    country: Optional[str] = Field(
        default=None,
        description="Column name for country (optional if country_filter is set)",
        example="country_original"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "address1": "address1_original",
                "address2": "address2_original",
                "city": "city_original",
                "state": "state_original",
                "zip": "zip_original",
                "country": "country_original"
            }
        }
    )


# ============================================================================
# REQUEST SCHEMAS
# ============================================================================

class ApplyOSMValidationRequest(BaseModel):
    """Request to apply OSM validation/enrichment to a file"""
    
    file_id: UUID = Field(
        ...,
        description="UUID of the file to validate (from file_catalog)"
    )
    
    country_filter: Optional[str] = Field(
        default="US",
        description="Country code filter (US, CA, GB, etc.). Validates only addresses from this country.",
        max_length=2,
        example="US"
    )
    
    source_file_stage: str = Field(
        default="transformed",
        description="Which file version to validate: 'cleaned', 'transformed', or 'raw'",
        pattern="^(raw|cleaned|transformed)$"
    )
    
    # =========================================================================
    # NEW: Column specification options (2026-01-25)
    # =========================================================================
    
    address_columns: Optional[List[AddressColumnMapping]] = Field(
        default=None,
        description="""
        Explicit list of address column mappings to validate.
        If provided, only these column sets will be validated.
        If not provided, columns will be auto-detected based on naming patterns.
        
        Example for a file with ship-to and bill-to addresses:
        [
            {"address1": "shipto_address1", "city": "shipto_city", "state": "shipto_state", "zip": "shipto_zip"},
            {"address1": "billto_address1", "city": "billto_city", "state": "billto_state", "zip": "billto_zip"}
        ]
        """
    )
    
    auto_detect_columns: bool = Field(
        default=True,
        description="""
        If True (default), automatically detect address columns by naming patterns.
        If False, only validate columns specified in address_columns.
        Set to False when you want precise control over which columns are validated.
        """
    )
    
    detection_strictness: str = Field(
        default="strict",
        description="""
        How strict the auto-detection should be:
        - 'strict': Requires address1+city+state+zip columns with content validation (recommended)
        - 'moderate': Requires address1+city+(state OR zip)
        - 'loose': Any columns matching address patterns (legacy behavior, may have false positives)
        """,
        pattern="^(strict|moderate|loose)$"
    )
    
    # =========================================================================
    # Existing options
    # =========================================================================
    
    confidence_threshold: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Minimum confidence score to accept validation result (0.0-1.0)"
    )
    
    enable_caching: bool = Field(
        default=True,
        description="Use cached results for previously validated addresses"
    )
    
    max_retries: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Maximum API call retries on failure"
    )
    
    timeout_seconds: int = Field(
        default=30,
        ge=5,
        le=120,
        description="API call timeout in seconds"
    )
    
    batch_size: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Number of addresses to process per batch"
    )
    
    # Advanced options
    skip_invalid_addresses: bool = Field(
        default=True,
        description="Skip addresses that fail basic validation"
    )
    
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
                "country_filter": "US",
                "source_file_stage": "cleaned",
                "auto_detect_columns": True,
                "detection_strictness": "strict",
                "confidence_threshold": 0.8,
                "enable_caching": True
            }
        }
    )


# ============================================================================
# RESPONSE SCHEMAS
# ============================================================================

class OSMValidationTaskResponse(BaseModel):
    """Response when OSM validation task is queued"""
    
    task_id: str = Field(
        ...,
        description="Celery task ID for tracking"
    )
    
    file_id: UUID = Field(
        ...,
        description="File being validated"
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
    
    addresses_to_validate: Optional[int] = Field(
        default=None,
        description="Number of addresses that will be validated"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "task_id": "xyz789-abc123-def456",
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "status": "queued",
                "message": "OSM validation task queued successfully",
                "estimated_duration_seconds": 180,
                "addresses_to_validate": 50
            }
        }
    )


class OSMValidationStatusResponse(BaseModel):
    """Response for OSM validation status check"""
    
    task_id: str = Field(..., description="Celery task ID")
    file_id: Optional[UUID] = Field(default=None, description="File being validated")
    status: str = Field(..., description="Current status: queued, running, completed, failed, rate_limited")
    
    # Message
    message: Optional[str] = Field(default=None, description="Human-readable status message")
    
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
    
    addresses_processed: Optional[int] = Field(
        default=None,
        description="Number of addresses processed so far"
    )
    
    addresses_remaining: Optional[int] = Field(
        default=None,
        description="Number of addresses remaining"
    )
    
    # Execution details
    started_at: Optional[datetime] = Field(
        default=None,
        description="When validation started"
    )
    
    completed_at: Optional[datetime] = Field(
        default=None,
        description="When validation completed"
    )
    
    duration_seconds: Optional[float] = Field(
        default=None,
        description="Total execution time in seconds"
    )
    
    # Results (when completed)
    total_addresses: Optional[int] = Field(
        default=None,
        description="Total addresses in file"
    )
    
    addresses_validated: Optional[int] = Field(
        default=None,
        description="Number of addresses successfully validated"
    )
    
    addresses_enriched: Optional[int] = Field(
        default=None,
        description="Number of addresses enriched with coordinates"
    )
    
    addresses_failed: Optional[int] = Field(
        default=None,
        description="Number of addresses that failed validation"
    )
    
    average_confidence: Optional[float] = Field(
        default=None,
        description="Average confidence score across validated addresses"
    )
    
    # API performance (enhanced)
    api_calls_made: Optional[int] = Field(
        default=None,
        description="Total API calls made to OSM"
    )
    
    cache_hit_rate: Optional[float] = Field(
        default=None,
        description="Cache hit rate (0.0-1.0)"
    )
    
    average_api_time_ms: Optional[int] = Field(
        default=None,
        description="Average API response time in milliseconds"
    )
    
    p95_api_time_ms: Optional[int] = Field(
        default=None,
        description="95th percentile API response time"
    )
    
    # Error details (if failed)
    error_message: Optional[str] = Field(
        default=None,
        description="Error message if validation failed"
    )
    
    error_details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Detailed error information"
    )
    
    # File paths
    enriched_file_path: Optional[str] = Field(
        default=None,
        description="MinIO path to enriched file"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "task_id": "xyz789",
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "status": "completed",
                "progress_percent": 100,
                "started_at": "2026-01-18T10:00:00Z",
                "completed_at": "2026-01-18T10:03:00Z",
                "duration_seconds": 180.2,
                "total_addresses": 50,
                "addresses_validated": 48,
                "addresses_enriched": 45,
                "average_confidence": 0.87,
                "api_calls_made": 50,
                "cache_hit_rate": 0.0,
                "average_api_time_ms": 245,
                "enriched_file_path": "/enriched/file-uuid/data.xlsx"
            }
        }
    )


class OSMValidationDownloadResponse(BaseModel):
    """Response containing download URL for enriched file"""
    
    file_id: UUID = Field(..., description="File ID")
    original_filename: str = Field(..., description="Original filename")
    enriched_filename: str = Field(..., description="Enriched filename")
    
    download_url: str = Field(
        ...,
        description="Presigned URL for downloading enriched file (valid 1 hour)"
    )
    
    file_size_bytes: Optional[int] = Field(
        default=None,
        description="Size of enriched file in bytes"
    )
    
    validation_summary: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Summary of validation results"
    )
    
    expires_at: datetime = Field(
        ...,
        description="When the download URL expires"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "original_filename": "customer_addresses.xlsx",
                "enriched_filename": "customer_addresses_enriched.xlsx",
                "download_url": "https://minio:9000/...",
                "file_size_bytes": 2148576,
                "expires_at": "2026-01-18T11:00:00Z",
                "validation_summary": {
                    "addresses_validated": 48,
                    "average_confidence": 0.87,
                    "coordinates_added": 45
                }
            }
        }
    )


class OSMValidationResultsListResponse(BaseModel):
    """Response listing all OSM validation executions for a file"""
    
    file_id: UUID = Field(..., description="File ID")
    total_executions: int = Field(..., description="Total number of validations")
    
    results: List[Dict[str, Any]] = Field(
        ...,
        description="List of OSM validation execution records"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "total_executions": 2,
                "results": [
                    {
                        "execution_id": "xyz789",
                        "execution_timestamp": "2026-01-18T10:00:00Z",
                        "status": "completed",
                        "addresses_validated": 48,
                        "duration_ms": 180200,
                        "average_confidence": 0.87
                    }
                ]
            }
        }
    )
