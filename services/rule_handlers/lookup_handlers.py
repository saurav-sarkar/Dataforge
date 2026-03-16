"""
Lookup, UOM, Cross-Reference & Alignment Rule Handlers
========================================================

Handlers for reference data lookups, UOM conversion validation,
cross-reference assignment, cross-OpCo alignment, lookup mapping,
and field presence validation:
- ITEM-UOM-001, ITEM-CAT-001: Lookup replacement (UOM/category mapping)
- ITEM-UOM-002/003: UOM conversion validation (single + batch)
- ITEM-G-012: Cross-reference assignment (customer/supplier part numbers)
- ITEM-XOPCO-001: Cross-OpCo alignment (template-based field alignment)
- OPP-STAGE-001/002, OPP-FIN-002: Lookup mapping (stage/probability/currency)
- OPP-STAGE-003: Field presence validation (required/recommended per stage)

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Tuple
import json
from .base import (
    RuleExecutionResult,
    TransformationRuleHandler,
    ValidationRuleHandler,
    EnrichmentRuleHandler,
)


class LookupReplacementHandler(TransformationRuleHandler):
    """
    Replace field values using an inline lookup table.

    Designed for reference-data-style replacements (UOM codes, category codes)
    with opco_aware and store_original semantics.

    Rules: ITEM-UOM-001, ITEM-CAT-001
    """

    def __init__(self):
        super().__init__(
            rule_code="LOOKUP_REPLACE",
            rule_name="Lookup Replacement"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_field = config.get("source_field", "")
        target_field = config.get("target_field", source_field)
        mapping = config.get("mapping", {})
        case_insensitive = config.get("case_insensitive", True)
        flag_unmapped = config.get("flag_unmapped", False)
        store_original = config.get("store_original", True)
        opco_aware = config.get("opco_aware", False)

        source_value = self._safe_str(record.get(source_field, ""))
        if not source_value:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before="", value_after="",
                message=f"Empty source field: {source_field}", confidence=0.0
            )

        # Build case-insensitive lookup index
        lookup = {}
        for k, v in mapping.items():
            key = k.lower() if case_insensitive else k
            lookup[key] = v

        lookup_val = source_value.lower() if case_insensitive else source_value
        mapped = None

        # OpCo-aware: try "{opco}:{value}" first
        if opco_aware:
            opco_code = self._safe_str(
                record.get("opco_code") or record.get("operating_company_code", "")
            )
            if opco_code:
                opco_key = f"{opco_code.lower()}:{lookup_val}" if case_insensitive else f"{opco_code}:{source_value}"
                mapped = lookup.get(opco_key)

        if mapped is None:
            mapped = lookup.get(lookup_val)

        if mapped is not None:
            if store_original:
                record[f"{source_field}_original"] = source_value
            record[target_field] = mapped
            return RuleExecutionResult(
                success=True, field_name=target_field,
                value_before=source_value, value_after=mapped,
                message=f"Lookup replaced '{source_value}' -> '{mapped}'",
                confidence=100.0, transformations=["lookup_replaced"],
                metadata={"source_field": source_field}
            )

        # Unmapped
        if flag_unmapped:
            record[f"{target_field}_status"] = "UNMAPPED"
        return RuleExecutionResult(
            success=False, field_name=target_field,
            value_before=source_value, value_after=source_value,
            message=f"No lookup match for '{source_value}'",
            confidence=0.0, transformations=["flagged_unmapped"] if flag_unmapped else []
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]):
        pass


class UomConversionValidationHandler(ValidationRuleHandler):
    """
    Validate UOM conversion pairs and detect cross-OpCo rate conflicts.

    Single-record: validate secondary UOM is allowed and rate > 0.
    Batch: group by (primary, secondary) UOM and detect rate conflicts.

    Rules: ITEM-UOM-002 (single), ITEM-UOM-003 (batch)
    """

    supports_batch = True

    def __init__(self):
        super().__init__(
            rule_code="UOM_CONV_VALID",
            rule_name="UOM Conversion Validation"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        primary_field = config.get("primary_uom_field", "primary_uom")
        secondary_field = config.get("secondary_uom_field", "secondary_uom")
        rate_field = config.get("conversion_rate_field", "conversion_rate")
        valid_conversions = config.get("valid_conversions", {})

        primary = self._safe_str(record.get(primary_field, ""))
        secondary = self._safe_str(record.get(secondary_field, ""))

        if not primary or not secondary:
            return True, "No UOM pair to validate"

        # Validate conversion rate
        rate = record.get(rate_field)
        try:
            rate_val = float(rate) if rate is not None else 0.0
        except (ValueError, TypeError):
            rate_val = 0.0

        if rate_val <= 0:
            return False, f"Invalid conversion rate: {rate} (must be > 0)"

        # Check valid conversions
        if valid_conversions:
            allowed = valid_conversions.get(primary.upper(), [])
            if allowed and secondary.upper() not in [a.upper() for a in allowed]:
                return False, f"Invalid conversion: {primary} -> {secondary} (allowed: {allowed})"

        # Check transitivity if configured
        if config.get("check_transitivity", False):
            # Transitivity: if A->B and B->C exist, A->C should also be valid
            # For single-record, just flag if the pair exists in valid_conversions
            pass

        return True, f"Valid UOM conversion: {primary} -> {secondary} (rate={rate_val})"

    def execute_batch(
        self,
        records: List[Dict[str, Any]],
        config: Dict[str, Any]
    ) -> List[RuleExecutionResult]:
        if not config.get("detect_conflicts", False):
            return [self.execute(r, config) for r in records]

        primary_field = config.get("primary_uom_field", "primary_uom")
        secondary_field = config.get("secondary_uom_field", "secondary_uom")
        rate_field = config.get("conversion_rate_field", "conversion_rate")
        tolerance = config.get("tolerance", 0.01)

        # Group by (primary_uom, secondary_uom)
        groups: Dict[str, List[int]] = {}
        for idx, rec in enumerate(records):
            primary = self._safe_str(rec.get(primary_field, "")).upper()
            secondary = self._safe_str(rec.get(secondary_field, "")).upper()
            if primary and secondary:
                key = f"{primary}:{secondary}"
                groups.setdefault(key, []).append(idx)

        results: List[RuleExecutionResult] = [None] * len(records)  # type: ignore

        for key, indices in groups.items():
            rates = []
            for i in indices:
                try:
                    rate = float(records[i].get(rate_field, 0))
                except (ValueError, TypeError):
                    rate = 0.0
                rates.append(rate)

            has_conflict = (max(rates) - min(rates)) > tolerance if rates else False

            for idx_pos, i in enumerate(indices):
                if has_conflict:
                    records[i]["uom_conflict_status"] = "CONFLICT"
                    results[i] = RuleExecutionResult(
                        success=True, field_name="validation_status",
                        value_before="UNKNOWN", value_after="INVALID",
                        message=f"Rate conflict in {key}: range={min(rates):.4f}-{max(rates):.4f}",
                        confidence=100.0, transformations=["validation"],
                        metadata={"is_valid": False, "conflict_key": key}
                    )
                else:
                    results[i] = RuleExecutionResult(
                        success=False, field_name="validation_status",
                        value_before="UNKNOWN", value_after="VALID",
                        message=f"No conflict in {key}",
                        confidence=100.0, transformations=["validation"],
                        metadata={"is_valid": True}
                    )

        # Fill remaining (records without UOM pair)
        for i in range(len(records)):
            if results[i] is None:
                results[i] = self.execute(records[i], config)

        return results


class CrossReferenceAssignmentHandler(EnrichmentRuleHandler):
    """
    Extract cross-reference entries from source fields into a JSON array field.

    For each source field with a non-empty value, creates a cross-reference
    entry {type, value, source_field} and appends to the target JSON array.

    Rules: ITEM-G-012
    """

    def __init__(self):
        super().__init__(
            rule_code="XREF_ASSIGN",
            rule_name="Cross-Reference Assignment"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_fields = config.get("source_fields", [])
        target_field = config.get("target_field", "cross_references")
        reference_type_map = config.get("reference_type_map", {})
        skip_empty = config.get("skip_empty", True)

        if not source_fields:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before="", value_after="",
                message="No source fields configured", confidence=0.0
            )

        cross_refs = []
        for field in source_fields:
            value = self._safe_str(record.get(field, ""))
            if skip_empty and not value:
                continue
            ref_type = reference_type_map.get(field, "UNKNOWN")
            cross_refs.append({
                "type": ref_type,
                "value": value,
                "source_field": field
            })

        if not cross_refs:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before="", value_after="[]",
                message="No cross-reference values found", confidence=0.0
            )

        # Merge with existing cross-references if any
        existing = record.get(target_field)
        if isinstance(existing, list):
            cross_refs = existing + cross_refs
        elif isinstance(existing, str):
            try:
                existing_list = json.loads(existing)
                if isinstance(existing_list, list):
                    cross_refs = existing_list + cross_refs
            except (json.JSONDecodeError, TypeError):
                pass

        record[target_field] = cross_refs

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before="",
            value_after=f"{len(cross_refs)} cross-references",
            message=f"Assigned {len(cross_refs)} cross-reference(s)",
            confidence=100.0, transformations=["cross_references_assigned"],
            metadata={"count": len(cross_refs), "types": [r["type"] for r in cross_refs]}
        )

    def _enrich(self, record: Dict[str, Any], config: Dict[str, Any]):
        pass


class CrossOpcoAlignmentHandler(TransformationRuleHandler):
    """
    Align field values across OpCos using template-based comparison.

    Batch: groups records by key_field, determines template values
    (from primary_opco or majority vote), and flags deviations.
    Single-record: validates field presence.

    Rules: ITEM-XOPCO-001
    """

    supports_batch = True

    def __init__(self):
        super().__init__(
            rule_code="XOPCO_ALIGN",
            rule_name="Cross-OpCo Alignment"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        template_fields = config.get("template_fields", [])
        override_flag_field = config.get("override_flag_field", "alignment_status")

        # Single-record: just validate field presence
        missing = [f for f in template_fields if not self._safe_str(record.get(f, ""))]
        if missing:
            record[override_flag_field] = "INCOMPLETE"
            return RuleExecutionResult(
                success=False, field_name=override_flag_field,
                value_before="", value_after="INCOMPLETE",
                message=f"Missing template fields: {', '.join(missing)}",
                confidence=50.0
            )

        record[override_flag_field] = "OK"
        return RuleExecutionResult(
            success=True, field_name=override_flag_field,
            value_before="", value_after="OK",
            message="All template fields present", confidence=100.0
        )

    def execute_batch(
        self,
        records: List[Dict[str, Any]],
        config: Dict[str, Any]
    ) -> List[RuleExecutionResult]:
        key_field = config.get("key_field", "item_number")
        template_fields = config.get("template_fields", [])
        opco_field = config.get("opco_field", "opco_code")
        primary_opco = config.get("primary_opco")
        override_flag_field = config.get("override_flag_field", "alignment_status")

        if not template_fields:
            return [self.execute(r, config) for r in records]

        # Group records by key_field
        groups: Dict[str, List[int]] = {}
        for idx, rec in enumerate(records):
            key = self._safe_str(rec.get(key_field, "")).upper()
            if key:
                groups.setdefault(key, []).append(idx)

        results: List[RuleExecutionResult] = [None] * len(records)  # type: ignore

        for _key, indices in groups.items():
            if len(indices) <= 1:
                # Single record in group, nothing to align
                for i in indices:
                    records[i][override_flag_field] = "SINGLE_OPCO"
                    results[i] = RuleExecutionResult(
                        success=True, field_name=override_flag_field,
                        value_before="", value_after="SINGLE_OPCO",
                        message="Only one OpCo for this item", confidence=100.0
                    )
                continue

            # Determine template values for each field
            template_values: Dict[str, str] = {}
            for field in template_fields:
                if primary_opco:
                    # Use primary_opco as template source
                    for i in indices:
                        if self._safe_str(records[i].get(opco_field, "")).upper() == primary_opco.upper():
                            template_values[field] = self._safe_str(records[i].get(field, ""))
                            break
                if field not in template_values:
                    # Majority vote: most common non-empty value
                    counts: Dict[str, int] = {}
                    for i in indices:
                        val = self._safe_str(records[i].get(field, ""))
                        if val:
                            counts[val] = counts.get(val, 0) + 1
                    if counts:
                        template_values[field] = max(counts, key=counts.get)  # type: ignore

            # Compare each record to template
            for i in indices:
                deviations = []
                for field in template_fields:
                    template_val = template_values.get(field, "")
                    record_val = self._safe_str(records[i].get(field, ""))
                    if template_val and record_val and record_val.upper() != template_val.upper():
                        deviations.append(field)

                if deviations:
                    records[i][override_flag_field] = "DEVIATED"
                    records[i]["alignment_deviations"] = deviations
                    results[i] = RuleExecutionResult(
                        success=False, field_name=override_flag_field,
                        value_before="", value_after="DEVIATED",
                        message=f"Deviations in: {', '.join(deviations)}",
                        confidence=80.0, transformations=["flagged_deviation"],
                        metadata={"deviations": deviations}
                    )
                else:
                    records[i][override_flag_field] = "ALIGNED"
                    results[i] = RuleExecutionResult(
                        success=True, field_name=override_flag_field,
                        value_before="", value_after="ALIGNED",
                        message="Aligned with template", confidence=100.0
                    )

        # Fill ungrouped records
        for i in range(len(records)):
            if results[i] is None:
                results[i] = self.execute(records[i], config)

        return results

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]):
        pass


class LookupMappingHandler(TransformationRuleHandler):
    """
    Map field values using an inline lookup table with default_value support.

    Always stores original value. Designed for stage/status/code translation
    (opportunity stages, probability codes, currency codes).

    Rules: OPP-STAGE-001, OPP-STAGE-002, OPP-FIN-002
    """

    def __init__(self):
        super().__init__(
            rule_code="LOOKUP_MAP",
            rule_name="Lookup Mapping"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        # Multi-field support: source_fields (list) applies same mapping to each field
        source_fields = config.get("source_fields")
        if source_fields and isinstance(source_fields, list):
            return self._execute_multi(record, config, source_fields)

        source_field = config.get("source_field", "")
        target_field = config.get("target_field", source_field)
        mapping = config.get("mapping", {})
        store_original = config.get("store_original", True)
        case_insensitive = config.get("case_insensitive", True)
        default_value = config.get("default_value")
        flag_unmapped = config.get("flag_unmapped", False)

        source_value = self._safe_str(record.get(source_field, ""))
        if not source_value:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before="", value_after="",
                message=f"Empty source field: {source_field}", confidence=0.0
            )

        # Build case-insensitive lookup
        lookup = {}
        for k, v in mapping.items():
            key = k.lower() if case_insensitive else k
            lookup[key] = v

        lookup_val = source_value.lower() if case_insensitive else source_value
        mapped = lookup.get(lookup_val)

        if store_original:
            record[f"{source_field}_original"] = source_value

        if mapped is not None:
            record[target_field] = mapped
            return RuleExecutionResult(
                success=True, field_name=target_field,
                value_before=source_value, value_after=mapped,
                message=f"Mapped '{source_value}' -> '{mapped}'",
                confidence=100.0, transformations=["lookup_mapped"],
                metadata={"source_field": source_field}
            )

        # Apply default if configured
        if default_value is not None:
            record[target_field] = default_value
            return RuleExecutionResult(
                success=True, field_name=target_field,
                value_before=source_value, value_after=default_value,
                message=f"Default applied for unmapped '{source_value}': '{default_value}'",
                confidence=70.0, transformations=["default_applied"],
                metadata={"source_field": source_field, "used_default": True}
            )

        # Unmapped, no default
        if flag_unmapped:
            record[f"{target_field}_status"] = "UNMAPPED"
        return RuleExecutionResult(
            success=False, field_name=target_field,
            value_before=source_value, value_after=source_value,
            message=f"No lookup match for '{source_value}'",
            confidence=0.0, transformations=["flagged_unmapped"] if flag_unmapped else []
        )

    def _execute_multi(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any],
        source_fields: List[str],
    ) -> RuleExecutionResult:
        """Apply the same lookup mapping to multiple source fields."""
        mapping = config.get("mapping", {})
        case_insensitive = config.get("case_insensitive", True)
        store_original = config.get("store_original", True)
        default_value = config.get("default_value")

        lookup = {}
        for k, v in mapping.items():
            key = k.lower() if case_insensitive else k
            lookup[key] = v

        fields_mapped = []
        for field in source_fields:
            val = self._safe_str(record.get(field, ""))
            if not val:
                continue
            if store_original:
                record[f"{field}_original"] = val
            lv = val.lower() if case_insensitive else val
            mapped = lookup.get(lv)
            if mapped is not None:
                record[field] = mapped
                fields_mapped.append(field)
            elif default_value is not None:
                record[field] = default_value
                fields_mapped.append(field)

        if not fields_mapped:
            return RuleExecutionResult(
                success=False, field_name="lookup_mapping",
                value_before=f"{len(source_fields)} fields",
                value_after="no matches",
                message=f"No mapping matches across {len(source_fields)} fields",
                confidence=0.0
            )

        return RuleExecutionResult(
            success=True, field_name="lookup_mapping",
            value_before=f"{len(source_fields)} fields",
            value_after=f"{len(fields_mapped)} mapped",
            message=f"Mapped {len(fields_mapped)} field(s): {', '.join(fields_mapped)}",
            confidence=100.0, transformations=["lookup_mapped"],
            metadata={"fields_mapped": fields_mapped}
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]):
        pass


class FieldPresenceValidationHandler(ValidationRuleHandler):
    """
    Validate required and recommended field presence.

    Checks that required fields are non-empty and not sentinel values.
    Recommended fields generate warnings but don't fail validation.

    Rules: OPP-STAGE-003
    """

    DEFAULT_SENTINELS = ["N/A", "NA", "TBD", "UNKNOWN", "-", ".", "0"]

    def __init__(self):
        super().__init__(
            rule_code="FIELD_PRESENCE",
            rule_name="Field Presence Validation"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        required_fields = config.get("required_fields", [])
        recommended_fields = config.get("recommended_fields", [])
        sentinels = config.get("empty_sentinels", self.DEFAULT_SENTINELS)
        flag_field = config.get("flag_field", "field_presence_status")

        sentinels_upper = [s.upper() for s in sentinels]

        missing_required = []
        missing_recommended = []

        for field in required_fields:
            value = self._safe_str(record.get(field, ""))
            if not value or value.upper() in sentinels_upper:
                missing_required.append(field)

        for field in recommended_fields:
            value = self._safe_str(record.get(field, ""))
            if not value or value.upper() in sentinels_upper:
                missing_recommended.append(field)

        # Build summary
        parts = []
        if missing_required:
            parts.append(f"missing_required: {', '.join(missing_required)}")
        if missing_recommended:
            parts.append(f"missing_recommended: {', '.join(missing_recommended)}")

        if missing_required:
            record[flag_field] = "INCOMPLETE"
            return False, "; ".join(parts)

        if missing_recommended:
            record[flag_field] = "WARNINGS"
            return True, "; ".join(parts)

        record[flag_field] = "COMPLETE"
        return True, "All required and recommended fields present"
