"""
Text Processing Rule Handlers
==============================

Handlers for regex-based text cleanup and keyword extraction:
- ITEM-G-002: Regex replacement (special character cleanup)
- OPP-LINK-002: Field extraction (keyword extraction from notes)

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any
import re
from .base import RuleExecutionResult, TransformationRuleHandler, EnrichmentRuleHandler


class RegexReplacementHandler(TransformationRuleHandler):
    """
    Apply regex find-and-replace patterns to specified fields.

    Each pattern in the config is applied in order. Tracks all transformations.

    Rules: ITEM-G-002
    """

    def __init__(self):
        super().__init__(
            rule_code="REGEX_REPLACE",
            rule_name="Regex Replacement"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        apply_to_fields = config.get("apply_to_fields", [])
        patterns = config.get("patterns", [])

        if not apply_to_fields or not patterns:
            return RuleExecutionResult(
                success=False, field_name="regex_replacement",
                value_before="", value_after="",
                message="No fields or patterns configured", confidence=0.0
            )

        fields_changed = []
        for field in apply_to_fields:
            value = self._safe_str(record.get(field, ""))
            if not value:
                continue

            original = value
            for pat in patterns:
                find = pat.get("find", "")
                replace = pat.get("replace", "")
                flags_str = pat.get("flags", "")
                if not find:
                    continue

                flags = 0
                if "i" in flags_str:
                    flags |= re.IGNORECASE
                if "m" in flags_str:
                    flags |= re.MULTILINE

                value = re.sub(find, replace, value, flags=flags)

            value = self._normalize_spaces(value)
            if value != original:
                record[field] = value
                fields_changed.append(field)

        if not fields_changed:
            return RuleExecutionResult(
                success=True, field_name="regex_replacement",
                value_before="NO_CHANGES", value_after="NO_CHANGES",
                message="No patterns matched, fields unchanged", confidence=100.0
            )

        return RuleExecutionResult(
            success=True, field_name="regex_replacement",
            value_before=f"{len(fields_changed)} fields",
            value_after="cleaned",
            message=f"Regex replacement applied to {len(fields_changed)} field(s): {', '.join(fields_changed)}",
            confidence=100.0, transformations=["regex_replaced"],
            metadata={"fields_changed": fields_changed}
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]):
        pass


class FieldExtractionHandler(EnrichmentRuleHandler):
    """
    Extract keywords and patterns from text fields into target fields.

    Scans a source field for keywords defined in extraction_rules and writes
    results (presence, matched text, or count) to target fields.

    Rules: OPP-LINK-002
    """

    def __init__(self):
        super().__init__(
            rule_code="FIELD_EXTRACT",
            rule_name="Field Extraction"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_field = config.get("source_field", "")
        extraction_rules = config.get("extraction_rules", [])
        case_insensitive = config.get("case_insensitive", True)

        if not source_field or not extraction_rules:
            return RuleExecutionResult(
                success=False, field_name="field_extraction",
                value_before="", value_after="",
                message="No source field or extraction rules configured", confidence=0.0
            )

        text = self._safe_str(record.get(source_field, ""))
        if not text:
            return RuleExecutionResult(
                success=False, field_name="field_extraction",
                value_before="", value_after="",
                message=f"Empty source field: {source_field}", confidence=0.0
            )

        search_text = text.lower() if case_insensitive else text
        fields_added = []

        for rule in extraction_rules:
            keywords = rule.get("keywords", [])
            target_field = rule.get("target_field", "")
            mode = rule.get("mode", "presence")

            if not keywords or not target_field:
                continue

            matches = []
            for kw in keywords:
                search_kw = kw.lower() if case_insensitive else kw
                if search_kw in search_text:
                    matches.append(kw)

            if mode == "presence":
                record[target_field] = len(matches) > 0
            elif mode == "extract":
                record[target_field] = matches if matches else []
            elif mode == "count":
                record[target_field] = len(matches)

            fields_added.append(target_field)

        if not fields_added:
            return RuleExecutionResult(
                success=False, field_name="field_extraction",
                value_before=text[:50], value_after="",
                message="No extraction rules produced results", confidence=0.0
            )

        return RuleExecutionResult(
            success=True, field_name="field_extraction",
            value_before=text[:50],
            value_after=f"{len(fields_added)} fields extracted",
            message=f"Extracted {len(fields_added)} field(s): {', '.join(fields_added)}",
            confidence=100.0, transformations=["fields_extracted"],
            metadata={"fields_added": fields_added}
        )

    def _enrich(self, record: Dict[str, Any], config: Dict[str, Any]):
        pass


class CrossReferenceExtractionHandler(EnrichmentRuleHandler):
    """
    Extract cross-reference identifiers from text fields using regex patterns.

    For each source field, runs each named regex pattern and stores the first
    match in the corresponding target field.

    Rules: ASSET-LINK-001, ASSET-LINK-002, ASSET-LINK-003
    """

    def __init__(self):
        super().__init__(
            rule_code="XREF_EXTRACT",
            rule_name="Cross-Reference Extraction"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        extract_from = config.get("extract_from_fields", [])
        patterns = config.get("patterns", {})
        store_in = config.get("store_in", {})
        preserve_original = config.get("preserve_original", True)

        if not extract_from or not patterns:
            return RuleExecutionResult(
                success=False, field_name="cross_reference_extraction",
                value_before="", value_after="",
                message="No extract_from_fields or patterns configured", confidence=0.0
            )

        extractions = {}  # pattern_name -> matched value

        for field in extract_from:
            text = self._safe_str(record.get(field, ""))
            if not text:
                continue
            if preserve_original and f"{field}_original" not in record:
                record[f"{field}_original"] = text

            for pat_name, pat_regex in patterns.items():
                if pat_name in extractions:
                    continue  # already found for this pattern
                match = re.search(pat_regex, text)
                if match:
                    extractions[pat_name] = match.group(0)

        # Store extractions in target fields
        fields_written = []
        for pat_name, value in extractions.items():
            target = store_in.get(pat_name, pat_name)
            record[target] = value
            fields_written.append(target)

        if not fields_written:
            return RuleExecutionResult(
                success=False, field_name="cross_reference_extraction",
                value_before=f"{len(extract_from)} fields scanned",
                value_after="no matches",
                message="No patterns matched in source fields",
                confidence=0.0
            )

        return RuleExecutionResult(
            success=True, field_name="cross_reference_extraction",
            value_before=f"{len(extract_from)} fields scanned",
            value_after=f"{len(fields_written)} extracted",
            message=f"Extracted {len(fields_written)} reference(s): {', '.join(fields_written)}",
            confidence=100.0, transformations=["cross_references_extracted"],
            metadata={"extractions": extractions, "fields_written": fields_written}
        )

    def _enrich(self, record: Dict[str, Any], config: Dict[str, Any]):
        pass
