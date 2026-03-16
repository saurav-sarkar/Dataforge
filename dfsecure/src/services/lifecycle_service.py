"""
DFSecure — JML Leaver Lifecycle Service
Detects suspended/inactive Oracle Fusion users, flags them as leavers,
manages grace periods for auto-revocation, and detects movers.
"""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.fusion_user import DFSecureFusionUser
from src.models.role_assignment import DFSecureRoleAssignment

logger = logging.getLogger(__name__)

# Account statuses that indicate a user has left / been terminated
INACTIVE_STATUSES = {"INACTIVE", "SUSPENDED", "LOCKED", "TERMINATED", "DISABLED"}


class LifecycleService:
    def __init__(self, db: Session):
        self.db = db

    # ── Detection ──────────────────────────────────────────

    def detect_leavers(self, connection_id: str) -> list[DFSecureFusionUser]:
        """
        Scan fusion users for accounts whose account_status indicates termination.
        Transitions ACTIVE → LEAVER_DETECTED for newly detected leavers.
        Returns list of newly flagged users.
        """
        users = (
            self.db.query(DFSecureFusionUser)
            .filter(
                DFSecureFusionUser.connection_id == connection_id,
                DFSecureFusionUser.lifecycle_status == "ACTIVE",
                DFSecureFusionUser.account_status.in_(INACTIVE_STATUSES),
            )
            .all()
        )

        now = datetime.now(timezone.utc)
        flagged = []
        for user in users:
            user.lifecycle_status = "LEAVER_DETECTED"
            user.leaver_detected_at = now
            flagged.append(user)
            logger.info(
                "Leaver detected: user=%s username=%s status=%s connection=%s",
                user.id, user.username, user.account_status, connection_id,
            )

        if flagged:
            self.db.flush()
        return flagged

    # ── Grace Period Auto-Revoke ───────────────────────────

    def auto_revoke_past_grace(self, connection_id: str, grace_days: int) -> dict:
        """
        Auto-revoke roles for leavers whose grace period has elapsed.
        Only processes LEAVER_DETECTED users detected more than `grace_days` ago.
        Returns summary of revocations.
        """
        if grace_days < 0:
            grace_days = 0

        cutoff = datetime.now(timezone.utc) - timedelta(days=grace_days)
        users = (
            self.db.query(DFSecureFusionUser)
            .filter(
                DFSecureFusionUser.connection_id == connection_id,
                DFSecureFusionUser.lifecycle_status == "LEAVER_DETECTED",
                DFSecureFusionUser.leaver_detected_at.isnot(None),
                DFSecureFusionUser.leaver_detected_at <= cutoff,
            )
            .all()
        )

        total_revoked = 0
        for user in users:
            result = self.revoke_all_roles(user.id, user_id="system")
            total_revoked += result.get("revoked", 0)

        logger.info(
            "Grace-period auto-revoke: connection=%s grace_days=%d users=%d revoked=%d",
            connection_id, grace_days, len(users), total_revoked,
        )
        return {"users_processed": len(users), "total_revoked": total_revoked}

    # ── Mover Detection ───────────────────────────────────

    def detect_movers(self, connection_id: str, user_ids: list[str]) -> list[DFSecureFusionUser]:
        """
        Flag ACTIVE users whose roles changed externally as MOVER for review.
        Called by monitoring when unauthorized role changes are detected.
        """
        if not user_ids:
            return []

        users = (
            self.db.query(DFSecureFusionUser)
            .filter(
                DFSecureFusionUser.connection_id == connection_id,
                DFSecureFusionUser.id.in_(user_ids),
                DFSecureFusionUser.lifecycle_status == "ACTIVE",
            )
            .all()
        )

        now = datetime.now(timezone.utc)
        flagged = []
        for user in users:
            user.lifecycle_status = "MOVER"
            user.mover_detected_at = now
            flagged.append(user)
            logger.info(
                "Mover detected: user=%s username=%s connection=%s",
                user.id, user.username, connection_id,
            )

        if flagged:
            self.db.flush()
        return flagged

    def acknowledge_mover(self, fusion_user_id: str) -> dict:
        """Acknowledge a mover and return them to ACTIVE status."""
        user = self.db.query(DFSecureFusionUser).filter_by(id=fusion_user_id).first()
        if not user or user.lifecycle_status != "MOVER":
            return {"error": "User not found or not in MOVER status"}
        user.lifecycle_status = "ACTIVE"
        user.mover_detected_at = None
        self.db.flush()
        return {"status": "acknowledged", "username": user.username}

    # ── Queries ────────────────────────────────────────────

    def list_leavers(
        self,
        connection_id: str | None = None,
        lifecycle_status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[DFSecureFusionUser], int]:
        q = self.db.query(DFSecureFusionUser).filter(
            DFSecureFusionUser.lifecycle_status != "ACTIVE",
        )
        if connection_id:
            q = q.filter(DFSecureFusionUser.connection_id == connection_id)
        if lifecycle_status:
            q = q.filter(DFSecureFusionUser.lifecycle_status == lifecycle_status)
        total = q.count()
        items = q.order_by(DFSecureFusionUser.leaver_detected_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def get_active_role_count(self, fusion_user_id: str) -> int:
        return (
            self.db.query(func.count(DFSecureRoleAssignment.id))
            .filter(
                DFSecureRoleAssignment.fusion_user_id == fusion_user_id,
                DFSecureRoleAssignment.assignment_status == "ASSIGNED",
            )
            .scalar()
            or 0
        )

    # ── Actions ────────────────────────────────────────────

    def revoke_all_roles(self, fusion_user_id: str, user_id: str) -> dict:
        """
        Create Railguard removal requests for all active role assignments.
        Transitions LEAVER_DETECTED → ROLES_REVOKED.
        """
        user = self.db.query(DFSecureFusionUser).filter_by(id=fusion_user_id).first()
        if not user or user.lifecycle_status not in ("LEAVER_DETECTED",):
            return {"error": "User not found or not in LEAVER_DETECTED status"}

        assignments = (
            self.db.query(DFSecureRoleAssignment)
            .filter(
                DFSecureRoleAssignment.fusion_user_id == fusion_user_id,
                DFSecureRoleAssignment.assignment_status == "ASSIGNED",
            )
            .all()
        )

        if not assignments:
            user.lifecycle_status = "ROLES_REVOKED"
            user.roles_revocation_mode = "AUTO_REVOKE"
            self.db.flush()
            return {"revoked": 0, "message": "No active assignments to revoke"}

        from src.services.role_assignment_service import RoleAssignmentService
        ra_svc = RoleAssignmentService(self.db)

        revoked = 0
        for a in assignments:
            result = ra_svc.request_remove(
                assignment_id=a.id,
                user_id=user_id,
                justification=f"JML Leaver auto-revocation: user {user.username} account status {user.account_status}",
            )
            if result.get("status") in ("AUTO_APPROVED", "PENDING_APPROVAL", "APPROVED"):
                revoked += 1

        user.lifecycle_status = "ROLES_REVOKED"
        user.roles_revocation_mode = "AUTO_REVOKE"
        self.db.flush()

        logger.info(
            "Leaver roles revoked: user=%s username=%s revoked=%d/%d",
            fusion_user_id, user.username, revoked, len(assignments),
        )
        return {"revoked": revoked, "total_assignments": len(assignments)}

    def retain_roles(self, fusion_user_id: str, user_id: str) -> dict:
        """Mark leaver as RETAIN — keep roles, acknowledge risk."""
        user = self.db.query(DFSecureFusionUser).filter_by(id=fusion_user_id).first()
        if not user or user.lifecycle_status not in ("LEAVER_DETECTED",):
            return {"error": "User not found or not in LEAVER_DETECTED status"}
        user.roles_revocation_mode = "RETAIN"
        self.db.flush()
        return {"status": "retained", "username": user.username}

    def archive_leaver(self, fusion_user_id: str) -> dict:
        """Move a revoked leaver to ARCHIVED status."""
        user = self.db.query(DFSecureFusionUser).filter_by(id=fusion_user_id).first()
        if not user or user.lifecycle_status not in ("ROLES_REVOKED",):
            return {"error": "User not found or not in ROLES_REVOKED status"}
        user.lifecycle_status = "ARCHIVED"
        self.db.flush()
        return {"status": "archived", "username": user.username}

    # ── Dashboard Stats ────────────────────────────────────

    def dashboard_stats(self, connection_id: str | None = None) -> dict:
        q = self.db.query(DFSecureFusionUser)
        if connection_id:
            q = q.filter(DFSecureFusionUser.connection_id == connection_id)

        active = q.filter(DFSecureFusionUser.lifecycle_status == "ACTIVE").count()
        leaver_detected = q.filter(DFSecureFusionUser.lifecycle_status == "LEAVER_DETECTED").count()
        mover = q.filter(DFSecureFusionUser.lifecycle_status == "MOVER").count()
        roles_revoked = q.filter(DFSecureFusionUser.lifecycle_status == "ROLES_REVOKED").count()
        archived = q.filter(DFSecureFusionUser.lifecycle_status == "ARCHIVED").count()

        return {
            "active": active,
            "leaver_detected": leaver_detected,
            "mover": mover,
            "roles_revoked": roles_revoked,
            "archived": archived,
            "total_pending_review": leaver_detected + mover,
        }
