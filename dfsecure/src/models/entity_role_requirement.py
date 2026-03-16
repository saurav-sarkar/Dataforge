"""
DFSecure — Entity Role Requirement Model
Maps FBDI entities + operations to required roles.
"""
from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureEntityRoleRequirement(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_entity_role_requirements"

    entity_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    entity_name: Mapped[str] = mapped_column(String(200), nullable=False)
    module: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    operation_type: Mapped[str] = mapped_column(String(50), nullable=False)
    operation_name: Mapped[str] = mapped_column(String(200), nullable=False)
    fbdi_template: Mapped[str | None] = mapped_column(String(200), nullable=True)
    ess_job_definition: Mapped[str | None] = mapped_column(String(300), nullable=True)
    rest_endpoint: Mapped[str | None] = mapped_column(String(500), nullable=True)
    role_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True
    )
    role_code: Mapped[str] = mapped_column(String(200), nullable=False)
    role_requirement: Mapped[str] = mapped_column(String(20), nullable=False, default="REQUIRED")
    data_access_needed: Mapped[str] = mapped_column(String(50), nullable=False, default="NONE")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
