"""
DFSecure — Analytics Service

Computes time-series metrics from existing security data:
compliance trends, assignment trends, SoD violations, top roles, risk distribution.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Any

from sqlalchemy import func, text
from sqlalchemy.orm import Session

from src.models.role_assignment import DFSecureRoleAssignment
from src.models.fusion_user import DFSecureFusionUser

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Security analytics from existing DFSecure data."""

    def __init__(self, db: Session):
        self.db = db

    def compliance_trend(self, days: int = 30, connection_id: str | None = None) -> list[dict[str, Any]]:
        """Compliance rate over time from scan history."""
        from src.models.security_scan import DFSecureSecurityScan

        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        query = (
            self.db.query(DFSecureSecurityScan)
            .filter(
                DFSecureSecurityScan.status == "COMPLETED",
                DFSecureSecurityScan.completed_at >= cutoff,
            )
        )
        if connection_id:
            query = query.filter(DFSecureSecurityScan.connection_id == connection_id)

        scans = query.order_by(DFSecureSecurityScan.completed_at).all()

        trend = []
        for scan in scans:
            total = scan.total_users or 0
            compliant = scan.users_compliant or 0
            rate = round(compliant / total * 100, 1) if total > 0 else 0
            trend.append({
                "date": scan.completed_at.strftime("%Y-%m-%d"),
                "compliance_rate": rate,
                "total_users": total,
                "compliant": compliant,
                "non_compliant": scan.users_non_compliant or 0,
            })
        return trend

    def assignment_trend(self, days: int = 30, connection_id: str | None = None) -> list[dict[str, Any]]:
        """Role assignment counts by day."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        query = (
            self.db.query(
                func.date(DFSecureRoleAssignment.created_at).label("date"),
                func.count().label("count"),
            )
            .filter(DFSecureRoleAssignment.created_at >= cutoff)
        )
        if connection_id:
            query = query.filter(DFSecureRoleAssignment.connection_id == connection_id)

        rows = query.group_by(func.date(DFSecureRoleAssignment.created_at)).order_by(text("date")).all()

        return [{"date": str(r.date), "assignments": r.count} for r in rows]

    def sod_trend(self, days: int = 30, connection_id: str | None = None) -> list[dict[str, Any]]:
        """SoD violations over time."""
        from src.models.sod_rule import DFSecureSoDViolation
        from src.models.security_scan import DFSecureSecurityScan

        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        query = (
            self.db.query(
                func.date(DFSecureSoDViolation.created_at).label("date"),
                func.count().label("count"),
            )
            .filter(DFSecureSoDViolation.created_at >= cutoff)
        )
        if connection_id:
            # SoD violations don't have connection_id directly — join through scans
            query = query.join(
                DFSecureSecurityScan,
                DFSecureSoDViolation.scan_id == DFSecureSecurityScan.id,
            ).filter(DFSecureSecurityScan.connection_id == connection_id)

        rows = query.group_by(func.date(DFSecureSoDViolation.created_at)).order_by(text("date")).all()

        return [{"date": str(r.date), "violations": r.count} for r in rows]

    def top_roles(self, limit: int = 10, connection_id: str | None = None) -> list[dict[str, Any]]:
        """Most assigned roles."""
        query = (
            self.db.query(
                DFSecureRoleAssignment.role_code,
                func.count().label("count"),
            )
            .filter(DFSecureRoleAssignment.assignment_status == "ASSIGNED")
        )
        if connection_id:
            query = query.filter(DFSecureRoleAssignment.connection_id == connection_id)

        rows = (
            query
            .group_by(DFSecureRoleAssignment.role_code)
            .order_by(func.count().desc())
            .limit(limit)
            .all()
        )

        return [{"role_code": r.role_code, "count": r.count} for r in rows]

    def risk_distribution(self, connection_id: str | None = None) -> dict[str, Any]:
        """Risk score histogram buckets."""
        query = self.db.query(DFSecureFusionUser).filter(
            DFSecureFusionUser.risk_score.isnot(None),
        )
        if connection_id:
            query = query.filter(DFSecureFusionUser.connection_id == connection_id)

        users = query.all()

        buckets = {"0-20": 0, "21-40": 0, "41-60": 0, "61-80": 0, "81-100": 0}
        for u in users:
            s = u.risk_score
            if s <= 20:
                buckets["0-20"] += 1
            elif s <= 40:
                buckets["21-40"] += 1
            elif s <= 60:
                buckets["41-60"] += 1
            elif s <= 80:
                buckets["61-80"] += 1
            else:
                buckets["81-100"] += 1

        return {
            "total": len(users),
            "buckets": [{"range": k, "count": v} for k, v in buckets.items()],
        }
