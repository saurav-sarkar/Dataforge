"""
DFMiner — Lightweight reference to DASM's file_catalog table.

This model maps to the existing file_catalog table in the Platform DB,
but only declares the columns DFMiner needs to INSERT new export records.
Full model lives in DASM: src/models/file_model.py
"""
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    String,
    Text,
    TIMESTAMP,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from src.models.base import Base


class DASMFileCatalog(Base):
    """
    Lightweight mapping to DASM's file_catalog table.
    Only includes columns needed for DFMiner → DASM export inserts.
    """

    __tablename__ = "file_catalog"

    # PK
    file_id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Organizational
    project_id = Column(PG_UUID(as_uuid=True), nullable=False, index=True)
    project_code = Column(String(50), nullable=False)
    wave_id = Column(PG_UUID(as_uuid=True), nullable=True)
    entity_type_id = Column(PG_UUID(as_uuid=True), nullable=True)

    # File storage
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(500), nullable=False)
    file_path = Column(Text, nullable=False)
    minio_bucket = Column(String(100), nullable=False)
    minio_object_key = Column(Text, nullable=False)
    file_size_bytes = Column(BigInteger, nullable=False)
    file_size_mb = Column(String(20), nullable=True)
    mime_type = Column(String(100), nullable=True)
    file_extension = Column(String(20), nullable=True)
    sha256_hash = Column(String(64), nullable=False)

    # Status
    processing_status = Column(String(50), nullable=False, default="uploaded")

    # Validation
    is_validated = Column(Boolean, nullable=False, default=False)

    # Upload context
    uploaded_by = Column(PG_UUID(as_uuid=True), nullable=False)
    uploaded_by_username = Column(String(100), nullable=True)
    upload_timestamp = Column(
        TIMESTAMP(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # DFMiner-specific metadata
    file_purpose = Column(String(100), nullable=True)
    file_category = Column(String(50), nullable=True)
    file_description = Column(Text, nullable=True)
    file_tags = Column(Text, nullable=True)  # JSON string

    # Audit
    is_deleted = Column(Boolean, nullable=False, default=False)
    created_at = Column(
        TIMESTAMP(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    created_by = Column(PG_UUID(as_uuid=True), nullable=False)
