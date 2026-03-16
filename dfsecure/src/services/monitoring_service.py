"""
DFSecure — Continuous Monitoring Service
Detects role/user changes between snapshots, classifies as authorized/unauthorized.
"""
import hashlib
import json
import logging
from datetime import datetime, timezone

import redis
from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.core.config import settings
from src.models.monitoring_event import DFSecureMonitoringEvent
from src.models.connection import DFSecureConnection
from src.models.role_assignment import DFSecureRoleAssignment

logger = logging.getLogger(__name__)


def _get_redis() -> redis.Redis | None:
    try:
        auth = f":{settings.REDIS_PASSWORD}@" if settings.REDIS_PASSWORD else ""
        url = f"redis://{auth}{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_CACHE_DB}"
        client = redis.from_url(url, decode_responses=True, socket_connect_timeout=2)
        client.ping()
        return client
    except Exception:
        return None


class MonitoringService:
    def __init__(self, db: Session):
        self.db = db

    # ── Change Detection ────────────────────────────────

    def detect_changes(
        self,
        connection_id: str,
        current_user_roles: dict[str, list[str]],
    ) -> list[DFSecureMonitoringEvent]:
        """
        Compare current_user_roles against stored Redis snapshot.
        current_user_roles: { fusion_user_id: [role_code, ...] }
        Returns created monitoring events.
        """
        r = _get_redis()
        events = []
        prefix = f"dfs:monitor:{connection_id}"

        for user_id, roles in current_user_roles.items():
            roles_sorted = sorted(roles)
            current_hash = hashlib.sha256(json.dumps(roles_sorted).encode()).hexdigest()

            # Get previous hash from Redis
            prev_hash = r.get(f"{prefix}:{user_id}:roles_hash") if r else None
            prev_roles_str = r.get(f"{prefix}:{user_id}:roles") if r else None
            prev_roles = json.loads(prev_roles_str) if prev_roles_str else None

            if prev_hash and prev_hash != current_hash and prev_roles is not None:
                # Detect additions
                added = set(roles_sorted) - set(prev_roles)
                removed = set(prev_roles) - set(roles_sorted)

                # Get username (best effort)
                from src.models.fusion_user import DFSecureFusionUser
                user = self.db.query(DFSecureFusionUser).filter_by(id=user_id).first()
                username = user.username if user else user_id[:8]

                for role in added:
                    is_auth = self._is_authorized_change(connection_id, user_id, role, "ROLE_ADDED")
                    event = DFSecureMonitoringEvent(
                        connection_id=connection_id,
                        event_type="ROLE_ADDED",
                        fusion_user_id=user_id,
                        username=username,
                        detail={"role_code": role, "previous_roles": prev_roles, "current_roles": roles_sorted},
                        is_authorized=is_auth,
                    )
                    self.db.add(event)
                    events.append(event)

                for role in removed:
                    is_auth = self._is_authorized_change(connection_id, user_id, role, "ROLE_REMOVED")
                    event = DFSecureMonitoringEvent(
                        connection_id=connection_id,
                        event_type="ROLE_REMOVED",
                        fusion_user_id=user_id,
                        username=username,
                        detail={"role_code": role, "previous_roles": prev_roles, "current_roles": roles_sorted},
                        is_authorized=is_auth,
                    )
                    self.db.add(event)
                    events.append(event)

            # Update Redis snapshot
            if r:
                r.set(f"{prefix}:{user_id}:roles_hash", current_hash, ex=86400 * 7)
                r.set(f"{prefix}:{user_id}:roles", json.dumps(roles_sorted), ex=86400 * 7)

        if events:
            self.db.flush()

        if r:
            r.close()

        return events

    def _is_authorized_change(self, connection_id: str, fusion_user_id: str, role_code: str, event_type: str) -> bool | None:
        """
        Check if a change was initiated by DFSecure.
        If a recent ASSIGNED/REMOVED role assignment matches, it's authorized.
        """
        from datetime import timedelta
        cutoff = datetime.now(timezone.utc) - timedelta(hours=2)

        if event_type == "ROLE_ADDED":
            match = (
                self.db.query(DFSecureRoleAssignment)
                .filter(
                    DFSecureRoleAssignment.connection_id == connection_id,
                    DFSecureRoleAssignment.fusion_user_id == fusion_user_id,
                    DFSecureRoleAssignment.role_code == role_code,
                    DFSecureRoleAssignment.assignment_status == "ASSIGNED",
                    DFSecureRoleAssignment.updated_at >= cutoff,
                )
                .first()
            )
            return True if match else False

        if event_type == "ROLE_REMOVED":
            match = (
                self.db.query(DFSecureRoleAssignment)
                .filter(
                    DFSecureRoleAssignment.connection_id == connection_id,
                    DFSecureRoleAssignment.fusion_user_id == fusion_user_id,
                    DFSecureRoleAssignment.role_code == role_code,
                    DFSecureRoleAssignment.assignment_status.in_(["REMOVED", "EXPIRED"]),
                    DFSecureRoleAssignment.updated_at >= cutoff,
                )
                .first()
            )
            return True if match else False

        return None

    # ── Queries ─────────────────────────────────────────

    def list_events(
        self,
        connection_id: str | None = None,
        event_type: str | None = None,
        is_authorized: bool | None = None,
        unacknowledged_only: bool = False,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[DFSecureMonitoringEvent], int]:
        q = self.db.query(DFSecureMonitoringEvent)
        if connection_id:
            q = q.filter(DFSecureMonitoringEvent.connection_id == connection_id)
        if event_type:
            q = q.filter(DFSecureMonitoringEvent.event_type == event_type)
        if is_authorized is not None:
            q = q.filter(DFSecureMonitoringEvent.is_authorized == is_authorized)
        if unacknowledged_only:
            q = q.filter(DFSecureMonitoringEvent.acknowledged_by.is_(None))
        total = q.count()
        items = q.order_by(DFSecureMonitoringEvent.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def acknowledge_event(self, event_id: str, user_id: str) -> DFSecureMonitoringEvent:
        e = self.db.query(DFSecureMonitoringEvent).filter_by(id=event_id).first()
        if not e:
            raise HTTPException(status_code=404, detail="Monitoring event not found")
        e.acknowledged_by = user_id
        e.acknowledged_at = datetime.now(timezone.utc)
        self.db.flush()
        return e

    def dashboard_stats(self, connection_id: str | None = None) -> dict:
        from datetime import timedelta
        now = datetime.now(timezone.utc)
        last_24h = now - timedelta(hours=24)

        q = self.db.query(DFSecureMonitoringEvent).filter(DFSecureMonitoringEvent.created_at >= last_24h)
        if connection_id:
            q = q.filter(DFSecureMonitoringEvent.connection_id == connection_id)

        total_24h = q.count()
        unauthorized = q.filter(DFSecureMonitoringEvent.is_authorized.is_(False)).count()
        unacknowledged = q.filter(DFSecureMonitoringEvent.acknowledged_by.is_(None)).count()

        return {
            "total_events_24h": total_24h,
            "unauthorized_24h": unauthorized,
            "unacknowledged_24h": unacknowledged,
        }
