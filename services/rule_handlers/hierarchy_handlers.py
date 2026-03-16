"""
Hierarchy Validation Rule Handlers
=====================================

Handlers for organizational hierarchy validation:
- EMP-ASG-003: Manager chain validation (circular refs, self-refs, max depth)

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Set, Tuple
from .base import RuleHandler, RuleExecutionResult


class HierarchyValidationHandler(RuleHandler):
    """
    Validate manager/reporting hierarchy for circular references and integrity.

    Detects:
    - Self-references (employee is their own manager)
    - Circular reference loops (A→B→C→A)
    - Chains exceeding max depth
    - Orphan records (manager ID not found in dataset)

    This handler works best in batch mode (execute_batch) where it can
    build the full manager chain graph. In single-record mode, it only
    checks self-reference.

    Rules: EMP-ASG-003
    """

    supports_batch = True

    def __init__(self):
        super().__init__(
            rule_code="HIER_VALID",
            rule_name="Hierarchy Validation"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Single-record mode: check self-reference only."""
        employee_id_field = config.get("employee_id_field", "employee_id")
        manager_id_field = config.get("manager_id_field", "manager_id")

        emp_id = str(record.get(employee_id_field, "")).strip()
        mgr_id = str(record.get(manager_id_field, "")).strip()

        if not emp_id:
            return RuleExecutionResult(
                success=False, field_name="hierarchy_status",
                value_before="", value_after="MISSING_ID",
                message="Missing employee ID", confidence=0.0
            )

        # Self-reference check
        if config.get("check_self_reference", True):
            if emp_id and mgr_id and emp_id == mgr_id:
                record["hierarchy_status"] = "SELF_REFERENCE"
                return RuleExecutionResult(
                    success=False, field_name="hierarchy_status",
                    value_before=f"mgr={mgr_id}", value_after="SELF_REFERENCE",
                    message=f"Employee {emp_id} is their own manager",
                    confidence=100.0, transformations=["flagged_self_reference"]
                )

        return RuleExecutionResult(
            success=True, field_name="hierarchy_status",
            value_before="UNCHECKED", value_after="OK",
            message="No self-reference detected", confidence=100.0
        )

    def execute_batch(
        self,
        records: List[Dict[str, Any]],
        config: Dict[str, Any]
    ) -> List[RuleExecutionResult]:
        """Batch mode: build full manager graph and detect all hierarchy issues."""
        employee_id_field = config.get("employee_id_field", "employee_id")
        manager_id_field = config.get("manager_id_field", "manager_id")
        max_depth = config.get("max_depth", 20)
        check_circular = config.get("check_circular", True)
        check_self = config.get("check_self_reference", True)
        flag_orphans = config.get("flag_orphans", True)

        # Build lookup: emp_id → manager_id, and emp_id → record index
        emp_to_mgr: Dict[str, str] = {}
        emp_to_idx: Dict[str, int] = {}
        all_emp_ids: Set[str] = set()

        for idx, rec in enumerate(records):
            emp_id = str(rec.get(employee_id_field, "")).strip()
            mgr_id = str(rec.get(manager_id_field, "")).strip()
            if emp_id:
                emp_to_mgr[emp_id] = mgr_id
                emp_to_idx[emp_id] = idx
                all_emp_ids.add(emp_id)

        results = []

        for idx, rec in enumerate(records):
            emp_id = str(rec.get(employee_id_field, "")).strip()
            mgr_id = str(rec.get(manager_id_field, "")).strip()

            if not emp_id:
                results.append(RuleExecutionResult(
                    success=False, field_name="hierarchy_status",
                    value_before="", value_after="MISSING_ID",
                    message="Missing employee ID", confidence=0.0
                ))
                continue

            issues = []

            # Self-reference
            if check_self and emp_id == mgr_id:
                issues.append("self_reference")

            # Circular reference detection
            if check_circular and not issues:
                visited: Set[str] = set()
                current = emp_id
                depth = 0
                is_circular = False

                while current and depth < max_depth + 1:
                    if current in visited:
                        is_circular = True
                        break
                    visited.add(current)
                    current = emp_to_mgr.get(current, "")
                    depth += 1

                if is_circular:
                    issues.append("circular_reference")
                elif depth > max_depth:
                    issues.append(f"depth_exceeded:{depth}")

            # Orphan check (manager not in dataset)
            if flag_orphans and mgr_id and mgr_id not in all_emp_ids:
                issues.append("orphan_manager")

            if issues:
                status = "|".join(issues)
                rec["hierarchy_status"] = status
                results.append(RuleExecutionResult(
                    success=False, field_name="hierarchy_status",
                    value_before=f"mgr={mgr_id}", value_after=status,
                    message=f"Hierarchy issues: {status}",
                    confidence=100.0,
                    transformations=[f"flagged_{i}" for i in issues],
                    metadata={"employee_id": emp_id, "manager_id": mgr_id}
                ))
            else:
                rec["hierarchy_status"] = "OK"
                results.append(RuleExecutionResult(
                    success=True, field_name="hierarchy_status",
                    value_before="UNCHECKED", value_after="OK",
                    message="Hierarchy valid", confidence=100.0
                ))

        return results
