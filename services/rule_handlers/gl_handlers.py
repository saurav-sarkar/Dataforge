"""
GL / Chart of Accounts Rule Handlers
======================================

Handlers for GL_COA module rules:
- SegmentFormattingHandler: Multi-mode COA segment processor (trim, uppercase,
  symbol cleanup, dash normalization, length enforcement)
- MappingCardinalityHandler: Validates mapping cardinality (1:1, 1:N, M:N)
  across a batch of records

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Tuple
import re
from .base import (
    RuleExecutionResult,
    TransformationRuleHandler,
    ValidationRuleHandler,
)


class SegmentFormattingHandler(TransformationRuleHandler):
    """
    Multi-mode COA segment processor.

    Iterates over each segment field in the record and applies the configured
    operation:
      - trim + collapse_whitespace: strip and collapse internal whitespace
      - convert UPPER: uppercase the segment value
      - remove_pattern: regex-remove invalid characters
      - collapse_multiple_dashes: collapse runs of dashes to a single dash
      - pad_character + pad_side + trim_if_longer: pad/trim to target length

    Each rule's config drives which operation runs.

    Rules: GL-COA-001 through GL-COA-010 (segment formatting family)
    """

    def __init__(self):
        super().__init__(
            rule_code="SEG_FMT",
            rule_name="Segment Formatting"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        segment_fields = config.get("segment_fields", [])
        apply_to = config.get("apply_to", "all_coa_segments")
        if apply_to == "all_coa_segments" and not segment_fields:
            segment_fields = [k for k in record if k.startswith("segment")]

        if not segment_fields:
            return RuleExecutionResult(
                success=False, field_name="segments",
                value_before="", value_after="",
                message="No segment fields found in record",
                confidence=0.0
            )

        transformations = []
        changes = {}
        for field in segment_fields:
            raw = str(record.get(field, "") or "")
            transformed = self._apply_operation(raw, config)
            if transformed != raw:
                changes[field] = (raw, transformed)
                record[field] = transformed

        if not changes:
            return RuleExecutionResult(
                success=False, field_name="segments",
                value_before="(no change)", value_after="(no change)",
                message="No segment values changed",
                confidence=100.0
            )

        first_field = next(iter(changes))
        before, after = changes[first_field]
        transformations = list(changes.keys())
        return RuleExecutionResult(
            success=True, field_name=first_field,
            value_before=before, value_after=after,
            message=f"Formatted {len(changes)} segment(s)",
            confidence=100.0,
            transformations=transformations,
            metadata={"fields_changed": len(changes), "changes": {k: v[1] for k, v in changes.items()}}
        )

    def _apply_operation(self, value: str, config: Dict[str, Any]) -> str:
        op = config.get("operation", "trim")

        if op in ("trim", "collapse_whitespace"):
            value = value.strip()
            value = re.sub(r'\s+', ' ', value)
            sep = config.get("separator")
            if sep:
                value = re.sub(rf'\s*{re.escape(sep)}\s*', sep, value)
            return value

        if op in ("convert", "uppercase"):
            target = config.get("convert", "UPPER")
            return value.upper() if target == "UPPER" else value.lower()

        if op == "remove_pattern":
            pattern = config.get("remove_pattern", r'[^A-Za-z0-9\s\-_.]')
            allowed = config.get("allowed_chars")
            if allowed:
                pattern = f'[^{re.escape(allowed)}]'
            return re.sub(pattern, '', value)

        if op in ("collapse_multiple_dashes", "regex_replace"):
            pat = config.get("pattern", r'-{2,}')
            repl = config.get("replacement", "-")
            return re.sub(pat, repl, value)

        if op in ("pad", "pad_character", "length_enforcement"):
            target_len = config.get("target_length")
            if target_len is None:
                return value
            pad_char = config.get("pad_character", "0")
            pad_side = config.get("pad_side", "left")
            trim_if_longer = config.get("trim_if_longer", False)

            if len(value) < target_len:
                pad_needed = target_len - len(value)
                if pad_side == "left":
                    value = pad_char * pad_needed + value
                else:
                    value = value + pad_char * pad_needed
            elif len(value) > target_len and trim_if_longer:
                value = value[:target_len]
            return value

        return value

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]):
        pass


class MappingCardinalityHandler(ValidationRuleHandler):
    """
    Validate mapping cardinality across a batch of records.

    Builds source->target and target->source maps, then detects:
    - 1:1 -> OK
    - 1:N -> Flag if not allowed; check justification if required
    - M:N -> Flag/block

    Single-record fallback flags INSUFFICIENT_DATA (needs batch context).

    Rules: GL-MAP-002, GL-MAP-003, GL-MAP-004
    """

    supports_batch = True

    def __init__(self):
        super().__init__(
            rule_code="MAP_CARD",
            rule_name="Mapping Cardinality"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        flag_field = config.get("flag_field", "cardinality_status")
        record[flag_field] = "INSUFFICIENT_DATA"
        return False, "Single-record mode: cardinality requires batch context"

    def execute_batch(
        self,
        records: List[Dict[str, Any]],
        config: Dict[str, Any]
    ) -> List[RuleExecutionResult]:
        source_field = config.get("source_field", "legacy_account")
        target_field = config.get("target_field", "fusion_account")
        preferred = config.get("preferred_cardinality", "one_to_one")
        allow_one_to_many = config.get("allow_one_to_many", False)
        require_justification = config.get("require_justification", False)
        justification_field = config.get("justification_field", "mapping_justification")
        block_many_to_many = config.get("block_many_to_many", True)
        flag_field = config.get("flag_field", "cardinality_status")

        # Build maps
        src_to_tgt: Dict[str, set] = {}
        tgt_to_src: Dict[str, set] = {}

        for rec in records:
            src = str(rec.get(source_field, "") or "").strip()
            tgt = str(rec.get(target_field, "") or "").strip()
            if src:
                src_to_tgt.setdefault(src, set()).add(tgt)
            if tgt:
                tgt_to_src.setdefault(tgt, set()).add(src)

        results = []
        for rec in records:
            src = str(rec.get(source_field, "") or "").strip()
            tgt = str(rec.get(target_field, "") or "").strip()

            if not src or not tgt:
                rec[flag_field] = "MISSING_FIELD"
                results.append(RuleExecutionResult(
                    success=True, field_name=flag_field,
                    value_before="", value_after="MISSING_FIELD",
                    message=f"Missing source or target field",
                    confidence=100.0, transformations=["cardinality_check"],
                    metadata={"cardinality": "unknown"}
                ))
                continue

            tgt_count = len(src_to_tgt.get(src, set()))
            src_count = len(tgt_to_src.get(tgt, set()))

            if tgt_count == 1 and src_count == 1:
                cardinality = "1:1"
                rec[flag_field] = "ONE_TO_ONE"
                results.append(RuleExecutionResult(
                    success=False, field_name=flag_field,
                    value_before="", value_after="ONE_TO_ONE",
                    message=f"1:1 mapping: {src} -> {tgt}",
                    confidence=100.0, transformations=["cardinality_check"],
                    metadata={"cardinality": cardinality, "is_valid": True}
                ))
            elif tgt_count > 1 and src_count == 1:
                cardinality = "1:N"
                if allow_one_to_many:
                    if require_justification:
                        just = str(rec.get(justification_field, "") or "").strip()
                        if just:
                            rec[flag_field] = "ONE_TO_MANY_JUSTIFIED"
                            results.append(RuleExecutionResult(
                                success=False, field_name=flag_field,
                                value_before="", value_after="ONE_TO_MANY_JUSTIFIED",
                                message=f"1:N mapping justified: {src} -> {tgt_count} targets",
                                confidence=100.0, transformations=["cardinality_check"],
                                metadata={"cardinality": cardinality, "is_valid": True}
                            ))
                        else:
                            rec[flag_field] = "ONE_TO_MANY_NO_JUSTIFICATION"
                            results.append(RuleExecutionResult(
                                success=True, field_name=flag_field,
                                value_before="", value_after="ONE_TO_MANY_NO_JUSTIFICATION",
                                message=f"1:N mapping lacks justification: {src} -> {tgt_count} targets",
                                confidence=90.0, transformations=["cardinality_check"],
                                metadata={"cardinality": cardinality, "is_valid": False}
                            ))
                    else:
                        rec[flag_field] = "ONE_TO_MANY_ALLOWED"
                        results.append(RuleExecutionResult(
                            success=False, field_name=flag_field,
                            value_before="", value_after="ONE_TO_MANY_ALLOWED",
                            message=f"1:N mapping allowed: {src} -> {tgt_count} targets",
                            confidence=100.0, transformations=["cardinality_check"],
                            metadata={"cardinality": cardinality, "is_valid": True}
                        ))
                else:
                    rec[flag_field] = "ONE_TO_MANY_FLAGGED"
                    results.append(RuleExecutionResult(
                        success=True, field_name=flag_field,
                        value_before="", value_after="ONE_TO_MANY_FLAGGED",
                        message=f"1:N mapping not allowed: {src} -> {tgt_count} targets",
                        confidence=100.0, transformations=["cardinality_check"],
                        metadata={"cardinality": cardinality, "is_valid": False}
                    ))
            else:
                cardinality = "M:N"
                if block_many_to_many:
                    rec[flag_field] = "MANY_TO_MANY_BLOCKED"
                    results.append(RuleExecutionResult(
                        success=True, field_name=flag_field,
                        value_before="", value_after="MANY_TO_MANY_BLOCKED",
                        message=f"M:N mapping blocked: {src} ({src_count} sources -> {tgt_count} targets)",
                        confidence=100.0, transformations=["cardinality_check"],
                        metadata={"cardinality": cardinality, "is_valid": False}
                    ))
                else:
                    rec[flag_field] = "MANY_TO_MANY_FLAGGED"
                    results.append(RuleExecutionResult(
                        success=True, field_name=flag_field,
                        value_before="", value_after="MANY_TO_MANY_FLAGGED",
                        message=f"M:N mapping flagged: {src} ({src_count} sources -> {tgt_count} targets)",
                        confidence=80.0, transformations=["cardinality_check"],
                        metadata={"cardinality": cardinality, "is_valid": False}
                    ))

        return results
