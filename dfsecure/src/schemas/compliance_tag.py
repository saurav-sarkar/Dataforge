"""
DFSecure — Compliance Tag Schemas
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ComplianceTagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    framework: str
    control_id: str
    control_name: str
    description: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None
    is_active: bool
    created_by: str | None = None
    created_at: datetime
    updated_at: datetime


class ComplianceTagListResponse(BaseModel):
    items: list[ComplianceTagResponse]
    total: int


class ComplianceTagCreateRequest(BaseModel):
    framework: str = Field(..., max_length=50, description="SOX, ITGC, GDPR, HIPAA, ISO27001, CUSTOM")
    control_id: str = Field(..., max_length=100, description="e.g. SOX-AC-01")
    control_name: str = Field(..., max_length=300)
    description: str | None = None
    resource_type: str | None = Field(None, max_length=50, description="sod_rule, role_catalog, mitigating_control, access_review, entity_role_requirement")
    resource_id: str | None = None


class ComplianceTagUpdateRequest(BaseModel):
    framework: str | None = None
    control_id: str | None = None
    control_name: str | None = None
    description: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None
    is_active: bool | None = None


class ComplianceTagBulkRequest(BaseModel):
    resource_type: str
    resource_id: str
    tag_ids: list[str]


class ComplianceTagSeedResponse(BaseModel):
    created: int
    skipped: int
