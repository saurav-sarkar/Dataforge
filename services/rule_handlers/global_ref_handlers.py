"""
Global Reference Validation Handlers
=====================================

Handlers for validation rules that check source data values against
global reference tables (Platform DB).

- GlobalRefExistsHandler: Validates value exists in a global reference table
  (e.g., country code exists in ref_global_country)
- GlobalRefFormatHandler: Validates value matches a regex pattern from a
  global reference table (e.g., postal code matches country-specific format)
- GlobalRefCrosswalkHandler: Validates value has a crosswalk mapping

The executor pre-loads reference table data into config["_preloaded_ref_data"]
before execution starts.  Handlers build O(1) lookup structures on first call.

Author: DataForge AI
Date: 2026-03-03
"""

from typing import Dict, List, Any, Optional
import re

from .base import RuleExecutionResult, RuleHandler

import logging

logger = logging.getLogger(__name__)


class GlobalRefExistsHandler(RuleHandler):
    """
    Validate that a source field value exists in a pre-loaded global reference table.

    Use cases:
        - Country code exists in ref_global_country.country_code_a2
        - Currency code exists in ref_global_currency.currency_code
        - Language code exists in ref_global_language.language_code_a2

    Config:
        source_field:          Field in the source record to validate
        ref_table_name:        Name of the global reference table (for logging)
        lookup_column:         Column in the ref table to match against
        case_insensitive:      Whether lookup is case-insensitive (default: true)
        severity:              ERROR or WARN (default: ERROR)
        allow_empty:           Whether empty/null values are valid (default: true)
        valid_values_override: Optional list of additional valid values

    Pre-loaded data injected by executor:
        _preloaded_ref_data:   List of row dicts from the global reference table
    """

    def __init__(self):
        super().__init__(
            rule_code="GLOBAL_REF_EXISTS",
            rule_name="Global Reference Exists Validation"
        )
        self._valid_set_cache: Dict[str, set] = {}

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_field = config.get("source_field", "")
        lookup_column = config.get("lookup_column", "")
        case_insensitive = config.get("case_insensitive", True)
        severity = config.get("severity", "ERROR")
        allow_empty = config.get("allow_empty", True)
        ref_table_name = config.get("ref_table_name", "unknown")

        if not source_field or not lookup_column:
            return RuleExecutionResult(
                success=False, field_name=source_field,
                value_before=None, value_after=None,
                message="Missing required config: source_field or lookup_column",
                confidence=0.0,
            )

        # Build valid value set on first call (O(1) lookups after)
        cache_key = f"{ref_table_name}:{lookup_column}:{case_insensitive}"
        if cache_key not in self._valid_set_cache:
            ref_data = config.get("_preloaded_ref_data", [])
            valid_set: set = set()
            for row in ref_data:
                val = self._safe_str(row.get(lookup_column, ""))
                if val:
                    valid_set.add(val.lower() if case_insensitive else val)

            # Add override values
            overrides = config.get("valid_values_override", [])
            for v in overrides:
                sv = self._safe_str(v)
                if sv:
                    valid_set.add(sv.lower() if case_insensitive else sv)

            self._valid_set_cache[cache_key] = valid_set

        valid_set = self._valid_set_cache[cache_key]

        # Get source value
        source_value = self._safe_str(record.get(source_field, ""))

        if not source_value:
            if allow_empty:
                return RuleExecutionResult(
                    success=True, field_name=source_field,
                    value_before=source_value, value_after=source_value,
                    message="Empty value — skipped (allow_empty=true)",
                    confidence=100.0,
                )
            else:
                return RuleExecutionResult(
                    success=False, field_name=source_field,
                    value_before=source_value, value_after=source_value,
                    message=f"[{severity}] Empty value not allowed for {source_field}",
                    confidence=0.0,
                    metadata={"severity": severity, "validation_type": "exists_in_ref"},
                )

        lookup_val = source_value.lower() if case_insensitive else source_value

        if lookup_val in valid_set:
            return RuleExecutionResult(
                success=True, field_name=source_field,
                value_before=source_value, value_after=source_value,
                message=f"Valid: '{source_value}' exists in {ref_table_name}.{lookup_column}",
                confidence=100.0,
                transformations=["global_ref_exists_valid"],
            )
        else:
            return RuleExecutionResult(
                success=False, field_name=source_field,
                value_before=source_value, value_after=source_value,
                message=f"[{severity}] '{source_value}' not found in {ref_table_name}.{lookup_column}",
                confidence=0.0,
                metadata={"severity": severity, "validation_type": "exists_in_ref"},
            )


class GlobalRefFormatHandler(RuleHandler):
    """
    Validate that a source field matches a regex pattern from a global reference table.

    Use cases:
        - Postal code matches country-specific format from ref_global_postal_format
        - Tax ID matches country-specific format from ref_global_tax_id_format
        - Phone number matches country-specific format

    Config:
        source_field:          Field in the source record to validate
        context_field:         Field used to select the regex (e.g., COUNTRY_CODE)
        ref_table_name:        Name of the global reference table (for logging)
        context_column:        Column in ref table matching context_field value
        regex_column:           Column in ref table containing the regex pattern
        case_insensitive:      Whether context matching is case-insensitive (default: true)
        severity:              ERROR or WARN (default: WARN)
        allow_empty:           Whether empty/null source values are valid (default: true)
        static_regex:          Optional: use a fixed regex instead of ref table lookup

    Pre-loaded data injected by executor:
        _preloaded_ref_data:   List of row dicts from the global reference table
    """

    def __init__(self):
        super().__init__(
            rule_code="GLOBAL_REF_FORMAT",
            rule_name="Global Reference Format Validation"
        )
        self._regex_cache: Dict[str, Dict[str, str]] = {}
        self._compiled_cache: Dict[str, re.Pattern] = {}

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_field = config.get("source_field", "")
        context_field = config.get("context_field", "")
        context_column = config.get("context_column", "")
        regex_column = config.get("regex_column", "regex")
        case_insensitive = config.get("case_insensitive", True)
        severity = config.get("severity", "WARN")
        allow_empty = config.get("allow_empty", True)
        static_regex = config.get("static_regex")
        ref_table_name = config.get("ref_table_name", "unknown")

        if not source_field:
            return RuleExecutionResult(
                success=False, field_name=source_field,
                value_before=None, value_after=None,
                message="Missing required config: source_field",
                confidence=0.0,
            )

        source_value = self._safe_str(record.get(source_field, ""))

        if not source_value:
            if allow_empty:
                return RuleExecutionResult(
                    success=True, field_name=source_field,
                    value_before=source_value, value_after=source_value,
                    message="Empty value — skipped (allow_empty=true)",
                    confidence=100.0,
                )
            else:
                return RuleExecutionResult(
                    success=False, field_name=source_field,
                    value_before=source_value, value_after=source_value,
                    message=f"[{severity}] Empty value not allowed for {source_field}",
                    confidence=0.0,
                    metadata={"severity": severity, "validation_type": "format"},
                )

        # Determine regex to use
        regex_pattern = None

        if static_regex:
            regex_pattern = static_regex
        elif context_field and context_column and regex_column:
            # Look up regex based on context field (e.g., country code)
            context_value = self._safe_str(record.get(context_field, ""))
            if not context_value:
                return RuleExecutionResult(
                    success=True, field_name=source_field,
                    value_before=source_value, value_after=source_value,
                    message=f"Context field '{context_field}' is empty — skipped",
                    confidence=100.0,
                )

            # Build context → regex map on first call
            cache_key = f"{ref_table_name}:{context_column}:{regex_column}:{case_insensitive}"
            if cache_key not in self._regex_cache:
                ref_data = config.get("_preloaded_ref_data", [])
                regex_map: Dict[str, str] = {}
                for row in ref_data:
                    ctx = self._safe_str(row.get(context_column, ""))
                    rgx = self._safe_str(row.get(regex_column, ""))
                    if ctx and rgx:
                        regex_map[ctx.lower() if case_insensitive else ctx] = rgx
                self._regex_cache[cache_key] = regex_map

            regex_map = self._regex_cache[cache_key]
            ctx_key = context_value.lower() if case_insensitive else context_value
            regex_pattern = regex_map.get(ctx_key)

            if not regex_pattern:
                return RuleExecutionResult(
                    success=True, field_name=source_field,
                    value_before=source_value, value_after=source_value,
                    message=f"No format rule for context '{context_value}' — skipped",
                    confidence=100.0,
                    metadata={"context_value": context_value, "skipped": True},
                )
        else:
            return RuleExecutionResult(
                success=False, field_name=source_field,
                value_before=source_value, value_after=source_value,
                message="Missing config: need static_regex or (context_field + context_column + regex_column)",
                confidence=0.0,
            )

        # Compile and cache regex
        if regex_pattern not in self._compiled_cache:
            try:
                self._compiled_cache[regex_pattern] = re.compile(regex_pattern)
            except re.error as e:
                return RuleExecutionResult(
                    success=False, field_name=source_field,
                    value_before=source_value, value_after=source_value,
                    message=f"Invalid regex '{regex_pattern}': {e}",
                    confidence=0.0,
                )

        compiled = self._compiled_cache[regex_pattern]

        if compiled.fullmatch(source_value):
            return RuleExecutionResult(
                success=True, field_name=source_field,
                value_before=source_value, value_after=source_value,
                message=f"Valid: '{source_value}' matches format",
                confidence=100.0,
                transformations=["global_ref_format_valid"],
            )
        else:
            return RuleExecutionResult(
                success=False, field_name=source_field,
                value_before=source_value, value_after=source_value,
                message=f"[{severity}] '{source_value}' does not match expected format for {source_field}",
                confidence=0.0,
                metadata={
                    "severity": severity,
                    "validation_type": "format",
                    "expected_pattern": regex_pattern,
                },
            )


class GlobalRefCrosswalkHandler(RuleHandler):
    """
    Validate that a source field value has a crosswalk mapping.

    Use cases:
        - Source system code has a target Fusion code in a crosswalk set
        - Pre-flight validation before transformation stage applies crosswalk lookup

    Config:
        source_field:          Field in the source record to validate
        ref_table_name:        Crosswalk set key (for logging)
        lookup_column:         Column in pre-loaded crosswalk data matching source values
        target_column:         Column with mapped target value (to check if mapped)
        case_insensitive:      Whether lookup is case-insensitive (default: true)
        severity:              ERROR or WARN (default: WARN)
        allow_empty:           Whether empty values pass (default: true)

    Pre-loaded data injected by executor:
        _preloaded_ref_data:   List of crosswalk rule dicts
    """

    def __init__(self):
        super().__init__(
            rule_code="GLOBAL_REF_CROSSWALK",
            rule_name="Global Reference Crosswalk Validation"
        )
        self._mapping_cache: Dict[str, Dict[str, Optional[str]]] = {}

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_field = config.get("source_field", "")
        lookup_column = config.get("lookup_column", "source_code")
        target_column = config.get("target_column", "target_code")
        case_insensitive = config.get("case_insensitive", True)
        severity = config.get("severity", "WARN")
        allow_empty = config.get("allow_empty", True)
        ref_table_name = config.get("ref_table_name", "crosswalk")

        if not source_field:
            return RuleExecutionResult(
                success=False, field_name=source_field,
                value_before=None, value_after=None,
                message="Missing required config: source_field",
                confidence=0.0,
            )

        source_value = self._safe_str(record.get(source_field, ""))

        if not source_value:
            if allow_empty:
                return RuleExecutionResult(
                    success=True, field_name=source_field,
                    value_before=source_value, value_after=source_value,
                    message="Empty value — skipped (allow_empty=true)",
                    confidence=100.0,
                )
            else:
                return RuleExecutionResult(
                    success=False, field_name=source_field,
                    value_before=source_value, value_after=source_value,
                    message=f"[{severity}] Empty value not allowed for {source_field}",
                    confidence=0.0,
                    metadata={"severity": severity, "validation_type": "crosswalk"},
                )

        # Build mapping cache on first call
        cache_key = f"{ref_table_name}:{lookup_column}:{target_column}:{case_insensitive}"
        if cache_key not in self._mapping_cache:
            ref_data = config.get("_preloaded_ref_data", [])
            mapping: Dict[str, Optional[str]] = {}
            for row in ref_data:
                key = self._safe_str(row.get(lookup_column, ""))
                target = row.get(target_column)
                if key:
                    mapping[key.lower() if case_insensitive else key] = (
                        self._safe_str(target) if target else None
                    )
            self._mapping_cache[cache_key] = mapping

        mapping = self._mapping_cache[cache_key]
        lookup_val = source_value.lower() if case_insensitive else source_value

        if lookup_val not in mapping:
            return RuleExecutionResult(
                success=False, field_name=source_field,
                value_before=source_value, value_after=source_value,
                message=f"[{severity}] '{source_value}' has no crosswalk entry in {ref_table_name}",
                confidence=0.0,
                metadata={"severity": severity, "validation_type": "crosswalk", "mapped": False},
            )

        target_value = mapping[lookup_val]
        if target_value:
            return RuleExecutionResult(
                success=True, field_name=source_field,
                value_before=source_value, value_after=source_value,
                message=f"Valid: '{source_value}' → '{target_value}' in {ref_table_name}",
                confidence=100.0,
                transformations=["global_ref_crosswalk_valid"],
                metadata={"target_value": target_value, "mapped": True},
            )
        else:
            return RuleExecutionResult(
                success=False, field_name=source_field,
                value_before=source_value, value_after=source_value,
                message=f"[{severity}] '{source_value}' exists in {ref_table_name} but is UNMAPPED (no target)",
                confidence=0.0,
                metadata={"severity": severity, "validation_type": "crosswalk", "mapped": False},
            )
