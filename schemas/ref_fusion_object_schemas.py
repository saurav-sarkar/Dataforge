"""
Pydantic schemas for Fusion Enterprise Structure & Reference Object tables.

Phase 3 of Reference Data Framework — Client Data DB.
Minimal response schemas for all 31 models, grouped by section.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ============================================================================
# Base response mixin
# ============================================================================


class _FusionRefResponse(BaseModel):
    """Shared fields for all Fusion reference object responses."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    snapshot_id: str
    created_at: datetime
    updated_at: datetime


# ============================================================================
# 4.1  Enterprise Structure
# ============================================================================


class RefFusionLedgerResponse(_FusionRefResponse):
    ledger_name: str
    ledger_short_name: Optional[str] = None
    ledger_type: Optional[str] = None
    currency_code: Optional[str] = None
    coa_name: Optional[str] = None
    calendar_name: Optional[str] = None
    period_type: Optional[str] = None
    description: Optional[str] = None
    is_enabled: bool


class RefFusionLegalEntityResponse(_FusionRefResponse):
    legal_entity_name: str
    legal_entity_identifier: Optional[str] = None
    country_code: Optional[str] = None
    registration_number: Optional[str] = None
    legal_entity_type: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    description: Optional[str] = None
    is_enabled: bool


class RefFusionBusinessUnitResponse(_FusionRefResponse):
    bu_name: str
    bu_short_name: Optional[str] = None
    bu_type: Optional[str] = None
    legal_entity_id: Optional[str] = None
    manager_name: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    description: Optional[str] = None
    is_enabled: bool


class RefFusionBuLeMapResponse(_FusionRefResponse):
    bu_id: str
    legal_entity_id: str
    effective_start_date: Optional[datetime] = None
    effective_end_date: Optional[datetime] = None
    is_primary: bool


class RefFusionLedgerLeMapResponse(_FusionRefResponse):
    ledger_id: str
    legal_entity_id: str
    effective_start_date: Optional[datetime] = None
    effective_end_date: Optional[datetime] = None


# ============================================================================
# 4.2  Code Sets & Values
# ============================================================================


class RefFusionCodeSetResponse(_FusionRefResponse):
    code_set_key: str
    kind: str
    display_name: Optional[str] = None
    module: Optional[str] = None
    description: Optional[str] = None
    is_enabled: bool


class RefFusionCodeValueResponse(_FusionRefResponse):
    code_set_id: str
    code: str
    meaning: Optional[str] = None
    description: Optional[str] = None
    tag: Optional[str] = None
    display_sequence: Optional[int] = None
    effective_start_date: Optional[datetime] = None
    effective_end_date: Optional[datetime] = None
    is_enabled: bool


class RefFusionCodeValueAliasResponse(_FusionRefResponse):
    code_value_id: str
    alias_text: str
    alias_type: str
    source_system: Optional[str] = None


class RefFusionCodeValueAttrResponse(_FusionRefResponse):
    code_value_id: str
    attr_key: str
    attr_value: Optional[str] = None
    attr_type: Optional[str] = None


# ============================================================================
# 4.3  Hierarchies
# ============================================================================


class RefFusionHierarchyResponse(_FusionRefResponse):
    hierarchy_key: str
    kind: str
    hierarchy_name: Optional[str] = None
    version_name: Optional[str] = None
    effective_start_date: Optional[datetime] = None
    effective_end_date: Optional[datetime] = None
    description: Optional[str] = None
    is_enabled: bool


class RefFusionHierarchyNodeResponse(_FusionRefResponse):
    hierarchy_id: str
    node_code: str
    node_name: Optional[str] = None
    node_type: Optional[str] = None
    is_leaf: bool


class RefFusionHierarchyEdgeResponse(_FusionRefResponse):
    hierarchy_id: str
    parent_node_id: str
    child_node_id: str
    depth: int
    sort_order: int


# ============================================================================
# 4.4  Chart of Accounts
# ============================================================================


class RefFusionCoaResponse(_FusionRefResponse):
    coa_name: str
    coa_type: Optional[str] = None
    segment_separator: Optional[str] = None
    num_segments: Optional[int] = None
    description: Optional[str] = None
    is_enabled: bool


class RefFusionCoaSegmentResponse(_FusionRefResponse):
    coa_id: str
    segment_number: int
    segment_name: str
    segment_label: Optional[str] = None
    value_set_key: Optional[str] = None
    max_length: Optional[int] = None
    is_qualifier: bool
    qualifier_type: Optional[str] = None
    description: Optional[str] = None


class RefFusionSegmentValueResponse(_FusionRefResponse):
    segment_id: str
    value: str
    description: Optional[str] = None
    account_type: Optional[str] = None
    effective_start_date: Optional[datetime] = None
    effective_end_date: Optional[datetime] = None
    is_enabled: bool
    is_summary: bool


# ============================================================================
# 4.5  Geography
# ============================================================================


class RefFusionLocationResponse(_FusionRefResponse):
    location_code: str
    location_name: Optional[str] = None
    location_type: Optional[str] = None
    address_line_1: Optional[str] = None
    address_line_2: Optional[str] = None
    city: Optional[str] = None
    state_province: Optional[str] = None
    postal_code: Optional[str] = None
    country_iso2: Optional[str] = None
    region: Optional[str] = None
    timezone: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_enabled: bool


# ============================================================================
# 4.6  Items & Inventory
# ============================================================================


class RefFusionItemOrgResponse(_FusionRefResponse):
    org_code: str
    org_name: Optional[str] = None
    org_type: Optional[str] = None
    is_master_org: bool
    legal_entity_name: Optional[str] = None
    country_code: Optional[str] = None
    is_enabled: bool


class RefFusionUomResponse(_FusionRefResponse):
    uom_code: str
    uom_name: Optional[str] = None
    uom_class: Optional[str] = None
    base_uom_code: Optional[str] = None
    description: Optional[str] = None
    is_enabled: bool


class RefFusionUomConversionResponse(_FusionRefResponse):
    from_uom: str
    to_uom: str
    conversion_factor: float
    uom_class: Optional[str] = None
    conversion_type: Optional[str] = None
    item_number: Optional[str] = None
    is_enabled: bool


class RefFusionCategorySetResponse(_FusionRefResponse):
    category_set_name: str
    control_level: Optional[str] = None
    default_category_code: Optional[str] = None
    functional_area: Optional[str] = None
    description: Optional[str] = None
    is_enabled: bool


class RefFusionCategoryResponse(_FusionRefResponse):
    category_set_id: str
    category_code: str
    category_name: Optional[str] = None
    description: Optional[str] = None
    is_enabled: bool


# ============================================================================
# 4.7  HCM
# ============================================================================


class RefFusionDepartmentResponse(_FusionRefResponse):
    dept_code: str
    dept_name: Optional[str] = None
    business_unit_name: Optional[str] = None
    location_code: Optional[str] = None
    manager_name: Optional[str] = None
    effective_start_date: Optional[datetime] = None
    effective_end_date: Optional[datetime] = None
    is_enabled: bool


class RefFusionJobResponse(_FusionRefResponse):
    job_code: str
    job_name: Optional[str] = None
    job_family: Optional[str] = None
    job_function: Optional[str] = None
    regular_temporary: Optional[str] = None
    full_part_time: Optional[str] = None
    effective_start_date: Optional[datetime] = None
    effective_end_date: Optional[datetime] = None
    is_enabled: bool


class RefFusionGradeResponse(_FusionRefResponse):
    grade_code: str
    grade_name: Optional[str] = None
    grade_type: Optional[str] = None
    set_name: Optional[str] = None
    effective_start_date: Optional[datetime] = None
    effective_end_date: Optional[datetime] = None
    is_enabled: bool


class RefFusionPositionResponse(_FusionRefResponse):
    position_code: str
    position_name: Optional[str] = None
    dept_code: Optional[str] = None
    job_code: Optional[str] = None
    grade_code: Optional[str] = None
    location_code: Optional[str] = None
    business_unit_name: Optional[str] = None
    headcount: Optional[int] = None
    fte: Optional[float] = None
    effective_start_date: Optional[datetime] = None
    effective_end_date: Optional[datetime] = None
    is_enabled: bool


# ============================================================================
# 4.8  Financial
# ============================================================================


class RefFusionPaymentTermResponse(_FusionRefResponse):
    term_name: str
    term_type: Optional[str] = None
    due_days: Optional[int] = None
    discount_percent: Optional[float] = None
    discount_days: Optional[int] = None
    description: Optional[str] = None
    is_enabled: bool


class RefFusionTaxCodeResponse(_FusionRefResponse):
    tax_code: str
    tax_regime_code: Optional[str] = None
    tax_name: Optional[str] = None
    tax_status_code: Optional[str] = None
    tax_jurisdiction: Optional[str] = None
    tax_rate: Optional[float] = None
    tax_type: Optional[str] = None
    country_code: Optional[str] = None
    effective_start_date: Optional[datetime] = None
    effective_end_date: Optional[datetime] = None
    description: Optional[str] = None
    is_enabled: bool


class RefFusionBankResponse(_FusionRefResponse):
    bank_name: str
    bank_number: Optional[str] = None
    bank_code: Optional[str] = None
    country_code: Optional[str] = None
    institution_type: Optional[str] = None
    description: Optional[str] = None
    is_enabled: bool


class RefFusionBankBranchResponse(_FusionRefResponse):
    bank_id: str
    branch_name: str
    branch_number: Optional[str] = None
    swift_code: Optional[str] = None
    ifsc_code: Optional[str] = None
    sort_code: Optional[str] = None
    routing_number: Optional[str] = None
    address_line_1: Optional[str] = None
    city: Optional[str] = None
    country_code: Optional[str] = None
    is_enabled: bool


# ============================================================================
# 4.9  Flexfields
# ============================================================================


class RefFusionFlexfieldResponse(_FusionRefResponse):
    flexfield_code: str
    flexfield_name: Optional[str] = None
    entity_name: Optional[str] = None
    flexfield_type: str
    module: Optional[str] = None
    context_segment_name: Optional[str] = None
    description: Optional[str] = None
    is_enabled: bool


class RefFusionFlexfieldSegmentResponse(_FusionRefResponse):
    flexfield_id: str
    segment_code: str
    segment_name: Optional[str] = None
    segment_number: int
    column_name: Optional[str] = None
    value_set_key: Optional[str] = None
    data_type: Optional[str] = None
    max_length: Optional[int] = None
    is_required: bool
    is_displayed: bool
    context_value: Optional[str] = None
    default_value: Optional[str] = None
    description: Optional[str] = None


# ============================================================================
# Generic paginated list response
# ============================================================================


class FusionRefListResponse(BaseModel):
    """Generic paginated response for any Fusion reference object list."""

    items: list = Field(default_factory=list)
    total: int = 0
    snapshot_id: Optional[str] = None
