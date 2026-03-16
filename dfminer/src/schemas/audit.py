"""
DFMiner — Audit Log schemas (Pydantic v2).
"""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class AuditLogItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    action: str
    resource_type: str
    resource_id: Optional[str]
    details: Optional[dict[str, Any]]
    ip_address: Optional[str]
    connection_id: Optional[str]
    status: str
    error_message: Optional[str]
    created_at: datetime


class AuditLogListResponse(BaseModel):
    items: list[AuditLogItem]
    total: int
    skip: int
    limit: int


class AuditLogStats(BaseModel):
    """Summary statistics for the audit dashboard."""
    total_actions: int
    total_queries: int
    total_connections: int
    total_exports: int
    actions_by_type: dict[str, int]
    actions_today: int
