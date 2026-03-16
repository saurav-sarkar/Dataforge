"""
DFSecure — Security Scan Schemas
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ScanCreateRequest(BaseModel):
    connection_id: str
    project_id: str | None = None
    scan_type: str = Field("FULL", description="FULL, ENTITY, USER")
    target_entity_codes: list[str] | None = Field(None, description="Filter to specific entities")
    target_user_ids: list[str] | None = Field(None, description="Filter to specific users (DFSecure UUIDs)")


class ScanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    connection_id: str
    project_id: str | None = None
    scan_type: str
    target_entity_codes: list[str] | None = None
    target_user_ids: list[str] | None = None
    status: str
    total_users: int | None = None
    users_compliant: int | None = None
    users_non_compliant: int | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
    created_by: str | None = None
    created_at: datetime
    updated_at: datetime


class ScanListResponse(BaseModel):
    items: list[ScanResponse]
    total: int


class ScanStartResponse(BaseModel):
    scan_id: str
    task_id: str
    message: str


class ScanResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scan_id: str
    fusion_user_id: str
    entity_code: str
    operation_type: str | None = None
    required_role_code: str
    has_role: bool
    has_data_access: bool
    data_access_details: dict | None = None
    compliance_status: str
    recommendation: str | None = None
    created_at: datetime


class ScanResultListResponse(BaseModel):
    items: list[ScanResultResponse]
    total: int


class QuickCheckRequest(BaseModel):
    connection_id: str
    fusion_user_id: str
    entity_code: str


class QuickCheckResponse(BaseModel):
    fusion_user_id: str
    entity_code: str
    entity_name: str
    is_compliant: bool
    missing_roles: list[str]
    has_data_access: bool
    details: list[ScanResultResponse]


class ScanDashboardResponse(BaseModel):
    total_scans: int
    last_scan_at: datetime | None = None
    last_scan_status: str | None = None
    total_users_scanned: int
    users_compliant: int
    users_non_compliant: int
    compliance_rate: float
    top_missing_roles: list[dict]
    entity_compliance: list[dict]
