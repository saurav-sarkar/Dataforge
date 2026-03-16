"""
DFMiner -- Seed Pack Mapping model.
Pre-defined entity-to-source-object mappings per source system.
System-seeded rows (is_system=True) are immutable; users can create custom rows.
"""
from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin, AuditMixin


class DFMinerSeedPackMapping(UUIDMixin, TimestampMixin, AuditMixin, Base):
    __tablename__ = "dfminer_seed_pack_mappings"

    # -- Source System Identity ---------------------------------------------
    connector_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
        comment="ORACLE_FUSION, ORACLE_EBS, SAP_ECC, SALESFORCE, etc.",
    )
    erp_system_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True,
        comment="Link to erp_systems in Platform DB",
    )

    # -- Source Object Details ----------------------------------------------
    source_object_name: Mapped[str] = mapped_column(
        String(500), nullable=False,
        comment="Remote table/object (e.g. MARA, HZ_PARTIES, POZ_SUPPLIERS)",
    )
    source_object_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="TABLE",
        comment="TABLE, VIEW, API_ENDPOINT, RFC_FUNCTION, SOQL_OBJECT",
    )
    source_module: Mapped[str | None] = mapped_column(
        String(100), nullable=True,
        comment="Module (FI, MM, HR, PROCUREMENT, GL, etc.)",
    )

    # -- DASM Entity Mapping ------------------------------------------------
    entity_type_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True,
        comment="Mapped DASM entity type UUID",
    )
    entity_code: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True,
        comment="Entity code (SUPPLIER_MASTER, CUSTOMER_MASTER, etc.)",
    )

    # -- Extraction Defaults ------------------------------------------------
    default_query: Mapped[str | None] = mapped_column(
        Text, nullable=True,
        comment="Default extraction query template",
    )
    default_columns: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True,
        comment="Default columns to extract",
    )
    column_mappings: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True,
        comment="Source-to-DASM column name hints",
    )
    default_filters: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True,
        comment="Default WHERE clause filters",
    )

    # -- Metadata -----------------------------------------------------------
    expected_row_range: Mapped[str | None] = mapped_column(
        String(50), nullable=True,
        comment="Expected row count range (e.g. '100-10K')",
    )
    display_name: Mapped[str] = mapped_column(
        String(200), nullable=False,
        comment="Human-readable name",
    )
    category: Mapped[str | None] = mapped_column(
        String(100), nullable=True,
        comment="MASTER, TRANSACTION, SETUP, REFERENCE",
    )
    domain: Mapped[str | None] = mapped_column(
        String(100), nullable=True,
        comment="PROCUREMENT, RECEIVABLES, HCM, FINANCIALS, INVENTORY, etc.",
    )
    priority: Mapped[int] = mapped_column(
        Integer, nullable=False, default=100,
        comment="Sort order (lower = higher priority)",
    )

    # -- Flags --------------------------------------------------------------
    is_system: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
        comment="true = system-seeded (immutable), false = user-created",
    )
