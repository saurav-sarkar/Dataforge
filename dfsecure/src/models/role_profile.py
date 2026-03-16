"""
DFSecure — Role Profile Models
Named collections of roles + data access policies that can be applied to users.
"""
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureRoleProfile(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_role_profiles"

    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    module: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    is_seeded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)

    items: Mapped[list["DFSecureRoleProfileItem"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan", lazy="selectin",
    )
    data_access: Mapped[list["DFSecureRoleProfileDataAccess"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan", lazy="selectin",
    )


class DFSecureRoleProfileItem(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_role_profile_items"

    profile_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("dfsecure_role_profiles.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    role_code: Mapped[str] = mapped_column(String(200), nullable=False)
    role_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    profile: Mapped["DFSecureRoleProfile"] = relationship(back_populates="items")


class DFSecureRoleProfileDataAccess(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_role_profile_data_access"

    profile_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("dfsecure_role_profiles.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    security_context: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    profile: Mapped["DFSecureRoleProfile"] = relationship(back_populates="data_access")
