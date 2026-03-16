"""
DFSecure — Audit Service
Logs all DFSecure operations to the audit trail.
"""
import logging

from sqlalchemy.orm import Session

from src.models.audit_log import DFSecureAuditLog

logger = logging.getLogger(__name__)


class AuditService:
    def __init__(self, db: Session):
        self.db = db

    def list_logs(
        self,
        connection_id: str | None = None,
        action: str | None = None,
        user_id: str | None = None,
        resource_type: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[DFSecureAuditLog], int]:
        q = self.db.query(DFSecureAuditLog)
        if connection_id:
            q = q.filter(DFSecureAuditLog.connection_id == connection_id)
        if action:
            q = q.filter(DFSecureAuditLog.action == action)
        if user_id:
            q = q.filter(DFSecureAuditLog.user_id == user_id)
        if resource_type:
            q = q.filter(DFSecureAuditLog.resource_type == resource_type)
        total = q.count()
        items = q.order_by(DFSecureAuditLog.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def get_distinct_actions(self) -> list[str]:
        rows = self.db.query(DFSecureAuditLog.action).distinct().order_by(DFSecureAuditLog.action).all()
        return [r[0] for r in rows]

    def log(
        self,
        user_id: str | None,
        action: str,
        resource_type: str | None = None,
        resource_id: str | None = None,
        connection_id: str | None = None,
        detail: dict | None = None,
        ip_address: str | None = None,
    ) -> DFSecureAuditLog:
        entry = DFSecureAuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            connection_id=connection_id,
            detail=detail,
            ip_address=ip_address,
        )
        self.db.add(entry)
        self.db.flush()
        logger.info(
            "Audit: user=%s action=%s resource=%s/%s",
            user_id, action, resource_type, resource_id,
        )
        return entry
