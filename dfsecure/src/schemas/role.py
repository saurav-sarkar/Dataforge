"""
DFSecure — Role Catalog Schemas
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RoleCatalogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    role_code: str
    role_name: str
    role_type: str | None = None
    module: str | None = None
    description: str | None = None
    is_seeded: bool
    requires_data_access: bool
    oracle_role_id: int | None = None
    created_at: datetime


class RoleCatalogListResponse(BaseModel):
    items: list[RoleCatalogResponse]
    total: int


class RoleDiscoverRequest(BaseModel):
    connection_id: str


class RoleDiscoverResponse(BaseModel):
    task_id: str
    message: str


class RoleSeedResponse(BaseModel):
    created: int
    updated: int
    total: int


# ── Role Hierarchy (Phase 2 Break 2) ──

class RoleHierarchyNode(BaseModel):
    role_code: str
    role_name: str
    role_type: str = "UNKNOWN"
    depth: int = 0
    children: list["RoleHierarchyNode"] = []


RoleHierarchyNode.model_rebuild()


class RoleHierarchyResponse(BaseModel):
    role_code: str
    role_name: str
    role_type: str = "UNKNOWN"
    depth: int = 0
    children: list[RoleHierarchyNode] = []
