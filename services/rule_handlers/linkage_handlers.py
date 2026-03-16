"""
Record Linkage Rule Handlers
==============================

Handlers for cross-entity record linking:
- OPP-G-003: Link opportunities to Customer Master
- OPP-LINK-001: Link opportunities to Item Master

Handlers have NO database access. The executor must pre-load candidate
records into record["match_candidates"] before calling these handlers.

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any
from difflib import SequenceMatcher
from .base import RuleExecutionResult, EnrichmentRuleHandler


class RecordLinkageHandler(EnrichmentRuleHandler):
    """
    Link records to target entities using fuzzy matching against pre-loaded candidates.

    The executor pre-loads candidate records into record["match_candidates"]
    (a List[Dict]). This handler computes weighted similarity scores and
    writes the best match ID and confidence to the record.

    Rules: OPP-G-003, OPP-LINK-001
    """

    supports_batch = True

    def __init__(self):
        super().__init__(
            rule_code="RECORD_LINK",
            rule_name="Record Linkage"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        match_fields = config.get("match_fields", [])
        threshold = config.get("threshold", 0.8)
        link_field = config.get("link_field", "linked_entity_id")
        link_score_field = config.get("link_score_field", "link_confidence")
        multi_match_strategy = config.get("multi_match_strategy", "best")
        candidates_field = config.get("match_candidates_field", "match_candidates")

        candidates = record.get(candidates_field, [])
        if not candidates or not match_fields:
            return RuleExecutionResult(
                success=False, field_name=link_field,
                value_before="", value_after="",
                message="No candidates or match fields configured", confidence=0.0
            )

        # Score all candidates
        scored = []
        for candidate in candidates:
            score = self._compute_match_score(record, candidate, match_fields)
            if score >= threshold:
                scored.append((candidate, score))

        if not scored:
            record[link_field] = None
            record[link_score_field] = 0.0
            return RuleExecutionResult(
                success=False, field_name=link_field,
                value_before="", value_after="NO_MATCH",
                message=f"No candidates above threshold ({threshold})",
                confidence=0.0, metadata={"threshold": threshold}
            )

        # Sort by score descending
        scored.sort(key=lambda x: x[1], reverse=True)

        if multi_match_strategy == "best":
            best_candidate, best_score = scored[0]
            candidate_id = best_candidate.get("id", best_candidate.get("entity_id", ""))
            record[link_field] = candidate_id
            record[link_score_field] = round(best_score, 4)
            return RuleExecutionResult(
                success=True, field_name=link_field,
                value_before="", value_after=str(candidate_id),
                message=f"Linked to {candidate_id} (score={best_score:.3f})",
                confidence=best_score * 100,
                transformations=["record_linked"],
                metadata={
                    "linked_id": candidate_id,
                    "score": round(best_score, 4),
                    "candidates_evaluated": len(candidates),
                    "matches_found": len(scored),
                }
            )
        else:
            # flag_all: store all matches
            all_matches = [
                {"id": c.get("id", c.get("entity_id", "")), "score": round(s, 4)}
                for c, s in scored
            ]
            record[link_field] = "MULTIPLE_MATCHES"
            record[link_score_field] = round(scored[0][1], 4)
            record["link_matches"] = all_matches
            return RuleExecutionResult(
                success=True, field_name=link_field,
                value_before="", value_after="MULTIPLE_MATCHES",
                message=f"Found {len(scored)} matches above threshold",
                confidence=scored[0][1] * 100,
                transformations=["multiple_matches_flagged"],
                metadata={"matches": all_matches}
            )

    def execute_batch(
        self,
        records: List[Dict[str, Any]],
        config: Dict[str, Any]
    ) -> List[RuleExecutionResult]:
        """Batch mode: build candidate index once, match all records."""
        candidates_field = config.get("match_candidates_field", "match_candidates")

        # Collect all candidates (may be shared across records or per-record)
        # If candidates are in each record, just call execute per record
        # If a shared candidates list is in config, distribute it
        shared_candidates = config.get("shared_candidates")
        if shared_candidates:
            for rec in records:
                if not rec.get(candidates_field):
                    rec[candidates_field] = shared_candidates

        return [self.execute(rec, config) for rec in records]

    @staticmethod
    def _compute_match_score(
        record: Dict[str, Any],
        candidate: Dict[str, Any],
        match_fields: List[Dict[str, Any]]
    ) -> float:
        """Compute weighted similarity score between a record and a candidate."""
        total_weight = 0.0
        weighted_score = 0.0

        for field_config in match_fields:
            source = field_config.get("source", "")
            target = field_config.get("target", source)
            weight = field_config.get("weight", 1.0)
            total_weight += weight

            val_a = str(record.get(source, "")).upper().strip()
            val_b = str(candidate.get(target, "")).upper().strip()

            if not val_a or not val_b:
                continue

            score = SequenceMatcher(None, val_a, val_b).ratio()
            weighted_score += score * weight

        return weighted_score / total_weight if total_weight > 0 else 0.0

    def _enrich(self, record: Dict[str, Any], config: Dict[str, Any]):
        pass
