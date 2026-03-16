"""
Pydantic schemas for Wave-OpCo Assignment entity.
Used for request validation and response serialization.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


# ─── Create Schemas ────────────────────────────────────────────────────────────

class WaveOpCoAssignmentCreate(BaseModel):
    """Schema for assigning an OpCo to a wave."""
    operating_company_id: str = Field(..., description="Operating company ID to assign")
    is_active: Optional[bool] = Field(default=True, description="Whether assignment is active")
    notes: Optional[str] = Field(None, description="Assignment notes")


class WaveOpCoAssignmentBulkCreate(BaseModel):
    """Schema for bulk assigning OpCos to a wave."""
    operating_company_ids: List[str] = Field(
        ..., min_length=1, description="List of operating company IDs to assign"
    )
    notes: Optional[str] = Field(None, description="Assignment notes (applied to all)")


# ─── Update Schema ─────────────────────────────────────────────────────────────

class WaveOpCoAssignmentUpdate(BaseModel):
    """Schema for updating a wave-opco assignment."""
    is_active: Optional[bool] = Field(None, description="Toggle active/inactive")
    notes: Optional[str] = Field(None, description="Updated notes")

    model_config = ConfigDict(use_enum_values=True)


# ─── Response Schemas ──────────────────────────────────────────────────────────

class WaveOpCoAssignmentResponse(BaseModel):
    """Schema for wave-opco assignment responses."""
    id: str
    wave_id: str
    operating_company_id: str
    is_active: bool
    assigned_by: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    # Enriched fields (from relationships)
    opco_code: Optional[str] = Field(None, description="Operating company code")
    opco_name: Optional[str] = Field(None, description="Operating company name")
    country: Optional[str] = Field(None, description="OpCo country")
    region: Optional[str] = Field(None, description="OpCo region")

    model_config = ConfigDict(from_attributes=True)


class WaveOpCoAssignmentListResponse(BaseModel):
    """Schema for paginated wave-opco assignment list."""
    total: int = Field(..., description="Total number of assignments")
    items: List[WaveOpCoAssignmentResponse] = Field(..., description="Assignment items")


class AvailableOpCoResponse(BaseModel):
    """Schema for OpCos available (not yet assigned) to a wave."""
    id: str
    opco_code: str
    opco_name: str
    short_name: Optional[str] = None
    country: Optional[str] = None
    region: Optional[str] = None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
