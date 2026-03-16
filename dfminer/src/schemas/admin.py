"""
DFMiner — Admin Dashboard schemas (Pydantic v2).
"""
from typing import Any

from pydantic import BaseModel


class QueryAnalytics(BaseModel):
    total_queries: int = 0
    completed: int = 0
    failed: int = 0
    cancelled: int = 0
    avg_duration_ms: float = 0.0
    p95_duration_ms: float = 0.0
    error_rate: float = 0.0
    top_tables: list[dict[str, Any]] = []
    busiest_users: list[dict[str, Any]] = []
    queries_by_hour: list[dict[str, Any]] = []


class ConnectionHealthItem(BaseModel):
    id: str
    name: str
    environment: str
    is_active: bool
    bip_setup_status: str | None = None
    last_test_status: str | None = None
    last_tested_at: str | None = None


class ConnectionHealthOverview(BaseModel):
    total_connections: int = 0
    active: int = 0
    inactive: int = 0
    bip_available: int = 0
    bip_pending: int = 0
    connections: list[ConnectionHealthItem] = []


class RateLimitStatus(BaseModel):
    limit_per_minute: int = 0
    active_users: list[dict[str, Any]] = []


class AdminDashboardResponse(BaseModel):
    query_analytics: QueryAnalytics
    connection_health: ConnectionHealthOverview
    rate_limit_status: RateLimitStatus
