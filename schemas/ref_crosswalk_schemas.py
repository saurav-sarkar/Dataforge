"""
Pydantic schemas for Crosswalk Mapping (Platform DB).

Phase 4 of Reference Data Framework:
- CrosswalkSet: CRUD schemas for mapping groups
- CrosswalkRule: CRUD schemas for individual code mappings
"""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


# ============================================================================
# CrosswalkSet schemas
# ============================================================================


class CrosswalkSetCreate(BaseModel):
    """Create a new crosswalk mapping set."""

    project_id: str = Field(..., description="DASM project UUID")
    crosswalk_key: str = Field(..., max_length=200, description="Unique key e.g. LEGACY_DEPT_TO_FUSION_BU")
    display_name: Optional[str] = Field(None, max_length=300)
    source_system: str = Field(..., max_length=100, description="Legacy system name")
    target_system: str = Field("FUSION", max_length=100, description="Target system")
    object_name: str = Field(..., max_length=100, description="What is being mapped")
    source_ref_table: Optional[str] = Field(None, max_length=200)
    target_ref_table: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None


class CrosswalkSetUpdate(BaseModel):
    """Update crosswalk set. All fields optional."""

    display_name: Optional[str] = Field(None, max_length=300)
    source_system: Optional[str] = Field(None, max_length=100)
    target_system: Optional[str] = Field(None, max_length=100)
    object_name: Optional[str] = Field(None, max_length=100)
    source_ref_table: Optional[str] = Field(None, max_length=200)
    target_ref_table: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    status: Optional[str] = Field(None, max_length=20, description="ACTIVE, ARCHIVED")
    is_locked: Optional[bool] = None


class CrosswalkSetResponse(BaseModel):
    """Full crosswalk set response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    crosswalk_key: str
    display_name: Optional[str] = None
    source_system: str
    target_system: str
    object_name: str
    source_ref_table: Optional[str] = None
    target_ref_table: Optional[str] = None
    description: Optional[str] = None
    status: str
    is_locked: bool
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    rule_count: int = Field(0, description="Number of rules in this set")
    approved_count: int = Field(0, description="Number of approved rules")
    pending_count: int = Field(0, description="Number of pending rules")
    unmapped_count: int = Field(0, description="Number of unmapped (NULL target) rules")


class CrosswalkSetListResponse(BaseModel):
    """Paginated list of crosswalk sets."""

    items: list[CrosswalkSetResponse]
    total: int


# ============================================================================
# CrosswalkRule schemas
# ============================================================================


class CrosswalkRuleCreate(BaseModel):
    """Create a new crosswalk rule."""

    source_code: str = Field(..., max_length=500, description="Source system value")
    source_label: Optional[str] = Field(None, max_length=500)
    target_code: Optional[str] = Field(None, max_length=500, description="Fusion target value (NULL = unmapped)")
    target_label: Optional[str] = Field(None, max_length=500)
    confidence_score: Optional[float] = Field(1.0, ge=0, le=1, description="Confidence 0.0-1.0")
    suggested_by: str = Field("USER", description="USER, AI, RULE")
    suggestion_reason: Optional[str] = None
    sort_order: int = Field(0)


class CrosswalkRuleBulkCreate(BaseModel):
    """Bulk create crosswalk rules."""

    rules: list[CrosswalkRuleCreate] = Field(..., min_length=1, max_length=5000)


class CrosswalkRuleUpdate(BaseModel):
    """Update a crosswalk rule. All fields optional."""

    source_label: Optional[str] = Field(None, max_length=500)
    target_code: Optional[str] = Field(None, max_length=500)
    target_label: Optional[str] = Field(None, max_length=500)
    confidence_score: Optional[float] = Field(None, ge=0, le=1)
    suggested_by: Optional[str] = Field(None, max_length=20)
    suggestion_reason: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None


class CrosswalkRuleApprove(BaseModel):
    """Approve or reject a crosswalk rule."""

    approval_status: str = Field(..., description="APPROVED or REJECTED")
    rejection_reason: Optional[str] = Field(None, description="Required if REJECTED")


class CrosswalkRuleBulkApprove(BaseModel):
    """Bulk approve/reject rules."""

    rule_ids: list[str] = Field(..., min_length=1)
    approval_status: str = Field(..., description="APPROVED or REJECTED")
    rejection_reason: Optional[str] = None


class CrosswalkRuleResponse(BaseModel):
    """Full crosswalk rule response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    crosswalk_set_id: str
    source_code: str
    source_label: Optional[str] = None
    target_code: Optional[str] = None
    target_label: Optional[str] = None
    confidence_score: Optional[float] = None
    suggested_by: str
    suggestion_reason: Optional[str] = None
    approval_status: str
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    sort_order: int = 0
    is_active: bool
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None


class CrosswalkRuleListResponse(BaseModel):
    """Paginated list of crosswalk rules."""

    items: list[CrosswalkRuleResponse]
    total: int
    crosswalk_set_id: Optional[str] = None


# ============================================================================
# Stats / summary schemas
# ============================================================================


class CrosswalkSetStats(BaseModel):
    """Statistics for a crosswalk set."""

    crosswalk_set_id: str
    total_rules: int = 0
    mapped_count: int = 0
    unmapped_count: int = 0
    approved_count: int = 0
    pending_count: int = 0
    rejected_count: int = 0
    ai_suggested_count: int = 0
    user_created_count: int = 0
    avg_confidence: Optional[float] = None
    completion_pct: float = Field(0.0, description="Mapped / total * 100")
    approval_pct: float = Field(0.0, description="Approved / total * 100")
