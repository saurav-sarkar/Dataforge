"""
DFMiner — Saved Query schemas (Pydantic v2).
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class SavedQueryCreate(BaseModel):
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    sql_text: str = Field(..., min_length=1)
    connection_id: Optional[str] = None
    folder: str = Field("General", max_length=100)
    is_shared: bool = False


class SavedQueryUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    sql_text: Optional[str] = None
    connection_id: Optional[str] = None
    folder: Optional[str] = Field(None, max_length=100)
    sort_order: Optional[int] = None
    is_shared: Optional[bool] = None


class SavedQueryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: Optional[str]
    sql_text: str
    user_id: str
    connection_id: Optional[str]
    folder: Optional[str]
    sort_order: int
    is_shared: bool = False
    created_at: datetime
    updated_at: datetime
