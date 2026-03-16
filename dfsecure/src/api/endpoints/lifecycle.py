"""
DFSecure — Leaver Lifecycle Endpoints
List detected leavers, revoke roles, retain, archive.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.services.lifecycle_service import LifecycleService

router = APIRouter(prefix="/lifecycle", tags=["lifecycle"])


@router.get("/leavers")
def list_leavers(
    connection_id: str | None = Query(None),
    lifecycle_status: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    svc = LifecycleService(db)
    items, total = svc.list_leavers(connection_id, lifecycle_status, skip, limit)
    result = []
    for u in items:
        active_roles = svc.get_active_role_count(u.id)
        result.append({
            "id": u.id,
            "connection_id": u.connection_id,
            "username": u.username,
            "display_name": u.display_name,
            "email": u.email,
            "account_status": u.account_status,
            "lifecycle_status": u.lifecycle_status,
            "leaver_detected_at": u.leaver_detected_at.isoformat() if u.leaver_detected_at else None,
            "roles_revocation_mode": u.roles_revocation_mode,
            "active_role_count": active_roles,
        })
    return {"items": result, "total": total, "skip": skip, "limit": limit}


@router.get("/leavers/stats")
def leaver_stats(
    connection_id: str | None = Query(None),
    db: Session = Depends(get_db),
):
    svc = LifecycleService(db)
    return svc.dashboard_stats(connection_id)


@router.post("/leavers/{user_id}/revoke")
def revoke_leaver_roles(
    user_id: str,
    db: Session = Depends(get_db),
):
    svc = LifecycleService(db)
    result = svc.revoke_all_roles(user_id, user_id="system")
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    db.commit()
    return result


@router.post("/leavers/{user_id}/retain")
def retain_leaver_roles(
    user_id: str,
    db: Session = Depends(get_db),
):
    svc = LifecycleService(db)
    result = svc.retain_roles(user_id, user_id="system")
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    db.commit()
    return result


@router.post("/leavers/{user_id}/archive")
def archive_leaver(
    user_id: str,
    db: Session = Depends(get_db),
):
    svc = LifecycleService(db)
    result = svc.archive_leaver(user_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    db.commit()
    return result


@router.post("/movers/{user_id}/acknowledge")
def acknowledge_mover(
    user_id: str,
    db: Session = Depends(get_db),
):
    """Acknowledge a mover and return them to ACTIVE status."""
    svc = LifecycleService(db)
    result = svc.acknowledge_mover(user_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    db.commit()
    return result
