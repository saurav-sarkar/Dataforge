"""
DFMiner — Lightweight reference to DASM's projects table.

Read-only model for listing projects in DFMiner's project selector.
Full model lives in DASM: src/models/platform_models.py
"""
from sqlalchemy import Column, String, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from src.models.base import Base


class DASMProject(Base):
    """Read-only mapping to DASM's projects table."""

    __tablename__ = "projects"

    id = Column(PG_UUID(as_uuid=True), primary_key=True)
    project_code = Column(String(50), nullable=False)
    project_name = Column(String(255), nullable=False)
    description = Column(String, nullable=True)
    status = Column(String(50), nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), nullable=True)
