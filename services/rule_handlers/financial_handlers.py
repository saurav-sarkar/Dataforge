"""
Financial & Asset Rule Handlers
================================

Handlers for asset accounting, balance validation, location normalization,
and anomaly detection:
- ASSET-ACCT-001: Cost normalization (consolidate cost components)
- ASSET-ACCT-003: Balance validation (cost - depreciation ≈ NBV)
- ASSET-LOC-001: Location normalization (free-text → hierarchy)
- ASSET-DUPE-003: Anomaly detection (zero cost, negative life, etc.)

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Tuple
import re
import json
from .base import (
    RuleExecutionResult,
    TransformationRuleHandler,
    ValidationRuleHandler,
)


class CostNormalizationHandler(TransformationRuleHandler):
    """
    Consolidate cost component fields into a single total cost field.

    Sums numeric component fields, stores breakdown as JSON, and flags
    mixed or missing currency.

    Rules: ASSET-ACCT-001
    """

    def __init__(self):
        super().__init__(
            rule_code="COST_NORM",
            rule_name="Cost Normalization"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        components = config.get("consolidate_components", [])
        target_field = config.get("target_field", "total_cost")
        breakdown_field = config.get("store_breakdown_in", "cost_breakdown")
        currency_field = config.get("functional_currency_field", "currency_code")
        flag_mixed = config.get("flag_mixed_currency", True)
        flag_missing = config.get("flag_missing_currency", True)

        if not components:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before="", value_after="",
                message="No cost components configured", confidence=0.0
            )

        total = 0.0
        breakdown = {}
        for comp in components:
            raw = record.get(comp)
            try:
                val = float(raw) if raw is not None and str(raw).strip() else 0.0
            except (ValueError, TypeError):
                val = 0.0
            breakdown[comp] = val
            total += val

        record[target_field] = round(total, 2)
        record[breakdown_field] = json.dumps(breakdown)

        # Currency checks
        flags = []
        currency = self._safe_str(record.get(currency_field, ""))
        if flag_missing and not currency:
            flags.append("MISSING_CURRENCY")
            record[f"{target_field}_status"] = "MISSING_CURRENCY"

        if flag_mixed:
            # Check if record has multiple currency fields with different values
            currency_fields = [f for f in record if f.endswith("_currency")]
            currencies = set()
            for cf in currency_fields:
                cv = self._safe_str(record.get(cf, ""))
                if cv:
                    currencies.add(cv.upper())
            if len(currencies) > 1:
                flags.append("MIXED_CURRENCY")
                record[f"{target_field}_status"] = "MIXED_CURRENCY"

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=f"{len(components)} components",
            value_after=str(round(total, 2)),
            message=f"Consolidated {len(components)} components: total={round(total, 2)}",
            confidence=100.0, transformations=["cost_consolidated"],
            metadata={"breakdown": breakdown, "flags": flags}
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]):
        pass


class BalanceValidationHandler(ValidationRuleHandler):
    """
    Validate asset balance: cost - accumulated depreciation ≈ NBV.

    Runs configurable checks: nbv_non_negative, accum_depn_lte_cost,
    formula_balance (cost - depn ≈ nbv within tolerance).

    Rules: ASSET-ACCT-003
    """

    def __init__(self):
        super().__init__(
            rule_code="BAL_VALID",
            rule_name="Balance Validation"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        cost_field = config.get("cost_field", "total_cost")
        depn_field = config.get("depreciation_field", "accumulated_depreciation")
        nbv_field = config.get("nbv_field", "net_book_value")
        tolerance_amt = config.get("tolerance_amount", 0.01)
        tolerance_pct = config.get("tolerance_pct")
        checks = config.get("checks", ["nbv_non_negative", "accum_depn_lte_cost", "formula_balance"])
        flag_field = config.get("flag_field", "balance_status")
        flag_values = config.get("flag_values", {})

        # Parse numeric fields
        cost = self._parse_num(record.get(cost_field))
        depn = self._parse_num(record.get(depn_field))
        nbv = self._parse_num(record.get(nbv_field))

        for check in checks:
            if check == "nbv_non_negative":
                if nbv is not None and nbv < 0:
                    flag_val = flag_values.get("nbv_non_negative", "NEGATIVE_NBV")
                    record[flag_field] = flag_val
                    return False, f"Negative NBV: {nbv}"

            elif check == "accum_depn_lte_cost":
                if cost is not None and depn is not None and depn > cost:
                    flag_val = flag_values.get("accum_depn_lte_cost", "DEPN_EXCEEDS_COST")
                    record[flag_field] = flag_val
                    return False, f"Depreciation ({depn}) exceeds cost ({cost})"

            elif check == "formula_balance":
                if cost is not None and depn is not None and nbv is not None:
                    expected_nbv = cost - depn
                    diff = abs(expected_nbv - nbv)
                    tol = tolerance_amt
                    if tolerance_pct and cost != 0:
                        tol = max(tol, abs(cost) * tolerance_pct / 100.0)
                    if diff > tol:
                        flag_val = flag_values.get("formula_balance", "BALANCE_MISMATCH")
                        record[flag_field] = flag_val
                        return False, f"Balance mismatch: cost({cost}) - depn({depn}) = {expected_nbv}, but NBV = {nbv} (diff={diff:.2f})"

        record[flag_field] = "BALANCED"
        return True, "All balance checks passed"

    @staticmethod
    def _parse_num(value: Any):
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None


class LocationNormalizationHandler(TransformationRuleHandler):
    """
    Split free-text location into hierarchy level fields.

    Parses location strings like "Site A > Building 1 > Floor 2 > Room 101"
    into separate fields (site, building, floor, room).

    Rules: ASSET-LOC-001
    """

    def __init__(self):
        super().__init__(
            rule_code="LOC_NORM",
            rule_name="Location Normalization"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_field = config.get("source_field", "location")
        hierarchy = config.get("location_hierarchy", ["site", "building", "floor", "room"])
        separators = config.get("separator_patterns", [r"\s*>\s*", r"\s*-\s*", r"\s*/\s*"])
        store_original = config.get("store_original", True)
        original_field = config.get("original_field", f"{source_field}_original")
        flag_unmatched = config.get("flag_unmatched", True)

        raw = self._safe_str(record.get(source_field, ""))
        if not raw:
            return RuleExecutionResult(
                success=False, field_name=source_field,
                value_before="", value_after="",
                message=f"Empty location field: {source_field}", confidence=0.0
            )

        if store_original:
            record[original_field] = raw

        # Try each separator pattern until one splits into >1 part
        parts = [raw]
        for sep in separators:
            candidate = re.split(sep, raw)
            if len(candidate) > 1:
                parts = candidate
                break

        # Map parts to hierarchy levels
        assigned = []
        for i, level in enumerate(hierarchy):
            if i < len(parts):
                cleaned = parts[i].strip()
                record[level] = cleaned
                assigned.append(level)
            else:
                record[level] = ""

        unmatched = len(parts) < len(hierarchy)
        if unmatched and flag_unmatched:
            record[f"{source_field}_status"] = "PARTIAL_HIERARCHY"

        return RuleExecutionResult(
            success=True, field_name=source_field,
            value_before=raw,
            value_after=f"{len(assigned)} levels assigned",
            message=f"Location split into {len(assigned)} hierarchy level(s): {', '.join(assigned)}",
            confidence=90.0 if not unmatched else 60.0,
            transformations=["location_normalized"],
            metadata={"levels_assigned": assigned, "parts_found": len(parts), "hierarchy_size": len(hierarchy)}
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]):
        pass


class AnomalyDetectionHandler(ValidationRuleHandler):
    """
    Detect data anomalies in asset records using configurable checks.

    Each check evaluates a field against a condition (zero cost, negative life,
    massive negative NBV, etc.) and flags anomalous records.

    Rules: ASSET-DUPE-003
    """

    def __init__(self):
        super().__init__(
            rule_code="ANOMALY_DETECT",
            rule_name="Anomaly Detection"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        anomaly_checks = config.get("anomaly_checks", [])
        flag_field = config.get("flag_field", "anomaly_status")
        flag_value = config.get("flag_value", "ANOMALY_DETECTED")

        if not anomaly_checks:
            record[flag_field] = "OK"
            return True, "No anomaly checks configured"

        anomalies_found = []
        for check in anomaly_checks:
            check_name = check.get("check", "")
            field = check.get("field", "")
            operator = check.get("operator", "eq")
            threshold = check.get("value", 0)

            raw = record.get(field)
            try:
                val = float(raw) if raw is not None and str(raw).strip() else None
            except (ValueError, TypeError):
                val = None

            triggered = False
            if operator == "eq":
                triggered = val is not None and val == threshold
            elif operator == "eq_or_null":
                triggered = val is None or val == threshold
            elif operator == "lt":
                triggered = val is not None and val < threshold
            elif operator == "lte":
                triggered = val is not None and val <= threshold
            elif operator == "gt":
                triggered = val is not None and val > threshold
            elif operator == "is_null":
                triggered = val is None
            elif operator == "has_flag":
                # Check a pre-existing string flag field
                flag_val = self._safe_str(record.get(field, ""))
                triggered = flag_val == str(threshold)

            if triggered:
                anomalies_found.append(check_name or f"{field}_{operator}_{threshold}")

        if anomalies_found:
            record[flag_field] = flag_value
            record["anomalies_detected"] = anomalies_found
            return False, f"Anomalies detected: {', '.join(anomalies_found)}"

        record[flag_field] = "OK"
        return True, "No anomalies detected"
