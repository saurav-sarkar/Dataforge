"""
Pydantic schemas for DatasetVersion entity.
Used for request validation and response serialization.

UPDATED: Added 11 load execution tracking fields
- load_method: str (FBDI, REST_API, HDL, etc.)
- load_config: Dict[str, Any]
- load_file_path: str
- load_job_id: str
- load_status: str (PENDING, RUNNING, COMPLETED, FAILED)
- load_started_at: datetime
- load_completed_at: datetime
- load_error_message: str
- load_records_processed: int
- load_records_success: int
- load_records_failed: int
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from src.models.platform_models import VersionStatus


# Base schema with common fields
class DatasetVersionBase(BaseModel):
    """Base DatasetVersion schema with common fields."""
    notes: Optional[str] = Field(None, description="Version notes or description")
    profile_summary: Optional[Dict[str, Any]] = Field(None, description="Profiling summary data")
    
    # NEW: Load method configuration
    load_method: Optional[str] = Field(None, max_length=50, description="Load method (FBDI, REST_API, HDL, etc.)")
    load_config: Optional[Dict[str, Any]] = Field(None, description="Load method-specific configuration")


# Schema for creating a new dataset version
class DatasetVersionCreate(DatasetVersionBase):
    """Schema for creating a new dataset version."""
    dataset_id: str = Field(..., description="Parent dataset ID (required)")
    batch_id: Optional[str] = Field(None, description="Batch ID (optional)")
    file_id: Optional[str] = Field(None, description="File ID (optional)")
    parent_version_id: Optional[str] = Field(None, description="Parent version ID for transformations (optional)")
    transform_set_id: Optional[str] = Field(None, description="Transform set ID (optional)")
    record_count: Optional[int] = Field(default=0, ge=0, description="Number of records")
    column_count: Optional[int] = Field(default=0, ge=0, description="Number of columns")
    status: Optional[VersionStatus] = Field(default=VersionStatus.DRAFT, description="Version status")


# Schema for updating an existing dataset version
class DatasetVersionUpdate(BaseModel):
    """Schema for updating an existing dataset version."""
    notes: Optional[str] = None
    record_count: Optional[int] = Field(None, ge=0)
    column_count: Optional[int] = Field(None, ge=0)
    profile_summary: Optional[Dict[str, Any]] = None
    
    # NEW: Load configuration can be updated
    load_method: Optional[str] = Field(None, max_length=50)
    load_config: Optional[Dict[str, Any]] = None
    
    model_config = ConfigDict(use_enum_values=True)


# Schema for dataset version responses
class DatasetVersionResponse(DatasetVersionBase):
    """Schema for dataset version responses."""
    id: str
    dataset_id: str
    batch_id: Optional[str] = None
    file_id: Optional[str] = None
    parent_version_id: Optional[str] = None
    transform_set_id: Optional[str] = None
    version_number: int
    status: VersionStatus
    locked_at: Optional[datetime] = None
    locked_by: Optional[str] = None
    record_count: int
    column_count: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    
    # NEW: Load execution tracking fields
    load_method: Optional[str] = None
    load_config: Optional[Dict[str, Any]] = None
    load_file_path: Optional[str] = None
    load_job_id: Optional[str] = None
    load_status: Optional[str] = None
    load_started_at: Optional[datetime] = None
    load_completed_at: Optional[datetime] = None
    load_error_message: Optional[str] = None
    load_records_processed: Optional[int] = None
    load_records_success: Optional[int] = None
    load_records_failed: Optional[int] = None
    
    # Computed fields (from relationships)
    dataset_code: Optional[str] = Field(default=None, description="Dataset code")
    dataset_name: Optional[str] = Field(default=None, description="Dataset name")
    batch_name: Optional[str] = Field(default=None, description="Batch name")
    file_name: Optional[str] = Field(default=None, description="Original filename")
    parent_version_number: Optional[int] = Field(default=None, description="Parent version number")
    is_locked: Optional[bool] = Field(default=None, description="Whether version is locked")
    column_schema_count: Optional[int] = Field(default=None, description="Number of column definitions")
    
    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True
    )


# Schema for dataset version list responses
class DatasetVersionListResponse(BaseModel):
    """Schema for paginated dataset version list responses."""
    total: int = Field(..., description="Total number of versions")
    skip: int = Field(..., description="Number of records skipped")
    limit: int = Field(..., description="Number of records returned")
    items: list[DatasetVersionResponse] = Field(..., description="Version items")


# Schema for version summary (lightweight)
class DatasetVersionSummary(BaseModel):
    """Lightweight version summary for listings."""
    id: str
    dataset_id: str
    version_number: int
    status: VersionStatus
    record_count: int
    column_count: int
    created_at: datetime
    
    # NEW: Include load status in summary
    load_method: Optional[str] = None
    load_status: Optional[str] = None
    
    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True
    )


# Schema for version statistics
class DatasetVersionStatistics(BaseModel):
    """Schema for dataset version statistics."""
    version_id: str
    version_number: int
    dataset_code: str
    dataset_name: str
    status: VersionStatus
    record_count: int
    column_count: int
    column_schema_count: int = Field(default=0, description="Number of column definitions")
    has_parent: bool = Field(default=False, description="Whether this version has a parent")
    is_locked: bool = Field(default=False, description="Whether version is locked")
    locked_at: Optional[datetime] = None
    locked_by: Optional[str] = None
    
    # NEW: Include load statistics
    load_method: Optional[str] = None
    load_status: Optional[str] = None
    load_records_processed: Optional[int] = None
    load_records_success: Optional[int] = None
    load_records_failed: Optional[int] = None


# Schema for locking a version
class VersionLockRequest(BaseModel):
    """Schema for locking a version."""
    notes: Optional[str] = Field(None, description="Notes about why version is being locked")


# Schema for status update
class VersionStatusUpdate(BaseModel):
    """Schema for updating version status."""
    status: VersionStatus = Field(..., description="New version status")
    notes: Optional[str] = Field(None, description="Notes about status change")
