"""
DFSecure — Role Catalog Model
Master catalog of Oracle Fusion roles — seeded and discovered.
"""
from sqlalchemy import BigInteger, Boolean, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureRoleCatalog(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_role_catalog"

    role_code: Mapped[str] = mapped_column(String(200), nullable=False, unique=True, index=True)
    role_name: Mapped[str] = mapped_column(String(400), nullable=False)
    role_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    module: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_seeded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    requires_data_access: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    oracle_role_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    raw_api_response: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
