"""
Pydantic schemas for Wave entity.
Used for request validation and response serialization.
"""

from datetime import date, datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

from src.models.platform_models import WaveStatus


# Base schema with common fields
class WaveBase(BaseModel):
    """Base Wave schema with common fields."""
    wave_code: str = Field(..., min_length=1, max_length=50, description="Unique wave code within project")
    wave_name: str = Field(..., min_length=1, max_length=255, description="Wave name")
    wave_number: int = Field(..., description="Wave number (sequence)")
    description: Optional[str] = Field(None, description="Wave description")
    planned_start_date: Optional[date] = Field(None, description="Planned start date")
    planned_end_date: Optional[date] = Field(None, description="Planned end date")
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None, 
        validation_alias="metadata_",
        serialization_alias="metadata",
        description="Additional metadata"
    )


# Schema for creating a new wave
class WaveCreate(WaveBase):
    """Schema for creating a new wave."""
    project_id: str = Field(..., description="Parent project ID")
    status: Optional[WaveStatus] = Field(default=WaveStatus.DRAFT, description="Wave status")
    model_config = ConfigDict(use_enum_values=True)

# Schema for updating an existing wave
class WaveUpdate(BaseModel):
    """Schema for updating an existing wave."""
    wave_name: Optional[str] = Field(None, min_length=1, max_length=255)
    wave_number: Optional[int] = None
    description: Optional[str] = None
    status: Optional[WaveStatus] = None
    planned_start_date: Optional[date] = None
    planned_end_date: Optional[date] = None
    actual_start_date: Optional[date] = None
    actual_end_date: Optional[date] = None
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata"
    )
    
    model_config = ConfigDict(use_enum_values=True)


# Schema for wave responses
class WaveResponse(WaveBase):
    """Schema for wave responses."""
    id: str
    project_id: str
    status: WaveStatus
    actual_start_date: Optional[date] = None
    actual_end_date: Optional[date] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    
    # Statistics (computed fields)
    batch_count: Optional[int] = Field(default=0, description="Number of batches")
    dataset_count: Optional[int] = Field(default=0, description="Number of datasets")
    
    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True,
        populate_by_name=True
    )


# Schema for wave list responses
class WaveListResponse(BaseModel):
    """Schema for paginated wave list responses."""
    total: int = Field(..., description="Total number of waves")
    skip: int = Field(..., description="Number of records skipped")
    limit: int = Field(..., description="Number of records returned")
    items: list[WaveResponse] = Field(..., description="Wave items")


# Schema for wave summary (lightweight)
class WaveSummary(BaseModel):
    """Lightweight wave summary for listings."""
    id: str
    wave_code: str
    wave_name: str
    wave_number: int
    project_id: str
    status: WaveStatus
    planned_start_date: Optional[date] = None
    planned_end_date: Optional[date] = None
    created_at: datetime
    
    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True
    )
