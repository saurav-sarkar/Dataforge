"""
Reference Table Lookup Handlers
================================

Handlers for transformation rules that look up values from pre-loaded
reference tables (Client Data DB).

- RefTableLookupHandler: Single-value lookup (e.g., Arizona → AZ)
- CrossTableLookupHandler: Multi-field copy from a matched ref table row

The executor pre-loads reference table data into config["_preloaded_ref_data"]
before execution starts. Handlers build an O(1) lookup dict on first call,
then perform instant lookups per record.

Author: DataForge AI
Date: 2026-03-03
"""

from typing import Dict, List, Any, Optional
from .base import RuleExecutionResult, RuleHandler

import logging

logger = logging.getLogger(__name__)


class RefTableLookupHandler(RuleHandler):
    """
    Look up a single value from a pre-loaded reference table.

    Config:
        reference_table_name: Name of the ref table (for display / logging)
        lookup_key_column:    Column in the ref table to match against
        return_column:        Column in the ref table to return
        source_field:         Field in the source record to use as lookup key
        target_field:         Field in the source record to write the result
        case_insensitive:     Whether lookup is case-insensitive (default: true)
        default_value:        Value to use when no match found (default: None)
        flag_unmapped:        If true, report failure for unmatched records

    Pre-loaded data injected by executor:
        _preloaded_ref_data:  List of row dicts from the reference table
    """

    def __init__(self):
        super().__init__(
            rule_code="REF_TABLE_LOOKUP",
            rule_name="Reference Table Lookup"
        )
        self._lookup_cache: Dict[str, Dict[str, str]] = {}

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_field = config.get("source_field", "")
        target_field = config.get("target_field", source_field)
        lookup_key_col = config.get("lookup_key_column", "")
        return_col = config.get("return_column", "")
        case_insensitive = config.get("case_insensitive", True)
        default_value = config.get("default_value")
        flag_unmapped = config.get("flag_unmapped", True)

        if not source_field or not lookup_key_col or not return_col:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=None, value_after=None,
                message="Missing required config: source_field, lookup_key_column, or return_column",
                confidence=0.0,
            )

        # Build lookup dict on first call (O(1) per record after this)
        cache_key = f"{config.get('reference_table_name', '')}:{lookup_key_col}:{return_col}:{case_insensitive}"
        if cache_key not in self._lookup_cache:
            ref_data = config.get("_preloaded_ref_data", [])
            lookup_dict: Dict[str, str] = {}
            for row in ref_data:
                key = self._safe_str(row.get(lookup_key_col, ""))
                val = self._safe_str(row.get(return_col, ""))
                if case_insensitive:
                    key = key.lower()
                lookup_dict[key] = val
            self._lookup_cache[cache_key] = lookup_dict

        lookup_dict = self._lookup_cache[cache_key]

        # Perform lookup
        source_value = self._safe_str(record.get(source_field, ""))
        value_before = self._safe_str(record.get(target_field, ""))
        lookup_key = source_value.lower() if case_insensitive else source_value

        if not source_value:
            return RuleExecutionResult(
                success=True, field_name=target_field,
                value_before=value_before, value_after=value_before,
                message="Source field is empty — skipped",
                confidence=100.0,
            )

        matched_value = lookup_dict.get(lookup_key)

        if matched_value is not None:
            record[target_field] = matched_value
            return RuleExecutionResult(
                success=True, field_name=target_field,
                value_before=value_before, value_after=matched_value,
                message=f"Mapped '{source_value}' → '{matched_value}'",
                confidence=100.0,
                transformations=["ref_table_lookup"],
            )
        else:
            # No match
            if default_value is not None:
                record[target_field] = default_value
                return RuleExecutionResult(
                    success=not flag_unmapped, field_name=target_field,
                    value_before=value_before, value_after=default_value,
                    message=f"No match for '{source_value}' — using default '{default_value}'",
                    confidence=50.0,
                    transformations=["ref_table_lookup_default"],
                )
            else:
                return RuleExecutionResult(
                    success=not flag_unmapped, field_name=target_field,
                    value_before=value_before, value_after=value_before,
                    message=f"No match found for '{source_value}' in reference table",
                    confidence=0.0 if flag_unmapped else 100.0,
                )


class CrossTableLookupHandler(RuleHandler):
    """
    Copy multiple fields from a matched reference table row into the source record.

    Config:
        reference_table_name: Name of the ref table
        lookup_key_column:    Column in the ref table to match against
        source_field:         Field in the source record to use as lookup key
        field_mapping:        Dict mapping ref_column → source_target_field
        case_insensitive:     Whether lookup is case-insensitive (default: true)

    Pre-loaded data injected by executor:
        _preloaded_ref_data:  List of row dicts from the reference table
    """

    def __init__(self):
        super().__init__(
            rule_code="CROSS_TABLE_LOOKUP",
            rule_name="Cross-Table Lookup"
        )
        self._row_cache: Dict[str, Dict[str, Dict[str, Any]]] = {}

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_field = config.get("source_field", "")
        lookup_key_col = config.get("lookup_key_column", "")
        field_mapping = config.get("field_mapping", {})
        case_insensitive = config.get("case_insensitive", True)

        if not source_field or not lookup_key_col or not field_mapping:
            return RuleExecutionResult(
                success=False, field_name=source_field,
                value_before=None, value_after=None,
                message="Missing required config: source_field, lookup_key_column, or field_mapping",
                confidence=0.0,
            )

        # Build row lookup cache on first call
        cache_key = f"{config.get('reference_table_name', '')}:{lookup_key_col}:{case_insensitive}"
        if cache_key not in self._row_cache:
            ref_data = config.get("_preloaded_ref_data", [])
            row_dict: Dict[str, Dict[str, Any]] = {}
            for row in ref_data:
                key = self._safe_str(row.get(lookup_key_col, ""))
                if case_insensitive:
                    key = key.lower()
                row_dict[key] = row
            self._row_cache[cache_key] = row_dict

        row_dict = self._row_cache[cache_key]

        source_value = self._safe_str(record.get(source_field, ""))
        lookup_key = source_value.lower() if case_insensitive else source_value

        if not source_value:
            return RuleExecutionResult(
                success=True, field_name=source_field,
                value_before=source_value, value_after=source_value,
                message="Source field is empty — skipped",
                confidence=100.0,
            )

        matched_row = row_dict.get(lookup_key)
        if not matched_row:
            return RuleExecutionResult(
                success=False, field_name=source_field,
                value_before=source_value, value_after=source_value,
                message=f"No match found for '{source_value}' in reference table",
                confidence=0.0,
            )

        # Copy fields
        fields_set = []
        first_target = None
        first_before = None
        first_after = None
        for ref_col, target_field in field_mapping.items():
            ref_value = self._safe_str(matched_row.get(ref_col, ""))
            old_value = self._safe_str(record.get(target_field, ""))
            record[target_field] = ref_value
            fields_set.append(f"{target_field}={ref_value}")
            if first_target is None:
                first_target = target_field
                first_before = old_value
                first_after = ref_value

        return RuleExecutionResult(
            success=True,
            field_name=first_target or source_field,
            value_before=first_before or source_value,
            value_after=first_after or source_value,
            message=f"Matched '{source_value}': set {', '.join(fields_set)}",
            confidence=100.0,
            transformations=["cross_table_lookup"],
            metadata={"fields_set": len(fields_set)},
        )
