"""
DFSecure — Fusion User Schemas
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class FusionUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    connection_id: str
    fusion_user_id: int | None = None
    username: str
    display_name: str | None = None
    email: str | None = None
    person_number: str | None = None
    business_unit: str | None = None
    user_category: str | None = None
    account_status: str | None = None
    last_synced_at: datetime | None = None
    created_at: datetime


class FusionUserListResponse(BaseModel):
    items: list[FusionUserResponse]
    total: int


class UserDiscoverRequest(BaseModel):
    connection_id: str
    limit: int | None = None
    username_filter: str | None = None


class UserDiscoverResponse(BaseModel):
    task_id: str
    message: str
