"""
DFSecure — Security Scan Result Model
Per-user, per-entity results within a scan.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin


class DFSecureSecurityScanResult(Base, UUIDMixin):
    __tablename__ = "dfsecure_security_scan_results"

    scan_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    fusion_user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    entity_code: Mapped[str] = mapped_column(String(100), nullable=False)
    operation_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    required_role_code: Mapped[str] = mapped_column(String(200), nullable=False)
    has_role: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_data_access: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    data_access_details: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    compliance_status: Mapped[str] = mapped_column(String(50), nullable=False, default="MISSING_ROLE")
    recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
