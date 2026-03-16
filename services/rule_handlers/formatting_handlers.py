"""
Date, Numeric & Amount Formatting Rule Handlers
=================================================

Handlers for data format normalization:
- EMP-G-003: Date normalization (multi-format parse → target format)
- OPP-FIN-003: Date normalization with logical checks
- EMP-ASG-004: Numeric normalization (FTE range validation, defaults by worker type)
- OPP-FIN-001: Amount normalization (currency cleanup, unit multipliers)

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Tuple, Optional
from datetime import datetime
import re
from .base import RuleExecutionResult, TransformationRuleHandler


class DateNormalizationHandler(TransformationRuleHandler):
    """
    Normalize date fields to a target format.

    Parses dates from multiple input formats and converts to a standard
    output format (default: MM/DD/YYYY for Oracle Fusion).

    Rules: EMP-G-003
    """

    # Python strptime format strings for common date formats
    FORMAT_MAP = {
        "YYYY-MM-DD": "%Y-%m-%d",
        "DD-MM-YYYY": "%d-%m-%Y",
        "DD/MM/YYYY": "%d/%m/%Y",
        "MM-DD-YYYY": "%m-%d-%Y",
        "MM/DD/YYYY": "%m/%d/%Y",
        "YYYYMMDD": "%Y%m%d",
        "DD.MM.YYYY": "%d.%m.%Y",
        "YYYY/MM/DD": "%Y/%m/%d",
    }

    TARGET_FORMAT_MAP = {
        "MM/DD/YYYY": "%m/%d/%Y",
        "YYYY-MM-DD": "%Y-%m-%d",
        "DD/MM/YYYY": "%d/%m/%Y",
        "DD-MM-YYYY": "%d-%m-%Y",
    }

    def __init__(self):
        super().__init__(
            rule_code="DATE_NORM",
            rule_name="Date Normalization"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        target_format_key = config.get("target_format", "MM/DD/YYYY")
        target_fmt = self.TARGET_FORMAT_MAP.get(target_format_key, "%m/%d/%Y")
        input_formats = config.get("input_formats", list(self.FORMAT_MAP.keys()))
        apply_to_fields = config.get("apply_to_fields", [])

        if not apply_to_fields:
            return RuleExecutionResult(
                success=False, field_name="date_normalization",
                value_before="", value_after="",
                message="No fields configured", confidence=0.0
            )

        fields_changed = []
        for field in apply_to_fields:
            value = self._safe_str(record.get(field, ""))
            if not value:
                continue

            parsed = self._parse_date(value, input_formats)
            if parsed:
                formatted = parsed.strftime(target_fmt)
                if formatted != value:
                    record[field] = formatted
                    fields_changed.append(field)

        # Run logical checks if configured (OPP-FIN-003)
        logical_checks = config.get("logical_checks", [])
        check_results = []
        for check in logical_checks:
            check_type = check.get("check", "")
            flag_field = check.get("flag_field")

            if check_type == "field_after_field":
                field_a = check.get("field_a", "")  # must be later
                field_b = check.get("field_b", "")  # must be earlier
                if not flag_field:
                    flag_field = f"{field_a}_date_check"
                val_a = self._parse_date(self._safe_str(record.get(field_a, "")), input_formats)
                val_b = self._parse_date(self._safe_str(record.get(field_b, "")), input_formats)
                if val_a and val_b:
                    if val_a >= val_b:
                        record[flag_field] = "VALID"
                        check_results.append(f"{field_a}>={field_b}: VALID")
                    else:
                        record[flag_field] = f"INVALID:{field_a}_before_{field_b}"
                        check_results.append(f"{field_a}>={field_b}: INVALID")

            elif check_type == "not_in_future":
                field_a = check.get("field_a", "")
                if not flag_field:
                    flag_field = f"{field_a}_date_check"
                val_a = self._parse_date(self._safe_str(record.get(field_a, "")), input_formats)
                if val_a:
                    if val_a <= datetime.now():
                        record[flag_field] = "VALID"
                        check_results.append(f"{field_a} not_in_future: VALID")
                    else:
                        record[flag_field] = "INVALID:future_date"
                        check_results.append(f"{field_a} not_in_future: INVALID")

            elif check_type == "not_before_date":
                field_a = check.get("field_a", "")
                ref_date_str = check.get("reference_date", "")
                if not flag_field:
                    flag_field = f"{field_a}_date_check"
                val_a = self._parse_date(self._safe_str(record.get(field_a, "")), input_formats)
                ref_date = None
                if ref_date_str:
                    try:
                        ref_date = datetime.fromisoformat(ref_date_str)
                    except ValueError:
                        pass
                if val_a and ref_date:
                    if val_a >= ref_date:
                        record[flag_field] = "VALID"
                        check_results.append(f"{field_a} not_before: VALID")
                    else:
                        record[flag_field] = f"INVALID:before_{ref_date_str}"
                        check_results.append(f"{field_a} not_before: INVALID")

        if not fields_changed and not check_results:
            return RuleExecutionResult(
                success=True, field_name="date_normalization",
                value_before="NO_CHANGES", value_after="NO_CHANGES",
                message="All dates already in target format", confidence=100.0
            )

        metadata = {"fields_changed": fields_changed, "target_format": target_format_key}
        if check_results:
            metadata["logical_checks"] = check_results

        transformations = ["dates_normalized"] if fields_changed else []
        if check_results:
            transformations.append("logical_checks_applied")

        return RuleExecutionResult(
            success=True, field_name="date_normalization",
            value_before=f"{len(fields_changed)} fields",
            value_after=f"normalized to {target_format_key}",
            message=f"Normalized {len(fields_changed)} date field(s){'; ' + str(len(check_results)) + ' logical check(s)' if check_results else ''}",
            confidence=100.0, transformations=transformations,
            metadata=metadata
        )

    def _parse_date(self, value: str, input_formats: List[str]) -> Optional[datetime]:
        """Try to parse a date string using multiple format patterns."""
        cleaned = value.strip()
        for fmt_key in input_formats:
            py_fmt = self.FORMAT_MAP.get(fmt_key)
            if not py_fmt:
                continue
            try:
                return datetime.strptime(cleaned, py_fmt)
            except ValueError:
                continue
        return None

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        pass


class NumericNormalizationHandler(TransformationRuleHandler):
    """
    Normalize and validate numeric fields (e.g., FTE values).

    Validates range (0.0-1.0 for FTE), applies defaults by worker type,
    and flags out-of-range values.

    Rules: EMP-ASG-004
    """

    def __init__(self):
        super().__init__(
            rule_code="NUM_NORM",
            rule_name="Numeric Normalization"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        field = config.get("field", "fte")
        min_value = config.get("min_value", 0.0)
        max_value = config.get("max_value", 1.0)
        defaults = config.get("defaults", {})

        raw_value = record.get(field)
        original_str = str(raw_value) if raw_value is not None else ""

        # Try to parse numeric value
        numeric_value = self._parse_numeric(raw_value)

        if numeric_value is None:
            # Apply default based on worker type if available
            worker_type = self._safe_str(record.get("worker_type", ""))
            default = defaults.get(worker_type.upper())
            if default is not None:
                record[field] = default
                return RuleExecutionResult(
                    success=True, field_name=field,
                    value_before=original_str, value_after=str(default),
                    message=f"Default {field}={default} applied for worker type {worker_type}",
                    confidence=80.0, transformations=["default_applied"],
                    metadata={"worker_type": worker_type, "default": default}
                )
            return RuleExecutionResult(
                success=False, field_name=field,
                value_before=original_str, value_after=original_str,
                message=f"Cannot parse numeric value: {original_str}",
                confidence=0.0
            )

        # Range validation
        if numeric_value < min_value or numeric_value > max_value:
            record[f"{field}_validation_status"] = "OUT_OF_RANGE"
            return RuleExecutionResult(
                success=False, field_name=field,
                value_before=original_str, value_after=str(numeric_value),
                message=f"{field}={numeric_value} outside range [{min_value}, {max_value}]",
                confidence=50.0, transformations=["flagged_out_of_range"],
                metadata={"min": min_value, "max": max_value}
            )

        # Normalize (round to 2 decimal places)
        normalized = round(numeric_value, 2)
        record[field] = normalized

        if str(normalized) == original_str:
            return RuleExecutionResult(
                success=True, field_name=field,
                value_before=original_str, value_after=original_str,
                message="Value already normalized", confidence=100.0
            )

        return RuleExecutionResult(
            success=True, field_name=field,
            value_before=original_str, value_after=str(normalized),
            message=f"{field} normalized to {normalized}",
            confidence=100.0, transformations=["numeric_normalized"]
        )

    @staticmethod
    def _parse_numeric(value: Any) -> Optional[float]:
        """Parse a value to float. Handles percentages like '50%' → 0.5."""
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        s = str(value).strip()
        if not s:
            return None
        # Handle percentage
        if s.endswith('%'):
            try:
                return float(s[:-1]) / 100.0
            except ValueError:
                return None
        try:
            return float(s)
        except ValueError:
            return None

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        pass


class AmountNormalizationHandler(TransformationRuleHandler):
    """
    Normalize currency amount fields.

    Strips currency symbols, detects and applies unit multipliers (K, M, B, CR, LAC),
    normalizes decimal/thousands separators, and rounds to target precision.

    Rules: OPP-FIN-001
    """

    CURRENCY_SYMBOLS = re.compile(r'[$\u00a3\u20ac\u00a5\u20b9\u20a8\u20b1\u20aa\u20a9]')

    DEFAULT_MULTIPLIERS = {
        "K": 1_000, "M": 1_000_000, "B": 1_000_000_000,
        "CR": 10_000_000, "LAC": 100_000, "L": 100_000,
    }

    def __init__(self):
        super().__init__(
            rule_code="AMT_NORM",
            rule_name="Amount Normalization"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        apply_to_fields = config.get("apply_to_fields", [])
        strip_symbols = config.get("strip_currency_symbols", True)
        multipliers = config.get("unit_multipliers", self.DEFAULT_MULTIPLIERS)
        thousands_sep = config.get("thousands_separator", ",")
        target_precision = config.get("target_precision", 2)

        if not apply_to_fields:
            return RuleExecutionResult(
                success=False, field_name="amount_normalization",
                value_before="", value_after="",
                message="No fields configured", confidence=0.0
            )

        fields_changed = []
        for field in apply_to_fields:
            raw = self._safe_str(record.get(field, ""))
            if not raw:
                continue

            original = raw
            value = raw.strip()

            # Strip currency symbols
            if strip_symbols:
                value = self.CURRENCY_SYMBOLS.sub('', value).strip()

            # Detect and apply unit multiplier suffix
            multiplier = 1.0
            value_upper = value.upper().strip()
            for suffix, mult in sorted(multipliers.items(), key=lambda x: -len(x[0])):
                if value_upper.endswith(suffix.upper()):
                    value = value[:len(value) - len(suffix)].strip()
                    multiplier = mult
                    break

            # Remove thousands separators
            if thousands_sep:
                value = value.replace(thousands_sep, "")

            # Parse to float
            try:
                numeric = float(value) * multiplier
            except (ValueError, TypeError):
                continue

            normalized = round(numeric, target_precision)
            formatted = f"{normalized:.{target_precision}f}"

            if formatted != original:
                record[field] = formatted
                fields_changed.append(field)

        if not fields_changed:
            return RuleExecutionResult(
                success=True, field_name="amount_normalization",
                value_before="NO_CHANGES", value_after="NO_CHANGES",
                message="All amounts already normalized", confidence=100.0
            )

        return RuleExecutionResult(
            success=True, field_name="amount_normalization",
            value_before=f"{len(fields_changed)} fields",
            value_after="normalized",
            message=f"Normalized {len(fields_changed)} amount field(s): {', '.join(fields_changed)}",
            confidence=100.0, transformations=["amounts_normalized"],
            metadata={"fields_changed": fields_changed}
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        pass
