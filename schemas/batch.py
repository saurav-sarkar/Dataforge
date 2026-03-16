"""
Pydantic schemas for Batch entity.
Used for request validation and response serialization.

ENHANCED: Now includes entity_type_id for Entity Hierarchy Refactoring.
"""

from datetime import datetime, date
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from src.models.platform_models import BatchStatus


# Base schema with common fields
class BatchBase(BaseModel):
    """Base Batch schema with common fields."""
    batch_name: str = Field(..., min_length=1, max_length=255, description="Batch name")
    source_system: Optional[str] = Field(None, max_length=100, description="Source system")
    extract_date: Optional[date] = Field(None, description="Data extraction date")
    received_date: Optional[date] = Field(None, description="Date batch was received")
    uploader_user_id: Optional[str] = Field(None, description="User who uploaded the batch")
    notes: Optional[str] = Field(None, description="Batch notes")
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata",
        description="Additional metadata"
    )


# Schema for creating a new batch
class BatchCreate(BatchBase):
    """Schema for creating a new batch."""
    project_id: str = Field(..., description="Parent project ID (required)")
    wave_id: Optional[str] = Field(None, description="Wave ID (optional)")
    operating_company_id: Optional[str] = Field(None, description="Operating company ID (optional)")
    entity_type_id: Optional[str] = Field(None, description="Entity type ID (optional)")
    status: Optional[BatchStatus] = Field(default=BatchStatus.UPLOADED, description="Batch status")


# Schema for updating an existing batch
class BatchUpdate(BaseModel):
    """Schema for updating an existing batch."""
    batch_name: Optional[str] = Field(None, min_length=1, max_length=255)
    source_system: Optional[str] = Field(None, max_length=100)
    extract_date: Optional[date] = None
    received_date: Optional[date] = None
    wave_id: Optional[str] = None
    operating_company_id: Optional[str] = None
    entity_type_id: Optional[str] = Field(None, description="Entity type ID")
    uploader_user_id: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[BatchStatus] = None
    file_count: Optional[int] = None
    total_record_count: Optional[int] = None
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata"
    )
    
    model_config = ConfigDict(use_enum_values=True)


# Schema for batch responses
class BatchResponse(BatchBase):
    """Schema for batch responses."""
    id: str
    project_id: str
    wave_id: Optional[str] = None
    operating_company_id: Optional[str] = None
    entity_type_id: Optional[str] = None
    status: BatchStatus
    file_count: int
    total_record_count: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    
    # Computed fields (from relationships)
    project_name: Optional[str] = Field(default=None, description="Project name")
    wave_name: Optional[str] = Field(default=None, description="Wave name")
    opco_name: Optional[str] = Field(default=None, description="Operating company name")
    entity_type_name: Optional[str] = Field(default=None, description="Entity type name")
    entity_type_code: Optional[str] = Field(default=None, description="Entity type code")
    
    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True,
        populate_by_name=True
    )


# Schema for batch list responses
class BatchListResponse(BaseModel):
    """Schema for paginated batch list responses."""
    total: int = Field(..., description="Total number of batches")
    skip: int = Field(..., description="Number of records skipped")
    limit: int = Field(..., description="Number of records returned")
    items: list[BatchResponse] = Field(..., description="Batch items")


# Schema for batch summary (lightweight)
class BatchSummary(BaseModel):
    """Lightweight batch summary for listings."""
    id: str
    batch_name: str
    project_id: str
    wave_id: Optional[str] = None
    operating_company_id: Optional[str] = None
    entity_type_id: Optional[str] = None
    status: BatchStatus
    received_date: Optional[date] = None
    file_count: int
    total_record_count: int
    created_at: datetime
    
    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True
    )


# Schema for batch statistics
class BatchStatistics(BaseModel):
    """Schema for batch statistics."""
    batch_id: str
    file_count: int
    total_record_count: int
    status: BatchStatus
    files_by_status: Dict[str, int] = Field(default_factory=dict, description="File counts by status")
    dataset_count: int = Field(default=0, description="Number of datasets created from this batch")
