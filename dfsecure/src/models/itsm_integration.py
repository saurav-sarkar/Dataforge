"""
DFSecure — ITSM Integration Model
External ServiceNow/Jira connector configuration.
"""
from sqlalchemy import Boolean, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureITSMIntegration(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_itsm_integrations"

    connection_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    itsm_type: Mapped[str] = mapped_column(String(20), nullable=False)  # SERVICENOW, JIRA, AZURE_DEVOPS
    base_url: Mapped[str] = mapped_column(String(500), nullable=False)
    api_key_encrypted: Mapped[str | None] = mapped_column(String(500), nullable=True)
    project_key: Mapped[str | None] = mapped_column(String(100), nullable=True)
    create_ticket_on_approval: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sync_ticket_status: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
