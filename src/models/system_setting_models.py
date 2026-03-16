"""
DataForge AI — System Settings Model
Persistent key-value store for all application configuration.
Categories map to .env sections; values override .env at runtime.
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Boolean, Integer, DateTime, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from src.models.base import Base


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category = Column(String(50), nullable=False, index=True)
    setting_key = Column(String(100), nullable=False)
    setting_value = Column(Text, nullable=True)
    value_type = Column(String(20), nullable=False, default="string")  # string, number, boolean, password, json, select
    display_name = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    is_secret = Column(Boolean, default=False, nullable=False)
    is_readonly = Column(Boolean, default=False, nullable=False)
    select_options = Column(Text, nullable=True)  # comma-separated for value_type='select'
    display_order = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    updated_by = Column(String(100), nullable=True)

    __table_args__ = (
        UniqueConstraint("category", "setting_key", name="uq_system_settings_cat_key"),
    )

    def __repr__(self):
        return f"<SystemSetting {self.category}.{self.setting_key}={self.setting_value!r}>"
