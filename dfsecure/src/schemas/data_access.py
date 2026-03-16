"""
DFSecure — Data Access Schemas
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DataAccessAssignRequest(BaseModel):
    connection_id: str
    fusion_user_id: str
    role_id: str | None = None
    security_context: str
    security_value: str
    security_value_id: int | None = None
    justification: str | None = None


class DataAccessRemoveRequest(BaseModel):
    justification: str | None = None


class DataAccessAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    connection_id: str
    fusion_user_id: str
    role_id: str | None = None
    security_context: str
    security_value: str
    security_value_id: int | None = None
    assignment_status: str
    assigned_by: str | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class DataAccessAssignmentListResponse(BaseModel):
    items: list[DataAccessAssignmentResponse]
    total: int


class SecurityContextResponse(BaseModel):
    context_type: str
    items: list[dict]
    total: int


class DataAccessProvisionRequest(BaseModel):
    connection_id: str
    fusion_user_id: str
    entity_code: str
    security_context: str
    security_value: str
    justification: str | None = None
