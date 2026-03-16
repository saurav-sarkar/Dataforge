"""
DFSecure — Role Profile Schemas
"""
from pydantic import BaseModel, ConfigDict


class RoleProfileItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    profile_id: str
    role_code: str
    role_id: str | None = None
    is_required: bool
    display_order: int


class RoleProfileDataAccessResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    profile_id: str
    security_context: str
    description: str | None = None
    is_required: bool
    display_order: int


class RoleProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str | None = None
    module: str
    is_seeded: bool
    is_active: bool
    created_by: str | None = None
    items: list[RoleProfileItemResponse] = []
    data_access: list[RoleProfileDataAccessResponse] = []


class RoleProfileListResponse(BaseModel):
    items: list[RoleProfileResponse]
    total: int


class RoleProfileItemInput(BaseModel):
    role_code: str
    is_required: bool = True
    display_order: int = 0


class RoleProfileDataAccessInput(BaseModel):
    security_context: str
    description: str | None = None
    is_required: bool = True
    display_order: int = 0


class RoleProfileCreateRequest(BaseModel):
    name: str
    description: str | None = None
    module: str
    items: list[RoleProfileItemInput] = []
    data_access: list[RoleProfileDataAccessInput] = []


class RoleProfileUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    module: str | None = None
    is_active: bool | None = None
    items: list[RoleProfileItemInput] | None = None
    data_access: list[RoleProfileDataAccessInput] | None = None


class ApplyProfileRequest(BaseModel):
    connection_id: str
    fusion_user_id: str
    profile_id: str
    security_values: dict[str, str] | None = None
    justification: str | None = None


class ApplyProfileResponse(BaseModel):
    profile_name: str
    roles_submitted: int
    data_access_submitted: int
    results: list[dict]


class RoleProfileSeedResponse(BaseModel):
    created: int
    updated: int
