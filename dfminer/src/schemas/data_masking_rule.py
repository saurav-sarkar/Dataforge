"""
DFMiner — Data Masking Rule schemas (Pydantic v2).
"""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class DataMaskingRuleCreate(BaseModel):
    connection_id: Optional[str] = None
    table_pattern: str = Field(..., max_length=200)
    column_pattern: str = Field(..., max_length=200)
    masking_type: str = Field(..., pattern=r"^(full|partial|hash|null|redact)$")
    masking_config: Optional[dict[str, Any]] = None
    reason: Optional[str] = None
    is_active: bool = True
    priority: int = Field(0, ge=0, le=1000)


class DataMaskingRuleUpdate(BaseModel):
    connection_id: Optional[str] = None
    table_pattern: Optional[str] = Field(None, max_length=200)
    column_pattern: Optional[str] = Field(None, max_length=200)
    masking_type: Optional[str] = Field(None, pattern=r"^(full|partial|hash|null|redact)$")
    masking_config: Optional[dict[str, Any]] = None
    reason: Optional[str] = None
    is_active: Optional[bool] = None
    priority: Optional[int] = Field(None, ge=0, le=1000)


class DataMaskingRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    connection_id: Optional[str] = None
    table_pattern: str
    column_pattern: str
    masking_type: str
    masking_config: Optional[dict[str, Any]] = None
    reason: Optional[str] = None
    is_active: bool
    priority: int
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class DataMaskingRuleListResponse(BaseModel):
    items: list[DataMaskingRuleResponse]
    total: int
    skip: int
    limit: int
