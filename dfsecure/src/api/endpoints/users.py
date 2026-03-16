"""
DFSecure — User Endpoints
Discover and query Oracle Fusion users.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.schemas.fusion_user import (
    FusionUserResponse,
    FusionUserListResponse,
    UserDiscoverRequest,
    UserDiscoverResponse,
)
from src.services.user_service import UserService
from src.services.connection_service import ConnectionService
from src.services.audit_service import AuditService
from src.workers.tasks import discover_users_task

router = APIRouter(prefix="/users", tags=["users"])


def _get_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown").split(",")[0].strip()


@router.get("", response_model=FusionUserListResponse)
def list_users(
    connection_id: str,
    search: str | None = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = UserService(db)
    items, total = svc.list(connection_id, skip=skip, limit=limit, search=search)
    return FusionUserListResponse(
        items=[FusionUserResponse.model_validate(u) for u in items],
        total=total,
    )


@router.post("/discover", response_model=UserDiscoverResponse)
def discover_users(
    data: UserDiscoverRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    conn_svc = ConnectionService(db)
    conn = conn_svc.get(data.connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    task = discover_users_task.delay(
        connection_id=data.connection_id,
        user_id=user_id,
        username_filter=data.username_filter,
        max_users=data.limit,
    )

    AuditService(db).log(
        user_id=user_id,
        action="DISCOVER_USERS_STARTED",
        resource_type="connection",
        resource_id=data.connection_id,
        detail={"task_id": task.id, "filter": data.username_filter},
        ip_address=_get_ip(request),
    )

    return UserDiscoverResponse(
        task_id=task.id,
        message="User discovery started. Poll task status for progress.",
    )


@router.get("/{fusion_user_id}", response_model=FusionUserResponse)
def get_user(
    fusion_user_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = UserService(db)
    user = svc.get(fusion_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return FusionUserResponse.model_validate(user)


@router.post("/{fusion_user_id}/sync", response_model=FusionUserResponse)
async def sync_user(
    fusion_user_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    user_svc = UserService(db)
    user = user_svc.get(fusion_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    conn_svc = ConnectionService(db)
    conn = conn_svc.get(user.connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    client = conn_svc.build_http_client(conn)
    updated = await user_svc.sync_single_user(client, user)

    AuditService(db).log(
        user_id=user_id,
        action="SYNC_USER",
        resource_type="fusion_user",
        resource_id=fusion_user_id,
        connection_id=user.connection_id,
        ip_address=_get_ip(request),
    )

    return FusionUserResponse.model_validate(updated)


@router.get("/{fusion_user_id}/roles")
async def get_user_roles(
    fusion_user_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    user_svc = UserService(db)
    user = user_svc.get(fusion_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    conn_svc = ConnectionService(db)
    conn = conn_svc.get(user.connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    client = conn_svc.build_http_client(conn)
    roles = await user_svc.get_user_roles(client, user)
    return {"items": roles, "total": len(roles)}


@router.get("/{fusion_user_id}/data-access")
async def get_user_data_access(
    fusion_user_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    user_svc = UserService(db)
    user = user_svc.get(fusion_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    conn_svc = ConnectionService(db)
    conn = conn_svc.get(user.connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    client = conn_svc.build_http_client(conn)
    data_access = await user_svc.get_user_data_access(client, user)
    return {"items": data_access, "total": len(data_access)}
