"""
DFSecure — Role Catalog Endpoints
Discover, seed, and query Oracle Fusion roles.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.core.cache import cache_get, cache_set, cache_invalidate_pattern, TTL_ROLE_CATALOG
from src.schemas.role import (
    RoleCatalogResponse,
    RoleCatalogListResponse,
    RoleDiscoverRequest,
    RoleDiscoverResponse,
    RoleSeedResponse,
    RoleHierarchyResponse,
)
from src.services.role_service import RoleService
from src.services.connection_service import ConnectionService
from src.services.audit_service import AuditService
from src.workers.tasks import discover_roles_task

router = APIRouter(prefix="/roles", tags=["roles"])


def _get_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown").split(",")[0].strip()


@router.get("", response_model=RoleCatalogListResponse)
def list_roles(
    module: str | None = None,
    search: str | None = None,
    is_seeded: bool | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    # 7.10 — Cache role catalog (skip cache for search queries)
    if not search:
        cache_key = f"roles:{module or 'all'}:{is_seeded}:{skip}:{limit}"
        cached = cache_get(cache_key)
        if cached:
            return RoleCatalogListResponse(**cached)

    svc = RoleService(db)
    items, total = svc.list(skip=skip, limit=limit, module=module, search=search, is_seeded=is_seeded)
    result = RoleCatalogListResponse(
        items=[RoleCatalogResponse.model_validate(r) for r in items],
        total=total,
    )

    if not search:
        cache_set(cache_key, result.model_dump(), ttl=TTL_ROLE_CATALOG)

    return result


@router.post("/discover", response_model=RoleDiscoverResponse)
def discover_roles(
    data: RoleDiscoverRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    conn_svc = ConnectionService(db)
    conn = conn_svc.get(data.connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    task = discover_roles_task.delay(
        connection_id=data.connection_id,
        user_id=user_id,
    )

    AuditService(db).log(
        user_id=user_id,
        action="DISCOVER_ROLES_STARTED",
        resource_type="connection",
        resource_id=data.connection_id,
        detail={"task_id": task.id},
        ip_address=_get_ip(request),
    )

    return RoleDiscoverResponse(
        task_id=task.id,
        message="Role discovery started. Poll task status for progress.",
    )


@router.get("/search", response_model=RoleCatalogListResponse)
def search_roles(
    q: str,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RoleService(db)
    items, total = svc.list(skip=skip, limit=limit, search=q)
    return RoleCatalogListResponse(
        items=[RoleCatalogResponse.model_validate(r) for r in items],
        total=total,
    )


@router.post("/seed", response_model=RoleSeedResponse)
def seed_roles(
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Seed the role catalog from built-in data (only roles, not requirements)."""
    import json
    from pathlib import Path

    seed_file = Path(__file__).parent.parent.parent.parent / "seed_data" / "role_catalog.json"
    if not seed_file.exists():
        raise HTTPException(status_code=500, detail="Seed data file not found")

    role_data = json.loads(seed_file.read_text(encoding="utf-8"))
    svc = RoleService(db)
    stats = svc.seed_from_data(role_data)

    # 7.10 — Invalidate role catalog cache after seeding
    cache_invalidate_pattern("roles:*")

    AuditService(db).log(
        user_id=user_id,
        action="SEED_ROLES",
        resource_type="role_catalog",
        detail=stats,
        ip_address=_get_ip(request),
    )

    return RoleSeedResponse(**stats)


@router.get("/{role_id}/hierarchy", response_model=RoleHierarchyResponse)
def get_role_hierarchy(
    role_id: str,
    connection_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Get the role hierarchy tree for a role (job → duty → privilege)."""
    svc = RoleService(db)
    role = svc.get(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    conn_svc = ConnectionService(db)
    conn = conn_svc.get(connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    import asyncio
    client = conn_svc.build_http_client(conn)
    tree = asyncio.get_event_loop().run_until_complete(
        svc.discover_hierarchy(client, connection_id, role.role_code)
    )
    return tree


@router.get("/{role_id}", response_model=RoleCatalogResponse)
def get_role(
    role_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RoleService(db)
    role = svc.get(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    return RoleCatalogResponse.model_validate(role)
