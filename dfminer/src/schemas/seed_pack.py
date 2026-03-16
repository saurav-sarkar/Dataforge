"""
DFMiner -- Seed Pack Pydantic schemas.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ─── Request ────────────────────────────────────────────────────────────────

class SeedPackCreate(BaseModel):
    connector_type: str = Field(..., max_length=50)
    erp_system_id: Optional[str] = None
    source_object_name: str = Field(..., min_length=1, max_length=500)
    source_object_type: str = Field("TABLE", max_length=50)
    source_module: Optional[str] = Field(None, max_length=100)
    entity_type_id: Optional[str] = None
    entity_code: str = Field(..., min_length=1, max_length=100)
    default_query: Optional[str] = None
    default_columns: Optional[dict[str, Any]] = None
    column_mappings: Optional[dict[str, Any]] = None
    default_filters: Optional[dict[str, Any]] = None
    expected_row_range: Optional[str] = Field(None, max_length=50)
    display_name: str = Field(..., min_length=1, max_length=200)
    category: Optional[str] = Field(None, max_length=100)
    domain: Optional[str] = Field(None, max_length=100)
    priority: int = Field(100, ge=1, le=9999)


class SeedPackUpdate(BaseModel):
    source_object_name: Optional[str] = Field(None, min_length=1, max_length=500)
    source_object_type: Optional[str] = Field(None, max_length=50)
    source_module: Optional[str] = None
    entity_type_id: Optional[str] = None
    entity_code: Optional[str] = Field(None, min_length=1, max_length=100)
    default_query: Optional[str] = None
    default_columns: Optional[dict[str, Any]] = None
    column_mappings: Optional[dict[str, Any]] = None
    default_filters: Optional[dict[str, Any]] = None
    expected_row_range: Optional[str] = None
    display_name: Optional[str] = Field(None, min_length=1, max_length=200)
    category: Optional[str] = None
    domain: Optional[str] = None
    priority: Optional[int] = Field(None, ge=1, le=9999)


# ─── Response ───────────────────────────────────────────────────────────────

class SeedPackResponse(BaseModel):
    id: str
    connector_type: str
    erp_system_id: Optional[str] = None
    source_object_name: str
    source_object_type: str
    source_module: Optional[str] = None
    entity_type_id: Optional[str] = None
    entity_code: str
    default_query: Optional[str] = None
    default_columns: Optional[dict[str, Any]] = None
    column_mappings: Optional[dict[str, Any]] = None
    default_filters: Optional[dict[str, Any]] = None
    expected_row_range: Optional[str] = None
    display_name: str
    category: Optional[str] = None
    domain: Optional[str] = None
    priority: int
    is_system: bool
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SeedPackListResponse(BaseModel):
    items: list[SeedPackResponse]
    total: int
    skip: int
    limit: int
