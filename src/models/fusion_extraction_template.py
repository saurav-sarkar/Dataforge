"""
DataForge AI — Fusion Extraction Template Model (Platform DB).

Phase 6 of Reference Data Framework:
BIP SQL extraction templates that define how to pull data from Oracle Fusion
via DFMiner's existing BIP pipeline and land it into the 31 ref_fusion_* tables.

Templates are seed-data managed (INSERT via SQL seed), not user-created.
Admins can PATCH to tweak SQL or column mappings.
"""

from sqlalchemy import Boolean, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin, UUIDMixin


class FusionExtractionTemplate(Base, UUIDMixin, TimestampMixin):
    """BIP SQL template for extracting data from Oracle Fusion into ref_fusion_* tables."""

    __tablename__ = "fusion_extraction_templates"

    object_name: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True,
        comment="e.g. BUSINESS_UNIT, LEDGER, CODE_SET",
    )
    object_category: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="ENTERPRISE_STRUCTURE, FINANCIALS, HCM, etc.",
    )
    display_name: Mapped[str] = mapped_column(
        String(200), nullable=False,
        comment="Human-readable name",
    )
    description: Mapped[str | None] = mapped_column(
        Text, nullable=True,
        comment="What this template extracts",
    )

    bip_sql_template: Mapped[str] = mapped_column(
        Text, nullable=False,
        comment="BIP SQL query (may contain {snapshot_date} placeholders)",
    )
    source_tables: Mapped[list | None] = mapped_column(
        JSONB, nullable=True,
        comment='Oracle source tables/views, e.g. ["FUN_ALL_BUSINESS_UNITS_V"]',
    )
    column_mapping: Mapped[dict] = mapped_column(
        JSONB, nullable=False,
        comment='Maps BIP result columns to ref_fusion_* columns, e.g. {"BU_NAME": "bu_name"}',
    )
    natural_keys: Mapped[list] = mapped_column(
        JSONB, nullable=False,
        comment='Columns forming the natural key for dedup, e.g. ["bu_name"]',
    )

    target_table: Mapped[str] = mapped_column(
        String(200), nullable=False,
        comment="Target ref_fusion_* table name",
    )
    target_model: Mapped[str] = mapped_column(
        String(100), nullable=False,
        comment="SQLAlchemy model class name, e.g. RefFusionBusinessUnit",
    )
    conflict_columns: Mapped[list] = mapped_column(
        JSONB, nullable=False,
        comment='UC columns for ON CONFLICT, e.g. ["snapshot_id", "bu_name"]',
    )

    display_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0",
        comment="Sort order within category",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true",
        comment="Soft disable",
    )
    bip_service: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="FSCM",
        comment="BIP pod: FSCM, HCM, CRM",
    )
    estimated_rows: Mapped[str | None] = mapped_column(
        String(20), nullable=True,
        comment="Expected magnitude: LOW(<100), MEDIUM(100-10K), HIGH(10K+)",
    )

    __table_args__ = (
        UniqueConstraint("object_name", name="uq_fusion_extraction_template_object_name"),
        Index("ix_fusion_extraction_template_category", "object_category"),
        Index("ix_fusion_extraction_template_active", "is_active"),
        Index("ix_fusion_extraction_template_bip_service", "bip_service"),
    )

    def __repr__(self) -> str:
        return f"<FusionExtractionTemplate({self.object_name} -> {self.target_table})>"
