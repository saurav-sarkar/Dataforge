"""
Rule Issue Generation Service — Auto-create governance issues from rule execution results.

Creates one Issue per failing column (pass_rate < 100%) from a completed RuleExecutionRun.
Follows the pattern from qualification_scoring_service.py → _create_issues().
"""
import logging
from typing import Dict, Any, List
from uuid import UUID

from sqlalchemy import func as sqlfunc
from sqlalchemy.orm import Session

from src.models.governance_models import IssueSource, IssueSeverity, IssueType, IssueStatus
from src.models.rules_engine_models import RuleExecution, RuleExecutionDetail, RuleExecutionRun
from src.models.rule_model import Rule

logger = logging.getLogger(__name__)


class RuleIssueGenerationService:
    """Auto-create governance issues from rule execution column summaries."""

    def __init__(self, db: Session):
        self.db = db

    def create_issues_from_run(
        self,
        run_id: UUID,
        created_by: str = "SYSTEM",
    ) -> Dict[str, Any]:
        """
        Fetch column summary for a completed run, create one Issue per failing column.

        Returns:
            {
                issues_created: int,
                issue_ids: list[str],
                skipped_healthy: int,
                skipped_duplicate: int,
            }
        """
        from services.issue_service import IssueService

        # 1. Fetch the RuleExecutionRun
        run = self.db.query(RuleExecutionRun).filter(RuleExecutionRun.id == run_id).first()
        if not run:
            raise ValueError(f"RuleExecutionRun {run_id} not found")

        if run.status != "COMPLETED":
            raise ValueError(f"Run {run_id} is not COMPLETED (status={run.status})")

        project_id = run.project_id
        source_table_id = run.source_table_id
        entity_type = run.entity_type or "UNKNOWN"

        # 2. Duplicate prevention — check if issues already exist for this run_id
        existing_count = self._count_existing_issues(run_id)
        if existing_count > 0:
            logger.info(
                "Skipping issue creation for run %s — %d issues already exist",
                run_id, existing_count,
            )
            return {
                "issues_created": 0,
                "issue_ids": [],
                "skipped_healthy": 0,
                "skipped_duplicate": existing_count,
            }

        # 3. Query column summary (same logic as the column-summary endpoint)
        column_summaries = self._get_column_summaries(run_id)

        # 4. Resolve entity_type_id from source_table_definitions if available
        entity_type_id = self._resolve_entity_type_id(source_table_id)

        # 5. Create one Issue per failing column
        issue_svc = IssueService(self.db)
        created_ids: List[str] = []
        skipped_healthy = 0

        for col in column_summaries:
            field_name = col["field_name"]
            pass_rate = col["pass_rate"]
            failed_count = col["failed_count"]
            passed_count = col["passed_count"]
            rules_applied = col["rules_applied"]
            rules_with_failures = col["rules_with_failures"]
            rule_names = col.get("rule_names", [])
            rule_breakdowns = col.get("rule_breakdowns", [])
            sample_failures = col.get("sample_failures", [])

            if pass_rate >= 100.0:
                skipped_healthy += 1
                continue

            # Determine severity based on pass_rate
            severity = self._severity_from_pass_rate(pass_rate)

            # Build title and description
            title = (
                f"[Rule Fail] {field_name} — {pass_rate:.1f}% pass "
                f"({failed_count} failures across {rules_with_failures} rules)"
            )

            description = self._build_description(
                field_name=field_name,
                pass_rate=pass_rate,
                passed_count=passed_count,
                failed_count=failed_count,
                rules_applied=rules_applied,
                rules_with_failures=rules_with_failures,
                rule_names=rule_names,
                entity_type=entity_type,
                rule_breakdowns=rule_breakdowns,
                sample_failures=sample_failures,
            )

            # Build rich validation_context with per-rule details
            failing_rules_ctx = [
                {
                    "rule_code": rb["rule_code"],
                    "rule_name": rb["rule_name"],
                    "description": rb["description"],
                    "reason": rb["reason"],
                    "rule_type": rb["rule_type"],
                    "failed": rb["failed"],
                    "passed": rb["passed"],
                    "total": rb["total"],
                }
                for rb in rule_breakdowns if rb["failed"] > 0
            ]

            validation_context = {
                "run_id": str(run_id),
                "source_table_id": str(source_table_id),
                "field_name": field_name,
                "pass_rate": pass_rate,
                "passed_count": passed_count,
                "failed_count": failed_count,
                "rules_applied": rules_applied,
                "rules_with_failures": rules_with_failures,
                "failing_rules": failing_rules_ctx,
                "sample_failures": sample_failures,
            }

            issue = issue_svc.create_issue(
                project_id=UUID(str(project_id)),
                title=title,
                description=description,
                issue_type=IssueType.DATA_QUALITY,
                severity=severity,
                raised_by=created_by or "SYSTEM",
                source=IssueSource.AUTO_RULE,
                is_auto_generated=True,
                affected_records=failed_count,
                affected_fields=[field_name],
                validation_context=validation_context,
                tags=["rule-fail", entity_type.lower()],
                category="Rule Execution",
            )
            created_ids.append(str(issue.id))

        self.db.commit()

        logger.info(
            "Created %d issues from run %s (%d healthy columns skipped)",
            len(created_ids), run_id, skipped_healthy,
        )

        return {
            "issues_created": len(created_ids),
            "issue_ids": created_ids,
            "skipped_healthy": skipped_healthy,
            "skipped_duplicate": 0,
        }

    # ── Helpers ──────────────────────────────────────────────────────────

    @staticmethod
    def _severity_from_pass_rate(pass_rate: float) -> IssueSeverity:
        if pass_rate == 0:
            return IssueSeverity.CRITICAL
        elif pass_rate < 50:
            return IssueSeverity.HIGH
        else:
            return IssueSeverity.MEDIUM

    def _count_existing_issues(self, run_id: UUID) -> int:
        """Check if open issues with source=AUTO_RULE already exist for this run_id."""
        from src.models.governance_models import Issue

        return (
            self.db.query(sqlfunc.count(Issue.id))
            .filter(
                Issue.source == IssueSource.AUTO_RULE,
                Issue.is_auto_generated.is_(True),
                Issue.validation_context["run_id"].as_string() == str(run_id),
            )
            .scalar()
        ) or 0

    def _get_column_summaries(self, run_id: UUID) -> List[Dict[str, Any]]:
        """Aggregate rule_execution_details grouped by field_name, with per-rule breakdowns."""
        rows = (
            self.db.query(
                RuleExecutionDetail.field_name,
                sqlfunc.count(RuleExecutionDetail.id).label("total_records"),
                sqlfunc.count(sqlfunc.nullif(RuleExecutionDetail.passed, True)).label("failed_count"),
                sqlfunc.count(sqlfunc.nullif(RuleExecutionDetail.passed, False)).label("passed_count"),
                sqlfunc.count(sqlfunc.distinct(RuleExecution.id)).label("rules_applied"),
            )
            .join(RuleExecution, RuleExecutionDetail.execution_id == RuleExecution.id)
            .filter(RuleExecution.run_id == run_id)
            .filter(RuleExecutionDetail.field_name.isnot(None))
            .group_by(RuleExecutionDetail.field_name)
            .all()
        )

        summaries = []
        for row in rows:
            total = row.total_records or 0
            failed = row.failed_count or 0
            passed = row.passed_count or 0
            rules_applied = row.rules_applied or 0
            pass_rate = (passed / total * 100) if total > 0 else 0.0

            rules_with_failures = (
                self.db.query(sqlfunc.count(sqlfunc.distinct(RuleExecution.id)))
                .join(RuleExecutionDetail, RuleExecutionDetail.execution_id == RuleExecution.id)
                .filter(RuleExecution.run_id == run_id)
                .filter(RuleExecutionDetail.field_name == row.field_name)
                .filter(RuleExecutionDetail.passed == False)  # noqa: E712
                .scalar()
            ) or 0

            # Get per-rule breakdown with full rule details
            rule_breakdowns = self._get_rule_breakdowns(run_id, row.field_name)

            # Get sample failing values + validation messages (up to 5)
            sample_failures = self._get_sample_failures(run_id, row.field_name, limit=5)

            summaries.append({
                "field_name": row.field_name,
                "total_records": total,
                "failed_count": failed,
                "passed_count": passed,
                "pass_rate": round(pass_rate, 2),
                "rules_applied": rules_applied,
                "rules_with_failures": rules_with_failures,
                "rule_names": [rb["rule_name"] for rb in rule_breakdowns if rb["failed"] > 0],
                "rule_breakdowns": rule_breakdowns,
                "sample_failures": sample_failures,
            })

        return summaries

    def _get_rule_breakdowns(self, run_id: UUID, field_name: str) -> List[Dict[str, Any]]:
        """Get per-rule failure breakdown for a given column, including rule description/reason."""
        rows = (
            self.db.query(
                Rule.rule_code,
                Rule.rule_name,
                Rule.description,
                Rule.reason,
                Rule.example_before,
                Rule.example_after,
                Rule.rule_type,
                sqlfunc.count(RuleExecutionDetail.id).label("total"),
                sqlfunc.count(sqlfunc.nullif(RuleExecutionDetail.passed, True)).label("failed"),
                sqlfunc.count(sqlfunc.nullif(RuleExecutionDetail.passed, False)).label("passed"),
            )
            .join(RuleExecution, RuleExecution.rule_id == Rule.id)
            .join(RuleExecutionDetail, RuleExecutionDetail.execution_id == RuleExecution.id)
            .filter(RuleExecution.run_id == run_id)
            .filter(RuleExecutionDetail.field_name == field_name)
            .group_by(
                Rule.rule_code, Rule.rule_name, Rule.description,
                Rule.reason, Rule.example_before, Rule.example_after, Rule.rule_type,
            )
            .order_by(sqlfunc.count(sqlfunc.nullif(RuleExecutionDetail.passed, True)).desc())
            .all()
        )
        return [
            {
                "rule_code": r.rule_code,
                "rule_name": r.rule_name,
                "description": r.description or "",
                "reason": r.reason or "",
                "example_before": r.example_before or "",
                "example_after": r.example_after or "",
                "rule_type": r.rule_type or "",
                "total": r.total or 0,
                "failed": r.failed or 0,
                "passed": r.passed or 0,
            }
            for r in rows
        ]

    def _get_sample_failures(self, run_id: UUID, field_name: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Get sample failing records with validation messages and actual values."""
        rows = (
            self.db.query(
                RuleExecutionDetail.record_id,
                RuleExecutionDetail.value_before,
                RuleExecutionDetail.validation_message,
                Rule.rule_name,
            )
            .join(RuleExecution, RuleExecutionDetail.execution_id == RuleExecution.id)
            .join(Rule, RuleExecution.rule_id == Rule.id)
            .filter(RuleExecution.run_id == run_id)
            .filter(RuleExecutionDetail.field_name == field_name)
            .filter(RuleExecutionDetail.passed == False)  # noqa: E712
            .limit(limit)
            .all()
        )
        return [
            {
                "record_id": r.record_id,
                "value": r.value_before or "(empty)",
                "message": r.validation_message or "",
                "rule": r.rule_name,
            }
            for r in rows
        ]

    def _resolve_entity_type_id(self, source_table_id: UUID):
        """Try to get entity_type_id from source_table_definitions.

        Note: SourceTableDefinition lives in the Client Data DB, not the
        Platform DB.  If the wrong session is used the query will fail and
        poison the transaction, so we rollback on error to keep the session
        usable for subsequent queries.
        """
        try:
            from src.models.table_registry_clientdata_models import SourceTableDefinition
            row = (
                self.db.query(SourceTableDefinition.entity_type_id)
                .filter(SourceTableDefinition.id == source_table_id)
                .first()
            )
            return row.entity_type_id if row else None
        except Exception:
            # Rollback to clear the aborted transaction state so the
            # session can be used for further queries.
            self.db.rollback()
            return None

    @staticmethod
    def _build_description(
        field_name: str,
        pass_rate: float,
        passed_count: int,
        failed_count: int,
        rules_applied: int,
        rules_with_failures: int,
        rule_names: List[str],
        entity_type: str,
        rule_breakdowns: List[Dict[str, Any]] = None,
        sample_failures: List[Dict[str, Any]] = None,
    ) -> str:
        lines: List[str] = []

        # ── Section 1: Summary ──
        lines.append("## Summary")
        lines.append(f"**Column:** `{field_name}`")
        lines.append(f"**Entity:** {entity_type}")
        lines.append(f"**Pass Rate:** {pass_rate:.1f}%")
        lines.append(f"**Records:** {passed_count:,} passed, {failed_count:,} failed "
                      f"({passed_count + failed_count:,} total)")
        lines.append(f"**Rules Applied:** {rules_applied} total, "
                      f"{rules_with_failures} with failures")
        lines.append("")

        # ── Section 2: Per-Rule Breakdown ──
        failing_rules = [rb for rb in (rule_breakdowns or []) if rb["failed"] > 0]
        if failing_rules:
            lines.append("## Failing Rules Detail")
            for i, rb in enumerate(failing_rules, 1):
                rule_pass_rate = (
                    (rb["passed"] / rb["total"] * 100) if rb["total"] > 0 else 0
                )
                lines.append(f"### {i}. {rb['rule_name']} (`{rb['rule_code']}`)")
                lines.append(f"- **Type:** {rb['rule_type']}")
                lines.append(f"- **Failed:** {rb['failed']:,} / {rb['total']:,} "
                              f"records ({rule_pass_rate:.1f}% pass)")
                if rb["description"]:
                    lines.append(f"- **What it checks:** {rb['description']}")
                if rb["reason"]:
                    lines.append(f"- **Why it matters:** {rb['reason']}")
                if rb["example_before"] or rb["example_after"]:
                    before = rb["example_before"] or "—"
                    after = rb["example_after"] or "—"
                    lines.append(f"- **Example:** `{before}` → `{after}`")
                lines.append("")
        else:
            rules_text = ", ".join(rule_names[:5]) if rule_names else "N/A"
            if len(rule_names) > 5:
                rules_text += f" (+{len(rule_names) - 5} more)"
            lines.append(f"**Failing Rules:** {rules_text}")
            lines.append("")

        # ── Section 3: Sample Failures ──
        if sample_failures:
            lines.append("## Sample Failing Records")
            lines.append("| Record | Value | Rule | Validation Message |")
            lines.append("|--------|-------|------|--------------------|")
            for sf in sample_failures:
                val = sf["value"]
                if len(val) > 40:
                    val = val[:37] + "..."
                msg = sf["message"]
                if len(msg) > 60:
                    msg = msg[:57] + "..."
                lines.append(f"| {sf['record_id'] or '—'} | `{val}` | {sf['rule']} | {msg} |")
            lines.append("")

        # ── Section 4: Recommended Actions ──
        lines.append("## Recommended Actions")
        lines.append("1. Review the sample failing records above to understand the pattern")
        lines.append("2. Check if the source data needs correction or if the rule needs adjustment")
        lines.append("3. For data corrections, use the cleansing pipeline to fix affected records")
        lines.append("4. For rule adjustments, review the rule definition in the Rules configuration")
        lines.append("")
        lines.append("---")
        lines.append("*This issue was auto-generated from rule execution results.*")

        return "\n".join(lines)
