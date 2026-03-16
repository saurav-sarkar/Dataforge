"""
DFMiner — Audit Service
Records all significant user actions for compliance and traceability.
Audit logging is a core pillar of DataForgeAI.

Usage in endpoints:
    audit = AuditService(db)
    audit.log(
        user_id=user_id,
        action="connection.create",
        resource_type="connection",
        resource_id=conn.id,
        details={"name": conn.name, "pod_url": conn.pod_url},
        request=request,
    )
"""
import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.audit_log import DFMinerAuditLog
from src.schemas.audit import AuditLogItem, AuditLogListResponse, AuditLogStats

logger = logging.getLogger(__name__)


class AuditService:
    def __init__(self, db: Session):
        self.db = db

    def log(
        self,
        user_id: str,
        action: str,
        resource_type: str,
        resource_id: str | None = None,
        details: dict[str, Any] | None = None,
        request: Request | None = None,
        connection_id: str | None = None,
        status: str = "success",
        error_message: str | None = None,
    ) -> DFMinerAuditLog:
        """Record an audit log entry."""
        ip_address = None
        user_agent = None

        if request:
            # Extract client IP — check X-Forwarded-For for proxied requests
            forwarded = request.headers.get("x-forwarded-for")
            if forwarded:
                ip_address = forwarded.split(",")[0].strip()
            elif request.client:
                ip_address = request.client.host
            user_agent = request.headers.get("user-agent", "")[:500]

        entry = DFMinerAuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent,
            connection_id=connection_id,
            status=status,
            error_message=error_message,
        )
        self.db.add(entry)
        self.db.flush()

        logger.info(
            "AUDIT: user=%s action=%s resource=%s/%s status=%s",
            user_id, action, resource_type, resource_id or "-", status,
        )
        return entry

    def get_logs(
        self,
        user_id: str | None = None,
        action: str | None = None,
        resource_type: str | None = None,
        connection_id: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> AuditLogListResponse:
        """List audit log entries with optional filters."""
        q = self.db.query(DFMinerAuditLog)

        if user_id:
            q = q.filter(DFMinerAuditLog.user_id == user_id)
        if action:
            q = q.filter(DFMinerAuditLog.action == action)
        if resource_type:
            q = q.filter(DFMinerAuditLog.resource_type == resource_type)
        if connection_id:
            q = q.filter(DFMinerAuditLog.connection_id == connection_id)

        total = q.count()
        items = (
            q.order_by(DFMinerAuditLog.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

        return AuditLogListResponse(
            items=[AuditLogItem.model_validate(item) for item in items],
            total=total,
            skip=skip,
            limit=limit,
        )

    def get_stats(self, user_id: str | None = None) -> AuditLogStats:
        """Get summary statistics for audit dashboard."""
        q = self.db.query(DFMinerAuditLog)
        if user_id:
            q = q.filter(DFMinerAuditLog.user_id == user_id)

        total_actions = q.count()

        total_queries = q.filter(
            DFMinerAuditLog.action == "query.execute"
        ).count()
        total_connections = q.filter(
            DFMinerAuditLog.action.like("connection.%")
        ).count()
        total_exports = q.filter(
            DFMinerAuditLog.action == "query.export"
        ).count()

        # Reset filter for by-type aggregation
        base_q = self.db.query(DFMinerAuditLog)
        if user_id:
            base_q = base_q.filter(DFMinerAuditLog.user_id == user_id)

        action_counts = (
            base_q.with_entities(
                DFMinerAuditLog.action,
                func.count(DFMinerAuditLog.id),
            )
            .group_by(DFMinerAuditLog.action)
            .all()
        )
        actions_by_type = {action: count for action, count in action_counts}

        today_start = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        actions_today = (
            base_q.filter(DFMinerAuditLog.created_at >= today_start).count()
        )

        return AuditLogStats(
            total_actions=total_actions,
            total_queries=total_queries,
            total_connections=total_connections,
            total_exports=total_exports,
            actions_by_type=actions_by_type,
            actions_today=actions_today,
        )
