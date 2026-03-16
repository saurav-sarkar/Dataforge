"""
DFMiner — AI Training Corpus Model
Approved training documents (schema docs, templates, glossary, query pairs)
used as context for AI SQL generation.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin


class DFMinerAITrainingCorpus(UUIDMixin, Base):
    __tablename__ = "dfminer_ai_training_corpus"

    doc_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # table_doc, column_doc, relationship_doc, template_doc, glossary_doc, query_pair
    doc_id: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True
    )  # e.g., table:HZ_PARTIES
    title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    doc_metadata: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)
    source: Mapped[str] = mapped_column(
        String(100), nullable=False, default="manual"
    )  # schema_extract, manual, approved_query, template
    is_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    approved_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
