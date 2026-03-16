"""
DFSecure — Notification Endpoints
CRUD for notifications + user preferences.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
def list_notifications(
    unread_only: bool = Query(False),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = NotificationService(db)
    items, total = svc.list_notifications(user_id, unread_only=unread_only, skip=skip, limit=limit)
    return {
        "items": [
            {
                "id": n.id,
                "notification_type": n.notification_type,
                "title": n.title,
                "message": n.message,
                "resource_type": n.resource_type,
                "resource_id": n.resource_id,
                "is_read": n.is_read,
                "read_at": n.read_at.isoformat() if n.read_at else None,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@router.get("/unread-count")
def get_unread_count(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = NotificationService(db)
    return {"count": svc.unread_count(user_id)}


@router.post("/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = NotificationService(db)
    ok = svc.mark_read(notification_id, user_id)
    if not ok:
        return {"error": "Notification not found"}
    return {"status": "ok"}


@router.post("/mark-all-read")
def mark_all_read(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = NotificationService(db)
    count = svc.mark_all_read(user_id)
    return {"marked": count}


# ── Preferences ─────────────────────────────────────────────────────

@router.get("/preferences")
def get_preferences(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = NotificationService(db)
    pref = svc.get_preferences(user_id)
    return {
        "email_enabled": pref.email_enabled,
        "email_on_approval_pending": pref.email_on_approval_pending,
        "email_on_approval_decided": pref.email_on_approval_decided,
        "email_on_expiry_warning": pref.email_on_expiry_warning,
        "email_on_sod_violation": pref.email_on_sod_violation,
        "email_on_scan_complete": pref.email_on_scan_complete,
        "email_on_monitoring_alert": pref.email_on_monitoring_alert,
        "in_app_enabled": pref.in_app_enabled,
    }


@router.put("/preferences")
def update_preferences(
    updates: dict,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = NotificationService(db)
    pref = svc.update_preferences(user_id, updates)
    return {
        "email_enabled": pref.email_enabled,
        "email_on_approval_pending": pref.email_on_approval_pending,
        "email_on_approval_decided": pref.email_on_approval_decided,
        "email_on_expiry_warning": pref.email_on_expiry_warning,
        "email_on_sod_violation": pref.email_on_sod_violation,
        "email_on_scan_complete": pref.email_on_scan_complete,
        "email_on_monitoring_alert": pref.email_on_monitoring_alert,
        "in_app_enabled": pref.in_app_enabled,
    }
