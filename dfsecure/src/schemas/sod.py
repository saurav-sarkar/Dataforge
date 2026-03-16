"""
DFSecure — Segregation of Duties Schemas
"""
from pydantic import BaseModel, ConfigDict


class SoDRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str | None = None
    role_code_a: str
    role_code_b: str
    severity: str
    category: str | None = None
    is_seeded: bool
    is_active: bool


class SoDRuleListResponse(BaseModel):
    items: list[SoDRuleResponse]
    total: int


class SoDRuleCreateRequest(BaseModel):
    name: str
    description: str | None = None
    role_code_a: str
    role_code_b: str
    severity: str = "HIGH"
    category: str | None = None


class SoDRuleUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    role_code_a: str | None = None
    role_code_b: str | None = None
    severity: str | None = None
    category: str | None = None
    is_active: bool | None = None


class SoDViolationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scan_id: str
    fusion_user_id: str
    sod_rule_id: str
    role_code_a: str
    role_code_b: str
    severity: str
    status: str
    acknowledged_by: str | None = None
    mitigation_notes: str | None = None


class SoDViolationListResponse(BaseModel):
    items: list[SoDViolationResponse]
    total: int


class SoDCheckResponse(BaseModel):
    fusion_user_id: str
    violations: list[dict]
    total: int


class SoDSimulateRequest(BaseModel):
    fusion_user_id: str
    proposed_role_codes: list[str]
    connection_id: str | None = None


class SoDSimulateResponse(BaseModel):
    fusion_user_id: str
    existing_roles: list[str]
    proposed_roles: list[str]
    combined_roles: list[str]
    conflicts: list[dict]
    new_conflicts: list[dict]
    would_violate: bool
    total_conflicts: int
    new_conflict_count: int


class SoDSeedResponse(BaseModel):
    created: int
    updated: int
