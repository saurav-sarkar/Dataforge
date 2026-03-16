"""
DFSecure — Monitoring Endpoints
Continuous monitoring events: list, acknowledge, dashboard stats.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.services.monitoring_service import MonitoringService

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/events")
def list_events(
    connection_id: str | None = None,
    event_type: str | None = None,
    is_authorized: bool | None = None,
    unacknowledged_only: bool = False,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    svc = MonitoringService(db)
    items, total = svc.list_events(
        connection_id=connection_id,
        event_type=event_type,
        is_authorized=is_authorized,
        unacknowledged_only=unacknowledged_only,
        skip=skip,
        limit=limit,
    )
    return {
        "items": [
            {
                "id": e.id,
                "connection_id": e.connection_id,
                "event_type": e.event_type,
                "fusion_user_id": e.fusion_user_id,
                "username": e.username,
                "detail": e.detail,
                "detected_at": e.detected_at.isoformat(),
                "is_authorized": e.is_authorized,
                "acknowledged_by": e.acknowledged_by,
                "acknowledged_at": e.acknowledged_at.isoformat() if e.acknowledged_at else None,
                "created_at": e.created_at.isoformat(),
            }
            for e in items
        ],
        "total": total,
    }


@router.post("/events/{event_id}/acknowledge")
def acknowledge_event(
    event_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = MonitoringService(db)
    e = svc.acknowledge_event(event_id, user_id)
    return {"id": e.id, "acknowledged_at": e.acknowledged_at.isoformat()}


@router.get("/dashboard")
def monitoring_dashboard(
    connection_id: str | None = None,
    db: Session = Depends(get_db),
):
    svc = MonitoringService(db)
    return svc.dashboard_stats(connection_id)
