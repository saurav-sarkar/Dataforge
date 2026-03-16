"""
DFMiner — AI Feedback Model
User ratings and corrections on AI-generated SQL for learning loop.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, UUIDMixin


class DFMinerAIFeedback(UUIDMixin, Base):
    __tablename__ = "dfminer_ai_feedback"

    ai_query_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("dfminer_ai_queries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)  # -1, 0, +1
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    corrected_sql: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    ai_query: Mapped["DFMinerAIQuery"] = relationship(
        "DFMinerAIQuery", back_populates="feedbacks"
    )
