"""
DFSecure — ESS Job Schemas
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ESSJobSubmitRequest(BaseModel):
    connection_id: str
    job_type: str = Field(..., description="IMPORT_ROLES, SYNC_ROLES, SEND_LDAP, RETRIEVE_LDAP, AUTOPROVISION, SECURITY_DIAGNOSTICS, IMPORT_USER_ROLE_SECURITY")
    parameters: dict | None = None


class ESSJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    connection_id: str
    job_type: str
    job_definition_name: str
    ess_request_id: int | None = None
    status: str
    submitted_by: str | None = None
    submitted_at: datetime | None = None
    completed_at: datetime | None = None
    result_message: str | None = None
    created_at: datetime
    updated_at: datetime


class ESSJobListResponse(BaseModel):
    items: list[ESSJobResponse]
    total: int


class ESSJobTemplateResponse(BaseModel):
    job_type: str
    job_definition_name: str
    description: str
    category: str


class ESSJobTemplatesResponse(BaseModel):
    items: list[ESSJobTemplateResponse]
