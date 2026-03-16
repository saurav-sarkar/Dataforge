"""
DFMiner — Git Config Pydantic Schemas
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ─── Config CRUD ─────────────────────────────────────────────────────────────

class GitConfigCreate(BaseModel):
    repo_url: str = Field(..., max_length=500)
    branch: str = Field(default="main", max_length=200)
    subfolder: str = Field(default="", max_length=500)
    pat: str = Field(..., min_length=1, description="Personal Access Token (plaintext, encrypted at rest)")
    git_author_name: str = Field(default="DFMiner User", max_length=200)
    git_author_email: str = Field(default="dfminer@dataforgeai.com", max_length=200)


class GitConfigUpdate(BaseModel):
    repo_url: str | None = Field(None, max_length=500)
    branch: str | None = Field(None, max_length=200)
    subfolder: str | None = Field(None, max_length=500)
    pat: str | None = Field(None, min_length=1, description="If provided, re-encrypts")
    git_author_name: str | None = Field(None, max_length=200)
    git_author_email: str | None = Field(None, max_length=200)
    is_active: bool | None = None


class GitConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    repo_url: str
    branch: str
    subfolder: str | None
    provider: str
    git_author_name: str
    git_author_email: str
    last_tested_at: datetime | None
    last_test_status: str | None
    last_test_message: str | None
    is_active: bool
    has_pat: bool = True
    created_at: datetime
    updated_at: datetime


# ─── Test Connection ─────────────────────────────────────────────────────────

class GitTestResponse(BaseModel):
    success: bool
    message: str
    duration_ms: int | None = None


# ─── Commit ──────────────────────────────────────────────────────────────────

class GitCommitRequest(BaseModel):
    filename: str = Field(..., pattern=r"^[a-zA-Z0-9_-]+$", max_length=200)
    sql_text: str = Field(..., min_length=1)
    commit_message: str | None = Field(None, max_length=500)


class GitCommitResponse(BaseModel):
    success: bool
    commit_hash: str | None = None
    filename: str
    message: str
    pushed: bool = False


# ─── File Browser ────────────────────────────────────────────────────────────

class GitFileItem(BaseModel):
    filename: str
    path: str
    size_bytes: int


class GitFileListResponse(BaseModel):
    files: list[GitFileItem]
    total: int
    branch: str
    subfolder: str | None


class GitFileContentResponse(BaseModel):
    filename: str
    path: str
    sql_text: str
    last_commit_hash: str | None = None
    last_commit_message: str | None = None
    last_commit_date: str | None = None


# ─── History ─────────────────────────────────────────────────────────────────

class GitCommitHistoryItem(BaseModel):
    commit_hash: str
    short_hash: str
    message: str
    author_name: str
    author_email: str
    date: str


class GitHistoryResponse(BaseModel):
    commits: list[GitCommitHistoryItem]
    total: int


# ─── Pull ────────────────────────────────────────────────────────────────────

class GitPullResponse(BaseModel):
    success: bool
    message: str
    new_commits: int = 0
    files_changed: int = 0
