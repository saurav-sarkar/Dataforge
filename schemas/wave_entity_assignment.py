"""
Pydantic schemas for Wave-Entity Assignment entity.
Used for request validation and response serialization.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


# ─── Create Schemas ────────────────────────────────────────────────────────────

class WaveEntityAssignmentCreate(BaseModel):
    """Schema for assigning an entity type to a wave."""
    entity_type_id: str = Field(..., description="Entity type ID to assign")
    operating_company_id: Optional[str] = Field(
        None, description="OpCo ID (NULL = applies to all OpCos in wave)"
    )
    status: Optional[str] = Field(default="active", description="active | inactive | completed")
    priority: Optional[int] = Field(default=0, description="Processing priority within wave")
    scope_notes: Optional[str] = Field(None, description="Wave-specific scope notes")
    target_record_count: Optional[int] = Field(None, description="Expected record count")


class WaveEntityAssignmentBulkCreate(BaseModel):
    """Schema for bulk assigning entity types to a wave."""
    entity_type_ids: List[str] = Field(
        ..., min_length=1, description="List of entity type IDs to assign"
    )
    operating_company_id: Optional[str] = Field(
        None, description="OpCo ID (NULL = applies to all OpCos)"
    )
    scope_notes: Optional[str] = Field(None, description="Scope notes (applied to all)")


# ─── Update Schema ─────────────────────────────────────────────────────────────

class WaveEntityAssignmentUpdate(BaseModel):
    """Schema for updating a wave-entity assignment."""
    status: Optional[str] = Field(None, description="active | inactive | completed")
    priority: Optional[int] = Field(None, description="Processing priority")
    scope_notes: Optional[str] = Field(None, description="Updated scope notes")
    target_record_count: Optional[int] = Field(None, description="Updated target count")

    model_config = ConfigDict(use_enum_values=True)


# ─── Response Schemas ──────────────────────────────────────────────────────────

class WaveEntityAssignmentResponse(BaseModel):
    """Schema for wave-entity assignment responses."""
    id: str
    wave_id: str
    entity_type_id: str
    operating_company_id: Optional[str] = None
    status: str
    priority: Optional[int] = 0
    scope_notes: Optional[str] = None
    target_record_count: Optional[int] = None
    assigned_by: Optional[str] = None
    assigned_at: datetime
    created_at: datetime
    updated_at: datetime

    # Enriched fields (from entity_type relationship)
    entity_code: Optional[str] = Field(None, description="Entity type code")
    entity_name: Optional[str] = Field(None, description="Entity type name")
    domain: Optional[str] = Field(None, description="Entity domain (RECEIVABLES, HCM, etc.)")
    category: Optional[str] = Field(None, description="Entity category")
    level: Optional[int] = Field(None, description="Entity level (0=parent, 1=sub-entity)")
    parent_entity_type_id: Optional[str] = Field(None, description="Parent entity ID if sub-entity")

    # Enriched fields (from entity_type → erp_module)
    erp_module_id: Optional[str] = Field(None, description="ERP module ID")
    erp_module_name: Optional[str] = Field(None, description="ERP module name")

    # Enriched fields (from opco relationship)
    opco_code: Optional[str] = Field(None, description="OpCo code (if scoped)")
    opco_name: Optional[str] = Field(None, description="OpCo name (if scoped)")

    model_config = ConfigDict(from_attributes=True)


class WaveEntityAssignmentListResponse(BaseModel):
    """Schema for paginated wave-entity assignment list."""
    total: int = Field(..., description="Total number of assignments")
    items: List[WaveEntityAssignmentResponse] = Field(..., description="Assignment items")


class AvailableEntityTypeResponse(BaseModel):
    """Schema for entity types available (not yet assigned) to a wave."""
    id: str
    entity_code: str
    entity_name: str
    domain: Optional[str] = None
    category: Optional[str] = None
    level: int
    is_standalone: bool
    parent_entity_type_id: Optional[str] = None
    erp_module_id: Optional[str] = None
    description: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class WaveEntityTreeNode(BaseModel):
    """Hierarchical tree node for assigned entity types in a wave."""
    id: str
    entity_code: str
    entity_name: str
    domain: Optional[str] = None
    category: Optional[str] = None
    level: int
    assignment_id: Optional[str] = Field(None, description="Assignment record ID (null for auto-included sub-entities)")
    assignment_status: Optional[str] = Field(None, description="Assignment status")
    priority: Optional[int] = None
    scope_notes: Optional[str] = None
    target_record_count: Optional[int] = None
    children: List["WaveEntityTreeNode"] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class WaveScopeSummary(BaseModel):
    """Full wave scope summary with counts."""
    wave_id: str
    wave_code: Optional[str] = None
    wave_name: Optional[str] = None
    opco_count: int = 0
    entity_count: int = 0
    sub_entity_count: int = 0
    batch_count: int = 0
    file_count: int = 0
    total_record_count: int = 0

    model_config = ConfigDict(from_attributes=True)
