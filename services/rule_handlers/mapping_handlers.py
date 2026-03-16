"""
Value Mapping, Completeness & Assignment Rule Handlers
=======================================================

Handlers for value lookups, completeness checks, and assignment validation:
- CONT-CUST-004/CONT-SUPP-004: Completeness validation (at-least-one-of)
- EMP-ASG-002, EMP-ORG-001/002, CONT-CUST-002/CONT-SUPP-002: Value mapping
- EMP-ASG-001: Assignment completeness validation
- CONT-CUST-003/CONT-SUPP-003: Primary designation enforcement

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Tuple
import re
from difflib import SequenceMatcher
from .base import RuleExecutionResult, TransformationRuleHandler, ValidationRuleHandler


class CompletenessValidationHandler(ValidationRuleHandler):
    """
    Validate that at least one field from a group has a value.

    Implements "at-least-one-of" checks (e.g., must have email OR phone).

    Rules: CONT-CUST-004, CONT-SUPP-004
    """

    def __init__(self):
        super().__init__(
            rule_code="COMPLETENESS",
            rule_name="Completeness Validation"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        field_groups = config.get("field_groups", [])
        if not field_groups:
            # Simple at-least-one check
            fields = config.get("required_one_of", [])
            if not fields:
                return True, "No fields configured"
            has_value = any(
                self._safe_str(record.get(f, ""))
                for f in fields
            )
            if has_value:
                return True, f"At least one of {fields} present"
            return False, f"None of {fields} has a value"

        # Multiple group checks
        issues = []
        for group in field_groups:
            group_name = group.get("name", "field_group")
            fields = group.get("fields", [])
            min_required = group.get("min_required", 1)
            filled = sum(1 for f in fields if self._safe_str(record.get(f, "")))
            if filled < min_required:
                issues.append(f"{group_name}: need {min_required}, have {filled}")

        if issues:
            return False, "; ".join(issues)
        return True, "Completeness check passed"


class ValueMappingHandler(TransformationRuleHandler):
    """
    Map legacy values to standard Fusion values using inline dictionary lookup.

    Supports exact match, case-insensitive match, and optional fuzzy matching.
    Unmapped values are flagged for review.

    Rules: EMP-ASG-002, EMP-ORG-001/002, CONT-CUST-002, CONT-SUPP-002
    """

    def __init__(self):
        super().__init__(
            rule_code="VALUE_MAP",
            rule_name="Value Mapping"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_field = config.get("source_field", "legacy_value")
        target_field = config.get("target_field", "fusion_value")
        mapping = config.get("mapping", {})

        source_value = self._safe_str(record.get(source_field, ""))

        if not source_value:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before="", value_after="",
                message=f"Empty source field: {source_field}", confidence=0.0
            )

        # Exact match (case-insensitive)
        mapped = None
        for key, val in mapping.items():
            if key.upper() == source_value.upper():
                mapped = val
                break

        # Fuzzy match if configured
        if mapped is None and config.get("fuzzy_match", False):
            threshold = config.get("threshold", 0.85)
            mapped = self._fuzzy_lookup(source_value, mapping, threshold)

        if mapped is not None:
            record[target_field] = mapped
            return RuleExecutionResult(
                success=True, field_name=target_field,
                value_before=source_value, value_after=mapped,
                message=f"Mapped '{source_value}' → '{mapped}'",
                confidence=100.0, transformations=["value_mapped"],
                metadata={"source_field": source_field}
            )

        # Unmapped — flag if configured
        if config.get("flag_unmapped", False):
            record[f"{target_field}_status"] = "UNMAPPED"
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=source_value, value_after=source_value,
                message=f"No mapping found for '{source_value}'",
                confidence=0.0, transformations=["flagged_unmapped"],
                metadata={"unmapped_value": source_value}
            )

        return RuleExecutionResult(
            success=False, field_name=target_field,
            value_before=source_value, value_after=source_value,
            message=f"No mapping for '{source_value}'", confidence=0.0
        )

    @staticmethod
    def _fuzzy_lookup(value: str, mapping: Dict[str, str], threshold: float) -> Any:
        """Find best fuzzy match in mapping keys."""
        best_score = 0.0
        best_match = None
        val_upper = value.upper()
        for key, target in mapping.items():
            score = SequenceMatcher(None, val_upper, key.upper()).ratio()
            if score > best_score and score >= threshold:
                best_score = score
                best_match = target
        return best_match

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        pass


class AssignmentValidationHandler(ValidationRuleHandler):
    """
    Validate that required assignment fields are complete.

    Checks that each active employee/entity has all required assignment fields
    (Legal Employer, BU, Department, Job, Location).

    Rules: EMP-ASG-001
    """

    def __init__(self):
        super().__init__(
            rule_code="ASG_VALID",
            rule_name="Assignment Validation"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        required_fields = config.get("required_fields", [])
        check_primary = config.get("check_primary", True)

        # Check if this is a primary assignment
        if check_primary:
            is_primary = record.get("is_primary_assignment", True)
            if not is_primary:
                return True, "Non-primary assignment, skipped"

        missing = []
        for field in required_fields:
            value = self._safe_str(record.get(field, ""))
            if not value:
                missing.append(field)

        if missing:
            if config.get("flag_incomplete", False):
                record["assignment_status"] = "INCOMPLETE"
                record["missing_fields"] = missing
            return False, f"Missing assignment fields: {', '.join(missing)}"

        return True, "Assignment is complete"


class PrimaryDesignationHandler(TransformationRuleHandler):
    """
    Enforce exactly one primary contact/record per parent entity group.

    Per (parent_entity_id, role) grouping, ensures only one record is marked primary.
    If none is marked, flags for review. If multiple, keeps first and flags others.

    Rules: CONT-CUST-003, CONT-SUPP-003

    NOTE: This handler works best in batch mode (execute_batch) for dataset-level logic.
    In single-record mode, it flags for manual review.
    """

    supports_batch = True

    def __init__(self):
        super().__init__(
            rule_code="PRIMARY_DESIG",
            rule_name="Primary Designation"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Single-record mode: flag for review if primary designation is ambiguous."""
        primary_field = config.get("primary_field", "is_primary")
        target_field = config.get("target_field", "primary_status")

        is_primary = record.get(primary_field)

        if is_primary is None:
            record[target_field] = "NEEDS_REVIEW"
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before="None", value_after="NEEDS_REVIEW",
                message="Primary designation not set, flagged for review",
                confidence=50.0, transformations=["flagged_for_review"]
            )

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=str(is_primary), value_after=str(is_primary),
            message="Primary designation present",
            confidence=100.0
        )

    def execute_batch(
        self,
        records: List[Dict[str, Any]],
        config: Dict[str, Any]
    ) -> List[RuleExecutionResult]:
        """Batch mode: enforce one primary per group."""
        primary_field = config.get("primary_field", "is_primary")
        group_by_field = config.get("group_by", "parent_entity_id")
        role_field = config.get("role_field", "role")
        target_field = config.get("target_field", "primary_status")

        # Group records — group_by can be a string or list of field names
        groups: Dict[str, List[int]] = {}
        for idx, rec in enumerate(records):
            if isinstance(group_by_field, list):
                group_parts = ":".join(str(rec.get(f, '')) for f in group_by_field)
            else:
                group_parts = f"{rec.get(group_by_field, '')}:{rec.get(role_field, '')}"
            groups.setdefault(group_parts, []).append(idx)

        results = []
        for _key, indices in groups.items():
            primary_indices = [i for i in indices if records[i].get(primary_field)]

            if len(primary_indices) == 1:
                # Exactly one primary — all good
                for i in indices:
                    records[i][target_field] = "OK"
                    results.append(RuleExecutionResult(
                        success=True, field_name=target_field,
                        value_before="", value_after="OK",
                        message="One primary per group", confidence=100.0
                    ))
            elif len(primary_indices) == 0:
                # No primary — flag all in group
                for i in indices:
                    records[i][target_field] = "NO_PRIMARY"
                    results.append(RuleExecutionResult(
                        success=False, field_name=target_field,
                        value_before="None", value_after="NO_PRIMARY",
                        message="No primary designated in group",
                        confidence=50.0, transformations=["flagged_no_primary"]
                    ))
            else:
                # Multiple primaries — keep first, flag others
                for idx_pos, i in enumerate(primary_indices):
                    if idx_pos == 0:
                        records[i][target_field] = "PRIMARY"
                        results.append(RuleExecutionResult(
                            success=True, field_name=target_field,
                            value_before="True", value_after="PRIMARY",
                            message="Kept as primary", confidence=100.0
                        ))
                    else:
                        records[i][primary_field] = False
                        records[i][target_field] = "DEMOTED"
                        results.append(RuleExecutionResult(
                            success=True, field_name=target_field,
                            value_before="True", value_after="DEMOTED",
                            message="Demoted from primary (duplicate)",
                            confidence=90.0, transformations=["primary_demoted"]
                        ))
                # Non-primary records in group
                for i in indices:
                    if i not in primary_indices:
                        records[i][target_field] = "OK"
                        results.append(RuleExecutionResult(
                            success=True, field_name=target_field,
                            value_before="", value_after="OK",
                            message="Non-primary, group resolved",
                            confidence=100.0
                        ))

        return results

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        pass


class StructuralCompletenessHandler(ValidationRuleHandler):
    """
    Validate structural completeness of project task hierarchies.

    Checks that a record has a task list with minimum entries and that
    a top-level task matches a required regex pattern.

    Rules: PROJ-STRUCT-002
    """

    def __init__(self):
        super().__init__(
            rule_code="STRUCT_COMPLETE",
            rule_name="Structural Completeness"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        min_tasks = config.get("require_min_tasks", 1)
        require_top = config.get("require_top_level_task", False)
        top_pattern = config.get("top_level_pattern", r"^T\d+$")
        task_field = config.get("task_list_field", "task_numbers")
        flag_field = config.get("flag_field", "structural_status")
        flag_value = config.get("flag_value", "INCOMPLETE")

        tasks = record.get(task_field)
        if isinstance(tasks, str):
            tasks = [t.strip() for t in tasks.split(",") if t.strip()]
        if not isinstance(tasks, list):
            tasks = []

        if len(tasks) < min_tasks:
            record[flag_field] = flag_value
            return False, f"Insufficient tasks: {len(tasks)} < {min_tasks}"

        if require_top:
            has_top = any(re.match(top_pattern, t) for t in tasks)
            if not has_top:
                record[flag_field] = flag_value
                return False, f"No top-level task matching pattern: {top_pattern}"

        record[flag_field] = "COMPLETE"
        return True, f"Structural check passed: {len(tasks)} tasks"
