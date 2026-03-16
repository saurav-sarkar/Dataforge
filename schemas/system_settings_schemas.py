"""
DataForge AI — System Settings Schemas
Request/response models for the system settings API.
"""

from typing import Optional, List
from pydantic import BaseModel, Field


# ─── Response: single setting ────────────────────────────

class SystemSettingResponse(BaseModel):
    id: str
    category: str
    setting_key: str
    setting_value: Optional[str] = None
    value_type: str = "string"
    display_name: Optional[str] = None
    description: Optional[str] = None
    is_secret: bool = False
    is_readonly: bool = False
    select_options: Optional[str] = None
    display_order: int = 0
    updated_at: Optional[str] = None
    updated_by: Optional[str] = None

    class Config:
        from_attributes = True


# ─── Response: category summary ──────────────────────────

class SettingsCategorySummary(BaseModel):
    category: str
    display_name: str
    icon: str
    setting_count: int


class SettingsCategoryListResponse(BaseModel):
    categories: List[SettingsCategorySummary]


# ─── Response: settings for a category ───────────────────

class CategorySettingsResponse(BaseModel):
    category: str
    display_name: str
    icon: str
    description: str
    settings: List[SystemSettingResponse]


# ─── Request: update a single setting ────────────────────

class SettingUpdate(BaseModel):
    setting_value: Optional[str] = None


# ─── Request: bulk update for a category ─────────────────

class BulkSettingUpdate(BaseModel):
    """Key-value pairs: { "setting_key": "new_value", ... }"""
    settings: dict = Field(default_factory=dict)


class BulkUpdateResponse(BaseModel):
    category: str
    updated_count: int
    settings: List[SystemSettingResponse]
