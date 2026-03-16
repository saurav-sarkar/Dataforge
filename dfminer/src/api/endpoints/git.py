"""
DFMiner — Git Integration Endpoints
Per-user Git repository management for SQL query version control.
"""
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.schemas.git_config import (
    GitConfigCreate,
    GitConfigUpdate,
    GitConfigResponse,
    GitTestResponse,
    GitCommitRequest,
    GitCommitResponse,
    GitFileListResponse,
    GitFileContentResponse,
    GitHistoryResponse,
    GitPullResponse,
)
from src.services.audit_service import AuditService
from src.services.git_service import GitService

router = APIRouter(prefix="/git", tags=["git"])


# ─── Config CRUD ─────────────────────────────────────────────────────────────

@router.post("/config", response_model=GitConfigResponse, status_code=201)
async def create_git_config(
    data: GitConfigCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = GitService(db)
    result = svc.create_config(data, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="git.config.create",
        resource_type="git_config",
        resource_id=result.id,
        details={"repo_url": data.repo_url, "branch": data.branch},
        request=request,
    )

    return result


@router.get("/config", response_model=GitConfigResponse)
async def get_git_config(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = GitService(db)
    return svc.get_config(user_id)


@router.put("/config", response_model=GitConfigResponse)
async def update_git_config(
    data: GitConfigUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = GitService(db)
    result = svc.update_config(data, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="git.config.update",
        resource_type="git_config",
        resource_id=result.id,
        details={"fields_changed": list(data.model_dump(exclude_unset=True).keys())},
        request=request,
    )

    return result


@router.delete("/config", status_code=204)
async def delete_git_config(
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = GitService(db)
    config = svc.get_config(user_id)
    svc.delete_config(user_id)

    AuditService(db).log(
        user_id=user_id,
        action="git.config.delete",
        resource_type="git_config",
        resource_id=config.id,
        details={"repo_url": config.repo_url},
        request=request,
    )


# ─── Test Connection ─────────────────────────────────────────────────────────

@router.post("/test", response_model=GitTestResponse)
async def test_git_connection(
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = GitService(db)
    result = svc.test_connection(user_id)

    AuditService(db).log(
        user_id=user_id,
        action="git.test",
        resource_type="git_config",
        details={"success": result.success},
        status="success" if result.success else "failed",
        error_message=None if result.success else result.message,
        request=request,
    )

    return result


# ─── Commit & Push ───────────────────────────────────────────────────────────

@router.post("/commit", response_model=GitCommitResponse)
async def commit_to_git(
    data: GitCommitRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = GitService(db)
    result = svc.commit_and_push(data, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="git.commit",
        resource_type="git_file",
        details={"commit_hash": result.commit_hash, "filename": result.filename, "pushed": result.pushed},
        request=request,
    )

    return result


# ─── File Operations ─────────────────────────────────────────────────────────

@router.get("/files", response_model=GitFileListResponse)
async def list_git_files(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = GitService(db)
    return svc.list_files(user_id)


@router.get("/files/{filepath:path}", response_model=GitFileContentResponse)
async def get_git_file(
    filepath: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = GitService(db)
    return svc.get_file_content(filepath, user_id)


# ─── History ─────────────────────────────────────────────────────────────────

@router.get("/history", response_model=GitHistoryResponse)
async def get_git_history(
    filepath: str | None = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = GitService(db)
    return svc.get_history(user_id, filepath=filepath, limit=limit)


# ─── Pull ────────────────────────────────────────────────────────────────────

@router.post("/pull", response_model=GitPullResponse)
async def pull_git(
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = GitService(db)
    result = svc.pull(user_id)

    AuditService(db).log(
        user_id=user_id,
        action="git.pull",
        resource_type="git_config",
        details={"new_commits": result.new_commits, "files_changed": result.files_changed},
        request=request,
    )

    return result
