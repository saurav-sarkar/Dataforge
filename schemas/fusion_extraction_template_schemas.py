"""
Pydantic schemas for Fusion Extraction Templates.

Phase 6 of Reference Data Framework — BIP SQL templates for extracting
Oracle Fusion data into ref_fusion_* tables.
"""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class FusionExtractionTemplateResponse(BaseModel):
    """Full template detail."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    object_name: str
    object_category: str
    display_name: str
    description: Optional[str] = None
    bip_sql_template: str
    source_tables: Optional[list[str]] = None
    column_mapping: dict[str, str]
    natural_keys: list[str]
    target_table: str
    target_model: str
    conflict_columns: list[str]
    display_order: int
    is_active: bool
    bip_service: str
    estimated_rows: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class FusionExtractionTemplateListItem(BaseModel):
    """Compact template for list views."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    object_name: str
    object_category: str
    display_name: str
    target_table: str
    bip_service: str
    estimated_rows: Optional[str] = None
    is_active: bool
    display_order: int
    bip_sql_template: Optional[str] = None


class FusionExtractionTemplateListResponse(BaseModel):
    """Paginated list grouped by category."""

    items: list[FusionExtractionTemplateListItem]
    total: int


class FusionExtractionTemplateUpdate(BaseModel):
    """Update a template. All fields optional."""

    bip_sql_template: Optional[str] = None
    column_mapping: Optional[dict[str, str]] = None
    natural_keys: Optional[list[str]] = None
    conflict_columns: Optional[list[str]] = None
    source_tables: Optional[list[str]] = None
    description: Optional[str] = None
    display_name: Optional[str] = None
    is_active: Optional[bool] = None
    bip_service: Optional[str] = None
    estimated_rows: Optional[str] = None
    display_order: Optional[int] = None


class FusionExtractionTemplateValidateRequest(BaseModel):
    """Request to validate a template's SQL against a DFMiner connection."""

    dfminer_connection_id: str = Field(
        ..., description="DFMiner connection UUID to validate against"
    )


class FusionExtractionTemplateValidateResponse(BaseModel):
    """Validation result."""

    template_id: str
    object_name: str
    is_valid: bool
    source_tables_found: list[str] = Field(default_factory=list)
    source_tables_missing: list[str] = Field(default_factory=list)
    column_mapping_valid: bool = True
    unmapped_columns: list[str] = Field(
        default_factory=list,
        description="BIP columns in mapping that don't exist in source",
    )
    message: str = ""
