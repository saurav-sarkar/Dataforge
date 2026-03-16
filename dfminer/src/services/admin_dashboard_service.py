"""
DFMiner — Admin Dashboard Service
Aggregates analytics from query history, connections, and audit logs.
"""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, case, text
from sqlalchemy.orm import Session

from src.models.connection import DFMinerConnection
from src.models.query_history import DFMinerQueryHistory
from src.models.audit_log import DFMinerAuditLog
from src.schemas.admin import (
    QueryAnalytics,
    ConnectionHealthItem,
    ConnectionHealthOverview,
    RateLimitStatus,
    AdminDashboardResponse,
)

logger = logging.getLogger(__name__)


class AdminDashboardService:
    def __init__(self, db: Session):
        self.db = db

    def get_query_analytics(self, days: int = 7) -> QueryAnalytics:
        """Aggregate query statistics over the last N days."""
        since = datetime.now(timezone.utc) - timedelta(days=days)
        base = self.db.query(DFMinerQueryHistory).filter(
            DFMinerQueryHistory.created_at >= since
        )

        total = base.count()
        if total == 0:
            return QueryAnalytics()

        # Status counts
        status_counts = dict(
            base.with_entities(
                DFMinerQueryHistory.status,
                func.count(DFMinerQueryHistory.id),
            )
            .group_by(DFMinerQueryHistory.status)
            .all()
        )
        completed = status_counts.get("completed", 0)
        failed = status_counts.get("failed", 0)
        cancelled = status_counts.get("cancelled", 0)

        # Duration stats (completed only)
        duration_stats = (
            base.filter(DFMinerQueryHistory.status == "completed")
            .with_entities(
                func.avg(DFMinerQueryHistory.duration_ms),
                func.percentile_cont(0.95).within_group(
                    DFMinerQueryHistory.duration_ms
                ),
            )
            .first()
        )
        avg_ms = float(duration_stats[0] or 0)
        p95_ms = float(duration_stats[1] or 0)

        # Busiest users (top 10)
        busiest = (
            base.with_entities(
                DFMinerQueryHistory.executed_by,
                func.count(DFMinerQueryHistory.id).label("count"),
            )
            .group_by(DFMinerQueryHistory.executed_by)
            .order_by(text("count DESC"))
            .limit(10)
            .all()
        )
        busiest_users = [
            {"user_id": uid, "query_count": cnt} for uid, cnt in busiest
        ]

        # Queries by hour (last 24h)
        last_24h = datetime.now(timezone.utc) - timedelta(hours=24)
        hourly = (
            self.db.query(
                func.date_trunc("hour", DFMinerQueryHistory.created_at).label("hour"),
                func.count(DFMinerQueryHistory.id).label("count"),
            )
            .filter(DFMinerQueryHistory.created_at >= last_24h)
            .group_by(text("hour"))
            .order_by(text("hour"))
            .all()
        )
        queries_by_hour = [
            {"hour": h.isoformat() if h else "", "count": c} for h, c in hourly
        ]

        error_rate = (failed / total * 100) if total > 0 else 0.0

        return QueryAnalytics(
            total_queries=total,
            completed=completed,
            failed=failed,
            cancelled=cancelled,
            avg_duration_ms=round(avg_ms, 1),
            p95_duration_ms=round(p95_ms, 1),
            error_rate=round(error_rate, 2),
            busiest_users=busiest_users,
            queries_by_hour=queries_by_hour,
        )

    def get_connection_health(self) -> ConnectionHealthOverview:
        """Overview of all connections and their health status."""
        conns = self.db.query(DFMinerConnection).all()

        items = []
        active = inactive = bip_available = bip_pending = 0

        for c in conns:
            if c.is_active:
                active += 1
            else:
                inactive += 1

            bip_status = getattr(c, "bip_setup_status", None)
            if bip_status == "available":
                bip_available += 1
            elif bip_status in ("pending", None):
                bip_pending += 1

            items.append(ConnectionHealthItem(
                id=c.id,
                name=c.name,
                environment=c.environment,
                is_active=c.is_active,
                bip_setup_status=bip_status,
                last_test_status=getattr(c, "last_test_status", None),
                last_tested_at=str(c.last_tested_at) if getattr(c, "last_tested_at", None) else None,
            ))

        return ConnectionHealthOverview(
            total_connections=len(conns),
            active=active,
            inactive=inactive,
            bip_available=bip_available,
            bip_pending=bip_pending,
            connections=items,
        )

    def get_rate_limit_status(self) -> RateLimitStatus:
        """Current rate limit configuration and usage."""
        from src.core.config import settings
        limit = getattr(settings, "RATE_LIMIT_PER_MINUTE", 60)
        return RateLimitStatus(limit_per_minute=limit, active_users=[])

    def get_dashboard(self, days: int = 7) -> AdminDashboardResponse:
        """Full admin dashboard data."""
        return AdminDashboardResponse(
            query_analytics=self.get_query_analytics(days),
            connection_health=self.get_connection_health(),
            rate_limit_status=self.get_rate_limit_status(),
        )
