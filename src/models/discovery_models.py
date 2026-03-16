"""
SQLAlchemy models for Oracle Fusion Endpoint Discovery.

Models:
- DiscoveryRun: Orchestrates a discovery execution against an Oracle pod
- DiscoveryRunResult: Individual resource discovered in a run, with classification & diff
"""

import enum
from sqlalchemy import (
    Column, String, Integer, Boolean, DateTime, Text, Numeric,
    ForeignKey, Index
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from src.models.base import Base


# ──────────────────────────────────────────────────────────────
# Enums (match DB enum type names exactly)
# ──────────────────────────────────────────────────────────────

class DiscoveryStatus(str, enum.Enum):
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class DiscoveryType(str, enum.Enum):
    rest = "rest"
    soap = "soap"
    both = "both"


class ResultAction(str, enum.Enum):
    new = "new"
    updated = "updated"
    unchanged = "unchanged"
    deprecated = "deprecated"


class ReviewStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    deferred = "deferred"


# ──────────────────────────────────────────────────────────────
# DiscoveryRun
# ──────────────────────────────────────────────────────────────

class DiscoveryRun(Base):
    """
    Discovery Run - orchestrates endpoint discovery against an Oracle Fusion pod.

    Tracks status, progress, throttle config, and aggregate metrics.
    One run can produce many DiscoveryRunResult rows.
    """
    __tablename__ = 'discovery_runs'

    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Scope
    project_id = Column(UUID(as_uuid=True), ForeignKey('projects.id', ondelete='CASCADE'), nullable=False, index=True)
    oracle_config_id = Column(UUID(as_uuid=True), ForeignKey('oracle_api_configs.id', ondelete='SET NULL'), nullable=True, index=True)
    erp_system_id = Column(UUID(as_uuid=True), ForeignKey('erp_systems.id', ondelete='SET NULL'), nullable=True)

    # Discovery params
    discovery_type = Column(String(10), nullable=False, default='rest')
    pod_base_url = Column(String(500), nullable=False)
    rest_version = Column(String(50), nullable=True, comment='e.g. 11.13.18.05')
    auth_type = Column(String(50), nullable=False, default='BASIC')
    auth_credentials_encrypted = Column(Text, nullable=True, comment='Encrypted JSON blob')

    # Rate limiting
    max_requests_per_second = Column(Integer, nullable=False, default=5)
    max_concurrent_requests = Column(Integer, nullable=False, default=3)
    timeout_seconds = Column(Integer, nullable=False, default=120)

    # Status
    status = Column(String(20), nullable=False, default='pending')
    status_message = Column(Text, nullable=True)
    progress_pct = Column(Integer, nullable=False, default=0)

    # Metrics
    total_resources_found = Column(Integer, nullable=False, default=0)
    new_resources = Column(Integer, nullable=False, default=0)
    updated_resources = Column(Integer, nullable=False, default=0)
    unchanged_resources = Column(Integer, nullable=False, default=0)
    deprecated_resources = Column(Integer, nullable=False, default=0)
    errors_count = Column(Integer, nullable=False, default=0)

    # Execution
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    celery_task_id = Column(String(255), nullable=True)

    # Audit
    initiated_by = Column(String(100), nullable=False, default='system')
    created_at = Column(DateTime, nullable=False, default=func.now())
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())

    # Metadata
    metadata_ = Column("metadata_", JSONB, nullable=True)

    # Relationships
    results = relationship("DiscoveryRunResult", back_populates="discovery_run", cascade="all, delete-orphan")

    __table_args__ = (
        Index('idx_discovery_runs_status', 'status'),
        Index('idx_discovery_runs_project_status', 'project_id', 'status'),
    )

    def __repr__(self):
        return f"<DiscoveryRun(id={self.id}, status='{self.status}', type='{self.discovery_type}')>"


# ──────────────────────────────────────────────────────────────
# DiscoveryRunResult
# ──────────────────────────────────────────────────────────────

class DiscoveryRunResult(Base):
    """
    Discovery Run Result - one discovered resource (REST endpoint or SOAP service).

    Contains classification suggestions, diff against existing repo,
    review status, and commit tracking.
    """
    __tablename__ = 'discovery_run_results'

    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Parent
    discovery_run_id = Column(UUID(as_uuid=True), ForeignKey('discovery_runs.id', ondelete='CASCADE'), nullable=False, index=True)

    # Resource identification
    resource_name = Column(String(500), nullable=False, comment='Oracle resource path e.g. invoices')
    resource_url = Column(String(1000), nullable=True)
    protocol = Column(String(10), nullable=False, default='REST')

    # Classification
    suggested_entity_code = Column(String(100), nullable=True)
    suggested_entity_name = Column(String(255), nullable=True)
    suggested_module_code = Column(String(50), nullable=True)
    suggested_domain = Column(String(100), nullable=True)
    classification_confidence = Column(Numeric(5, 2), nullable=True)

    # Diff
    action = Column(String(20), nullable=False, default='new')
    diff_summary = Column(Text, nullable=True)
    diff_details = Column(JSONB, nullable=True, comment='Field-level diff')
    is_breaking_change = Column(Boolean, nullable=False, default=False)

    # Schema snapshot
    discovered_schema = Column(JSONB, nullable=True, comment='Raw /describe response')
    discovered_fields = Column(JSONB, nullable=True)
    discovered_child_resources = Column(JSONB, nullable=True)

    # Matching to existing
    matched_endpoint_id = Column(UUID(as_uuid=True), ForeignKey('oracle_fusion_endpoints.id', ondelete='SET NULL'), nullable=True)
    matched_entity_type_id = Column(UUID(as_uuid=True), ForeignKey('entity_types.id', ondelete='SET NULL'), nullable=True)

    # Review
    review_status = Column(String(20), nullable=False, default='pending')
    reviewed_by = Column(String(100), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    review_notes = Column(Text, nullable=True)

    # Commit tracking
    committed = Column(Boolean, nullable=False, default=False)
    committed_at = Column(DateTime, nullable=True)
    committed_endpoint_id = Column(UUID(as_uuid=True), nullable=True)
    committed_entity_type_id = Column(UUID(as_uuid=True), nullable=True)

    # Audit
    created_at = Column(DateTime, nullable=False, default=func.now())
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())

    # Relationships
    discovery_run = relationship("DiscoveryRun", back_populates="results")

    __table_args__ = (
        Index('idx_drr_run_action', 'discovery_run_id', 'action'),
        Index('idx_drr_review_status', 'review_status'),
        Index('idx_drr_resource_name', 'resource_name'),
    )

    def __repr__(self):
        return f"<DiscoveryRunResult(resource='{self.resource_name}', action='{self.action}', review='{self.review_status}')>"
