"""
DFMiner — Git Config Model
Stores per-user Git repository configuration for SQL query version control.
One repo per user (UNIQUE constraint on user_id).
"""
from sqlalchemy import Boolean, Column, DateTime, String, Text
from sqlalchemy.dialects.postgresql import UUID

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFMinerGitConfig(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "dfminer_git_configs"

    user_id = Column(UUID(as_uuid=False), nullable=False, unique=True, index=True)
    repo_url = Column(String(500), nullable=False)
    branch = Column(String(200), nullable=False, default="main")
    subfolder = Column(String(500), nullable=True, default="")
    provider = Column(String(50), nullable=False, default="github")
    pat_encrypted = Column(String(500), nullable=False)
    git_author_name = Column(String(200), nullable=False, default="DFMiner User")
    git_author_email = Column(String(200), nullable=False, default="dfminer@dataforgeai.com")
    last_tested_at = Column(DateTime(timezone=True), nullable=True)
    last_test_status = Column(String(50), nullable=True)
    last_test_message = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
