"""
DFSecure — Entity-Role Requirement Schemas
"""
from pydantic import BaseModel, ConfigDict


class RequirementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    entity_code: str
    entity_name: str
    module: str
    operation_type: str
    operation_name: str
    fbdi_template: str | None = None
    ess_job_definition: str | None = None
    rest_endpoint: str | None = None
    role_code: str
    role_requirement: str
    data_access_needed: str
    notes: str | None = None
    display_order: int
    is_active: bool


class RequirementListResponse(BaseModel):
    items: list[RequirementResponse]
    total: int


class RequirementSummary(BaseModel):
    entity_code: str
    entity_name: str
    module: str
    role_count: int
    operations: list[str]


class RequirementSummaryResponse(BaseModel):
    items: list[RequirementSummary]
    total: int


class ModuleSummary(BaseModel):
    module: str
    entity_count: int
    role_count: int


class ModuleSummaryResponse(BaseModel):
    items: list[ModuleSummary]


class RequirementCreateRequest(BaseModel):
    entity_code: str
    entity_name: str
    module: str
    operation_type: str
    operation_name: str
    fbdi_template: str | None = None
    ess_job_definition: str | None = None
    rest_endpoint: str | None = None
    role_code: str
    role_requirement: str = "REQUIRED"
    data_access_needed: str = "NONE"
    notes: str | None = None
    display_order: int = 0


class RequirementUpdateRequest(BaseModel):
    entity_code: str | None = None
    entity_name: str | None = None
    module: str | None = None
    operation_type: str | None = None
    operation_name: str | None = None
    fbdi_template: str | None = None
    ess_job_definition: str | None = None
    rest_endpoint: str | None = None
    role_code: str | None = None
    role_requirement: str | None = None
    data_access_needed: str | None = None
    notes: str | None = None
    display_order: int | None = None
    is_active: bool | None = None


class RequirementSeedResponse(BaseModel):
    roles_created: int
    roles_updated: int
    requirements_created: int
    requirements_updated: int
