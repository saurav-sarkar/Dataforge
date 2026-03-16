"""
DFMiner — PGP Key Model
Stores per-user PGP public keys for encrypted data exports.
Private keys are NEVER stored — returned once on generation.
"""
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFMinerPGPKey(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "dfminer_pgp_keys"

    user_id = Column(UUID(as_uuid=False), nullable=False, index=True)
    key_label = Column(String(200), nullable=False)
    fingerprint = Column(String(50), nullable=False, unique=True)
    key_id = Column(String(20), nullable=False, index=True)
    algorithm = Column(String(20), nullable=False, default="RSA")
    key_size = Column(Integer, nullable=False, default=4096)
    public_key_armor = Column(Text, nullable=False)
    uid_name = Column(String(200), nullable=True)
    uid_email = Column(String(200), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    is_default = Column(Boolean, nullable=False, default=False)
    is_active = Column(Boolean, nullable=False, default=True)
