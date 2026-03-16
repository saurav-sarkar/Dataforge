"""
DFMiner — Table Access Rule schemas (Pydantic v2).
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TableAccessRuleCreate(BaseModel):
    connection_id: Optional[str] = None
    table_pattern: str = Field(..., max_length=200)
    list_type: str = Field(..., pattern=r"^(allow|block)$")
    reason: Optional[str] = None
    is_active: bool = True
    priority: int = Field(0, ge=0, le=1000)


class TableAccessRuleUpdate(BaseModel):
    connection_id: Optional[str] = None
    table_pattern: Optional[str] = Field(None, max_length=200)
    list_type: Optional[str] = Field(None, pattern=r"^(allow|block)$")
    reason: Optional[str] = None
    is_active: Optional[bool] = None
    priority: Optional[int] = Field(None, ge=0, le=1000)


class TableAccessRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    connection_id: Optional[str] = None
    table_pattern: str
    list_type: str
    reason: Optional[str] = None
    is_active: bool
    priority: int
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class TableAccessRuleListResponse(BaseModel):
    items: list[TableAccessRuleResponse]
    total: int
    skip: int
    limit: int


class TableAccessValidationResult(BaseModel):
    allowed: bool
    blocked_tables: list[str] = []
    reason: Optional[str] = None
