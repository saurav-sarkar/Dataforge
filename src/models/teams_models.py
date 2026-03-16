"""
Teams Integration Models — TeamsConfig, TeamsRoleMapping, TeamsChannelMapping.

Platform DB tables for Microsoft Teams / Entra ID integration.
"""
from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from .base import Base, UUIDMixin, TimestampMixin

if TYPE_CHECKING:
    from .user_models import Role
    from .platform_models import Project, Wave


# ============================================================================
# TeamsConfig — singleton-ish row holding Azure AD credentials + sync state
# ============================================================================

class TeamsConfig(Base, UUIDMixin, TimestampMixin):
    """Azure AD / Bot Framework credentials and sync configuration."""
    __tablename__ = "teams_config"

    # Azure AD / Entra ID
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    client_id: Mapped[str] = mapped_column(String(100), nullable=False)
    client_secret_enc: Mapped[str] = mapped_column(
        Text, nullable=False, comment="Fernet-encrypted client secret")

    # Bot Framework
    bot_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    bot_secret_enc: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Fernet-encrypted bot secret")

    # Sync settings
    sync_scope: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="all")
    sync_filter: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    auto_provision: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true")
    deactivation_policy: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="flag_for_review")
    default_role_code: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="VIEWER")
    mention_handle_strategy: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="upn_prefix")
    sync_schedule: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="*/15 * * * *")

    # Last sync state
    last_full_sync_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True)
    last_delta_sync_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True)
    delta_link: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_sync_status: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True)
    last_sync_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_sync_user_count: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True)

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true")

    # Audit
    created_by: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), nullable=True)
    updated_by: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), nullable=True)

    def __repr__(self) -> str:
        return f"<TeamsConfig(tenant='{self.tenant_id}', active={self.is_active})>"


# ============================================================================
# TeamsRoleMapping — Entra security group → DataForge role
# ============================================================================

class TeamsRoleMapping(Base, UUIDMixin, TimestampMixin):
    """Maps an Entra ID security group to a DataForge role with optional scope."""
    __tablename__ = "teams_role_mappings"

    entra_group_id: Mapped[str] = mapped_column(
        String(36), nullable=False, index=True)
    entra_group_name: Mapped[str] = mapped_column(
        String(200), nullable=False)

    dataforge_role_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("roles.id", ondelete="CASCADE"),
        nullable=False, index=True)

    # Optional scope
    project_scope: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=True)
    wave_scope: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("waves.id", ondelete="CASCADE"),
        nullable=True)

    priority: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0")
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true")
    auto_revoke: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true")

    # Audit
    created_by: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), nullable=True)
    updated_by: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), nullable=True)

    # Relationships
    role: Mapped["Role"] = relationship("Role", foreign_keys=[dataforge_role_id])
    project: Mapped[Optional["Project"]] = relationship(
        "Project", foreign_keys=[project_scope])
    wave: Mapped[Optional["Wave"]] = relationship(
        "Wave", foreign_keys=[wave_scope])

    def __repr__(self) -> str:
        return (f"<TeamsRoleMapping(group='{self.entra_group_name}' "
                f"→ role={self.dataforge_role_id}, priority={self.priority})>")


# ============================================================================
# TeamsChannelMapping — Project → Teams channel
# ============================================================================

class TeamsChannelMapping(Base, UUIDMixin, TimestampMixin):
    """Links a DataForge project to a Teams channel for notifications."""
    __tablename__ = "teams_channel_mappings"

    project_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False, index=True)

    channel_type: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="project")
    teams_team_id: Mapped[str] = mapped_column(String(255), nullable=False)
    teams_channel_id: Mapped[str] = mapped_column(String(255), nullable=False)
    teams_channel_name: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True)

    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true")

    # Audit
    created_by: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), nullable=True)

    # Relationships
    project: Mapped["Project"] = relationship("Project", foreign_keys=[project_id])

    __table_args__ = (
        Index("ix_teams_channel_mappings_project", "project_id"),
    )

    def __repr__(self) -> str:
        return (f"<TeamsChannelMapping(project={self.project_id}, "
                f"channel='{self.teams_channel_name}')>")
