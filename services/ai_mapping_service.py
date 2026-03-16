"""
AI Mapping Service — Orchestrator

Combines thesaurus matching + AI suggestions for field mapping.
All suggestions are persisted as 'pending' — never auto-applied.

Golden Rule: AI recommends, humans decide.

Flow:
1. Build context from source + target + reference + rules
2. Run thesaurus matching (zero cost, handles obvious matches)
3. Send remaining unmapped fields to AI Gateway
4. Persist ALL suggestions (thesaurus + AI) with status='pending'
5. Return for user review

Location: services/ai_mapping_service.py
"""
import logging
from typing import List, Optional
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from src.models.mapping_ai_suggestion import MappingAISuggestion
from src.models.table_registry_clientdata_models import (
    SourceToLoadMapping,
    FieldMappingDetail,
)

from services.mapping_context_builder import MappingContextBuilder, MappingContext
from services.thesaurus_mapping_service import ThesaurusMappingService, ThesaurusMatch
from services.ai_field_mapping_service import (
    AIFieldMappingService,
    MappingContext as AIContext,
    FieldMappingSuggestion,
)

logger = logging.getLogger(__name__)


class AIMappingService:
    """
    Orchestrator for AI-assisted field mapping.

    Dual-DB aware:
    - Platform DB: stores MappingAISuggestion (governance)
    - Client Data DB: reads SourceToLoadMapping, FieldMappingDetail
    """

    def __init__(self, db: Session, clientdata_db: Session):
        self.db = db                        # Platform DB
        self.clientdata_db = clientdata_db   # Client Data DB
        self.context_builder = MappingContextBuilder(db, clientdata_db)
        self.thesaurus = ThesaurusMappingService()

    async def suggest_for_mapping(
        self,
        mapping_id: UUID,
        target_fields: Optional[List[str]] = None,
        model: str = "claude-sonnet-4-20250514",
        include_low_confidence: bool = False,
    ) -> dict:
        """
        Generate mapping suggestions for a mapping.

        1. Build rich context
        2. Thesaurus matching (free)
        3. AI suggestions for remainder
        4. Persist all as 'pending'

        Args:
            mapping_id: SourceToLoadMapping ID (Client Data DB)
            target_fields: Specific fields to suggest for (None = all unmapped)
            model: AI model for LLM suggestions
            include_low_confidence: Include AI suggestions with confidence < 0.5

        Returns:
            dict with batch_id, suggestions, unmatched lists
        """
        batch_id = uuid4()

        # 1. Build context
        ctx = self.context_builder.build_context(mapping_id)

        # 2. Determine which target fields need suggestions
        fields_to_map = target_fields or ctx.unmapped_target_fields
        if not fields_to_map:
            return {
                "batch_id": str(batch_id),
                "mapping_id": str(mapping_id),
                "total_suggestions": 0,
                "suggestions": [],
                "unmapped_source_fields": [],
                "unmapped_target_fields": [],
                "message": "All target fields are already mapped",
            }

        # Get source field names
        source_fields = [
            col.get("name") or col.get("column_name", "")
            for col in ctx.source_columns
            if col.get("name") or col.get("column_name")
        ]

        all_suggestions: List[MappingAISuggestion] = []
        matched_targets: set = set()
        matched_sources: set = set()

        # 3. Thesaurus matching (zero cost)
        thesaurus_result = self.thesaurus.match_fields(source_fields, fields_to_map)

        for match in thesaurus_result.matches:
            suggestion = self._create_suggestion(
                batch_id=batch_id,
                mapping_id=mapping_id,
                target_field=match.target_field,
                target_cols=ctx.target_columns,
                source_field=match.source_field,
                mapping_type=match.mapping_type,
                confidence=match.confidence,
                reasoning=match.reasoning,
                source="thesaurus",
                ai_model=None,
            )
            all_suggestions.append(suggestion)
            matched_targets.add(match.target_field)
            matched_sources.add(match.source_field)

        logger.info(
            f"Thesaurus: {len(thesaurus_result.matches)} matches for mapping {mapping_id}"
        )

        # 4. AI suggestions for remaining fields
        remaining_targets = [f for f in fields_to_map if f not in matched_targets]
        remaining_sources = [f for f in source_fields if f not in matched_sources]

        if remaining_targets and remaining_sources:
            ai_suggestions = await self._get_ai_suggestions(
                ctx, remaining_sources, remaining_targets, model
            )

            for ai_sugg in ai_suggestions:
                if not include_low_confidence and ai_sugg.confidence < 0.5:
                    continue

                suggestion = self._create_suggestion(
                    batch_id=batch_id,
                    mapping_id=mapping_id,
                    target_field=ai_sugg.target_field,
                    target_cols=ctx.target_columns,
                    source_field=ai_sugg.source_field,
                    mapping_type=ai_sugg.mapping_type,
                    confidence=ai_sugg.confidence,
                    reasoning=ai_sugg.reasoning,
                    source="ai",
                    ai_model=model,
                    transformation=ai_sugg.transformation,
                    transform_rule=ai_sugg.transform_rule,
                )
                all_suggestions.append(suggestion)
                matched_targets.add(ai_sugg.target_field)

            logger.info(
                f"AI: {len(ai_suggestions)} suggestions for mapping {mapping_id}"
            )

        # 5. Persist all suggestions
        for sugg in all_suggestions:
            self.db.add(sugg)
        self.db.commit()

        # 6. Update mapping metadata
        self._update_mapping_ai_status(mapping_id)

        # Build response
        final_unmatched_targets = [f for f in fields_to_map if f not in matched_targets]
        final_unmatched_sources = [
            f for f in source_fields
            if f not in matched_sources
            and f not in {s.suggested_source_field for s in all_suggestions}
        ]

        return {
            "batch_id": str(batch_id),
            "mapping_id": str(mapping_id),
            "total_suggestions": len(all_suggestions),
            "suggestions": [self._suggestion_to_dict(s) for s in all_suggestions],
            "unmapped_source_fields": final_unmatched_sources,
            "unmapped_target_fields": final_unmatched_targets,
        }

    def get_suggestions(
        self,
        mapping_id: UUID,
        status: Optional[str] = None,
        min_confidence: Optional[float] = None,
    ) -> List[MappingAISuggestion]:
        """List persisted suggestions for a mapping."""
        query = self.db.query(MappingAISuggestion).filter(
            MappingAISuggestion.mapping_id == mapping_id
        )
        if status:
            query = query.filter(MappingAISuggestion.status == status)
        if min_confidence is not None:
            query = query.filter(MappingAISuggestion.confidence >= min_confidence)

        return query.order_by(
            MappingAISuggestion.confidence.desc()
        ).all()

    def get_suggestion(self, suggestion_id: UUID) -> Optional[MappingAISuggestion]:
        """Get a single suggestion by ID."""
        return self.db.query(MappingAISuggestion).filter(
            MappingAISuggestion.id == suggestion_id
        ).first()

    # ── Private helpers ────────────────────────────────────────────────────

    async def _get_ai_suggestions(
        self,
        ctx: MappingContext,
        source_fields: List[str],
        target_fields: List[str],
        model: str,
    ) -> List[FieldMappingSuggestion]:
        """Call AI Gateway for field mapping suggestions."""
        try:
            # Build schema dicts for AIFieldMappingService
            source_schema = {}
            for col in ctx.source_columns:
                name = col.get("name") or col.get("column_name", "")
                if name in source_fields:
                    source_schema[name] = {
                        "type": col.get("type") or col.get("data_type", "TEXT"),
                        "sample": col.get("sample", ""),
                    }

            target_schema = {}
            for col in ctx.target_columns:
                name = col.get("name") or col.get("column_name", "")
                if name in target_fields:
                    target_schema[name] = {
                        "type": col.get("type") or col.get("data_type", "VARCHAR2"),
                        "required": name in ctx.target_required_fields,
                    }

            ai_context = AIContext(
                entity_type=str(ctx.entity_type_id) if ctx.entity_type_id else None,
                target_system="Oracle Fusion Cloud",
            )

            service = AIFieldMappingService()
            try:
                result = await service.suggest_mappings(
                    source_schema=source_schema,
                    target_schema=target_schema,
                    context=ai_context,
                    model=model,
                )
                return result.suggestions
            finally:
                await service.close()

        except Exception as e:
            logger.error(f"AI mapping suggestion failed: {e}")
            return []

    def _create_suggestion(
        self,
        batch_id: UUID,
        mapping_id: UUID,
        target_field: str,
        target_cols: list,
        source_field: str,
        mapping_type: str,
        confidence: float,
        reasoning: str,
        source: str,
        ai_model: Optional[str],
        transformation: Optional[str] = None,
        transform_rule: Optional[dict] = None,
    ) -> MappingAISuggestion:
        """Create a MappingAISuggestion instance."""
        # Find target field type and required status
        target_type = None
        is_required = False
        for col in target_cols:
            name = col.get("name") or col.get("column_name", "")
            if name == target_field:
                target_type = col.get("type") or col.get("data_type")
                is_required = col.get("required", False)
                break

        # Build transformation rule if provided
        t_rule = transform_rule
        if transformation and not t_rule:
            t_rule = {"transform": transformation}

        return MappingAISuggestion(
            batch_id=batch_id,
            mapping_id=mapping_id,
            target_field_name=target_field,
            target_field_type=target_type,
            is_required=is_required,
            suggested_source_field=source_field,
            mapping_type=mapping_type,
            transformation_rule=t_rule,
            confidence=confidence,
            reasoning=reasoning,
            suggestion_source=source,
            ai_model_used=ai_model,
            status="pending",
        )

    def _update_mapping_ai_status(self, mapping_id: UUID) -> None:
        """Update the mapping's ai_suggested flag."""
        try:
            mapping = self.clientdata_db.query(SourceToLoadMapping).filter(
                SourceToLoadMapping.id == mapping_id
            ).first()
            if mapping:
                mapping.ai_suggested = True
                self.clientdata_db.commit()
        except Exception as e:
            logger.warning(f"Could not update ai_suggested flag: {e}")

    @staticmethod
    def _suggestion_to_dict(s: MappingAISuggestion) -> dict:
        """Convert suggestion to response dict."""
        return {
            "id": str(s.id),
            "target_field_name": s.target_field_name,
            "target_field_type": s.target_field_type,
            "is_required": s.is_required,
            "suggested_source_field": s.suggested_source_field,
            "mapping_type": s.mapping_type,
            "transformation_rule": s.transformation_rule,
            "lookup_config": s.lookup_config,
            "constant_value": s.constant_value,
            "confidence": s.confidence,
            "reasoning": s.reasoning,
            "suggestion_source": s.suggestion_source,
            "ai_model_used": s.ai_model_used,
            "status": s.status,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        }
