"""
DFSecure — EBS Role Mapping Model
Maps Oracle EBS responsibilities to Fusion roles.
"""
from sqlalchemy import Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureEBSRoleMapping(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_ebs_role_mappings"

    ebs_responsibility_name: Mapped[str] = mapped_column(String(400), nullable=False)
    ebs_responsibility_key: Mapped[str | None] = mapped_column(String(200), nullable=True, index=True)
    fusion_role_code: Mapped[str | None] = mapped_column(String(200), nullable=True)
    mapping_status: Mapped[str] = mapped_column(String(30), nullable=False, default="UNMAPPED")
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
