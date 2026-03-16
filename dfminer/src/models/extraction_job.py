"""
DFMiner -- Extraction Job model.
Tracks source data extraction runs from any connector to source tables.
Lifecycle: pending -> running -> extracting -> creating_table -> loading -> completed | failed
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin, AuditMixin


class DFMinerExtractionJob(UUIDMixin, TimestampMixin, AuditMixin, Base):
    __tablename__ = "dfminer_extraction_jobs"

    # -- Source Connector ---------------------------------------------------
    connector_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), nullable=False, index=True,
        comment="Source connector used for extraction",
    )

    # -- DASM Linking (cross-DB UUIDs, no FK) -------------------------------
    project_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), nullable=False, index=True,
        comment="Target DASM project",
    )
    entity_type_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True,
        comment="Target entity type",
    )
    entity_code: Mapped[str | None] = mapped_column(
        String(100), nullable=True,
        comment="Entity code (SUPPLIER_MASTER, CUSTOMER_MASTER, etc.)",
    )

    # -- Extraction Config --------------------------------------------------
    extraction_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="query",
        comment="query, entity_extract, full_table, incremental",
    )
    source_object: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="Source table/object name (e.g. POZ_SUPPLIERS, MARA)",
    )
    extraction_query: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="SQL/SOQL query",
    )
    extraction_filters: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, comment="Filter conditions",
    )
    seed_pack_mapping_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True,
        comment="If this extraction was initiated from a seed pack",
    )

    # -- Status & Lifecycle -------------------------------------------------
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="pending", index=True,
        comment="pending, running, extracting, creating_table, loading, completed, failed, cancelled",
    )

    # -- Result Info --------------------------------------------------------
    target_table_name: Mapped[str | None] = mapped_column(
        String(200), nullable=True,
        comment="Created source table name in Client Data DB",
    )
    source_table_def_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True,
        comment="Registered source_table_definitions.id in Client Data DB",
    )
    row_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    column_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # -- Progress Tracking (SSE) --------------------------------------------
    progress_pct: Mapped[int | None] = mapped_column(
        Integer, nullable=True, default=0,
        comment="0-100 progress percentage",
    )
    progress_detail: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="Human-readable progress detail",
    )

    # -- Celery Integration -------------------------------------------------
    celery_task_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True,
        comment="Celery async task ID",
    )
    is_background: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
    )
