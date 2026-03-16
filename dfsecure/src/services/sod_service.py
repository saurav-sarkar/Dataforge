"""
DFSecure — Segregation of Duties (SoD) Service
CRUD for SoD rules, conflict detection, seed from JSON.
"""
import json
import logging
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.models.sod_rule import DFSecureSoDRule, DFSecureSoDViolation
from src.models.role_assignment import DFSecureRoleAssignment

logger = logging.getLogger(__name__)

SEED_DIR = Path(__file__).parent.parent.parent / "seed_data"


class SoDService:
    def __init__(self, db: Session):
        self.db = db

    # ── Rules CRUD ────────────────────────────────────

    def list_rules(
        self,
        category: str | None = None,
        severity: str | None = None,
        is_active: bool | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[DFSecureSoDRule], int]:
        q = self.db.query(DFSecureSoDRule)
        if category:
            q = q.filter(DFSecureSoDRule.category == category)
        if severity:
            q = q.filter(DFSecureSoDRule.severity == severity)
        if is_active is not None:
            q = q.filter(DFSecureSoDRule.is_active == is_active)
        total = q.count()
        items = q.order_by(DFSecureSoDRule.severity.desc(), DFSecureSoDRule.name).offset(skip).limit(limit).all()
        return items, total

    def get_rule(self, rule_id: str) -> DFSecureSoDRule:
        rule = self.db.query(DFSecureSoDRule).filter(DFSecureSoDRule.id == rule_id).first()
        if not rule:
            raise HTTPException(status_code=404, detail="SoD rule not found")
        return rule

    def create_rule(self, data: dict) -> DFSecureSoDRule:
        # Normalize: always store alphabetically to prevent duplicate A/B vs B/A
        a, b = sorted([data["role_code_a"], data["role_code_b"]])
        rule = DFSecureSoDRule(
            name=data["name"],
            description=data.get("description"),
            role_code_a=a,
            role_code_b=b,
            severity=data.get("severity", "HIGH"),
            category=data.get("category"),
            is_seeded=data.get("is_seeded", False),
            is_active=True,
        )
        self.db.add(rule)
        self.db.flush()
        return rule

    def update_rule(self, rule_id: str, data: dict) -> DFSecureSoDRule:
        rule = self.get_rule(rule_id)
        for field in ("name", "description", "severity", "category", "is_active"):
            if field in data and data[field] is not None:
                setattr(rule, field, data[field])
        if "role_code_a" in data and "role_code_b" in data:
            a, b = sorted([data["role_code_a"], data["role_code_b"]])
            rule.role_code_a = a
            rule.role_code_b = b
        self.db.flush()
        return rule

    def delete_rule(self, rule_id: str) -> None:
        rule = self.get_rule(rule_id)
        self.db.delete(rule)
        self.db.flush()

    # ── Pre-Provisioning SoD Check (v2) ──────────────

    def pre_check(
        self,
        fusion_user_id: str,
        role_code: str,
        connection_id: str | None = None,
    ) -> list[dict]:
        """
        Check if assigning `role_code` to `fusion_user_id` would violate any SoD rules.
        Returns list of conflict dicts (empty = safe to proceed).
        """
        # Get user's currently assigned roles
        q = self.db.query(DFSecureRoleAssignment.role_code).filter(
            DFSecureRoleAssignment.fusion_user_id == fusion_user_id,
            DFSecureRoleAssignment.assignment_status.in_(["ASSIGNED", "APPROVED", "PENDING_APPROVAL"]),
        )
        if connection_id:
            q = q.filter(DFSecureRoleAssignment.connection_id == connection_id)

        existing_roles = {r.role_code for r in q.all()}
        existing_roles.add(role_code)  # include the proposed role

        if len(existing_roles) < 2:
            return []

        # Get active rules where either side matches the proposed role
        rules = self.db.query(DFSecureSoDRule).filter(
            DFSecureSoDRule.is_active.is_(True),
            (
                (DFSecureSoDRule.role_code_a == role_code) |
                (DFSecureSoDRule.role_code_b == role_code)
            ),
        ).all()

        conflicts = []
        for rule in rules:
            if rule.role_code_a in existing_roles and rule.role_code_b in existing_roles:
                conflicts.append({
                    "rule_id": rule.id,
                    "rule_name": rule.name,
                    "role_code_a": rule.role_code_a,
                    "role_code_b": rule.role_code_b,
                    "severity": rule.severity,
                    "category": rule.category,
                    "description": rule.description,
                })

        return conflicts

    # ── Simulation / What-If ─────────────────────────

    def simulate(
        self,
        fusion_user_id: str,
        proposed_role_codes: list[str],
        connection_id: str | None = None,
    ) -> dict:
        """
        Simulate assigning proposed_role_codes to a user.
        Returns conflicts that WOULD occur (existing + proposed combined).
        Does NOT persist anything — pure read-only analysis.
        """
        # Get user's currently assigned roles
        q = self.db.query(DFSecureRoleAssignment.role_code).filter(
            DFSecureRoleAssignment.fusion_user_id == fusion_user_id,
            DFSecureRoleAssignment.assignment_status.in_(["ASSIGNED", "APPROVED", "PENDING_APPROVAL"]),
        )
        if connection_id:
            q = q.filter(DFSecureRoleAssignment.connection_id == connection_id)

        existing_roles = {r.role_code for r in q.all()}
        combined_roles = existing_roles | set(proposed_role_codes)

        if len(combined_roles) < 2:
            return {
                "fusion_user_id": fusion_user_id,
                "existing_roles": sorted(existing_roles),
                "proposed_roles": proposed_role_codes,
                "combined_roles": sorted(combined_roles),
                "conflicts": [],
                "new_conflicts": [],
                "would_violate": False,
                "total_conflicts": 0,
                "new_conflict_count": 0,
            }

        # Get all active SoD rules
        rules = self.db.query(DFSecureSoDRule).filter(
            DFSecureSoDRule.is_active.is_(True)
        ).all()

        # Check conflicts with combined role set (existing + proposed)
        all_conflicts = []
        new_conflicts = []
        for rule in rules:
            if rule.role_code_a in combined_roles and rule.role_code_b in combined_roles:
                conflict = {
                    "rule_id": rule.id,
                    "rule_name": rule.name,
                    "role_code_a": rule.role_code_a,
                    "role_code_b": rule.role_code_b,
                    "severity": rule.severity,
                    "category": rule.category,
                    "description": rule.description,
                }
                all_conflicts.append(conflict)
                # Is this a NEW conflict introduced by the proposed roles?
                is_new = not (rule.role_code_a in existing_roles and rule.role_code_b in existing_roles)
                if is_new:
                    new_conflicts.append(conflict)

        return {
            "fusion_user_id": fusion_user_id,
            "existing_roles": sorted(existing_roles),
            "proposed_roles": proposed_role_codes,
            "combined_roles": sorted(combined_roles),
            "conflicts": all_conflicts,
            "new_conflicts": new_conflicts,
            "would_violate": len(new_conflicts) > 0,
            "total_conflicts": len(all_conflicts),
            "new_conflict_count": len(new_conflicts),
        }

    # ── Conflict Detection ────────────────────────────

    def check_user_conflicts(
        self, fusion_user_id: str, connection_id: str | None = None
    ) -> list[dict]:
        """Check a single user's assigned roles against all active SoD rules."""
        # Get user's assigned roles
        q = self.db.query(DFSecureRoleAssignment.role_code).filter(
            DFSecureRoleAssignment.fusion_user_id == fusion_user_id,
            DFSecureRoleAssignment.assignment_status == "ASSIGNED",
        )
        if connection_id:
            q = q.filter(DFSecureRoleAssignment.connection_id == connection_id)

        user_roles = {r.role_code for r in q.all()}
        if len(user_roles) < 2:
            return []

        # Get active rules
        rules = self.db.query(DFSecureSoDRule).filter(
            DFSecureSoDRule.is_active.is_(True)
        ).all()

        violations = []
        for rule in rules:
            if rule.role_code_a in user_roles and rule.role_code_b in user_roles:
                violations.append({
                    "rule_id": rule.id,
                    "rule_name": rule.name,
                    "role_code_a": rule.role_code_a,
                    "role_code_b": rule.role_code_b,
                    "severity": rule.severity,
                    "category": rule.category,
                    "description": rule.description,
                })

        return violations

    def run_scan_sod_check(
        self, scan_id: str, fusion_user_ids: list[str], connection_id: str | None = None
    ) -> list[DFSecureSoDViolation]:
        """Run SoD checks for all users in a scan, create violation records."""
        all_violations = []

        for uid in fusion_user_ids:
            conflicts = self.check_user_conflicts(uid, connection_id)
            for conflict in conflicts:
                violation = DFSecureSoDViolation(
                    scan_id=scan_id,
                    fusion_user_id=uid,
                    sod_rule_id=conflict["rule_id"],
                    role_code_a=conflict["role_code_a"],
                    role_code_b=conflict["role_code_b"],
                    severity=conflict["severity"],
                    status="OPEN",
                )
                self.db.add(violation)
                all_violations.append(violation)

        self.db.flush()
        return all_violations

    # ── Violations ────────────────────────────────────

    def list_violations(
        self,
        scan_id: str | None = None,
        fusion_user_id: str | None = None,
        severity: str | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[DFSecureSoDViolation], int]:
        q = self.db.query(DFSecureSoDViolation)
        if scan_id:
            q = q.filter(DFSecureSoDViolation.scan_id == scan_id)
        if fusion_user_id:
            q = q.filter(DFSecureSoDViolation.fusion_user_id == fusion_user_id)
        if severity:
            q = q.filter(DFSecureSoDViolation.severity == severity)
        if status:
            q = q.filter(DFSecureSoDViolation.status == status)
        total = q.count()
        items = q.order_by(DFSecureSoDViolation.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def acknowledge_violation(self, violation_id: str, user_id: str, notes: str | None = None) -> DFSecureSoDViolation:
        v = self.db.query(DFSecureSoDViolation).filter(DFSecureSoDViolation.id == violation_id).first()
        if not v:
            raise HTTPException(status_code=404, detail="SoD violation not found")
        v.status = "ACKNOWLEDGED"
        v.acknowledged_by = user_id
        v.mitigation_notes = notes
        self.db.flush()
        return v

    def mitigate_violation(self, violation_id: str, user_id: str, notes: str) -> DFSecureSoDViolation:
        v = self.db.query(DFSecureSoDViolation).filter(DFSecureSoDViolation.id == violation_id).first()
        if not v:
            raise HTTPException(status_code=404, detail="SoD violation not found")
        v.status = "MITIGATED"
        v.acknowledged_by = user_id
        v.mitigation_notes = notes
        self.db.flush()
        return v

    # ── Seed ──────────────────────────────────────────

    def seed(self) -> dict:
        """Seed SoD rules from built-in JSON."""
        seed_file = SEED_DIR / "sod_rules.json"
        if not seed_file.exists():
            logger.warning("Seed file not found: %s", seed_file)
            return {"created": 0, "updated": 0}

        rules_data = json.loads(seed_file.read_text(encoding="utf-8"))
        created = 0
        updated = 0

        for r_data in rules_data:
            a, b = sorted([r_data["role_code_a"], r_data["role_code_b"]])
            existing = self.db.query(DFSecureSoDRule).filter(
                DFSecureSoDRule.role_code_a == a,
                DFSecureSoDRule.role_code_b == b,
            ).first()

            if existing:
                existing.name = r_data.get("name", existing.name)
                existing.description = r_data.get("description", existing.description)
                existing.severity = r_data.get("severity", existing.severity)
                existing.category = r_data.get("category", existing.category)
                updated += 1
            else:
                r_data["is_seeded"] = True
                r_data["role_code_a"] = a
                r_data["role_code_b"] = b
                self.create_rule(r_data)
                created += 1

        self.db.flush()
        return {"created": created, "updated": updated}
