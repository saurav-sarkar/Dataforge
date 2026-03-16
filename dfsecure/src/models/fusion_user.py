"""
DFSecure — Fusion User Model
Tracks Oracle Fusion users discovered or managed.
"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureFusionUser(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_fusion_users"

    connection_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), nullable=False, index=True
    )
    fusion_user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    username: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    display_name: Mapped[str | None] = mapped_column(String(400), nullable=True)
    email: Mapped[str | None] = mapped_column(String(400), nullable=True)
    person_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    business_unit: Mapped[str | None] = mapped_column(String(200), nullable=True)
    user_category: Mapped[str | None] = mapped_column(String(50), nullable=True)
    account_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    raw_api_response: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # v2 Phase 1 — JML Leaver Lifecycle
    lifecycle_status: Mapped[str] = mapped_column(String(50), nullable=False, default="ACTIVE", index=True)
    leaver_detected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    roles_revocation_mode: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # v2 Phase 3 — Mover Detection
    mover_detected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # v2 Phase 4 — AI Risk Assessment
    risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    risk_assessment: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    risk_assessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
