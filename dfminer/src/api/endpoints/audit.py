"""
DFMiner — Audit Log Endpoints
Read-only access to audit trail. Audit logging is written by other endpoints.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.schemas.audit import AuditLogListResponse, AuditLogStats
from src.services.audit_service import AuditService

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=AuditLogListResponse)
async def list_audit_logs(
    action: str | None = Query(None, description="Filter by action (e.g. connection.create)"),
    resource_type: str | None = Query(None, description="Filter by resource type"),
    connection_id: str | None = Query(None, description="Filter by connection ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List audit log entries for the current user."""
    svc = AuditService(db)
    return svc.get_logs(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        connection_id=connection_id,
        skip=skip,
        limit=limit,
    )


@router.get("/stats", response_model=AuditLogStats)
async def get_audit_stats(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Get audit log summary statistics for the current user."""
    svc = AuditService(db)
    return svc.get_stats(user_id=user_id)
