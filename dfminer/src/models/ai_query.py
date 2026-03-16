"""
DFMiner — AI Query History Model
Tracks every NL→SQL generation for analytics, feedback, and learning.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, UUIDMixin


class DFMinerAIQuery(UUIDMixin, Base):
    __tablename__ = "dfminer_ai_queries"

    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    connection_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    generated_sql: Mapped[str | None] = mapped_column(Text, nullable=True)
    executed_sql: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    tables_used: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    confidence: Mapped[str] = mapped_column(String(20), nullable=False, default="medium")
    correctness_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="generated", index=True
    )
    rows_returned: Mapped[int | None] = mapped_column(Integer, nullable=True)
    execution_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    context_docs: Mapped[dict | None] = mapped_column("context_docs", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    # Relationships (import target via string to avoid circular)
    feedbacks: Mapped[list["DFMinerAIFeedback"]] = relationship(
        "DFMinerAIFeedback", back_populates="ai_query", cascade="all, delete-orphan"
    )
