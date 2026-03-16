"""
DFSecure — Audit Log Endpoints
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.services.audit_service import AuditService
from src.schemas.audit import AuditLogResponse, AuditLogListResponse

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=AuditLogListResponse)
def list_audit_logs(
    connection_id: str | None = None,
    action: str | None = None,
    user_id_filter: str | None = None,
    resource_type: str | None = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = AuditService(db)
    items, total = svc.list_logs(
        connection_id=connection_id,
        action=action,
        user_id=user_id_filter,
        resource_type=resource_type,
        skip=skip,
        limit=limit,
    )
    return AuditLogListResponse(
        items=[AuditLogResponse.model_validate(e) for e in items],
        total=total,
    )


@router.get("/actions")
def list_distinct_actions(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = AuditService(db)
    return {"actions": svc.get_distinct_actions()}
