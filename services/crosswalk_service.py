"""
DataForge AI — Crosswalk Mapping Service.

Phase 4 of Reference Data Framework:
CRUD + approval workflow for source-to-Fusion target code mappings.
"""

from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from src.models.ref_crosswalk_models import CrosswalkRule, CrosswalkSet

import structlog

logger = structlog.get_logger(__name__)


class CrosswalkService:
    """Service for managing crosswalk sets and rules."""

    def __init__(self, db: Session):
        self.db = db

    # ====================================================================
    # CrosswalkSet CRUD
    # ====================================================================

    def list_sets(
        self,
        project_id: str,
        status: Optional[str] = None,
        object_name: Optional[str] = None,
        source_system: Optional[str] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict[str, Any]], int]:
        """List crosswalk sets for a project with optional filters."""
        query = self.db.query(CrosswalkSet).filter(
            CrosswalkSet.project_id == project_id
        )

        if status:
            query = query.filter(CrosswalkSet.status == status)
        if object_name:
            query = query.filter(CrosswalkSet.object_name == object_name)
        if source_system:
            query = query.filter(CrosswalkSet.source_system == source_system)
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(
                    CrosswalkSet.crosswalk_key.ilike(pattern),
                    CrosswalkSet.display_name.ilike(pattern),
                    CrosswalkSet.description.ilike(pattern),
                )
            )

        total = query.count()
        sets = query.order_by(CrosswalkSet.created_at.desc()).offset(skip).limit(limit).all()

        results = []
        for s in sets:
            stats = self._get_set_stats(s.id)
            results.append({
                **{c.key: getattr(s, c.key) for c in s.__table__.columns},
                "rule_count": stats["total_rules"],
                "approved_count": stats["approved_count"],
                "pending_count": stats["pending_count"],
                "unmapped_count": stats["unmapped_count"],
            })

        return results, total

    def get_set(self, set_id: str) -> Optional[CrosswalkSet]:
        """Get a crosswalk set by ID."""
        return self.db.query(CrosswalkSet).filter(CrosswalkSet.id == set_id).first()

    def create_set(self, data: dict[str, Any]) -> CrosswalkSet:
        """Create a new crosswalk set."""
        # Check uniqueness
        existing = (
            self.db.query(CrosswalkSet)
            .filter(
                CrosswalkSet.project_id == data["project_id"],
                CrosswalkSet.crosswalk_key == data["crosswalk_key"],
            )
            .first()
        )
        if existing:
            raise ValueError(
                f"Crosswalk set '{data['crosswalk_key']}' already exists for this project"
            )

        cw_set = CrosswalkSet(**data)
        self.db.add(cw_set)
        self.db.commit()
        self.db.refresh(cw_set)

        logger.info(
            "crosswalk_set_created",
            crosswalk_set_id=cw_set.id,
            crosswalk_key=cw_set.crosswalk_key,
            project_id=cw_set.project_id,
        )
        return cw_set

    def update_set(self, set_id: str, data: dict[str, Any]) -> CrosswalkSet:
        """Update a crosswalk set."""
        cw_set = self.get_set(set_id)
        if not cw_set:
            raise ValueError(f"Crosswalk set not found: {set_id}")
        if cw_set.is_locked:
            raise ValueError("Cannot modify a locked crosswalk set")

        for key, value in data.items():
            if value is not None and hasattr(cw_set, key):
                setattr(cw_set, key, value)

        self.db.commit()
        self.db.refresh(cw_set)
        return cw_set

    def delete_set(self, set_id: str) -> bool:
        """Delete a crosswalk set and all its rules."""
        cw_set = self.get_set(set_id)
        if not cw_set:
            raise ValueError(f"Crosswalk set not found: {set_id}")
        if cw_set.is_locked:
            raise ValueError("Cannot delete a locked crosswalk set")

        self.db.delete(cw_set)
        self.db.commit()
        logger.info("crosswalk_set_deleted", crosswalk_set_id=set_id)
        return True

    def get_set_stats(self, set_id: str) -> dict[str, Any]:
        """Get statistics for a crosswalk set."""
        cw_set = self.get_set(set_id)
        if not cw_set:
            raise ValueError(f"Crosswalk set not found: {set_id}")
        stats = self._get_set_stats(set_id)
        stats["crosswalk_set_id"] = set_id
        return stats

    # ====================================================================
    # CrosswalkRule CRUD
    # ====================================================================

    def list_rules(
        self,
        crosswalk_set_id: str,
        approval_status: Optional[str] = None,
        suggested_by: Optional[str] = None,
        unmapped_only: bool = False,
        search: Optional[str] = None,
        active_only: bool = True,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[CrosswalkRule], int]:
        """List rules within a crosswalk set."""
        query = self.db.query(CrosswalkRule).filter(
            CrosswalkRule.crosswalk_set_id == crosswalk_set_id
        )

        if active_only:
            query = query.filter(CrosswalkRule.is_active == True)  # noqa: E712
        if approval_status:
            query = query.filter(CrosswalkRule.approval_status == approval_status)
        if suggested_by:
            query = query.filter(CrosswalkRule.suggested_by == suggested_by)
        if unmapped_only:
            query = query.filter(CrosswalkRule.target_code.is_(None))
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(
                    CrosswalkRule.source_code.ilike(pattern),
                    CrosswalkRule.source_label.ilike(pattern),
                    CrosswalkRule.target_code.ilike(pattern),
                    CrosswalkRule.target_label.ilike(pattern),
                )
            )

        total = query.count()
        rules = (
            query.order_by(CrosswalkRule.sort_order, CrosswalkRule.source_code)
            .offset(skip)
            .limit(limit)
            .all()
        )

        return rules, total

    def get_rule(self, rule_id: str) -> Optional[CrosswalkRule]:
        """Get a crosswalk rule by ID."""
        return self.db.query(CrosswalkRule).filter(CrosswalkRule.id == rule_id).first()

    def create_rule(self, crosswalk_set_id: str, data: dict[str, Any]) -> CrosswalkRule:
        """Create a new crosswalk rule."""
        cw_set = self.get_set(crosswalk_set_id)
        if not cw_set:
            raise ValueError(f"Crosswalk set not found: {crosswalk_set_id}")
        if cw_set.is_locked:
            raise ValueError("Cannot add rules to a locked crosswalk set")

        # Check uniqueness
        existing = (
            self.db.query(CrosswalkRule)
            .filter(
                CrosswalkRule.crosswalk_set_id == crosswalk_set_id,
                CrosswalkRule.source_code == data["source_code"],
            )
            .first()
        )
        if existing:
            raise ValueError(
                f"Source code '{data['source_code']}' already exists in this crosswalk set"
            )

        rule = CrosswalkRule(crosswalk_set_id=crosswalk_set_id, **data)
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def bulk_create_rules(
        self, crosswalk_set_id: str, rules_data: list[dict[str, Any]]
    ) -> tuple[int, int]:
        """Bulk create rules. Returns (created_count, skipped_count)."""
        cw_set = self.get_set(crosswalk_set_id)
        if not cw_set:
            raise ValueError(f"Crosswalk set not found: {crosswalk_set_id}")
        if cw_set.is_locked:
            raise ValueError("Cannot add rules to a locked crosswalk set")

        # Get existing source codes for dedup
        existing_codes = set(
            row[0]
            for row in self.db.query(CrosswalkRule.source_code)
            .filter(CrosswalkRule.crosswalk_set_id == crosswalk_set_id)
            .all()
        )

        created = 0
        skipped = 0
        for data in rules_data:
            if data["source_code"] in existing_codes:
                skipped += 1
                continue
            rule = CrosswalkRule(crosswalk_set_id=crosswalk_set_id, **data)
            self.db.add(rule)
            existing_codes.add(data["source_code"])
            created += 1

        self.db.commit()
        logger.info(
            "crosswalk_rules_bulk_created",
            crosswalk_set_id=crosswalk_set_id,
            created=created,
            skipped=skipped,
        )
        return created, skipped

    def update_rule(self, rule_id: str, data: dict[str, Any]) -> CrosswalkRule:
        """Update a crosswalk rule."""
        rule = self.get_rule(rule_id)
        if not rule:
            raise ValueError(f"Crosswalk rule not found: {rule_id}")

        # Check if set is locked
        cw_set = self.get_set(rule.crosswalk_set_id)
        if cw_set and cw_set.is_locked:
            raise ValueError("Cannot modify rules in a locked crosswalk set")

        for key, value in data.items():
            if value is not None and hasattr(rule, key):
                setattr(rule, key, value)

        # Reset approval if target changed
        if "target_code" in data:
            rule.approval_status = "PENDING"
            rule.approved_by = None
            rule.approved_at = None

        self.db.commit()
        self.db.refresh(rule)
        return rule

    def delete_rule(self, rule_id: str) -> bool:
        """Delete a crosswalk rule."""
        rule = self.get_rule(rule_id)
        if not rule:
            raise ValueError(f"Crosswalk rule not found: {rule_id}")

        cw_set = self.get_set(rule.crosswalk_set_id)
        if cw_set and cw_set.is_locked:
            raise ValueError("Cannot delete rules from a locked crosswalk set")

        self.db.delete(rule)
        self.db.commit()
        return True

    # ====================================================================
    # Approval workflow
    # ====================================================================

    def approve_rule(
        self,
        rule_id: str,
        approval_status: str,
        user_id: str,
        rejection_reason: Optional[str] = None,
    ) -> CrosswalkRule:
        """Approve or reject a single crosswalk rule."""
        if approval_status not in ("APPROVED", "REJECTED"):
            raise ValueError("approval_status must be APPROVED or REJECTED")
        if approval_status == "REJECTED" and not rejection_reason:
            raise ValueError("rejection_reason is required when rejecting")

        rule = self.get_rule(rule_id)
        if not rule:
            raise ValueError(f"Crosswalk rule not found: {rule_id}")

        rule.approval_status = approval_status
        rule.approved_by = user_id
        rule.approved_at = datetime.now(timezone.utc)
        if approval_status == "REJECTED":
            rule.rejection_reason = rejection_reason
        else:
            rule.rejection_reason = None

        self.db.commit()
        self.db.refresh(rule)
        return rule

    def bulk_approve_rules(
        self,
        rule_ids: list[str],
        approval_status: str,
        user_id: str,
        rejection_reason: Optional[str] = None,
    ) -> int:
        """Bulk approve/reject rules. Returns count updated."""
        if approval_status not in ("APPROVED", "REJECTED"):
            raise ValueError("approval_status must be APPROVED or REJECTED")

        now = datetime.now(timezone.utc)
        count = (
            self.db.query(CrosswalkRule)
            .filter(CrosswalkRule.id.in_(rule_ids))
            .update(
                {
                    CrosswalkRule.approval_status: approval_status,
                    CrosswalkRule.approved_by: user_id,
                    CrosswalkRule.approved_at: now,
                    CrosswalkRule.rejection_reason: rejection_reason
                    if approval_status == "REJECTED"
                    else None,
                },
                synchronize_session="fetch",
            )
        )

        self.db.commit()
        logger.info(
            "crosswalk_rules_bulk_approved",
            count=count,
            approval_status=approval_status,
        )
        return count

    # ====================================================================
    # Lookup helpers (for rule execution pipeline)
    # ====================================================================

    def lookup_target(
        self,
        crosswalk_set_id: str,
        source_code: str,
    ) -> Optional[str]:
        """Look up a target code for a source code. Returns None if unmapped."""
        rule = (
            self.db.query(CrosswalkRule)
            .filter(
                CrosswalkRule.crosswalk_set_id == crosswalk_set_id,
                CrosswalkRule.source_code == source_code,
                CrosswalkRule.is_active == True,  # noqa: E712
                CrosswalkRule.approval_status == "APPROVED",
            )
            .first()
        )
        return rule.target_code if rule else None

    def lookup_target_by_key(
        self,
        project_id: str,
        crosswalk_key: str,
        source_code: str,
    ) -> Optional[str]:
        """Look up a target code using crosswalk key. Returns None if unmapped."""
        cw_set = (
            self.db.query(CrosswalkSet)
            .filter(
                CrosswalkSet.project_id == project_id,
                CrosswalkSet.crosswalk_key == crosswalk_key,
                CrosswalkSet.status == "ACTIVE",
            )
            .first()
        )
        if not cw_set:
            return None
        return self.lookup_target(cw_set.id, source_code)

    # ====================================================================
    # Internal helpers
    # ====================================================================

    def _get_set_stats(self, set_id: str) -> dict[str, Any]:
        """Compute stats for a crosswalk set."""
        base = self.db.query(CrosswalkRule).filter(
            CrosswalkRule.crosswalk_set_id == set_id,
            CrosswalkRule.is_active == True,  # noqa: E712
        )

        total = base.count()
        mapped = base.filter(CrosswalkRule.target_code.isnot(None)).count()
        unmapped = total - mapped
        approved = base.filter(CrosswalkRule.approval_status == "APPROVED").count()
        pending = base.filter(CrosswalkRule.approval_status == "PENDING").count()
        rejected = base.filter(CrosswalkRule.approval_status == "REJECTED").count()
        ai_suggested = base.filter(CrosswalkRule.suggested_by == "AI").count()
        user_created = base.filter(CrosswalkRule.suggested_by == "USER").count()
        avg_conf = base.with_entities(func.avg(CrosswalkRule.confidence_score)).scalar()

        return {
            "total_rules": total,
            "mapped_count": mapped,
            "unmapped_count": unmapped,
            "approved_count": approved,
            "pending_count": pending,
            "rejected_count": rejected,
            "ai_suggested_count": ai_suggested,
            "user_created_count": user_created,
            "avg_confidence": float(avg_conf) if avg_conf else None,
            "completion_pct": round((mapped / total * 100), 1) if total > 0 else 0.0,
            "approval_pct": round((approved / total * 100), 1) if total > 0 else 0.0,
        }
