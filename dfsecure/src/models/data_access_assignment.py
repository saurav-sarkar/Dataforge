"""
DFSecure — Data Access Assignment Model
Tracks data security / data role assignments.
"""
from sqlalchemy import BigInteger, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureDataAccessAssignment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_data_access_assignments"

    connection_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    fusion_user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    role_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    security_context: Mapped[str] = mapped_column(String(100), nullable=False)
    security_value: Mapped[str] = mapped_column(String(200), nullable=False)
    security_value_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    assignment_status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING")
    assigned_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_api_response: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
