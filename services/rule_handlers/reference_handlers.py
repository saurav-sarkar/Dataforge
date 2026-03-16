"""
Reference Validation Rule Handlers
=====================================

Handlers for validating field values against reference data:
- EMP-ORG-003: Validate BU/Dept/Job against reference data
- CONT-G-004: Validate parent entity sites and roles

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Tuple, Set
from .base import RuleExecutionResult, ValidationRuleHandler


class ReferenceValidationHandler(ValidationRuleHandler):
    """
    Validate that field values exist in a reference dataset.

    Checks fields against a configurable set of valid values (inline list
    or reference table lookup). Flags unrecognized values for review.

    Rules: EMP-ORG-003, CONT-G-004
    """

    def __init__(self):
        super().__init__(
            rule_code="REF_VALID",
            rule_name="Reference Validation"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        validations = config.get("validations", [])
        if not validations:
            # Simple single-field mode
            field = config.get("field", "")
            valid_values = config.get("valid_values", [])
            if field and valid_values:
                validations = [{"field": field, "valid_values": valid_values}]
            else:
                return True, "No reference validations configured"

        issues = []
        for validation in validations:
            field = validation.get("field", "")
            valid_values_list = validation.get("valid_values", [])
            case_sensitive = validation.get("case_sensitive", False)

            value = self._safe_str(record.get(field, ""))
            if not value:
                if validation.get("required", False):
                    issues.append(f"{field}: empty (required)")
                continue

            # Build lookup set
            if case_sensitive:
                valid_set: Set[str] = set(valid_values_list)
                lookup = value
            else:
                valid_set = {v.upper() for v in valid_values_list}
                lookup = value.upper()

            if lookup not in valid_set:
                issues.append(f"{field}: '{value}' not in reference data")

        if issues:
            flag_field = config.get("flag_field", "reference_validation_status")
            record[flag_field] = "INVALID_REFERENCE"
            if config.get("store_issues", True):
                record["reference_issues"] = issues
            return False, "; ".join(issues)

        return True, "All reference values valid"
