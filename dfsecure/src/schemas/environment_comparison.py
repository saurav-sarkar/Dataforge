"""
DFSecure — Environment Comparison Schemas
"""
from pydantic import BaseModel


class ComparisonDiff(BaseModel):
    username: str
    only_in_source: list[str]
    only_in_target: list[str]
    common_roles: list[str]
    source_role_count: int
    target_role_count: int


class ComparisonSummary(BaseModel):
    users_compared: int
    users_matching: int
    users_different: int
    only_in_source: int = 0
    only_in_target: int = 0


class ComparisonResponse(BaseModel):
    source_connection_id: str
    target_connection_id: str
    compared_at: str
    summary: ComparisonSummary
    differences: list[ComparisonDiff]


class CompareRequest(BaseModel):
    source_connection_id: str
    target_connection_id: str
    username_filter: str | None = None
    live: bool = False  # if True, query Oracle REST directly
