"""
Inventory Rule Handlers
========================

Handlers for Inventory module rules:
- INV-QTY-002: Dual UOM derivation (primary → secondary qty conversion)
- INV-RES-003: Field comparison (over-reservation check)
- INV-DUPE-002: Stale record detection (obsolete stock by last transaction date)

Also used by Cash & Bank module:
- CASH-OBAL-003: Field comparison (petty cash verification)

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Tuple
from datetime import datetime
from .base import (
    RuleExecutionResult,
    TransformationRuleHandler,
    ValidationRuleHandler,
)


class DualUomDerivationHandler(TransformationRuleHandler):
    """
    Derive secondary UOM quantity from primary quantity using conversion factor.

    Checks if item is dual-UOM, computes secondary_qty = primary_qty / factor.
    Flags items with missing conversion factors.

    Rules: INV-QTY-002
    """

    def __init__(self):
        super().__init__(
            rule_code="DUAL_UOM",
            rule_name="Dual UOM Derivation"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        dual_flag_field = config.get("dual_uom_flag_field", "dual_uom_flag")
        detect = config.get("detect_dual_uom_items", True)
        primary_field = config.get("primary_qty_field", "primary_qty")
        secondary_field = config.get("secondary_qty_field", "secondary_qty")
        factor_field = config.get("conversion_factor_field", "conversion_factor")
        on_missing = config.get("on_missing_factor", "FLAG_FOR_REVIEW")
        flag_field = config.get("flag_field", "uom_status")
        flag_value = config.get("flag_value", "MISSING_CONVERSION_FACTOR")

        # Check if item is dual-UOM
        if detect:
            dual_flag = self._safe_str(record.get(dual_flag_field, ""))
            if dual_flag.upper() not in ("Y", "YES", "TRUE", "1"):
                return RuleExecutionResult(
                    success=True, field_name=secondary_field,
                    value_before=str(record.get(secondary_field, "")),
                    value_after=str(record.get(secondary_field, "")),
                    message="Not a dual-UOM item, skipped",
                    confidence=100.0, transformations=[],
                    metadata={"skipped": True}
                )

        # Parse primary qty
        raw_primary = record.get(primary_field)
        try:
            primary_qty = float(raw_primary) if raw_primary is not None and str(raw_primary).strip() else None
        except (ValueError, TypeError):
            primary_qty = None

        if primary_qty is None:
            return RuleExecutionResult(
                success=False, field_name=primary_field,
                value_before=str(raw_primary), value_after=str(raw_primary),
                message=f"Cannot parse primary qty: {raw_primary}",
                confidence=0.0
            )

        # Parse conversion factor
        raw_factor = record.get(factor_field)
        try:
            factor = float(raw_factor) if raw_factor is not None and str(raw_factor).strip() else None
        except (ValueError, TypeError):
            factor = None

        if factor is None or factor == 0:
            if on_missing == "SKIP":
                return RuleExecutionResult(
                    success=False, field_name=factor_field,
                    value_before=str(raw_factor), value_after=str(raw_factor),
                    message=f"Missing/zero conversion factor, skipped",
                    confidence=0.0, metadata={"skipped": True}
                )
            # FLAG_FOR_REVIEW
            record[flag_field] = flag_value
            return RuleExecutionResult(
                success=True, field_name=flag_field,
                value_before="", value_after=flag_value,
                message=f"Missing conversion factor for dual-UOM item",
                confidence=80.0, transformations=["flagged_missing_factor"],
                metadata={"flag": flag_value}
            )

        # Compute secondary qty
        secondary_qty = round(primary_qty / factor, 4)
        old_val = str(record.get(secondary_field, ""))
        record[secondary_field] = secondary_qty
        record[flag_field] = "DERIVED"

        return RuleExecutionResult(
            success=True, field_name=secondary_field,
            value_before=old_val, value_after=str(secondary_qty),
            message=f"Derived secondary qty: {primary_qty} / {factor} = {secondary_qty}",
            confidence=100.0, transformations=["dual_uom_derived"],
            metadata={"primary_qty": primary_qty, "factor": factor, "secondary_qty": secondary_qty}
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]):
        pass


class FieldComparisonHandler(ValidationRuleHandler):
    """
    Compare two numeric fields using a configurable operator and flag violations.

    Supports: gt, gte, lt, lte, eq, neq operators.
    Optionally computes a diff field and checks required field presence.

    Rules: INV-RES-003 (over_reservation_check), CASH-OBAL-003 (petty_cash_verification)
    """

    def __init__(self):
        super().__init__(
            rule_code="FIELD_CMP",
            rule_name="Field Comparison"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        field_a = config.get("field_a", "")
        field_b = config.get("field_b", "")
        operator = config.get("operator", "gt")
        flag_field = config.get("flag_field", "comparison_status")
        flag_value = config.get("flag_value", "VIOLATION")
        diff_field = config.get("compute_diff_field")
        required_fields = config.get("required_fields", [])

        # Parse both fields as floats
        val_a = self._parse_float(record.get(field_a))
        val_b = self._parse_float(record.get(field_b))

        if val_a is None or val_b is None:
            record[flag_field] = "UNPARSEABLE"
            missing = []
            if val_a is None:
                missing.append(field_a)
            if val_b is None:
                missing.append(field_b)
            return False, f"Cannot parse numeric fields: {', '.join(missing)}"

        # Compute diff if requested
        if diff_field:
            record[diff_field] = round(val_a - val_b, 4)

        # Evaluate operator
        triggered = False
        if operator == "gt":
            triggered = val_a > val_b
        elif operator == "gte":
            triggered = val_a >= val_b
        elif operator == "lt":
            triggered = val_a < val_b
        elif operator == "lte":
            triggered = val_a <= val_b
        elif operator == "eq":
            triggered = val_a == val_b
        elif operator == "neq":
            triggered = val_a != val_b

        # Check required fields presence
        missing_required = []
        if triggered and required_fields:
            for rf in required_fields:
                rv = self._safe_str(record.get(rf, ""))
                if not rv:
                    missing_required.append(rf)

        if triggered:
            record[flag_field] = flag_value
            msg = f"{field_a}({val_a}) {operator} {field_b}({val_b}) = True"
            if missing_required:
                record[flag_field] = f"{flag_value}_MISSING_CERT"
                msg += f"; missing required: {', '.join(missing_required)}"
            return False, msg

        record[flag_field] = "OK"
        return True, f"{field_a}({val_a}) {operator} {field_b}({val_b}) = False, no issue"

    @staticmethod
    def _parse_float(value: Any):
        if value is None:
            return None
        try:
            s = str(value).strip()
            return float(s) if s else None
        except (ValueError, TypeError):
            return None


class StaleRecordDetectionHandler(ValidationRuleHandler):
    """
    Detect stale/obsolete inventory records by last transaction date.

    Computes months since last transaction relative to cutover date and
    applies tiered thresholds (e.g. 36m=OBSOLETE, 24m=SLOW_MOVING).
    Optionally skips zero/negative qty records.

    Rules: INV-DUPE-002 (obsolete_stock_detection)
    """

    def __init__(self):
        super().__init__(
            rule_code="STALE_DETECT",
            rule_name="Stale Record Detection"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        last_txn_field = config.get("last_transaction_date_field", "last_transaction_date")
        cutover_field = config.get("cutover_date_field", "cutover_date")
        thresholds = config.get("thresholds", [
            {"months_no_movement": 36, "flag_value": "OBSOLETE"},
            {"months_no_movement": 24, "flag_value": "SLOW_MOVING"},
        ])
        apply_positive_only = config.get("apply_only_when_positive_qty", False)
        qty_field = config.get("qty_field", "on_hand_qty")
        flag_field = config.get("flag_field", "staleness_status")
        date_formats = config.get("input_date_formats", ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"])

        # Check qty filter
        if apply_positive_only:
            raw_qty = record.get(qty_field)
            try:
                qty = float(raw_qty) if raw_qty is not None and str(raw_qty).strip() else 0.0
            except (ValueError, TypeError):
                qty = 0.0
            if qty <= 0:
                record[flag_field] = "SKIPPED_ZERO_QTY"
                return True, "Zero/negative qty, skipped stale check"

        # Parse dates
        last_txn_date = self._parse_date(record.get(last_txn_field), date_formats)
        cutover_date = self._parse_date(record.get(cutover_field), date_formats)

        if last_txn_date is None:
            record[flag_field] = "NO_TRANSACTION_DATE"
            return False, f"Cannot parse last transaction date: {record.get(last_txn_field)}"

        if cutover_date is None:
            record[flag_field] = "NO_CUTOVER_DATE"
            return False, f"Cannot parse cutover date: {record.get(cutover_field)}"

        # Compute months gap
        months_gap = (cutover_date.year - last_txn_date.year) * 12 + (cutover_date.month - last_txn_date.month)
        record["months_no_movement"] = months_gap

        # Sort thresholds descending by months_no_movement to match highest first
        sorted_thresholds = sorted(thresholds, key=lambda t: t.get("months_no_movement", 0), reverse=True)

        for t in sorted_thresholds:
            threshold_months = t.get("months_no_movement", 0)
            t_flag = t.get("flag_value", "STALE")
            if months_gap >= threshold_months:
                record[flag_field] = t_flag
                return False, f"Stale: {months_gap} months no movement (threshold: {threshold_months}m = {t_flag})"

        record[flag_field] = "ACTIVE"
        return True, f"Active: {months_gap} months since last transaction"

    @staticmethod
    def _parse_date(value: Any, formats: List[str]):
        if value is None:
            return None
        s = str(value).strip()
        if not s:
            return None
        for fmt in formats:
            try:
                return datetime.strptime(s, fmt)
            except ValueError:
                continue
        return None
