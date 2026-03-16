"""
DFSecure — Role Assignment Schemas
"""
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class RoleAssignRequest(BaseModel):
    connection_id: str
    fusion_user_id: str
    role_code: str
    justification: str | None = None
    # v2 — Time-Bound Role Assignments
    expires_at: datetime | None = None
    expiry_action: str | None = Field(None, description="REMOVE or NOTIFY_ONLY")


class BulkRoleAssignRequest(BaseModel):
    connection_id: str
    assignments: list[dict] = Field(..., description="List of {fusion_user_id, role_code}")
    justification: str | None = None
    expires_at: datetime | None = None
    expiry_action: str | None = None


class ProvisionForEntityRequest(BaseModel):
    connection_id: str
    fusion_user_id: str
    entity_code: str
    justification: str | None = None
    expires_at: datetime | None = None
    expiry_action: str | None = None


class RoleAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    connection_id: str
    fusion_user_id: str
    role_id: str | None = None
    role_code: str
    assignment_status: str
    assigned_by: str | None = None
    assigned_at: datetime | None = None
    removed_at: datetime | None = None
    oracle_assignment_id: int | None = None
    error_message: str | None = None
    # v2 — Time-Bound
    expires_at: datetime | None = None
    expiry_action: str | None = None
    expiry_notified_at: datetime | None = None
    expired_by_system: bool = False
    # v2 Phase 2 — Dormant Detection
    is_dormant: bool = False
    dormant_since: date | None = None
    created_at: datetime
    updated_at: datetime


class RoleAssignmentListResponse(BaseModel):
    items: list[RoleAssignmentResponse]
    total: int


class ProvisionForEntityResponse(BaseModel):
    entity_code: str
    fusion_user_id: str
    roles_requested: int
    approval_request_ids: list[str]
    message: str


class CopyRolesRequest(BaseModel):
    connection_id: str
    source_fusion_user_id: str
    target_fusion_user_id: str
    justification: str | None = None
    expires_at: datetime | None = None
    expiry_action: str | None = None


class CopyRolesResponse(BaseModel):
    source_user_id: str
    target_user_id: str
    roles_copied: int
    results: list[dict]


# ── Dormant Role Detection (Phase 2 Break 2) ──

class DormantAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    connection_id: str
    fusion_user_id: str
    role_code: str
    assignment_status: str
    assigned_at: datetime | None = None
    assigned_by: str | None = None
    is_dormant: bool = True
    dormant_since: date | None = None
    expires_at: datetime | None = None


class DormantAssignmentListResponse(BaseModel):
    items: list[DormantAssignmentResponse]
    total: int


class DormantBulkRemoveRequest(BaseModel):
    assignment_ids: list[str] = Field(..., min_length=1, description="IDs of dormant assignments to remove")


class DormantBulkRemoveResponse(BaseModel):
    submitted: int
    skipped: int
    errors: list[dict]


class DormantCountResponse(BaseModel):
    count: int
