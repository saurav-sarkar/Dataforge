"""
FilePromotion model — tracks promotion of qualified files into Client Data DB source tables.

Platform DB table: file_promotions
"""
from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    Column, String, Integer, BigInteger, Text,
    TIMESTAMP, Numeric, ForeignKey,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQL_UUID, JSONB
from sqlalchemy.orm import relationship

from src.models.base import Base


class FilePromotion(Base):
    """
    Tracks the lifecycle of promoting a qualified file into a source table
    in the Client Data DB.

    Lifecycle: pending → in_progress → completed | failed
    """

    __tablename__ = 'file_promotions'

    id = Column(PostgreSQL_UUID(as_uuid=True), primary_key=True, default=uuid4)
    file_id = Column(
        PostgreSQL_UUID(as_uuid=True),
        ForeignKey('file_catalog.file_id', ondelete='CASCADE'),
        nullable=False, index=True,
    )
    project_id = Column(
        PostgreSQL_UUID(as_uuid=True),
        ForeignKey('projects.id', ondelete='CASCADE'),
        nullable=False, index=True,
    )
    entity_type_id = Column(PostgreSQL_UUID(as_uuid=True), nullable=True)
    qualification_score_id = Column(PostgreSQL_UUID(as_uuid=True), nullable=True)

    readiness_score = Column(Numeric(7, 4), nullable=True)
    qualification_decision = Column(String(30), nullable=True)

    # Cross-DB reference — plain UUID, no FK
    source_table_id = Column(PostgreSQL_UUID(as_uuid=True), nullable=True)
    source_table_name = Column(String(200), nullable=True)
    schema_name = Column(String(100), default='public')

    original_filename = Column(String(255), nullable=True)
    file_size_bytes = Column(BigInteger, nullable=True)
    row_count = Column(Integer, nullable=True)
    column_count = Column(Integer, nullable=True)

    promotion_status = Column(String(30), nullable=False, default='pending', index=True)
    promotion_trigger = Column(String(30), default='manual')
    promoted_at = Column(TIMESTAMP(timezone=True), nullable=True)
    promotion_duration_secs = Column(Integer, nullable=True)

    error_message = Column(Text, nullable=True)
    error_details = Column(JSONB, nullable=True)

    celery_task_id = Column(String(255), nullable=True)
    promoted_by = Column(String(255), nullable=True)

    created_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    file = relationship("FileCatalog", backref="promotions", foreign_keys=[file_id])
    project = relationship("Project", backref="file_promotions", foreign_keys=[project_id])

    def __repr__(self):
        return (
            f"<FilePromotion(id={self.id}, file={self.file_id}, "
            f"status={self.promotion_status}, table={self.source_table_name})>"
        )
