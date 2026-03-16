"""
Mapping Quality Score Service (Phase 5B — Week 22)

Read-only, dual-DB service that computes a six-dimension quality score
for source-to-load mappings.  Used by the quality-score endpoint and
the governance integration service to gate approval workflows.

Dimensions:
  MQ1  Field Completeness       (25%)
  MQ2  Required Field Coverage  (30%)
  MQ3  AI Confidence            (10%)
  MQ4  Rule Coverage            (15%)
  MQ5  Reference Coverage       (10%)
  MQ6  Transform Coverage       (10%)

Location: services/mapping_quality_service.py
"""
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.mapping_ai_suggestion import MappingAISuggestion
from src.models.rule_model import Rule
from src.models.table_registry_clientdata_models import (
    FieldMappingDetail,
    LoadTableDefinition,
    SourceToLoadMapping,
)

logger = logging.getLogger(__name__)

# ─── Constants ────────────────────────────────────────────────────────────────

WEIGHTS: Dict[str, int] = {
    "MQ1": 25,
    "MQ2": 30,
    "MQ3": 10,
    "MQ4": 15,
    "MQ5": 10,
    "MQ6": 10,
}

APPROVAL_THRESHOLD = 70.0
REQUIRED_COV_GATE = 80.0

TRANSFORM_TYPES = {"transform", "concat", "conditional", "derived", "split"}


class MappingQualityService:
    """
    Dual-DB, **read-only** quality scorer.

    Platform DB  → MappingAISuggestion, Rule
    Client Data DB → SourceToLoadMapping, LoadTableDefinition, FieldMappingDetail
    """

    def __init__(self, db: Session, clientdata_db: Session):
        self.db = db
        self.clientdata_db = clientdata_db

    # ═════════════════════════════════════════════════════════════════════════
    # PUBLIC
    # ═════════════════════════════════════════════════════════════════════════

    def compute_quality_score(self, mapping_id: UUID) -> Dict[str, Any]:
        """
        Compute the full quality score for a mapping.

        Returns a dict matching ``MappingQualityScoreResponse``.
        """
        # ── Query 1: mapping + load table (Client Data DB) ────────────────
        mapping = (
            self.clientdata_db.query(SourceToLoadMapping)
            .filter(SourceToLoadMapping.id == mapping_id)
            .first()
        )
        if not mapping:
            raise ValueError(f"Mapping {mapping_id} not found")

        load_table = (
            self.clientdata_db.query(LoadTableDefinition)
            .filter(LoadTableDefinition.id == mapping.load_table_id)
            .first()
        )

        required_field_names: List[str] = []
        if load_table and load_table.required_fields:
            required_field_names = load_table.required_fields if isinstance(
                load_table.required_fields, list
            ) else []

        # ── Query 2: all field mapping details (Client Data DB) ───────────
        field_mappings: List[FieldMappingDetail] = (
            self.clientdata_db.query(FieldMappingDetail)
            .filter(FieldMappingDetail.table_mapping_id == mapping_id)
            .all()
        )

        # ── Query 3: accepted AI suggestions (Platform DB) ───────────────
        ai_suggestions: List[MappingAISuggestion] = (
            self.db.query(MappingAISuggestion)
            .filter(
                MappingAISuggestion.mapping_id == mapping_id,
                MappingAISuggestion.status.in_(["accepted", "modified"]),
            )
            .all()
        )

        # ── Query 4: rules by applied_rule_id (Platform DB) ──────────────
        applied_rule_ids: Set[UUID] = {
            s.applied_rule_id
            for s in ai_suggestions
            if s.applied_rule_id is not None
        }
        rules: List[Rule] = []
        if applied_rule_ids:
            rules = (
                self.db.query(Rule)
                .filter(
                    Rule.id.in_(applied_rule_ids),
                    Rule.status.in_(["DRAFT", "ACTIVE", "REVIEW"]),
                )
                .all()
            )

        # ── Compute each dimension ───────────────────────────────────────
        dims: Dict[str, Dict[str, Any]] = {}

        dims["MQ1"] = self._mq1_field_completeness(
            field_mappings, required_field_names
        )
        dims["MQ2"] = self._mq2_required_coverage(
            field_mappings, required_field_names
        )
        dims["MQ3"] = self._mq3_ai_confidence(ai_suggestions)
        dims["MQ4"] = self._mq4_rule_coverage(
            field_mappings, rules, ai_suggestions
        )
        dims["MQ5"] = self._mq5_reference_coverage(field_mappings)
        dims["MQ6"] = self._mq6_transform_coverage(field_mappings)

        overall = self._compute_overall(dims)
        grade = self._grade(overall)
        mq2_score = dims["MQ2"]["score"]

        # Counts
        total_fields = mapping.total_target_fields or 0
        mapped_count = sum(1 for f in field_mappings if f.is_mapped)
        required_count = len(required_field_names)

        return {
            "mapping_id": mapping.id,
            "mapping_name": mapping.mapping_name,
            "mapping_status": mapping.mapping_status,
            "overall_score": round(overall, 2),
            "grade": grade,
            "ready_for_approval": self._ready_for_approval(overall, mq2_score),
            "dimensions": dims,
            "total_fields": total_fields,
            "mapped_fields": mapped_count,
            "required_fields": required_count,
            "computed_at": datetime.now(timezone.utc),
        }

    # ═════════════════════════════════════════════════════════════════════════
    # DIMENSION METHODS (private)
    # ═════════════════════════════════════════════════════════════════════════

    def _mq1_field_completeness(
        self,
        fields: List[FieldMappingDetail],
        required_names: List[str],
    ) -> Dict[str, Any]:
        """MQ1: Field Completeness — required fields weighted 2x."""
        required_set = {n.upper() for n in required_names}

        regular_total = 0
        regular_mapped = 0
        required_total = 0
        required_mapped = 0

        for f in fields:
            is_req = (
                f.is_required
                or f.target_field_name.upper() in required_set
            )
            if is_req:
                required_total += 1
                if f.is_mapped:
                    required_mapped += 1
            else:
                regular_total += 1
                if f.is_mapped:
                    regular_mapped += 1

        numerator = regular_mapped + 2 * required_mapped
        denominator = regular_total + 2 * required_total

        score = (numerator / denominator * 100) if denominator > 0 else 0.0

        return self._dim(
            "MQ1",
            "Field Completeness",
            score,
            f"{numerator}/{denominator} (required fields weighted 2x)",
            numerator,
            denominator,
        )

    def _mq2_required_coverage(
        self,
        fields: List[FieldMappingDetail],
        required_names: List[str],
    ) -> Dict[str, Any]:
        """MQ2: Required Field Coverage."""
        required_set = {n.upper() for n in required_names}

        required_total = 0
        required_mapped = 0

        for f in fields:
            is_req = (
                f.is_required
                or f.target_field_name.upper() in required_set
            )
            if is_req:
                required_total += 1
                if f.is_mapped:
                    required_mapped += 1

        if required_total == 0:
            return self._dim(
                "MQ2",
                "Required Field Coverage",
                100.0,
                "No required fields defined",
                0,
                0,
            )

        score = required_mapped / required_total * 100

        return self._dim(
            "MQ2",
            "Required Field Coverage",
            score,
            f"{required_mapped}/{required_total} required fields mapped",
            required_mapped,
            required_total,
        )

    def _mq3_ai_confidence(
        self, suggestions: List[MappingAISuggestion]
    ) -> Dict[str, Any]:
        """MQ3: AI Confidence — avg confidence of accepted/modified suggestions."""
        if not suggestions:
            return self._dim(
                "MQ3",
                "AI Confidence",
                0.0,
                "No AI suggestions applied",
                0,
                0,
            )

        confidences = [s.confidence for s in suggestions]
        avg = sum(confidences) / len(confidences)
        score = avg * 100  # confidence is 0.0-1.0

        return self._dim(
            "MQ3",
            "AI Confidence",
            score,
            f"Average confidence {avg:.0%} across {len(suggestions)} suggestions",
            len(suggestions),
            len(suggestions),
        )

    def _mq4_rule_coverage(
        self,
        fields: List[FieldMappingDetail],
        rules: List[Rule],
        suggestions: List[MappingAISuggestion],
    ) -> Dict[str, Any]:
        """MQ4: Rule Coverage — fields with associated rules / mapped fields."""
        mapped_count = sum(1 for f in fields if f.is_mapped)
        if mapped_count == 0:
            return self._dim(
                "MQ4",
                "Rule Coverage",
                0.0,
                "No mapped fields",
                0,
                0,
            )

        rule_ids = {r.id for r in rules}
        fields_with_rules = sum(
            1
            for s in suggestions
            if s.applied_rule_id and s.applied_rule_id in rule_ids
        )

        score = fields_with_rules / mapped_count * 100

        return self._dim(
            "MQ4",
            "Rule Coverage",
            score,
            f"{fields_with_rules}/{mapped_count} mapped fields have rules",
            fields_with_rules,
            mapped_count,
        )

    def _mq5_reference_coverage(
        self, fields: List[FieldMappingDetail]
    ) -> Dict[str, Any]:
        """MQ5: Reference Coverage — lookup fields with reference_table_id."""
        lookup_fields = [f for f in fields if f.mapping_type == "lookup"]

        if not lookup_fields:
            return self._dim(
                "MQ5",
                "Reference Coverage",
                100.0,
                "No lookup fields",
                0,
                0,
            )

        with_ref = sum(
            1 for f in lookup_fields if f.reference_table_id is not None
        )
        total_lookup = len(lookup_fields)
        score = with_ref / total_lookup * 100

        return self._dim(
            "MQ5",
            "Reference Coverage",
            score,
            f"{with_ref}/{total_lookup} lookup fields have reference tables",
            with_ref,
            total_lookup,
        )

    def _mq6_transform_coverage(
        self, fields: List[FieldMappingDetail]
    ) -> Dict[str, Any]:
        """MQ6: Transform Coverage — transform fields with transformation rules."""
        transform_fields = [
            f for f in fields if f.mapping_type in TRANSFORM_TYPES
        ]

        if not transform_fields:
            return self._dim(
                "MQ6",
                "Transform Coverage",
                100.0,
                "No transform fields",
                0,
                0,
            )

        with_rule = sum(
            1 for f in transform_fields if f.transformation_rule
        )
        total_transform = len(transform_fields)
        score = with_rule / total_transform * 100

        return self._dim(
            "MQ6",
            "Transform Coverage",
            score,
            f"{with_rule}/{total_transform} transform fields have rules",
            with_rule,
            total_transform,
        )

    # ═════════════════════════════════════════════════════════════════════════
    # HELPERS
    # ═════════════════════════════════════════════════════════════════════════

    def _dim(
        self,
        code: str,
        name: str,
        score: float,
        detail: str,
        numerator: int,
        denominator: int,
    ) -> Dict[str, Any]:
        """Build a dimension dict matching QualityDimension schema."""
        weight = WEIGHTS[code]
        score = max(0.0, min(100.0, score))  # clamp
        return {
            "code": code,
            "name": name,
            "score": round(score, 2),
            "weight": weight,
            "weighted_contribution": round(score * weight / 100, 2),
            "detail": detail,
            "numerator": numerator,
            "denominator": denominator,
        }

    @staticmethod
    def _compute_overall(dimensions: Dict[str, Dict[str, Any]]) -> float:
        """Weighted average across all dimensions."""
        total_weight = sum(d["weight"] for d in dimensions.values())
        if total_weight == 0:
            return 0.0
        return sum(d["weighted_contribution"] for d in dimensions.values())

    @staticmethod
    def _grade(score: float) -> str:
        if score >= 90:
            return "A"
        if score >= 75:
            return "B"
        if score >= 60:
            return "C"
        if score >= 45:
            return "D"
        return "F"

    @staticmethod
    def _ready_for_approval(overall: float, mq2_score: float) -> bool:
        return overall >= APPROVAL_THRESHOLD and mq2_score >= REQUIRED_COV_GATE
