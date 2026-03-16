"""Add FileCatalog-like organizational metadata to source/reference table definitions

Revision ID: 20260228_0003_table_registry_metadata
Revises: 20260224_0002_add_reference_table_promote_columns
Create Date: 2026-02-28

Adds wave_id, operating_company_id, batch_id, sub_entity_id, erp_system_id,
connector_type, source_system_name, and extraction metadata to both
source_table_definitions and reference_table_definitions for DFMiner universal IDE.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260228_0003_table_registry_metadata"
down_revision = "20260224_0002_add_reference_table_promote_columns"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── source_table_definitions ──────────────────────────────────────
    op.add_column(
        "source_table_definitions",
        sa.Column("wave_id", postgresql.UUID(as_uuid=False), nullable=True,
                   comment="Cross-DB reference to Platform DB waves"),
    )
    op.add_column(
        "source_table_definitions",
        sa.Column("operating_company_id", postgresql.UUID(as_uuid=False), nullable=True,
                   comment="Cross-DB reference to Platform DB operating_companies"),
    )
    op.add_column(
        "source_table_definitions",
        sa.Column("batch_id", postgresql.UUID(as_uuid=False), nullable=True,
                   comment="Cross-DB reference to Platform DB batches"),
    )
    op.add_column(
        "source_table_definitions",
        sa.Column("sub_entity_id", postgresql.UUID(as_uuid=False), nullable=True,
                   comment="Cross-DB reference to Platform DB entity_types (sub-entity)"),
    )
    op.add_column(
        "source_table_definitions",
        sa.Column("erp_system_id", postgresql.UUID(as_uuid=False), nullable=True,
                   comment="Cross-DB reference to Platform DB erp_systems"),
    )
    op.add_column(
        "source_table_definitions",
        sa.Column("connector_type", sa.String(50), nullable=True,
                   comment="e.g. ORACLE_FUSION, POSTGRESQL, MSSQL"),
    )
    op.add_column(
        "source_table_definitions",
        sa.Column("source_system_name", sa.String(200), nullable=True,
                   comment="Human-readable source system name"),
    )
    op.add_column(
        "source_table_definitions",
        sa.Column("extraction_query", sa.Text(), nullable=True,
                   comment="The SQL that produced this data"),
    )
    op.add_column(
        "source_table_definitions",
        sa.Column("extraction_source", sa.String(100), nullable=True,
                   comment="dfminer_query, file_upload, etc."),
    )
    op.add_column(
        "source_table_definitions",
        sa.Column("extraction_duration_ms", sa.Integer(), nullable=True),
    )
    op.add_column(
        "source_table_definitions",
        sa.Column("data_hash", sa.String(64), nullable=True,
                   comment="SHA256 of extracted data"),
    )

    # Indexes for common filters
    op.create_index("ix_source_table_defs_wave_id", "source_table_definitions", ["wave_id"])
    op.create_index("ix_source_table_defs_opco_id", "source_table_definitions", ["operating_company_id"])
    op.create_index("ix_source_table_defs_erp_system_id", "source_table_definitions", ["erp_system_id"])

    # ── reference_table_definitions ───────────────────────────────────
    op.add_column(
        "reference_table_definitions",
        sa.Column("wave_id", postgresql.UUID(as_uuid=False), nullable=True,
                   comment="Cross-DB reference to Platform DB waves"),
    )
    op.add_column(
        "reference_table_definitions",
        sa.Column("operating_company_id", postgresql.UUID(as_uuid=False), nullable=True,
                   comment="Cross-DB reference to Platform DB operating_companies"),
    )
    op.add_column(
        "reference_table_definitions",
        sa.Column("batch_id", postgresql.UUID(as_uuid=False), nullable=True,
                   comment="Cross-DB reference to Platform DB batches"),
    )
    op.add_column(
        "reference_table_definitions",
        sa.Column("sub_entity_id", postgresql.UUID(as_uuid=False), nullable=True,
                   comment="Cross-DB reference to Platform DB entity_types (sub-entity)"),
    )
    op.add_column(
        "reference_table_definitions",
        sa.Column("erp_system_id", postgresql.UUID(as_uuid=False), nullable=True,
                   comment="Cross-DB reference to Platform DB erp_systems"),
    )
    op.add_column(
        "reference_table_definitions",
        sa.Column("connector_type", sa.String(50), nullable=True,
                   comment="e.g. ORACLE_FUSION, POSTGRESQL, MSSQL"),
    )
    op.add_column(
        "reference_table_definitions",
        sa.Column("source_system_name", sa.String(200), nullable=True,
                   comment="Human-readable source system name"),
    )

    op.create_index("ix_ref_table_defs_wave_id", "reference_table_definitions", ["wave_id"])
    op.create_index("ix_ref_table_defs_opco_id", "reference_table_definitions", ["operating_company_id"])
    op.create_index("ix_ref_table_defs_erp_system_id", "reference_table_definitions", ["erp_system_id"])


def downgrade() -> None:
    # reference_table_definitions
    op.drop_index("ix_ref_table_defs_erp_system_id", table_name="reference_table_definitions")
    op.drop_index("ix_ref_table_defs_opco_id", table_name="reference_table_definitions")
    op.drop_index("ix_ref_table_defs_wave_id", table_name="reference_table_definitions")
    op.drop_column("reference_table_definitions", "source_system_name")
    op.drop_column("reference_table_definitions", "connector_type")
    op.drop_column("reference_table_definitions", "erp_system_id")
    op.drop_column("reference_table_definitions", "sub_entity_id")
    op.drop_column("reference_table_definitions", "batch_id")
    op.drop_column("reference_table_definitions", "operating_company_id")
    op.drop_column("reference_table_definitions", "wave_id")

    # source_table_definitions
    op.drop_index("ix_source_table_defs_erp_system_id", table_name="source_table_definitions")
    op.drop_index("ix_source_table_defs_opco_id", table_name="source_table_definitions")
    op.drop_index("ix_source_table_defs_wave_id", table_name="source_table_definitions")
    op.drop_column("source_table_definitions", "data_hash")
    op.drop_column("source_table_definitions", "extraction_duration_ms")
    op.drop_column("source_table_definitions", "extraction_source")
    op.drop_column("source_table_definitions", "extraction_query")
    op.drop_column("source_table_definitions", "source_system_name")
    op.drop_column("source_table_definitions", "connector_type")
    op.drop_column("source_table_definitions", "erp_system_id")
    op.drop_column("source_table_definitions", "sub_entity_id")
    op.drop_column("source_table_definitions", "batch_id")
    op.drop_column("source_table_definitions", "operating_company_id")
    op.drop_column("source_table_definitions", "wave_id")
