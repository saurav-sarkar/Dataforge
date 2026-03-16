"""
DFSecure — Railguard & Approval Schemas
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ── Railguard Policies ─────────────────────────────

class RailguardPolicyCreate(BaseModel):
    connection_id: str
    operation_type: str = Field(..., description="CREATE_USER, ASSIGN_ROLE, REMOVE_ROLE, ASSIGN_DATA_ACCESS, REMOVE_DATA_ACCESS, BULK_ROLE_PROVISION, SUBMIT_ESS_JOB, UPDATE_USER, SUSPEND_USER")
    policy: str = Field("REQUIRE_APPROVAL", description="AUTO_APPROVE, REQUIRE_APPROVAL, REQUIRE_DUAL_APPROVAL, BLOCKED")
    approver_user_ids: list[str] | None = None
    notify_on_auto_approve: bool = False
    max_auto_approve_count: int | None = None
    is_active: bool = True
    sod_enforcement_mode: str = Field("WARN", description="WARN or BLOCK")


class RailguardPolicyUpdate(BaseModel):
    policy: str | None = None
    approver_user_ids: list[str] | None = None
    notify_on_auto_approve: bool | None = None
    max_auto_approve_count: int | None = None
    is_active: bool | None = None
    sod_enforcement_mode: str | None = None


class RailguardPolicyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    connection_id: str
    operation_type: str
    policy: str
    approver_user_ids: list[str] | None = None
    notify_on_auto_approve: bool
    max_auto_approve_count: int | None = None
    is_active: bool
    sod_enforcement_mode: str = "WARN"
    created_at: datetime
    updated_at: datetime


class RailguardPolicyListResponse(BaseModel):
    items: list[RailguardPolicyResponse]
    total: int


class RailguardDefaultPolicy(BaseModel):
    operation_type: str
    default_policy: str
    risk_level: str
    description: str


class RailguardDefaultsResponse(BaseModel):
    items: list[RailguardDefaultPolicy]


# ── Approval Requests ──────────────────────────────

class ApprovalSubmitRequest(BaseModel):
    connection_id: str
    request_type: str
    target_fusion_user_id: str | None = None
    target_summary: str | None = None
    operation_payload: dict | None = None
    oracle_rest_endpoint: str | None = None
    oracle_rest_method: str | None = None
    justification: str | None = None


class ApprovalRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    connection_id: str
    policy_id: str | None = None
    request_type: str
    risk_level: str
    status: str
    requester_id: str
    target_fusion_user_id: str | None = None
    target_summary: str | None = None
    operation_payload: dict | None = None
    oracle_rest_endpoint: str | None = None
    oracle_rest_method: str | None = None
    justification: str | None = None
    approver_user_ids: list[str] | None = None
    approved_by: str | None = None
    approved_at: datetime | None = None
    second_approver_id: str | None = None
    second_approved_at: datetime | None = None
    rejected_by: str | None = None
    rejected_at: datetime | None = None
    rejection_reason: str | None = None
    execution_started_at: datetime | None = None
    execution_completed_at: datetime | None = None
    execution_result: dict | None = None
    execution_error: str | None = None
    expires_at: datetime | None = None
    # v2 — Multi-Stage Approval
    current_stage: int = 1
    total_stages: int = 1
    # v2 — SoD Pre-Check
    sod_conflicts: dict | None = None
    sod_override_justification: str | None = None
    created_at: datetime
    updated_at: datetime


class ApprovalRequestListResponse(BaseModel):
    items: list[ApprovalRequestResponse]
    total: int


class ApprovalActionRequest(BaseModel):
    comment: str | None = None


class ApprovalRejectRequest(BaseModel):
    reason: str
    comment: str | None = None


class ApprovalCommentCreate(BaseModel):
    comment: str


class ApprovalCommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    request_id: str
    user_id: str
    comment: str
    action: str
    created_at: datetime


class ApprovalCommentListResponse(BaseModel):
    items: list[ApprovalCommentResponse]


class ApprovalDashboardResponse(BaseModel):
    pending_count: int
    approved_today: int
    rejected_today: int
    my_pending_approvals: int
    my_pending_requests: int
    recent_requests: list[ApprovalRequestResponse]


# ── Approval Stages ──────────────────────────────

class ApprovalStageCreate(BaseModel):
    stage_order: int
    stage_name: str
    approver_user_ids: list[str]
    approval_mode: str = Field("ANY_ONE", description="ANY_ONE or ALL")
    auto_approve_after_hours: int | None = None


class ApprovalStageUpdate(BaseModel):
    stage_name: str | None = None
    approver_user_ids: list[str] | None = None
    approval_mode: str | None = None
    auto_approve_after_hours: int | None = None


class ApprovalStageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    policy_id: str
    stage_order: int
    stage_name: str
    approver_user_ids: list[str]
    approval_mode: str
    auto_approve_after_hours: int | None = None
    created_at: datetime
    updated_at: datetime | None = None


class ApprovalStageListResponse(BaseModel):
    items: list[ApprovalStageResponse]
    total: int


class ApprovalStageReorderRequest(BaseModel):
    stage_ids: list[str] = Field(..., description="Ordered list of stage IDs")


# ── Stage Decisions ──────────────────────────────

class ApprovalStageDecisionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    request_id: str
    stage_id: str | None = None
    stage_order: int
    stage_name: str
    decision: str
    decided_by: str | None = None
    decided_at: datetime
    comment: str | None = None
    created_at: datetime


class ApprovalStageDecisionListResponse(BaseModel):
    items: list[ApprovalStageDecisionResponse]
