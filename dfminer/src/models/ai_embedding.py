"""
DFMiner — AI Embedding Model (PGVector)
Vector store for schema-aware semantic retrieval.
Requires PostgreSQL pgvector extension.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin

# PGVector column type — import at runtime to avoid hard failure if pgvector not installed.
# In production Docker, pgvector Python package is available.
try:
    from pgvector.sqlalchemy import Vector

    VECTOR_TYPE = Vector(1536)  # OpenAI text-embedding-3-large dimension
except ImportError:
    # Fallback: use plain Text column (keyword search only, no vector ops)
    from sqlalchemy import Text as _FallbackText

    VECTOR_TYPE = _FallbackText()


class DFMinerAIEmbedding(UUIDMixin, Base):
    __tablename__ = "dfminer_ai_embeddings"

    doc_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # table_doc, column_doc, relationship_doc, template_doc, glossary_doc
    doc_id: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True
    )  # Reference to training_corpus
    text: Mapped[str] = mapped_column(Text, nullable=False)
    embedding = mapped_column(VECTOR_TYPE, nullable=True)  # 1536-dim vector (nullable for keyword-only mode)
    doc_metadata: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
