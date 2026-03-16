"""
DFMiner — Audit Log model.
Tracks all significant user actions: connections, queries, exports, BIP setup.
Audit logging is a core pillar of DataForgeAI.
"""
from sqlalchemy import String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFMinerAuditLog(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "dfminer_audit_log"

    # Who performed the action
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), nullable=False, index=True,
        comment="User who performed the action",
    )

    # What action was performed
    action: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True,
        comment="Action performed: connection.create, query.execute, bip.setup, etc.",
    )

    # What resource was acted on
    resource_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
        comment="Resource type: connection, query, bip, export",
    )
    resource_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True,
        comment="ID of the affected resource (connection_id, query_id, etc.)",
    )

    # Action-specific details (flexible JSONB)
    details: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True,
        comment="Action-specific details (connection name, SQL text, etc.)",
    )

    # Request context
    ip_address: Mapped[str | None] = mapped_column(
        String(45), nullable=True,
        comment="Client IP address (IPv4 or IPv6)",
    )
    user_agent: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="Client user agent string",
    )

    # Optional connection context (useful for query/export actions)
    connection_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True,
        comment="Connection used for the action (if applicable)",
    )

    # Status of the action
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="success",
        comment="Outcome: success, failed, denied",
    )
    error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True,
        comment="Error details if status is failed",
    )
