"""
Mention Model — platform-wide @mention tracking.

Every @mention event (across files, governance, mapping, shoutouts, etc.)
creates a row linking mentioner → mentioned_user with source context and
deep-link URL.
"""
from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from .base import Base, UUIDMixin

if TYPE_CHECKING:
    from .user_models import User
    from .notification import Notification


class Mention(Base, UUIDMixin):
    """Tracks a single @mention event with source context and read state."""
    __tablename__ = "mentions"

    # Who mentioned whom
    mentioner_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True)
    mentioned_user_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True)

    # Source context
    source_module: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="files, mapping, governance, shoutouts, etc.")
    source_entity_type: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="project, wave, file, mapping, sign_off, etc.")
    source_entity_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), nullable=True)
    source_field: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True,
        comment="comment, notes, status_update, etc.")

    # Content
    text_excerpt: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="~100 chars surrounding the mention")
    mention_offset: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True)
    mention_length: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True)

    # Deep link
    deep_link_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True)

    # Notification & Teams references
    notification_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("notifications.id", ondelete="SET NULL"),
        nullable=True)
    teams_message_id: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True)

    # Read tracking
    is_read: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false")
    read_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True)

    # Audit
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(), index=True)

    # Relationships
    mentioner: Mapped["User"] = relationship(
        "User", foreign_keys=[mentioner_id])
    mentioned_user: Mapped["User"] = relationship(
        "User", foreign_keys=[mentioned_user_id])
    notification: Mapped[Optional["Notification"]] = relationship(
        "Notification", foreign_keys=[notification_id])

    __table_args__ = (
        Index("ix_mentions_source_entity", "source_module", "source_entity_id"),
        Index("ix_mentions_unread", "mentioned_user_id", "is_read",
              postgresql_where="is_read = false"),
    )

    def __repr__(self) -> str:
        return (f"<Mention(mentioner={self.mentioner_id}, "
                f"mentioned={self.mentioned_user_id}, "
                f"module='{self.source_module}')>")
