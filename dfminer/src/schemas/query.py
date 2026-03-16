"""
DFMiner — Query execution schemas (Pydantic v2).
"""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class QueryExecuteRequest(BaseModel):
    connection_id: str
    sql: str = Field(..., min_length=1)
    max_rows: Optional[int] = Field(None, ge=1, le=1000000)
    background: bool = Field(
        False,
        description="If true, execute asynchronously via Celery worker. "
        "Returns immediately with query_id for polling.",
    )


class QueryExecuteResponse(BaseModel):
    query_id: str
    status: str  # pending | running | completed | failed | cancelled
    column_names: Optional[list[str]] = None
    rows: Optional[list[list[Any]]] = None
    row_count: Optional[int] = None
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    truncated: bool = False
    is_background: bool = False
    celery_task_id: Optional[str] = None


class QueryStatusResponse(BaseModel):
    """Lightweight polling response for background queries."""
    query_id: str
    status: str  # pending | running | completed | failed | cancelled
    row_count: Optional[int] = None
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    truncated: bool = False
    is_background: bool = True
    celery_task_id: Optional[str] = None


class QueryHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    connection_id: str
    sql_text: str
    status: str
    row_count: Optional[int]
    duration_ms: Optional[int]
    error_message: Optional[str]
    executed_by: str
    is_background: bool = False
    celery_task_id: Optional[str] = None
    created_at: datetime


class QueryHistoryDetail(QueryHistoryItem):
    column_names: Optional[list[str]] = None
    result_data: Optional[dict[str, Any]] = None


class QueryHistoryListResponse(BaseModel):
    items: list[QueryHistoryItem]
    total: int
    skip: int
    limit: int


class ValidateSQLServerRequest(BaseModel):
    """Request to validate SQL server-side (parse without executing)."""
    connection_id: str
    sql: str = Field(..., min_length=1)


class ValidateSQLServerResponse(BaseModel):
    """Response from server-side SQL validation."""
    valid: bool
    method: str  # explain | parseonly | skipped
    message: Optional[str] = None
    error_type: Optional[str] = None
