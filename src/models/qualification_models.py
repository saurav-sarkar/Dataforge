"""
Qualification Models — Data Profiling & Qualification Scoring

Three models in Platform DB:
- QualificationRule: Global per-entity scoring rules (knowledge base)
- QualificationProfile: Per-file EDA profiling results
- QualificationScore: Per-file scoring result with dimension breakdown
"""
from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    Column, String, Integer, Boolean, Text, Numeric,
    TIMESTAMP, ForeignKey, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQL_UUID, JSONB
from sqlalchemy.orm import relationship

from src.models.base import Base, TimestampMixin, UUIDMixin, AuditMixin


class QualificationRule(UUIDMixin, TimestampMixin, AuditMixin, Base):
    """
    Global per-entity scoring rules (knowledge base).

    Each entity type has 6-7 dimensions (D1-D7) with configurable weights.
    D4 (Reference Validity) and D6 (Mapping Coverage) are stubs for future phases.
    D7 (Date Effectivity) is HCM-specific.
    """
    __tablename__ = 'qualification_rules'
    __table_args__ = (
        UniqueConstraint('entity_type_id', 'dimension_code', 'load_method', 'version',
                         name='uq_qualification_rule_entity_dim_lm_ver'),
    )

    entity_type_id = Column(
        PostgreSQL_UUID(as_uuid=False),
        ForeignKey('entity_types.id', ondelete='CASCADE'),
        nullable=False, index=True
    )
    load_method = Column(String(50), nullable=False, default='REST_API', server_default='REST_API')
    dimension_code = Column(String(10), nullable=False)  # D1..D7
    dimension_name = Column(String(100), nullable=False)
    weight = Column(Numeric(5, 4), nullable=False)  # e.g. 0.15, 0.25
    is_active = Column(Boolean, nullable=False, default=True, server_default='true')
    is_stub = Column(Boolean, nullable=False, default=False, server_default='false')
    config = Column(JSONB, nullable=False, server_default='{}')
    description = Column(Text)
    version = Column(Integer, nullable=False, default=1, server_default='1')

    # Relationships
    entity_type = relationship('EntityType', backref='qualification_rules')

    def __repr__(self):
        return (
            f"<QualificationRule(id={self.id}, entity={self.entity_type_id}, "
            f"dim={self.dimension_code}, weight={self.weight})>"
        )


class QualificationProfile(UUIDMixin, TimestampMixin, Base):
    """
    Per-file EDA profiling results.

    Stores column-level and file-level statistics from exploratory data analysis.
    Created when profiling is triggered, updated as profiling progresses.
    """
    __tablename__ = 'qualification_profiles'

    file_id = Column(
        PostgreSQL_UUID(as_uuid=True),
        ForeignKey('file_catalog.file_id', ondelete='CASCADE'),
        nullable=False, unique=True, index=True
    )
    entity_type_id = Column(
        PostgreSQL_UUID(as_uuid=False),
        ForeignKey('entity_types.id'),
        nullable=True, index=True
    )
    project_id = Column(
        PostgreSQL_UUID(as_uuid=False),
        ForeignKey('projects.id', ondelete='CASCADE'),
        nullable=False, index=True
    )

    # Profiling lifecycle
    profiling_status = Column(String(30), nullable=False, default='pending', index=True)
    profiling_started_at = Column(TIMESTAMP(timezone=True))
    profiling_completed_at = Column(TIMESTAMP(timezone=True))
    profiling_duration_ms = Column(Integer)
    profiling_error = Column(Text)
    celery_task_id = Column(String(255))

    # File structure
    row_count = Column(Integer)
    column_count = Column(Integer)
    file_encoding = Column(String(50))
    has_header = Column(Boolean)
    delimiter = Column(String(10))

    # Column-level profiles (JSONB array)
    column_profiles = Column(JSONB, server_default='[]')

    # File-level aggregates
    total_null_pct = Column(Numeric(7, 4))
    total_duplicate_pct = Column(Numeric(7, 4))
    total_duplicate_rows = Column(Integer)
    special_char_pct = Column(Numeric(7, 4))
    multiline_pct = Column(Numeric(7, 4))
    comma_in_cell_pct = Column(Numeric(7, 4))
    empty_column_count = Column(Integer)
    malformed_row_count = Column(Integer)
    row_shift_count = Column(Integer)
    encoding_errors = Column(Integer)

    # Full raw profile data
    raw_profile = Column(JSONB)

    # Relationships
    project = relationship('Project', backref='qualification_profiles')
    entity_type = relationship('EntityType', backref='qualification_profiles')

    def __repr__(self):
        return (
            f"<QualificationProfile(id={self.id}, file={self.file_id}, "
            f"status={self.profiling_status})>"
        )


class QualificationScore(UUIDMixin, TimestampMixin, Base):
    """
    Per-file scoring result with dimension breakdown.

    Contains individual dimension scores (D1-D7), weighted readiness score,
    confidence score, decision, hard blocks, and recommended actions.
    """
    __tablename__ = 'qualification_scores'

    file_id = Column(
        PostgreSQL_UUID(as_uuid=True),
        ForeignKey('file_catalog.file_id', ondelete='CASCADE'),
        nullable=False, unique=True, index=True
    )
    profile_id = Column(
        PostgreSQL_UUID(as_uuid=False),
        ForeignKey('qualification_profiles.id', ondelete='CASCADE'),
        nullable=False, index=True
    )
    entity_type_id = Column(
        PostgreSQL_UUID(as_uuid=False),
        ForeignKey('entity_types.id'),
        nullable=False, index=True
    )
    project_id = Column(
        PostgreSQL_UUID(as_uuid=False),
        ForeignKey('projects.id', ondelete='CASCADE'),
        nullable=False, index=True
    )

    # Individual dimension scores (0-100)
    d1_structural_integrity = Column(Numeric(7, 4))
    d2_mandatory_completeness = Column(Numeric(7, 4))
    d3_domain_validity = Column(Numeric(7, 4))
    d4_reference_validity = Column(Numeric(7, 4))    # stub -> 100.0
    d5_uniqueness_duplicates = Column(Numeric(7, 4))
    d6_mapping_coverage = Column(Numeric(7, 4))       # stub -> 100.0
    d7_date_effectivity = Column(Numeric(7, 4))        # HCM only
    d8_business_rule_compliance = Column(Numeric(7, 4))  # Business rule pre-checks

    # Dimension detail breakdowns
    dimension_details = Column(JSONB, server_default='{}')

    # Aggregate scores
    readiness_score = Column(Numeric(7, 4))  # weighted avg 0-100
    confidence_score = Column(Numeric(7, 4))  # 0.0-1.0

    # Decision
    decision = Column(String(30), nullable=False, index=True)  # BLOCKED/READY_FOR_LOAD/READY_WITH_FIXES
    decision_reason = Column(Text)

    # Hard blocks and penalties
    hard_blocks = Column(JSONB, server_default='[]')
    confidence_penalties = Column(JSONB, server_default='[]')
    weights_snapshot = Column(JSONB, server_default='{}')

    # Recommended actions
    recommended_actions = Column(JSONB, server_default='[]')

    # Issue tracking
    issues_created_count = Column(Integer, default=0, server_default='0')
    issue_ids = Column(JSONB, server_default='[]')

    # Decision Override
    decision_override = Column(String(30), nullable=True, index=True)
    decision_override_reason = Column(Text, nullable=True)
    decision_overridden_by = Column(String(200), nullable=True)
    decision_overridden_at = Column(TIMESTAMP(timezone=True), nullable=True)

    # Timing
    scored_at = Column(TIMESTAMP(timezone=True))

    # Relationships
    profile = relationship('QualificationProfile', backref='score')
    project = relationship('Project', backref='qualification_scores')
    entity_type = relationship('EntityType', backref='qualification_scores')

    def __repr__(self):
        return (
            f"<QualificationScore(id={self.id}, file={self.file_id}, "
            f"readiness={self.readiness_score}, decision={self.decision})>"
        )
