"""
Tax Registration Rule Handlers
===============================

Handlers for tax ID normalization and validation:
- CUST-TAX-001/SUPP-TAX-001/EMP-G-004: Tax ID normalization (strip chars, store original)
- CUST-TAX-002/003, SUPP-TAX-002/003: Tax ID pattern validation (EIN, SSN, GSTIN, PAN, VAT, ABN)

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Optional, Tuple
import re
from .base import RuleExecutionResult, TransformationRuleHandler, ValidationRuleHandler


class TaxIdNormalizationHandler(TransformationRuleHandler):
    """
    Normalize tax registration numbers by stripping formatting characters.

    Strips spaces, dashes, dots from tax IDs while preserving the original value
    in a separate field for audit trail.

    Rules: CUST-TAX-001, SUPP-TAX-001, EMP-G-004
    """

    def __init__(self):
        super().__init__(
            rule_code="TAX_NORM",
            rule_name="Tax ID Normalization"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_field = config.get("source_field", "tax_registration_number")
        target_field = config.get("target_field", "tax_registration_number")
        original_field = config.get("original_field", "tax_registration_original")

        tax_id = self._safe_str(record.get(source_field, ""))

        if not tax_id:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=tax_id, value_after=tax_id,
                message="Empty tax ID", confidence=0.0
            )

        # Preserve original
        if config.get("store_original", True):
            record[original_field] = tax_id

        # Strip formatting characters
        strip_chars = config.get("strip_chars", [" ", "-", "."])
        cleaned = tax_id
        for char in strip_chars:
            cleaned = cleaned.replace(char, "")

        transformations = ["tax_id_normalized"]

        # Optional pattern validation inline
        patterns = config.get("patterns", {})
        if patterns and config.get("flag_invalid", False):
            matched = False
            for pattern_name, pattern in patterns.items():
                if re.match(pattern, cleaned):
                    matched = True
                    break
            if not matched and config.get("never_auto_correct", False):
                record["tax_validation_status"] = "INVALID_FORMAT"
                transformations.append("flagged_invalid")

        if cleaned == tax_id:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=tax_id, value_after=tax_id,
                message="No formatting to strip", confidence=100.0
            )

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=tax_id, value_after=cleaned,
            message=f"Tax ID normalized: stripped {strip_chars}",
            confidence=100.0, transformations=transformations
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        pass


class TaxIdValidationHandler(ValidationRuleHandler):
    """
    Validate tax registration numbers against country-specific patterns.

    Supports EIN, SSN, GSTIN, PAN, VAT (EU), ABN (AU) format checks.
    Does NOT auto-correct — only flags invalid entries for review.

    Rules: CUST-TAX-002/003, SUPP-TAX-002/003
    """

    def __init__(self):
        super().__init__(
            rule_code="TAX_VALID",
            rule_name="Tax ID Validation"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        source_field = config.get("source_field", "tax_registration_number")
        tax_id = self._safe_str(record.get(source_field, ""))

        if not tax_id:
            return True, "No tax ID to validate"

        patterns = config.get("patterns", {})
        if not patterns:
            return True, "No patterns configured"

        # Try each pattern — if any matches, it's valid
        for pattern_name, pattern in patterns.items():
            if re.match(pattern, tax_id):
                return True, f"Valid {pattern_name} format"

        # None matched — flag
        on_invalid = config.get("on_invalid", "FLAG_AND_STORE")
        flag_field = config.get("flag_field", "tax_validation_status")
        flag_value = config.get("flag_value", "INVALID_FORMAT")

        if on_invalid == "FLAG_AND_STORE":
            record[flag_field] = flag_value
            if config.get("store_reason", False):
                record["tax_validation_reason"] = f"Does not match any known pattern: {tax_id}"

        return False, f"Tax ID '{tax_id}' does not match any configured pattern"
