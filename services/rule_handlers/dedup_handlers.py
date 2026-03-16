"""
Duplicate Detection Rule Handlers
===================================

Handlers for identifying potential duplicate records:
- CUST-DUPE-001/002, SUPP-DUPE-001/002, EMP-DUPE-001/002, CONT-G-003:
  Weighted field matching using SequenceMatcher

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Tuple
from difflib import SequenceMatcher
from .base import RuleHandler, RuleExecutionResult


class DuplicateDetectionHandler(RuleHandler):
    """
    Detect potential duplicate records using weighted field similarity.

    Compares configurable fields using SequenceMatcher with field-level
    weights. Records exceeding the threshold are flagged for review.

    This handler works best in batch mode (execute_batch) where it can
    compare all records pairwise. In single-record mode, it only validates
    the record has the fields needed for dedup.

    Rules: CUST-DUPE-001/002, SUPP-DUPE-001/002, EMP-DUPE-001/002, CONT-G-003
    """

    supports_batch = True

    def __init__(self):
        super().__init__(
            rule_code="DEDUP",
            rule_name="Duplicate Detection"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Single-record mode: validate dedup fields are present."""
        match_fields = config.get("match_fields", [])
        if not match_fields:
            match_fields = [f.get("field", "") for f in config.get("weighted_fields", [])]

        filled = sum(1 for f in match_fields if self._safe_str(record.get(f, "")))

        if filled == 0:
            return RuleExecutionResult(
                success=False, field_name="dedup_status",
                value_before="", value_after="INSUFFICIENT_DATA",
                message="No dedup fields populated", confidence=0.0
            )

        return RuleExecutionResult(
            success=True, field_name="dedup_status",
            value_before="", value_after="READY",
            message=f"{filled}/{len(match_fields)} dedup fields populated",
            confidence=100.0, transformations=["dedup_ready"]
        )

    def execute_batch(
        self,
        records: List[Dict[str, Any]],
        config: Dict[str, Any]
    ) -> List[RuleExecutionResult]:
        """Batch mode: pairwise comparison with weighted field matching."""
        threshold = config.get("threshold", 0.8)
        weighted_fields = config.get("weighted_fields", [])

        if not weighted_fields:
            # Build from simple match_fields with equal weights
            match_fields = config.get("match_fields", ["entity_name_clean"])
            weighted_fields = [{"field": f, "weight": 1.0 / len(match_fields)} for f in match_fields]

        results = []
        duplicate_groups: Dict[int, List[int]] = {}

        # Pairwise comparison (O(n^2) — fine for typical batch sizes <10k)
        for i in range(len(records)):
            if i in duplicate_groups:
                continue  # Already assigned to a group

            for j in range(i + 1, len(records)):
                if j in duplicate_groups:
                    continue

                score = self._compute_similarity(records[i], records[j], weighted_fields)
                if score >= threshold:
                    group = duplicate_groups.get(i, [i])
                    group.append(j)
                    duplicate_groups[i] = group
                    duplicate_groups[j] = group

                    # Flag both records
                    records[i]["dedup_status"] = "POTENTIAL_DUPLICATE"
                    records[i]["dedup_match_score"] = round(score, 3)
                    records[j]["dedup_status"] = "POTENTIAL_DUPLICATE"
                    records[j]["dedup_match_score"] = round(score, 3)

        # Build results for all records
        for i, rec in enumerate(records):
            status = rec.get("dedup_status", "UNIQUE")
            score = rec.get("dedup_match_score", 0.0)

            if status == "POTENTIAL_DUPLICATE":
                results.append(RuleExecutionResult(
                    success=False, field_name="dedup_status",
                    value_before="UNCHECKED", value_after="POTENTIAL_DUPLICATE",
                    message=f"Potential duplicate (score={score})",
                    confidence=score * 100,
                    transformations=["flagged_duplicate"],
                    metadata={"match_score": score}
                ))
            else:
                rec["dedup_status"] = "UNIQUE"
                results.append(RuleExecutionResult(
                    success=True, field_name="dedup_status",
                    value_before="UNCHECKED", value_after="UNIQUE",
                    message="No duplicates found", confidence=100.0
                ))

        return results

    @staticmethod
    def _compute_similarity(
        rec_a: Dict[str, Any],
        rec_b: Dict[str, Any],
        weighted_fields: List[Dict[str, Any]]
    ) -> float:
        """Compute weighted similarity score between two records."""
        total_weight = 0.0
        weighted_score = 0.0

        for field_config in weighted_fields:
            field = field_config["field"]
            weight = field_config.get("weight", 1.0)
            total_weight += weight

            val_a = str(rec_a.get(field, "")).upper().strip()
            val_b = str(rec_b.get(field, "")).upper().strip()

            if not val_a or not val_b:
                continue

            score = SequenceMatcher(None, val_a, val_b).ratio()
            weighted_score += score * weight

        return weighted_score / total_weight if total_weight > 0 else 0.0
