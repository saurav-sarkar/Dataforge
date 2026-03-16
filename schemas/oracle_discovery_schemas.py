"""
Pydantic schemas for Oracle Fusion Endpoint Discovery.

Request/Response models for the discovery workflow:
  Start → Execute (async) → Review → Commit
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ──────────────────────────────────────────────────────────────
# Sub-schemas / Embeddable
# ──────────────────────────────────────────────────────────────

class ThrottleConfig(BaseModel):
    """Rate-limiting configuration for discovery requests."""
    max_requests_per_second: int = Field(default=5, ge=1, le=50)
    max_concurrent_requests: int = Field(default=3, ge=1, le=20)
    timeout_seconds: int = Field(default=120, ge=10, le=600)


# ──────────────────────────────────────────────────────────────
# Requests
# ──────────────────────────────────────────────────────────────

class StartDiscoveryRequest(BaseModel):
    """Start a new discovery run."""
    project_id: UUID = Field(..., description="Project scope")
    oracle_config_id: Optional[UUID] = Field(None, description="Oracle API config to use for auth")
    erp_system_id: Optional[UUID] = Field(None, description="Target ERP system (defaults to Oracle Fusion)")
    discovery_type: str = Field(default="rest", description="rest, soap, or both")
    pod_base_url: str = Field(..., max_length=500, description="Oracle pod base URL (e.g. https://fa-xxxx.oraclecloud.com)")
    rest_version: Optional[str] = Field(None, max_length=50, description="REST API version e.g. 11.13.18.05")
    auth_type: str = Field(default="BASIC", description="BASIC, OAUTH, or TOKEN")
    username: Optional[str] = Field(None, max_length=200)
    password: Optional[str] = Field(None, max_length=500)
    throttle: ThrottleConfig = Field(default_factory=ThrottleConfig)
    initiated_by: str = Field(default="system", max_length=100)


class DiscoveryPreviewRequest(BaseModel):
    """Dry-run discovery to see what would be found (no DB writes)."""
    project_id: UUID
    pod_base_url: str = Field(..., max_length=500)
    rest_version: Optional[str] = Field(None, max_length=50)
    auth_type: str = Field(default="BASIC")
    username: Optional[str] = None
    password: Optional[str] = None
    discovery_type: str = Field(default="rest")
    throttle: ThrottleConfig = Field(default_factory=ThrottleConfig)


class ReviewResultRequest(BaseModel):
    """Review a single discovery result."""
    review_status: str = Field(..., description="approved, rejected, or deferred")
    review_notes: Optional[str] = Field(None, max_length=2000)
    reviewed_by: str = Field(default="system", max_length=100)
    # Override suggestions
    override_entity_code: Optional[str] = Field(None, max_length=100)
    override_entity_name: Optional[str] = Field(None, max_length=255)
    override_module_code: Optional[str] = Field(None, max_length=50)


class BulkReviewRequest(BaseModel):
    """Bulk-review multiple discovery results."""
    result_ids: List[UUID] = Field(..., min_length=1)
    review_status: str = Field(..., description="approved, rejected, or deferred")
    review_notes: Optional[str] = Field(None, max_length=2000)
    reviewed_by: str = Field(default="system", max_length=100)


class CommitDiscoveryRequest(BaseModel):
    """Commit approved results to the endpoint repository."""
    commit_new: bool = Field(default=True, description="Commit NEW resources")
    commit_updated: bool = Field(default=True, description="Commit UPDATED resources")
    committed_by: str = Field(default="system", max_length=100)


# ──────────────────────────────────────────────────────────────
# Responses
# ──────────────────────────────────────────────────────────────

class DiscoveryRunResponse(BaseModel):
    """Full discovery run detail."""
    id: UUID
    project_id: UUID
    oracle_config_id: Optional[UUID] = None
    erp_system_id: Optional[UUID] = None
    discovery_type: str
    pod_base_url: str
    rest_version: Optional[str] = None
    auth_type: str
    status: str
    status_message: Optional[str] = None
    progress_pct: int
    total_resources_found: int
    new_resources: int
    updated_resources: int
    unchanged_resources: int
    deprecated_resources: int
    errors_count: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    celery_task_id: Optional[str] = None
    initiated_by: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DiscoveryRunListResponse(BaseModel):
    """Paginated list of discovery runs."""
    items: List[DiscoveryRunResponse]
    total: int
    skip: int
    limit: int


class DiscoveryRunSummaryResponse(BaseModel):
    """Summary statistics for a discovery run."""
    run_id: UUID
    status: str
    total_resources_found: int
    new_resources: int
    updated_resources: int
    unchanged_resources: int
    deprecated_resources: int
    errors_count: int
    pending_review: int
    approved: int
    rejected: int
    deferred: int
    committed: int
    progress_pct: int


class DiscoveryResultResponse(BaseModel):
    """Single discovery result."""
    id: UUID
    discovery_run_id: UUID
    resource_name: str
    resource_url: Optional[str] = None
    protocol: str
    suggested_entity_code: Optional[str] = None
    suggested_entity_name: Optional[str] = None
    suggested_module_code: Optional[str] = None
    suggested_domain: Optional[str] = None
    classification_confidence: Optional[float] = None
    action: str
    diff_summary: Optional[str] = None
    diff_details: Optional[Dict[str, Any]] = None
    is_breaking_change: bool = False
    discovered_schema: Optional[Dict[str, Any]] = None
    discovered_fields: Optional[List[Dict[str, Any]]] = None
    discovered_child_resources: Optional[List[Dict[str, Any]]] = None
    matched_endpoint_id: Optional[UUID] = None
    matched_entity_type_id: Optional[UUID] = None
    review_status: str
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    review_notes: Optional[str] = None
    committed: bool = False
    committed_at: Optional[datetime] = None
    committed_endpoint_id: Optional[UUID] = None
    committed_entity_type_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DiscoveryResultListResponse(BaseModel):
    """Paginated list of discovery results."""
    items: List[DiscoveryResultResponse]
    total: int
    skip: int
    limit: int


class DiscoveryPreviewResponse(BaseModel):
    """Preview / dry-run response."""
    resources_found: int
    resources: List[Dict[str, Any]]
    errors: List[str]


class DiffDetailResponse(BaseModel):
    """Diff report for a discovery run."""
    run_id: UUID
    total_diffs: int
    new_resources: List[Dict[str, Any]]
    updated_resources: List[Dict[str, Any]]
    deprecated_resources: List[Dict[str, Any]]
    breaking_changes: List[Dict[str, Any]]


class CommitResponse(BaseModel):
    """Result of committing discovery results."""
    run_id: UUID
    endpoints_created: int
    endpoints_updated: int
    entity_types_created: int
    schemas_created: int
    errors: List[str]
