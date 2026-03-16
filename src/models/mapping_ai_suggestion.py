"""
Mapping AI Suggestion Model (Phase 5B — Week 20)

Stores AI-generated field mapping suggestions in Platform DB.
All suggestions start as 'pending' — only applied when user explicitly accepts.

Golden Rule: AI recommends, humans decide.

File Location: src/models/mapping_ai_suggestion.py
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    text,
    Index,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class MappingAISuggestion(Base):
    """
    AI-generated field mapping suggestion.

    Stored in Platform DB (governance). The mapping_id references
    SourceToLoadMapping in Client Data DB (cross-DB, no FK).

    Lifecycle: pending → accepted | rejected | modified
    Nothing is applied without explicit user action.
    """
    __tablename__ = "mapping_ai_suggestions"

    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    # Cross-DB reference to SourceToLoadMapping in Client Data DB
    mapping_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False,
        index=True
    )

    # Batch grouping — all suggestions from one AI request share a batch_id
    batch_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False,
        index=True
    )

    # Target field (Oracle Fusion)
    target_field_name: Mapped[str] = mapped_column(String(200), nullable=False)
    target_field_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    is_required: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)

    # Suggested source field(s)
    suggested_source_field: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    suggested_source_fields: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Mapping type: direct, transform, lookup, constant, derived, concat, conditional, split
    mapping_type: Mapped[str] = mapped_column(String(50), nullable=False, server_default="direct")

    # Transformation rule (JSONB config for the transformation)
    transformation_rule: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Reference lookup config
    lookup_config: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Constant value (for mapping_type='constant')
    constant_value: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # AI confidence and reasoning
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)

    # Source of suggestion: 'thesaurus' or 'ai'
    suggestion_source: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default="ai"
    )

    # AI model used (null for thesaurus matches)
    ai_model_used: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # ── Suggestion lifecycle ──────────────────────────────────────────────
    # pending → accepted | rejected | modified
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default="pending", index=True
    )

    # Accept tracking
    accepted_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Reject tracking
    rejected_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    rejected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Applied references (set when accepted — traceability)
    # Points to FieldMappingDetail.id in Client Data DB (cross-DB UUID)
    applied_field_mapping_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    # Points to Rule.id in Platform DB (could add FK, but keeping flexible)
    applied_rule_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )

    # Audit
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
        nullable=False
    )

    # ── Indexes ───────────────────────────────────────────────────────────
    __table_args__ = (
        Index("ix_mapping_ai_sugg_mapping_status", "mapping_id", "status"),
        Index("ix_mapping_ai_sugg_batch", "batch_id"),
        {"extend_existing": True},
    )

    def __repr__(self) -> str:
        return (
            f"<MappingAISuggestion("
            f"target={self.target_field_name}, "
            f"source={self.suggested_source_field}, "
            f"type={self.mapping_type}, "
            f"confidence={self.confidence:.0%}, "
            f"status={self.status})>"
        )
