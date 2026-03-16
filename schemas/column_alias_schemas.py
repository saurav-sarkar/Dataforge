"""
Pydantic v2 schemas for Column Alias Groups (thesaurus).
"""
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# ── Entry Schemas ──────────────────────────────────────────────

class ColumnAliasEntryBase(BaseModel):
    col_name: str = Field(..., min_length=1, max_length=200)


class ColumnAliasEntryResponse(ColumnAliasEntryBase):
    id: UUID
    group_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ── Group Schemas ──────────────────────────────────────────────

class ColumnAliasGroupCreate(BaseModel):
    group_name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    entries: List[str] = Field(default_factory=list, description="Initial column names to add as entries")


class ColumnAliasGroupUpdate(BaseModel):
    group_name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None


class ColumnAliasGroupResponse(BaseModel):
    id: UUID
    group_name: str
    description: Optional[str] = None
    entries: List[ColumnAliasEntryResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ── Auto-Map Schemas ──────────────────────────────────────────

class AutoMapRequest(BaseModel):
    file_id: str = Field(..., description="File ID to auto-map columns from")
    entity_label: Optional[str] = Field(None, description="Optional entity label to prefix group names")


class AutoMapCreatedGroup(BaseModel):
    group_name: str
    col_name: str


class AutoMapResponse(BaseModel):
    created_count: int
    skipped_count: int
    created_groups: list[AutoMapCreatedGroup]
    skipped_columns: list[str]
