"""
Suggestion Lifecycle Service (Phase 5B — Week 21)

Accept, reject, modify AI mapping suggestions.
Creates FieldMappingDetail (Client Data DB) + Rule (Platform DB) on accept.

Golden Rule: AI recommends, humans decide.

Location: services/suggestion_lifecycle_service.py
"""
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.mapping_ai_suggestion import MappingAISuggestion
from src.models.rule_model import Rule
from src.models.rule_category_model import RuleCategory
from src.models.rule_scope_model import RuleScope
from src.models.table_registry_clientdata_models import (
    FieldMappingDetail,
    SourceToLoadMapping,
)

logger = logging.getLogger(__name__)


# =============================================================================
# CONSTANTS
# =============================================================================

MAPPING_TYPE_TO_CATEGORY = {
    "direct": "MAP_DIRECT",
    "transform": "MAP_TRANSFORM",
    "lookup": "MAP_LOOKUP",
    "constant": "MAP_DEFAULT",
    "concat": "MAP_CONCAT",
    "conditional": "MAP_CONDITIONAL",
    "derived": "MAP_DERIVED",
    "split": "MAP_SPLIT",
    "default": "MAP_DEFAULT",
    "enrichment": "MAP_ENRICHMENT",
}

CATEGORY_SHORT = {
    "MAP_DIRECT": "DIR",
    "MAP_TRANSFORM": "TRF",
    "MAP_LOOKUP": "LKP",
    "MAP_DEFAULT": "DEF",
    "MAP_CONCAT": "CNC",
    "MAP_CONDITIONAL": "CND",
    "MAP_DERIVED": "DRV",
    "MAP_SPLIT": "SPL",
    "MAP_ENRICHMENT": "ENR",
    "MAP_VALIDATION": "VAL",
}


class SuggestionLifecycleService:
    """
    Dual-DB service for managing AI suggestion lifecycle.

    Platform DB: MappingAISuggestion, Rule, RuleCategory, RuleScope
    Client Data DB: FieldMappingDetail, SourceToLoadMapping
    """

    def __init__(self, db: Session, clientdata_db: Session):
        self.db = db
        self.clientdata_db = clientdata_db
        self._scope_cache: Optional[UUID] = None
        self._category_cache: Dict[str, UUID] = {}

    # ─────────────────────────────────────────────────────────────────────────
    # REJECT
    # ─────────────────────────────────────────────────────────────────────────

    def reject_suggestion(
        self,
        suggestion_id: UUID,
        user_id: str,
        reason: str,
    ) -> MappingAISuggestion:
        """Reject a pending suggestion with a reason."""
        suggestion = self.db.query(MappingAISuggestion).filter(
            MappingAISuggestion.id == suggestion_id
        ).first()

        if not suggestion:
            raise ValueError(f"Suggestion {suggestion_id} not found")

        if suggestion.status != "pending":
            raise ValueError(
                f"Cannot reject suggestion with status '{suggestion.status}'. "
                f"Only 'pending' suggestions can be rejected."
            )

        suggestion.status = "rejected"
        suggestion.rejected_by = user_id
        suggestion.rejected_at = datetime.now(timezone.utc)
        suggestion.rejection_reason = reason
        suggestion.updated_at = datetime.now(timezone.utc)

        self.db.flush()
        self.db.commit()
        return suggestion

    # ─────────────────────────────────────────────────────────────────────────
    # ACCEPT
    # ─────────────────────────────────────────────────────────────────────────

    def accept_suggestion(
        self,
        suggestion_id: UUID,
        user_id: str,
    ) -> Dict[str, Any]:
        """Accept a pending suggestion, creating FieldMappingDetail + Rule."""
        suggestion = self.db.query(MappingAISuggestion).filter(
            MappingAISuggestion.id == suggestion_id
        ).first()

        if not suggestion:
            raise ValueError(f"Suggestion {suggestion_id} not found")

        if suggestion.status != "pending":
            raise ValueError(
                f"Cannot accept suggestion with status '{suggestion.status}'. "
                f"Only 'pending' suggestions can be accepted."
            )

        result = self._apply_single_accept(suggestion, user_id)
        completeness = self._update_mapping_completeness(suggestion.mapping_id)

        self.db.commit()

        return {
            **result,
            "mapping_completeness": completeness,
        }

    # ─────────────────────────────────────────────────────────────────────────
    # MODIFY + ACCEPT
    # ─────────────────────────────────────────────────────────────────────────

    def modify_and_accept(
        self,
        suggestion_id: UUID,
        modifications: Dict[str, Any],
        user_id: str,
    ) -> Dict[str, Any]:
        """Apply modifications to a suggestion then accept it."""
        suggestion = self.db.query(MappingAISuggestion).filter(
            MappingAISuggestion.id == suggestion_id
        ).first()

        if not suggestion:
            raise ValueError(f"Suggestion {suggestion_id} not found")

        if suggestion.status not in ("pending", "modified"):
            raise ValueError(
                f"Cannot modify suggestion with status '{suggestion.status}'."
            )

        # Track which fields were modified
        applied = []

        if "source_field_name" in modifications and modifications["source_field_name"] is not None:
            suggestion.suggested_source_field = modifications["source_field_name"]
            applied.append("source_field_name")

        if "mapping_type" in modifications and modifications["mapping_type"] is not None:
            suggestion.mapping_type = modifications["mapping_type"]
            applied.append("mapping_type")

        if "transformation_rule" in modifications and modifications["transformation_rule"] is not None:
            suggestion.transformation_rule = modifications["transformation_rule"]
            applied.append("transformation_rule")

        if "lookup_config" in modifications and modifications["lookup_config"] is not None:
            suggestion.lookup_config = modifications["lookup_config"]
            applied.append("lookup_config")

        if "constant_value" in modifications and modifications["constant_value"] is not None:
            suggestion.constant_value = modifications["constant_value"]
            applied.append("constant_value")

        suggestion.status = "modified"
        suggestion.updated_at = datetime.now(timezone.utc)
        self.db.flush()

        result = self._apply_single_accept(suggestion, user_id)
        completeness = self._update_mapping_completeness(suggestion.mapping_id)

        self.db.commit()

        return {
            **result,
            "modifications_applied": applied,
            "mapping_completeness": completeness,
        }

    # ─────────────────────────────────────────────────────────────────────────
    # BULK ACCEPT
    # ─────────────────────────────────────────────────────────────────────────

    def bulk_accept(
        self,
        mapping_id: UUID,
        suggestion_ids: Optional[List[UUID]] = None,
        batch_id: Optional[UUID] = None,
        min_confidence: Optional[float] = None,
        user_id: str = "system",
    ) -> Dict[str, Any]:
        """Bulk accept suggestions by IDs, batch, or confidence threshold."""
        query = self.db.query(MappingAISuggestion).filter(
            MappingAISuggestion.mapping_id == mapping_id,
            MappingAISuggestion.status == "pending",
        )

        if suggestion_ids:
            query = query.filter(MappingAISuggestion.id.in_(suggestion_ids))
        elif batch_id:
            query = query.filter(MappingAISuggestion.batch_id == batch_id)
        elif min_confidence is not None:
            query = query.filter(MappingAISuggestion.confidence >= min_confidence)
        else:
            # Accept all pending for this mapping
            pass

        suggestions = query.all()

        results = []
        accepted = 0
        failed = 0

        for suggestion in suggestions:
            try:
                result = self._apply_single_accept(suggestion, user_id)
                results.append({
                    "suggestion_id": suggestion.id,
                    "status": "accepted",
                    "field_mapping_id": result["field_mapping_id"],
                    "rule_id": result["rule_id"],
                    "rule_code": result["rule_code"],
                    "error": None,
                })
                accepted += 1
            except Exception as e:
                logger.warning(f"Bulk accept failed for {suggestion.id}: {e}")
                results.append({
                    "suggestion_id": suggestion.id,
                    "status": "failed",
                    "field_mapping_id": None,
                    "rule_id": None,
                    "rule_code": None,
                    "error": str(e),
                })
                failed += 1

        completeness = self._update_mapping_completeness(mapping_id)
        self.db.commit()

        return {
            "mapping_id": mapping_id,
            "total_processed": len(suggestions),
            "accepted": accepted,
            "failed": failed,
            "results": results,
            "mapping_completeness": completeness,
        }

    # ─────────────────────────────────────────────────────────────────────────
    # INTERNAL: Single accept
    # ─────────────────────────────────────────────────────────────────────────

    def _apply_single_accept(
        self,
        suggestion: MappingAISuggestion,
        user_id: str,
    ) -> Dict[str, Any]:
        """
        Create FieldMappingDetail + Rule for an accepted suggestion.

        Cross-DB commit order:
        1. Flush both sessions
        2. Commit Client Data DB (FieldMappingDetail)
        3. Commit Platform DB (Rule + suggestion update)
        """
        # Create FieldMappingDetail in Client Data DB
        fmd = self._create_field_mapping_detail(suggestion)
        self.clientdata_db.add(fmd)
        self.clientdata_db.flush()

        # Create Rule in Platform DB
        rule = self._create_mapping_rule(suggestion, user_id)
        self.db.add(rule)
        self.db.flush()

        # Update suggestion status
        now = datetime.now(timezone.utc)
        suggestion.status = "accepted"
        suggestion.accepted_by = user_id
        suggestion.accepted_at = now
        suggestion.applied_field_mapping_id = fmd.id
        suggestion.applied_rule_id = rule.id
        suggestion.updated_at = now
        self.db.flush()

        # Cross-DB commit: Client Data first, then Platform
        try:
            self.clientdata_db.commit()
        except Exception:
            self.clientdata_db.rollback()
            self.db.rollback()
            raise

        return {
            "suggestion_id": suggestion.id,
            "status": "accepted",
            "field_mapping_id": fmd.id,
            "rule_id": rule.id,
            "rule_code": rule.rule_code,
        }

    def _create_field_mapping_detail(
        self, suggestion: MappingAISuggestion
    ) -> FieldMappingDetail:
        """Create a FieldMappingDetail from an accepted suggestion."""
        ref_table_id = None
        if suggestion.mapping_type == "lookup" and suggestion.lookup_config:
            ref_id = suggestion.lookup_config.get("reference_table_id")
            if ref_id:
                try:
                    ref_table_id = UUID(ref_id) if isinstance(ref_id, str) else ref_id
                except (ValueError, AttributeError):
                    pass

        return FieldMappingDetail(
            table_mapping_id=suggestion.mapping_id,
            target_field_name=suggestion.target_field_name,
            target_field_type=suggestion.target_field_type or "VARCHAR2",
            is_required=suggestion.is_required,
            mapping_type=suggestion.mapping_type,
            source_field_name=suggestion.suggested_source_field,
            source_fields=suggestion.suggested_source_fields,
            transformation_rule=suggestion.transformation_rule,
            reference_table_id=ref_table_id,
            lookup_config=suggestion.lookup_config,
            constant_value=suggestion.constant_value,
            ai_suggested=True,
            ai_confidence=int(suggestion.confidence * 100),
            ai_reasoning=suggestion.reasoning,
            is_mapped=True,
            is_validated=False,
        )

    def _create_mapping_rule(
        self,
        suggestion: MappingAISuggestion,
        user_id: str,
    ) -> Rule:
        """Create a DRAFT mapping rule from an accepted suggestion."""
        category_code = MAPPING_TYPE_TO_CATEGORY.get(
            suggestion.mapping_type, "MAP_DIRECT"
        )
        category_id = self._get_category_id(category_code)
        scope_id = self._get_scope_id()

        rule_code = self._next_rule_code(category_code)

        # Determine rule_type
        rule_type_map = {
            "direct": "MAPPING",
            "transform": "FUNCTION",
            "lookup": "LOOKUP",
            "constant": "CONSTANT",
            "concat": "FUNCTION",
            "conditional": "FUNCTION",
            "derived": "FUNCTION",
            "split": "FUNCTION",
            "default": "CONSTANT",
            "enrichment": "LOOKUP",
        }
        rule_type = rule_type_map.get(suggestion.mapping_type, "MAPPING")

        # Build rule_definition
        rule_definition = {}
        if suggestion.transformation_rule:
            rule_definition = suggestion.transformation_rule
        elif suggestion.lookup_config:
            rule_definition = suggestion.lookup_config
        elif suggestion.constant_value:
            rule_definition = {"constant_value": suggestion.constant_value}
        else:
            rule_definition = {
                "mapping_type": suggestion.mapping_type,
                "source_field": suggestion.suggested_source_field,
                "target_field": suggestion.target_field_name,
            }

        return Rule(
            rule_code=rule_code,
            rule_name=f"AI Map: {suggestion.target_field_name}",
            category_id=category_id,
            scope_id=scope_id,
            description=(
                f"AI-generated {suggestion.mapping_type} mapping rule for "
                f"'{suggestion.target_field_name}' from '{suggestion.suggested_source_field or 'N/A'}'. "
                f"Confidence: {suggestion.confidence:.0%}. "
                f"Source: {suggestion.suggestion_source}."
            ),
            rule_type=rule_type,
            rule_definition=rule_definition,
            priority=100,
            execution_order=0,
            is_blocking=False,
            status="DRAFT",
            version="1.0",
            tags={"ai_generated": True, "suggestion_source": suggestion.suggestion_source},
            created_by=user_id,
            updated_by=user_id,
        )

    def _next_rule_code(self, category_code: str) -> str:
        """Generate next sequential rule code: MAP-DIR-001, MAP-DIR-002, etc."""
        short = CATEGORY_SHORT.get(category_code, "MAP")
        prefix = f"MAP-{short}-"

        # Find max existing code
        max_code = self.db.query(
            func.max(Rule.rule_code)
        ).filter(
            Rule.rule_code.like(f"{prefix}%")
        ).scalar()

        if max_code:
            # Parse numeric suffix
            suffix = max_code[len(prefix):]
            try:
                next_num = int(suffix) + 1
            except ValueError:
                next_num = 1
        else:
            next_num = 1

        return f"{prefix}{next_num:03d}"

    def _get_category_id(self, category_code: str) -> UUID:
        """Look up category UUID, with caching."""
        if category_code in self._category_cache:
            return self._category_cache[category_code]

        cat = self.db.query(RuleCategory).filter(
            RuleCategory.category_code == category_code,
            RuleCategory.is_active.is_(True),
        ).first()

        if not cat:
            raise ValueError(f"Rule category '{category_code}' not found in database")

        self._category_cache[category_code] = cat.id
        return cat.id

    def _get_scope_id(self) -> UUID:
        """Look up MAP_GLOBAL scope UUID, with caching."""
        if self._scope_cache:
            return self._scope_cache

        scope = self.db.query(RuleScope).filter(
            RuleScope.scope_code == "MAP_GLOBAL",
            RuleScope.is_active.is_(True),
        ).first()

        if not scope:
            raise ValueError(
                "Rule scope 'MAP_GLOBAL' not found. "
                "Run migration 0056 to seed mapping rule scope."
            )

        self._scope_cache = scope.id
        return scope.id

    # ─────────────────────────────────────────────────────────────────────────
    # COMPLETENESS
    # ─────────────────────────────────────────────────────────────────────────

    def _update_mapping_completeness(self, mapping_id: UUID) -> Dict[str, Any]:
        """Recount mapped fields and update SourceToLoadMapping stats."""
        mapping = self.clientdata_db.query(SourceToLoadMapping).filter(
            SourceToLoadMapping.id == mapping_id
        ).first()

        if not mapping:
            return {"total": 0, "mapped": 0, "percentage": 0}

        mapped_count = self.clientdata_db.query(
            func.count(FieldMappingDetail.id)
        ).filter(
            FieldMappingDetail.table_mapping_id == mapping_id,
            FieldMappingDetail.is_mapped.is_(True),
        ).scalar() or 0

        total = mapping.total_target_fields or 0

        percentage = int((mapped_count / total * 100) if total > 0 else 0)

        mapping.mapped_fields_count = mapped_count
        mapping.mapping_percentage = percentage
        self.clientdata_db.flush()

        return {
            "total": total,
            "mapped": mapped_count,
            "percentage": percentage,
        }
