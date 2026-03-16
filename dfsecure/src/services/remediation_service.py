"""
DFSecure — Remediation Service
SoD violation remediation workflow: assign action, execute removal, link controls, accept risk.
"""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.models.sod_rule import DFSecureSoDViolation
from src.models.mitigating_control import DFSecureMitigatingControl

logger = logging.getLogger(__name__)

VALID_ACTIONS = {"REMOVE_ROLE_A", "REMOVE_ROLE_B", "REASSIGN_ROLE_A", "REASSIGN_ROLE_B", "ADD_MITIGATING_CONTROL", "ACCEPT_RISK", "DEFER"}
VALID_STATUSES = {"OPEN", "IN_REMEDIATION", "REMEDIATED", "ACCEPTED", "DEFERRED"}
SEED_DIR = Path(__file__).parent.parent.parent / "seed_data"


class RemediationService:
    def __init__(self, db: Session):
        self.db = db

    # ── Remediation Actions ─────────────────────────────

    def assign_action(
        self,
        violation_id: str,
        user_id: str,
        action: str,
        deadline: str | None = None,
        assigned_to: str | None = None,
        justification: str | None = None,
        mitigating_control_id: str | None = None,
    ) -> DFSecureSoDViolation:
        v = self._get_violation(violation_id)

        if action not in VALID_ACTIONS:
            raise HTTPException(status_code=400, detail=f"Invalid action: {action}")

        if action == "ACCEPT_RISK" and not justification:
            raise HTTPException(status_code=400, detail="Justification required for risk acceptance")

        if action == "ADD_MITIGATING_CONTROL" and not mitigating_control_id:
            raise HTTPException(status_code=400, detail="Mitigating control ID required")

        v.remediation_action = action
        v.remediation_status = "IN_REMEDIATION"
        v.remediation_assigned_to = assigned_to or user_id

        if deadline:
            from datetime import date as date_type
            v.remediation_deadline = date_type.fromisoformat(deadline)

        if action == "ACCEPT_RISK":
            v.remediation_status = "ACCEPTED"
            v.risk_acceptance_justification = justification
            v.risk_accepted_by = user_id
            v.remediation_completed_at = datetime.now(timezone.utc)

        if action == "DEFER":
            v.remediation_status = "DEFERRED"

        if mitigating_control_id:
            # Validate control exists
            ctrl = self.db.query(DFSecureMitigatingControl).filter_by(id=mitigating_control_id).first()
            if not ctrl:
                raise HTTPException(status_code=404, detail="Mitigating control not found")
            v.mitigating_control_id = mitigating_control_id

        self.db.flush()

        # Auto-remediation: if REMOVE_ROLE_A/B, create Railguard removal request
        if action in ("REMOVE_ROLE_A", "REMOVE_ROLE_B"):
            self._auto_remediate(v, user_id)

        return v

    def update_status(self, violation_id: str, status: str) -> DFSecureSoDViolation:
        v = self._get_violation(violation_id)
        if status not in VALID_STATUSES:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
        v.remediation_status = status
        if status == "REMEDIATED":
            v.remediation_completed_at = datetime.now(timezone.utc)
        self.db.flush()
        return v

    def complete_remediation(self, violation_id: str) -> DFSecureSoDViolation:
        v = self._get_violation(violation_id)
        v.remediation_status = "REMEDIATED"
        v.remediation_completed_at = datetime.now(timezone.utc)
        self.db.flush()
        return v

    def _auto_remediate(self, violation: DFSecureSoDViolation, user_id: str) -> None:
        """Create a Railguard removal request for auto-remediation."""
        try:
            role_to_remove = violation.role_code_a if violation.remediation_action == "REMOVE_ROLE_A" else violation.role_code_b

            # Find the role assignment to remove
            from src.models.role_assignment import DFSecureRoleAssignment
            assignment = (
                self.db.query(DFSecureRoleAssignment)
                .filter(
                    DFSecureRoleAssignment.fusion_user_id == violation.fusion_user_id,
                    DFSecureRoleAssignment.role_code == role_to_remove,
                    DFSecureRoleAssignment.assignment_status == "ASSIGNED",
                )
                .first()
            )

            if assignment:
                from src.services.role_assignment_service import RoleAssignmentService
                ra_svc = RoleAssignmentService(self.db)
                ra_svc.request_remove(
                    assignment_id=assignment.id,
                    user_id=user_id,
                    justification=f"Auto-remediation: SoD violation {violation.id} — removing {role_to_remove}",
                )
                logger.info("Auto-remediation: created removal request for %s", role_to_remove)
        except Exception as e:
            logger.warning("Auto-remediation failed for violation %s: %s", violation.id, e)

    def _get_violation(self, violation_id: str) -> DFSecureSoDViolation:
        v = self.db.query(DFSecureSoDViolation).filter_by(id=violation_id).first()
        if not v:
            raise HTTPException(status_code=404, detail="SoD violation not found")
        return v

    # ── Mitigating Controls CRUD ────────────────────────

    def list_controls(
        self, is_active: bool | None = None, skip: int = 0, limit: int = 100,
    ) -> tuple[list[DFSecureMitigatingControl], int]:
        q = self.db.query(DFSecureMitigatingControl)
        if is_active is not None:
            q = q.filter(DFSecureMitigatingControl.is_active == is_active)
        total = q.count()
        items = q.order_by(DFSecureMitigatingControl.name).offset(skip).limit(limit).all()
        return items, total

    def create_control(self, data: dict, user_id: str) -> DFSecureMitigatingControl:
        ctrl = DFSecureMitigatingControl(
            name=data["name"],
            description=data.get("description"),
            control_type=data.get("control_type", "DETECTIVE"),
            frequency=data.get("frequency", "MONTHLY"),
            owner_user_id=data.get("owner_user_id"),
            sox_control_id=data.get("sox_control_id"),
            created_by=user_id,
        )
        self.db.add(ctrl)
        self.db.flush()
        return ctrl

    def update_control(self, control_id: str, data: dict) -> DFSecureMitigatingControl:
        ctrl = self.db.query(DFSecureMitigatingControl).filter_by(id=control_id).first()
        if not ctrl:
            raise HTTPException(status_code=404, detail="Mitigating control not found")
        for field in ("name", "description", "control_type", "frequency", "owner_user_id", "sox_control_id", "is_active"):
            if field in data and data[field] is not None:
                setattr(ctrl, field, data[field])
        self.db.flush()
        return ctrl

    def delete_control(self, control_id: str) -> None:
        ctrl = self.db.query(DFSecureMitigatingControl).filter_by(id=control_id).first()
        if not ctrl:
            raise HTTPException(status_code=404, detail="Mitigating control not found")
        self.db.delete(ctrl)
        self.db.flush()

    def seed_controls(self) -> dict:
        """Seed mitigating controls from JSON."""
        seed_file = SEED_DIR / "mitigating_controls.json"
        if not seed_file.exists():
            return {"created": 0}

        controls_data = json.loads(seed_file.read_text(encoding="utf-8"))
        created = 0
        for c in controls_data:
            existing = self.db.query(DFSecureMitigatingControl).filter_by(name=c["name"]).first()
            if not existing:
                ctrl = DFSecureMitigatingControl(
                    name=c["name"],
                    description=c.get("description"),
                    control_type=c.get("control_type", "DETECTIVE"),
                    frequency=c.get("frequency", "MONTHLY"),
                    sox_control_id=c.get("sox_control_id"),
                )
                self.db.add(ctrl)
                created += 1
        self.db.flush()
        return {"created": created}
