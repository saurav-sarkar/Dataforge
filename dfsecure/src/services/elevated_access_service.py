"""
DFSecure — Elevated Access Service
Manages firefighter/elevated access sessions: request, activate, expire, revoke.
"""
import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.models.elevated_access_session import DFSecureElevatedAccessSession
from src.models.role_assignment import DFSecureRoleAssignment

logger = logging.getLogger(__name__)

VALID_DURATIONS = {1, 2, 4, 8, 12, 24}


class ElevatedAccessService:
    def __init__(self, db: Session):
        self.db = db

    def request_elevated_access(
        self,
        connection_id: str,
        fusion_user_id: str,
        role_codes: list[str],
        justification: str,
        duration_hours: int,
        requested_by: str,
        ticket_reference: str | None = None,
    ) -> DFSecureElevatedAccessSession:
        """
        Create an elevated access session request.
        Goes through Railguard for approval (ELEVATED_ACCESS operation type).
        """
        if duration_hours not in VALID_DURATIONS:
            raise HTTPException(400, f"Invalid duration. Must be one of: {sorted(VALID_DURATIONS)}")

        if not role_codes:
            raise HTTPException(400, "At least one role code is required")

        # Check for existing active session for same user/connection
        existing = (
            self.db.query(DFSecureElevatedAccessSession)
            .filter(
                DFSecureElevatedAccessSession.connection_id == connection_id,
                DFSecureElevatedAccessSession.fusion_user_id == fusion_user_id,
                DFSecureElevatedAccessSession.status.in_(["ACTIVE", "PENDING_APPROVAL"]),
            )
            .first()
        )
        if existing:
            raise HTTPException(
                409,
                f"User already has an {existing.status.lower().replace('_', ' ')} elevated access session",
            )

        session = DFSecureElevatedAccessSession(
            id=str(uuid.uuid4()),
            connection_id=connection_id,
            fusion_user_id=fusion_user_id,
            role_codes=role_codes,
            justification=justification,
            ticket_reference=ticket_reference,
            duration_hours=duration_hours,
            status="PENDING_APPROVAL",
            requested_by=requested_by,
        )
        self.db.add(session)
        self.db.flush()

        # Route through Railguard
        try:
            from src.services.railguard_service import RailguardService
            rg = RailguardService(self.db)
            result = rg.evaluate(
                connection_id=connection_id,
                operation_type="ELEVATED_ACCESS",
                user_id=requested_by,
                payload={
                    "fusion_user_id": fusion_user_id,
                    "role_codes": role_codes,
                    "duration_hours": duration_hours,
                    "ticket_reference": ticket_reference,
                    "elevated_session_id": session.id,
                },
                justification=justification,
                risk_level="HIGH",
            )

            approval_id = result.get("approval_request_id")
            if approval_id:
                session.approval_request_id = approval_id

            # If auto-approved, activate immediately
            if result.get("status") == "AUTO_APPROVED":
                self._activate_session(session)

        except Exception as e:
            logger.warning("Railguard evaluation failed for elevated access: %s", e)
            # Still keep session as PENDING_APPROVAL

        self.db.flush()
        return session

    def activate_session(self, session_id: str, approved_by: str) -> DFSecureElevatedAccessSession:
        """Activate an approved elevated access session — creates time-bound role assignments."""
        session = self.db.query(DFSecureElevatedAccessSession).filter_by(id=session_id).first()
        if not session:
            raise HTTPException(404, "Elevated access session not found")
        if session.status != "PENDING_APPROVAL":
            raise HTTPException(400, f"Session is {session.status}, not PENDING_APPROVAL")

        session.approved_by = approved_by
        self._activate_session(session)
        self.db.flush()
        return session

    def _activate_session(self, session: DFSecureElevatedAccessSession) -> None:
        """Internal: start session, create time-bound role assignments."""
        now = datetime.now(timezone.utc)
        session.status = "ACTIVE"
        session.started_at = now
        session.expires_at = now + timedelta(hours=session.duration_hours)

        # Create time-bound role assignments for each elevated role
        from src.services.role_assignment_service import RoleAssignmentService
        ra_svc = RoleAssignmentService(self.db)

        for role_code in session.role_codes:
            try:
                ra_svc.request_assign(
                    connection_id=session.connection_id,
                    fusion_user_id=session.fusion_user_id,
                    role_code=role_code,
                    user_id=session.requested_by,
                    justification=f"[ELEVATED ACCESS] {session.justification}",
                    expires_at=session.expires_at,
                    expiry_action="REMOVE",
                )
            except Exception as e:
                logger.warning(
                    "Failed to create elevated role assignment: session=%s role=%s error=%s",
                    session.id, role_code, e,
                )

    def revoke_session(self, session_id: str, user_id: str) -> DFSecureElevatedAccessSession:
        """Revoke an active elevated access session early."""
        session = self.db.query(DFSecureElevatedAccessSession).filter_by(id=session_id).first()
        if not session:
            raise HTTPException(404, "Elevated access session not found")
        if session.status != "ACTIVE":
            raise HTTPException(400, f"Session is {session.status}, not ACTIVE")

        now = datetime.now(timezone.utc)
        session.status = "REVOKED"
        session.ended_at = now
        session.ended_reason = "MANUAL_REVOKE"

        # Remove the time-bound role assignments
        self._remove_session_roles(session, user_id)
        self.db.flush()
        return session

    def expire_active_sessions(self) -> int:
        """Expire all active sessions past their expires_at. Returns count."""
        now = datetime.now(timezone.utc)
        expired = (
            self.db.query(DFSecureElevatedAccessSession)
            .filter(
                DFSecureElevatedAccessSession.status == "ACTIVE",
                DFSecureElevatedAccessSession.expires_at.isnot(None),
                DFSecureElevatedAccessSession.expires_at <= now,
            )
            .all()
        )

        for session in expired:
            session.status = "EXPIRED"
            session.ended_at = now
            session.ended_reason = "AUTO_EXPIRED"
            logger.info(
                "Elevated session expired: id=%s user=%s roles=%s",
                session.id, session.fusion_user_id, session.role_codes,
            )

        if expired:
            self.db.flush()
        return len(expired)

    def _remove_session_roles(self, session: DFSecureElevatedAccessSession, user_id: str) -> None:
        """Remove role assignments created for this elevated session."""
        from src.services.role_assignment_service import RoleAssignmentService
        ra_svc = RoleAssignmentService(self.db)

        assignments = (
            self.db.query(DFSecureRoleAssignment)
            .filter(
                DFSecureRoleAssignment.connection_id == session.connection_id,
                DFSecureRoleAssignment.fusion_user_id == session.fusion_user_id,
                DFSecureRoleAssignment.role_code.in_(session.role_codes),
                DFSecureRoleAssignment.assignment_status == "ASSIGNED",
            )
            .all()
        )

        for a in assignments:
            try:
                ra_svc.request_remove(
                    assignment_id=a.id,
                    user_id=user_id,
                    justification=f"[ELEVATED ACCESS REVOKED] Session {session.id}",
                )
            except Exception as e:
                logger.warning("Failed to remove elevated role: assignment=%s error=%s", a.id, e)

    # ── Queries ────────────────────────────────────────

    def list_active(self, connection_id: str | None = None) -> list[DFSecureElevatedAccessSession]:
        q = self.db.query(DFSecureElevatedAccessSession).filter(
            DFSecureElevatedAccessSession.status == "ACTIVE",
        )
        if connection_id:
            q = q.filter(DFSecureElevatedAccessSession.connection_id == connection_id)
        return q.order_by(DFSecureElevatedAccessSession.expires_at.asc()).all()

    def list_history(
        self,
        connection_id: str | None = None,
        fusion_user_id: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[DFSecureElevatedAccessSession], int]:
        q = self.db.query(DFSecureElevatedAccessSession)
        if connection_id:
            q = q.filter(DFSecureElevatedAccessSession.connection_id == connection_id)
        if fusion_user_id:
            q = q.filter(DFSecureElevatedAccessSession.fusion_user_id == fusion_user_id)
        total = q.count()
        items = q.order_by(DFSecureElevatedAccessSession.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def get(self, session_id: str) -> DFSecureElevatedAccessSession | None:
        return self.db.query(DFSecureElevatedAccessSession).filter_by(id=session_id).first()

    def active_count(self, connection_id: str | None = None) -> int:
        q = self.db.query(DFSecureElevatedAccessSession).filter(
            DFSecureElevatedAccessSession.status == "ACTIVE",
        )
        if connection_id:
            q = q.filter(DFSecureElevatedAccessSession.connection_id == connection_id)
        return q.count()
