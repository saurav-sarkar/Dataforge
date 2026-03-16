"""
Shoutout Models — team recognition system.

Shoutout: a public or private recognition message between team members.
ShoutoutReaction: like / reaction tracking with unique (shoutout, user) constraint.
"""
from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import (
    Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from .base import Base, UUIDMixin

if TYPE_CHECKING:
    from .user_models import User
    from .platform_models import Project, Wave


class Shoutout(Base, UUIDMixin):
    """Team recognition / shoutout message."""
    __tablename__ = "shoutouts"

    # Sender / Recipient
    sender_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True)
    recipient_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True)

    # Content
    message: Mapped[str] = mapped_column(Text, nullable=False)
    message_mentions: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True,
        comment="Parsed mention tokens from message")
    category: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="teamwork",
        comment="teamwork, innovation, quality, delivery, mentorship")

    # Scope
    project_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("projects.id", ondelete="SET NULL"),
        nullable=True, index=True)
    wave_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("waves.id", ondelete="SET NULL"),
        nullable=True)

    # Visibility & source
    visibility: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="public")
    source: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="dataforge")
    teams_message_id: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True)

    # Engagement
    reaction_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0")
    is_pinned: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false")

    # Audit
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(), index=True)

    # Relationships
    sender: Mapped["User"] = relationship("User", foreign_keys=[sender_id])
    recipient: Mapped["User"] = relationship("User", foreign_keys=[recipient_id])
    project: Mapped[Optional["Project"]] = relationship(
        "Project", foreign_keys=[project_id])
    wave: Mapped[Optional["Wave"]] = relationship(
        "Wave", foreign_keys=[wave_id])
    reactions: Mapped[list["ShoutoutReaction"]] = relationship(
        "ShoutoutReaction", back_populates="shoutout",
        cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return (f"<Shoutout(sender={self.sender_id}, "
                f"recipient={self.recipient_id}, "
                f"category='{self.category}')>")


class ShoutoutReaction(Base, UUIDMixin):
    """Tracks a single user reaction on a shoutout."""
    __tablename__ = "shoutout_reactions"

    shoutout_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("shoutouts.id", ondelete="CASCADE"),
        nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False)
    reaction_type: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="like")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now())

    # Relationships
    shoutout: Mapped["Shoutout"] = relationship(
        "Shoutout", back_populates="reactions")
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])

    __table_args__ = (
        UniqueConstraint("shoutout_id", "user_id",
                         name="uq_shoutout_reaction_user"),
    )

    def __repr__(self) -> str:
        return (f"<ShoutoutReaction(shoutout={self.shoutout_id}, "
                f"user={self.user_id}, type='{self.reaction_type}')>")
