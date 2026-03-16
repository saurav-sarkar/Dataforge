"""
DFSecure — Access Review Schemas
"""
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class AccessReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    connection_id: str
    name: str
    status: str
    review_type: str
    target_modules: list[str] | None = None
    target_user_ids: list[str] | None = None
    due_date: str | None = None
    total_items: int
    items_certified: int
    items_revoked: int
    items_pending: int
    completed_at: datetime | None = None
    created_by: str
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class AccessReviewListResponse(BaseModel):
    items: list[AccessReviewResponse]
    total: int


class AccessReviewCreateRequest(BaseModel):
    connection_id: str
    name: str
    review_type: str = "FULL"
    target_modules: list[str] | None = None
    target_user_ids: list[str] | None = None
    due_date: str | None = None
    notes: str | None = None


class ImportSignoffResponse(BaseModel):
    review_id: str
    certified: int
    revoked: int
    errors: list[dict] = []
    status: str
