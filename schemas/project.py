"""
Pydantic schemas for Project entity.
Used for request validation and response serialization.

UPDATED: Added project cancellation governance fields and response schemas.
"""

from datetime import date, datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict
from src.models.platform_models import ProjectStatus


# Base schema with common fields
class ProjectBase(BaseModel):
    """Base Project schema with common fields."""
    project_code: str = Field(..., min_length=1, max_length=50, description="Unique project code")
    project_name: str = Field(..., min_length=1, max_length=255, description="Project name")
    client_name: Optional[str] = Field(None, max_length=255, description="Client name")
    description: Optional[str] = Field(None, description="Project description")
    target_system: Optional[str] = Field(None, max_length=100, description="Target ERP system")
    go_live_date: Optional[date] = Field(None, description="Planned go-live date")
    metadata_: Optional[Dict[str, Any]] = Field(default=None, alias="metadata", description="Additional metadata")


# Schema for creating a new project
class ProjectCreate(ProjectBase):
    """Schema for creating a new project."""
    status: Optional[ProjectStatus] = Field(default="draft", description="Project status")
    
    model_config = ConfigDict(use_enum_values=True)


# Schema for updating an existing project
class ProjectUpdate(BaseModel):
    """Schema for updating an existing project."""
    project_name: Optional[str] = Field(None, min_length=1, max_length=255)
    client_name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    target_system: Optional[str] = Field(None, max_length=100)
    go_live_date: Optional[date] = None
    status: Optional[ProjectStatus] = None
    completion_notes: Optional[str] = None
    cancellation_reason: Optional[str] = Field(None, description="Reason for cancellation")
    metadata_: Optional[Dict[str, Any]] = Field(default=None, alias="metadata")
    
    model_config = ConfigDict(use_enum_values=True)


# Schema for project responses
class ProjectResponse(ProjectBase):
    """Schema for project responses."""
    id: str
    status: ProjectStatus
    completion_notes: Optional[str] = None
    completed_at: Optional[datetime] = None
    
    # Cancellation governance fields
    cancelled_at: Optional[datetime] = Field(None, description="When the project was cancelled")
    cancelled_by: Optional[str] = Field(None, description="Who cancelled the project")
    cancellation_reason: Optional[str] = Field(None, description="Reason for cancellation")
    
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    
    # Override metadata_ to use the column name directly
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None, 
        validation_alias="metadata_",
        serialization_alias="metadata"
    )
    
    # Statistics (computed fields)
    wave_count: Optional[int] = Field(default=0, description="Number of waves")
    dataset_count: Optional[int] = Field(default=0, description="Number of datasets")

    # Multi-target-system (populated from junction table)
    erp_systems: List["ProjectERPSystemResponse"] = Field(
        default_factory=list, description="Assigned ERP systems"
    )

    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True,
        populate_by_name=True
    )


# Schema for project list responses
class ProjectListResponse(BaseModel):
    """Schema for paginated project list responses."""
    total: int = Field(..., description="Total number of projects")
    skip: int = Field(..., description="Number of records skipped")
    limit: int = Field(..., description="Number of records returned")
    items: list[ProjectResponse] = Field(..., description="Project items")


# Schema for project summary (lightweight)
class ProjectSummary(BaseModel):
    """Lightweight project summary for listings."""
    id: str
    project_code: str
    project_name: str
    client_name: Optional[str] = None
    status: ProjectStatus
    go_live_date: Optional[date] = None
    created_at: datetime
    
    model_config = ConfigDict(
        from_attributes=True,
        use_enum_values=True
    )


# ============================================================================
# Project Cancellation Governance Schemas (NEW)
# ============================================================================

class ProjectCancelRequest(BaseModel):
    """Request to cancel a project."""
    reason: str = Field(..., min_length=1, max_length=2000, description="Reason for cancellation")
    cancelled_by: str = Field(..., min_length=1, max_length=100, description="User cancelling the project")


class ProjectCancelResponse(BaseModel):
    """Response after cancelling a project."""
    project_id: str
    project_name: str
    project_code: str
    cancelled_at: datetime
    cancelled_by: str
    cancellation_reason: str
    decision_id: Optional[str] = Field(None, description="Auto-created deletion decision ID")
    notification_sent: bool = Field(default=False, description="Whether notification was created")
    delete_eligible_at: Optional[datetime] = Field(None, description="When deletion becomes eligible (cancelled_at + 24h)")
    message: str = Field(default="Project cancelled successfully. A deletion decision has been created for Super User approval.")


class ProjectDeleteCheckResponse(BaseModel):
    """Response for checking if a cancelled project can be deleted."""
    project_id: str
    can_delete: bool = Field(description="Whether the project can be deleted now")
    cancelled_at: Optional[datetime] = None
    delete_eligible_at: Optional[datetime] = Field(None, description="When deletion becomes eligible")
    time_remaining_seconds: Optional[int] = Field(None, description="Seconds until deletion is eligible (null if eligible)")
    decision_status: Optional[str] = Field(None, description="Status of the associated deletion decision")
    decision_id: Optional[str] = Field(None, description="ID of the associated deletion decision")
    reasons: list[str] = Field(default_factory=list, description="Reasons why deletion is blocked")


# ============================================================================
# Project ERP System (multi-target-system junction)
# ============================================================================

class ProjectERPSystemCreate(BaseModel):
    """Request to assign an ERP system to a project."""
    erp_system_id: str = Field(..., description="ERP system ID")
    is_primary: bool = Field(default=False, description="Whether this is the primary ERP system")
    notes: Optional[str] = Field(None, description="Notes about this assignment")


class ProjectERPSystemResponse(BaseModel):
    """Response for a project-ERP system assignment."""
    id: str
    project_id: str
    erp_system_id: str
    is_primary: bool
    notes: Optional[str] = None
    created_at: datetime
    created_by: Optional[str] = None
    # Denormalized from ERP system
    system_code: Optional[str] = None
    system_name: Optional[str] = None
    vendor: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
