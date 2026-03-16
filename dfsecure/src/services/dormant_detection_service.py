"""
DFSecure — Dormant Role Detection Service
Identifies role assignments that may be unused/dormant and flags them for review.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.role_assignment import DFSecureRoleAssignment
from src.models.entity_role_requirement import DFSecureEntityRoleRequirement

logger = logging.getLogger(__name__)

# Default threshold: assignments older than 90 days without active entity usage
DORMANT_THRESHOLD_DAYS = 90


class DormantDetectionService:
    def __init__(self, db: Session):
        self.db = db

    def detect_dormant(
        self,
        connection_id: str,
        threshold_days: int = DORMANT_THRESHOLD_DAYS,
    ) -> dict:
        """
        Analyze role assignments for a connection and flag dormant ones.

        A role assignment is considered dormant if:
        1. It is currently ASSIGNED (active)
        2. It was assigned more than `threshold_days` ago
        3. The role is NOT in any entity-role requirement (i.e., not required
           for any known data conversion operation)

        Returns stats: { flagged, already_dormant, cleared, total_checked }
        """
        cutoff = datetime.now(timezone.utc) - timedelta(days=threshold_days)
        cutoff_date = cutoff.date()

        # Get all active assignments for this connection
        assignments = (
            self.db.query(DFSecureRoleAssignment)
            .filter(
                DFSecureRoleAssignment.connection_id == connection_id,
                DFSecureRoleAssignment.assignment_status == "ASSIGNED",
            )
            .all()
        )

        if not assignments:
            return {"flagged": 0, "already_dormant": 0, "cleared": 0, "total_checked": 0}

        # Get all role codes that appear in entity-role requirements
        # (these are actively needed for data conversion operations)
        required_roles = set(
            r[0]
            for r in self.db.query(DFSecureEntityRoleRequirement.role_code)
            .distinct()
            .all()
        )

        flagged = 0
        already_dormant = 0
        cleared = 0

        for assignment in assignments:
            is_old = assignment.assigned_at and assignment.assigned_at < cutoff
            is_unrequired = assignment.role_code not in required_roles

            should_be_dormant = is_old and is_unrequired

            if should_be_dormant and not assignment.is_dormant:
                assignment.is_dormant = True
                assignment.dormant_since = cutoff_date
                flagged += 1
            elif should_be_dormant and assignment.is_dormant:
                already_dormant += 1
            elif not should_be_dormant and assignment.is_dormant:
                # Clear dormant flag if role is now in requirements or recently assigned
                assignment.is_dormant = False
                assignment.dormant_since = None
                cleared += 1

        self.db.flush()

        stats = {
            "flagged": flagged,
            "already_dormant": already_dormant,
            "cleared": cleared,
            "total_checked": len(assignments),
        }
        logger.info("Dormant detection for connection %s: %s", connection_id, stats)
        return stats

    def list_dormant(
        self,
        connection_id: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[DFSecureRoleAssignment], int]:
        """List all dormant role assignments, optionally filtered by connection."""
        q = self.db.query(DFSecureRoleAssignment).filter(
            DFSecureRoleAssignment.is_dormant.is_(True),
        )
        if connection_id:
            q = q.filter(DFSecureRoleAssignment.connection_id == connection_id)

        total = q.count()
        items = (
            q.order_by(DFSecureRoleAssignment.dormant_since.asc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return items, total

    def get_dormant_count(self, connection_id: str | None = None) -> int:
        """Get count of dormant assignments."""
        q = self.db.query(func.count(DFSecureRoleAssignment.id)).filter(
            DFSecureRoleAssignment.is_dormant.is_(True),
        )
        if connection_id:
            q = q.filter(DFSecureRoleAssignment.connection_id == connection_id)
        return q.scalar() or 0

    def bulk_request_removal(
        self,
        assignment_ids: list[str],
        user_id: str,
    ) -> dict:
        """
        Request removal of multiple dormant assignments via Railguard.
        Returns stats: { submitted, skipped, errors }
        """
        from src.services.role_assignment_service import RoleAssignmentService

        ra_svc = RoleAssignmentService(self.db)
        submitted = 0
        skipped = 0
        errors = []

        for aid in assignment_ids:
            assignment = (
                self.db.query(DFSecureRoleAssignment)
                .filter(
                    DFSecureRoleAssignment.id == aid,
                    DFSecureRoleAssignment.is_dormant.is_(True),
                )
                .first()
            )

            if not assignment:
                skipped += 1
                continue

            try:
                result = ra_svc.request_remove(
                    assignment_id=aid,
                    user_id=user_id,
                    justification="Dormant role removal: role flagged as unused",
                )
                if result.get("status") in ("APPROVED", "AUTO_APPROVED", "PENDING_APPROVAL"):
                    submitted += 1
                else:
                    errors.append({"assignment_id": aid, "reason": result.get("message", "Unknown")})
            except Exception as e:
                errors.append({"assignment_id": aid, "reason": str(e)})

        return {"submitted": submitted, "skipped": skipped, "errors": errors}
