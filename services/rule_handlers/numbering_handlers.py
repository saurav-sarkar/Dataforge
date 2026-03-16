"""
Numbering & Code Rule Handlers
===============================

Handlers for legacy number preservation, Fusion numbering, and OpCo codes:
- CUST-G-010/SUPP-G-010: Legacy number preservation
- CUST-G-012/SUPP-G-012: OpCo-specific code assignment
- CUST-G-011/SUPP-G-011/EMP-G-002: Fusion numbering scheme (Sprint 2B)
- CUST-G-005/SUPP-G-005: Consolidated key generation (Sprint 2B)

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Tuple
import re
from .base import RuleExecutionResult, TransformationRuleHandler


class LegacyNumberPreservationHandler(TransformationRuleHandler):
    """
    Preserve legacy entity numbers in a dedicated field with OpCo prefix.

    Format: {opco_code}:{legacy_number}

    Rules: CUST-G-010, SUPP-G-010
    """

    def __init__(self):
        super().__init__(
            rule_code="LEGACY_NUM",
            rule_name="Legacy Number Preservation"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        legacy_field = config.get("legacy_field", "legacy_number")
        target_field = config.get("target_field", legacy_field)
        fmt = config.get("format", "{opco_code}:{legacy_number}")

        # Get the legacy number value
        legacy_number = self._safe_str(record.get(legacy_field, ""))
        if not legacy_number:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before="", value_after="",
                message="No legacy number to preserve", confidence=0.0
            )

        # Get OpCo code from record
        opco_code = self._safe_str(
            record.get("opco_code") or record.get("operating_company_code", "")
        )
        if not opco_code:
            opco_code = "UNKNOWN"

        # Format the preserved number
        formatted = fmt.format(
            opco_code=opco_code.upper(),
            legacy_number=legacy_number.strip()
        )

        # Preserve original if configured
        if config.get("preserve_original", True):
            record[f"{legacy_field}_original"] = legacy_number

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=legacy_number, value_after=formatted,
            message=f"Legacy number preserved as {formatted}",
            confidence=100.0, transformations=["legacy_preserved"],
            metadata={"opco_code": opco_code, "original": legacy_number}
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        pass


class OpcoCodeAssignmentHandler(TransformationRuleHandler):
    """
    Assign OpCo-specific entity codes in a configurable format.

    Format: {opco_prefix}-CUST-{sequence:05d}

    Rules: CUST-G-012, SUPP-G-012
    """

    # Class-level sequence counters per format prefix
    _sequence_counters: Dict[str, int] = {}

    def __init__(self):
        super().__init__(
            rule_code="OPCO_CODE",
            rule_name="OpCo Code Assignment"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        target_field = config.get("field", "opco_entity_code")
        fmt = config.get("format", "{opco_prefix}-ENTITY-{sequence:05d}")

        opco_prefix = self._safe_str(
            record.get("opco_code") or record.get("opco_prefix", "")
        ).upper()
        if not opco_prefix:
            opco_prefix = "DEFAULT"

        # Get or increment sequence
        counter_key = f"{opco_prefix}:{target_field}"
        seq = self._sequence_counters.get(counter_key, 0) + 1
        self._sequence_counters[counter_key] = seq

        formatted = fmt.format(opco_prefix=opco_prefix, sequence=seq)

        existing = self._safe_str(record.get(target_field, ""))

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=existing, value_after=formatted,
            message=f"OpCo code assigned: {formatted}",
            confidence=100.0, transformations=["opco_code_assigned"],
            metadata={"opco_prefix": opco_prefix, "sequence": seq}
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        pass


class FusionNumberingHandler(TransformationRuleHandler):
    """
    Auto-generate Fusion entity numbers from a configurable sequence range.

    Generates sequential numeric IDs starting from a configurable base
    (e.g., 10000000 for customers, 20000000 for suppliers, 30000000 for employees).

    Rules: CUST-G-011, SUPP-G-011, EMP-G-002
    """

    _sequence_counters: Dict[str, int] = {}

    def __init__(self):
        super().__init__(
            rule_code="FUSION_NUM",
            rule_name="Fusion Numbering Scheme"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        target_field = config.get("target_field", "fusion_number")
        start_from = config.get("start_from", 10000000)
        length = config.get("length", 8)
        scope = config.get("scope", "group_wide")

        # Determine counter key
        counter_key = f"fusion:{target_field}:{scope}"
        current = self._sequence_counters.get(counter_key, start_from - 1)
        next_num = current + 1
        self._sequence_counters[counter_key] = next_num

        formatted = str(next_num).zfill(length)

        # Optionally store legacy number
        if config.get("store_legacy", False):
            legacy_fmt = config.get("legacy_format", "{opco_code}:{legacy_number}")
            opco = self._safe_str(record.get("opco_code", "UNKNOWN"))
            legacy = self._safe_str(
                record.get("legacy_number") or record.get("legacy_employee_number", "")
            )
            if legacy:
                record["legacy_number_formatted"] = legacy_fmt.format(
                    opco_code=opco, legacy_emp_number=legacy, legacy_number=legacy
                )

        existing = self._safe_str(record.get(target_field, ""))

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=existing, value_after=formatted,
            message=f"Fusion number assigned: {formatted}",
            confidence=100.0, transformations=["fusion_number_assigned"],
            metadata={"sequence": next_num, "scope": scope}
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        pass


class ConsolidatedKeyGenerationHandler(TransformationRuleHandler):
    """
    Generate consolidated entity keys that link legacy IDs across OpCos.

    Format: CUST_CONSOL_{sequence:06d} or SUPP_CONSOL_{sequence:06d}

    Rules: CUST-G-005, SUPP-G-005
    """

    _sequence_counters: Dict[str, int] = {}

    def __init__(self):
        super().__init__(
            rule_code="CONSOL_KEY",
            rule_name="Consolidated Key Generation"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        prefix = config.get("prefix", "ENTITY_CONSOL_")
        fmt = config.get("format", "{prefix}{sequence:06d}")
        target_field = config.get("target_field", "consolidated_key")

        # Check if already has a consolidated key
        existing_key = self._safe_str(record.get(target_field, ""))
        if existing_key and existing_key.startswith(prefix):
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=existing_key, value_after=existing_key,
                message="Already has consolidated key", confidence=100.0
            )

        # Generate next key
        counter_key = f"consol:{prefix}"
        seq = self._sequence_counters.get(counter_key, 0) + 1
        self._sequence_counters[counter_key] = seq

        key = fmt.format(prefix=prefix, sequence=seq)

        # Link legacy IDs if configured
        metadata: Dict[str, Any] = {"sequence": seq}
        if config.get("link_legacy_ids", False):
            legacy_ids = []
            for field in ["legacy_number", "legacy_customer_number", "legacy_supplier_number"]:
                val = self._safe_str(record.get(field, ""))
                if val:
                    legacy_ids.append(val)
            if legacy_ids:
                record["linked_legacy_ids"] = legacy_ids
                metadata["linked_legacy_ids"] = legacy_ids

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=existing_key, value_after=key,
            message=f"Consolidated key assigned: {key}",
            confidence=100.0, transformations=["consolidated_key_generated"],
            metadata=metadata
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        pass


class InvoiceNumberingHandler(TransformationRuleHandler):
    """
    Generate Fusion invoice number placeholders and preserve legacy invoice numbers.

    Stores legacy invoice number with OpCo prefix, then generates a Fusion number
    placeholder using a format pattern + record index as sequence proxy.

    Rules: AR-G-002
    """

    _sequence_counters: Dict[str, int] = {}

    def __init__(self):
        super().__init__(
            rule_code="INV_NUM",
            rule_name="Invoice Numbering"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        legacy_field = config.get("legacy_field", "legacy_invoice_number")
        target_field = config.get("target_field", "fusion_invoice_number")
        fusion_format = config.get("fusion_number_format", "INV-{opco}-{sequence:06d}")
        opco_field = config.get("opco_indicator_field", "opco_code")
        preserve_original = config.get("preserve_original", True)

        legacy_value = self._safe_str(record.get(legacy_field, ""))
        opco_code = self._safe_str(
            record.get(opco_field) or record.get("operating_company_code", "")
        ).upper()
        if not opco_code:
            opco_code = "UNKNOWN"

        # Preserve legacy invoice number with OpCo prefix
        if legacy_value and preserve_original:
            record[f"{legacy_field}_preserved"] = f"{opco_code}:{legacy_value}"

        # Generate Fusion number placeholder
        counter_key = f"inv:{target_field}:{opco_code}"
        seq = self._sequence_counters.get(counter_key, 0) + 1
        self._sequence_counters[counter_key] = seq

        fusion_number = fusion_format.format(opco=opco_code, sequence=seq)
        record[target_field] = fusion_number

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=legacy_value or "",
            value_after=fusion_number,
            message=f"Invoice number assigned: {fusion_number} (legacy: {opco_code}:{legacy_value})",
            confidence=100.0, transformations=["invoice_number_assigned"],
            metadata={
                "opco_code": opco_code,
                "legacy_value": legacy_value,
                "sequence": seq,
            }
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        pass
