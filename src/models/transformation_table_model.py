"""
Transformation Table Definition — Client Data DB

Tracks transformation table iterations. Each iteration is a physical copy
of the source table (or previous iteration) where rules execute in WRITE mode.
Source tables remain immutable.

Lineage: Source Table → trn_*_v1 → trn_*_v2 → ... → latest feeds into Mapping

File Location: src/models/transformation_table_model.py
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    text,
    Index,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import ClientDataBase


class TransformationTableDefinition(ClientDataBase):
    """
    Registry for transformation table iterations in Client Data DB.

    Each record represents one iteration of a transformation table.
    The physical table (trn_*_vN) is created via DDL in
    TransformationTableService.

    Cross-DB references (project_id, rule_execution_run_id, etc.)
    use plain UUID columns — no FK constraints across databases.
    """

    __tablename__ = "transformation_table_definitions"

    # ── Primary Key ──────────────────────────────────────────────────────
    id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    # ── Cross-DB: Platform project ───────────────────────────────────────
    project_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False),
        nullable=False,
        index=True,
        comment="Cross-DB ref to Platform projects.id",
    )

    # ── Source table FK (internal to Client Data DB) ─────────────────────
    source_table_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("source_table_definitions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ── Physical table metadata ──────────────────────────────────────────
    table_name: Mapped[str] = mapped_column(
        String(200),
        unique=True,
        nullable=False,
        comment="Physical table name, e.g. trn_dorse_suppliers_v1",
    )
    display_name: Mapped[Optional[str]] = mapped_column(
        String(300), nullable=True,
        comment="Human-friendly label for UI display",
    )

    # ── Iteration tracking ───────────────────────────────────────────────
    iteration_number: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1,
        comment="Iteration version: 1, 2, 3...",
    )
    previous_iteration_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("transformation_table_definitions.id", ondelete="SET NULL"),
        nullable=True,
        comment="Self-FK for lineage to previous iteration",
    )

    # ── Schema snapshot ──────────────────────────────────────────────────
    column_definitions: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Column schema including data columns + _trn_* metadata columns",
    )

    # ── Row / rule stats ─────────────────────────────────────────────────
    row_count: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True,
        comment="Row count after table copy",
    )
    records_modified: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, default=0,
        comment="Count of rows modified by rules in this iteration",
    )
    rules_applied: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, default=0,
        comment="Count of distinct rules executed",
    )

    # ── Quality scoring ──────────────────────────────────────────────────
    quality_score_before: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True,
        comment="Quality % before rules execution (total_passed/total_processed*100)",
    )
    quality_score_after: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True,
        comment="Quality % after rules execution",
    )

    # ── Status ───────────────────────────────────────────────────────────
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="pending",
        server_default=text("'pending'"),
        index=True,
        comment="pending | copying | transforming | completed | failed",
    )
    error_message: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="Error details if status=failed",
    )

    # ── Cross-DB: Platform rule execution / transformation result ────────
    rule_execution_run_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False),
        nullable=True,
        comment="Cross-DB ref to Platform rule_execution_runs.id",
    )
    transformation_result_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Cross-DB ref to Platform transformation_results.execution_id",
    )

    # ── Entity context (cross-DB) ────────────────────────────────────────
    entity_type_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False),
        nullable=True,
        comment="Cross-DB ref to Platform entity_types.id",
    )

    # ── Version flags ────────────────────────────────────────────────────
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
        server_default=text("true"),
    )
    is_latest: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
        server_default=text("false"),
        comment="Only one per source_table_id should be True",
    )

    # ── Duration tracking ────────────────────────────────────────────────
    duration_seconds: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True,
        comment="Total execution time for this iteration",
    )

    # ── Audit ────────────────────────────────────────────────────────────
    created_by: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), nullable=True,
        comment="User who triggered this iteration",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=datetime.utcnow,
    )

    # ── Relationships (internal to Client Data DB) ───────────────────────
    source_table = relationship(
        "SourceTableDefinition",
        foreign_keys=[source_table_id],
        lazy="joined",
    )
    previous_iteration = relationship(
        "TransformationTableDefinition",
        foreign_keys=[previous_iteration_id],
        remote_side="TransformationTableDefinition.id",
        lazy="select",
    )

    # ── Indexes ──────────────────────────────────────────────────────────
    __table_args__ = (
        Index(
            "ix_trn_table_project_source",
            "project_id", "source_table_id",
        ),
        Index(
            "ix_trn_table_source_latest",
            "source_table_id", "is_latest",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<TransformationTableDefinition "
            f"table={self.table_name} iter={self.iteration_number} "
            f"status={self.status}>"
        )
