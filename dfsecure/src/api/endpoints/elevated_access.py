"""
DFSecure — Elevated/Firefighter Access Endpoints
Request, manage, and track temporary privileged access sessions.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.services.elevated_access_service import ElevatedAccessService
from src.services.audit_service import AuditService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/elevated-access", tags=["Elevated Access"])

USER_HEADER = "x-user-id"


def _get_user_id(request: Request) -> str:
    return request.headers.get(USER_HEADER) or "system"


# ── Schemas ──────────────────────────────────────────

class ElevatedAccessRequest(BaseModel):
    connection_id: str
    fusion_user_id: str
    role_codes: list[str] = Field(..., min_length=1)
    justification: str = Field(..., min_length=5)
    duration_hours: int = Field(..., description="1, 2, 4, 8, 12, or 24")
    ticket_reference: str | None = None


class ElevatedAccessResponse(BaseModel):
    id: str
    connection_id: str
    fusion_user_id: str
    role_codes: list[str]
    justification: str
    ticket_reference: str | None
    duration_hours: int
    status: str
    requested_by: str
    approved_by: str | None
    approval_request_id: str | None
    started_at: str | None
    expires_at: str | None
    ended_at: str | None
    ended_reason: str | None
    created_at: str
    updated_at: str | None


def _to_response(s) -> dict:
    return {
        "id": s.id,
        "connection_id": s.connection_id,
        "fusion_user_id": s.fusion_user_id,
        "role_codes": s.role_codes or [],
        "justification": s.justification,
        "ticket_reference": s.ticket_reference,
        "duration_hours": s.duration_hours,
        "status": s.status,
        "requested_by": s.requested_by,
        "approved_by": s.approved_by,
        "approval_request_id": s.approval_request_id,
        "started_at": s.started_at.isoformat() if s.started_at else None,
        "expires_at": s.expires_at.isoformat() if s.expires_at else None,
        "ended_at": s.ended_at.isoformat() if s.ended_at else None,
        "ended_reason": s.ended_reason,
        "created_at": s.created_at.isoformat() if s.created_at else "",
        "updated_at": s.updated_at.isoformat() if s.updated_at else None,
    }


# ── Endpoints ────────────────────────────────────────

@router.post("", status_code=201)
def request_elevated_access(
    body: ElevatedAccessRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Request temporary elevated/firefighter access."""
    user_id = _get_user_id(request)
    svc = ElevatedAccessService(db)
    session = svc.request_elevated_access(
        connection_id=body.connection_id,
        fusion_user_id=body.fusion_user_id,
        role_codes=body.role_codes,
        justification=body.justification,
        duration_hours=body.duration_hours,
        requested_by=user_id,
        ticket_reference=body.ticket_reference,
    )
    AuditService(db).log(
        user_id=user_id,
        action="ELEVATED_ACCESS_REQUESTED",
        resource_type="elevated_access_session",
        resource_id=session.id,
        connection_id=body.connection_id,
        detail={
            "fusion_user_id": body.fusion_user_id,
            "role_codes": body.role_codes,
            "duration_hours": body.duration_hours,
        },
    )
    db.commit()
    return _to_response(session)


@router.get("/active")
def list_active_sessions(
    connection_id: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """List all currently active elevated access sessions."""
    svc = ElevatedAccessService(db)
    sessions = svc.list_active(connection_id)
    return {"items": [_to_response(s) for s in sessions], "total": len(sessions)}


@router.get("/active/count")
def active_session_count(
    connection_id: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """Get count of active elevated access sessions."""
    svc = ElevatedAccessService(db)
    return {"count": svc.active_count(connection_id)}


@router.get("/history")
def list_session_history(
    connection_id: str | None = Query(None),
    fusion_user_id: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """List elevated access session history."""
    svc = ElevatedAccessService(db)
    items, total = svc.list_history(connection_id, fusion_user_id, skip, limit)
    return {"items": [_to_response(s) for s in items], "total": total}


@router.post("/{session_id}/activate")
def activate_session(
    session_id: str,
    request: Request,
    db: Session = Depends(get_db),
):
    """Activate a pending elevated access session (after approval)."""
    user_id = _get_user_id(request)
    svc = ElevatedAccessService(db)
    session = svc.activate_session(session_id, approved_by=user_id)
    AuditService(db).log(
        user_id=user_id,
        action="ELEVATED_ACCESS_ACTIVATED",
        resource_type="elevated_access_session",
        resource_id=session_id,
        connection_id=session.connection_id,
    )
    db.commit()
    return _to_response(session)


@router.post("/{session_id}/revoke")
def revoke_session(
    session_id: str,
    request: Request,
    db: Session = Depends(get_db),
):
    """Revoke an active elevated access session early."""
    user_id = _get_user_id(request)
    svc = ElevatedAccessService(db)
    session = svc.revoke_session(session_id, user_id)
    AuditService(db).log(
        user_id=user_id,
        action="ELEVATED_ACCESS_REVOKED",
        resource_type="elevated_access_session",
        resource_id=session_id,
        connection_id=session.connection_id,
        detail={"ended_reason": "MANUAL_REVOKE"},
    )
    db.commit()
    return _to_response(session)
