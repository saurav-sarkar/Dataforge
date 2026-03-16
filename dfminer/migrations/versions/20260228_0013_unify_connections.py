"""DFMiner -- Unify connections: add universal fields to dfminer_connections

Extends dfminer_connections to support all source system types (not just Oracle Fusion).
Adds connector_type, adapter_type, hostname, port, database_name, schema_name, etc.
Backfills existing rows as ORACLE_FUSION / BIP_SOAP.

Revision ID: 20260228_0013_unify_connections
Revises: 20260228_0012_seed_pack_data
Create Date: 2026-02-28
"""
from alembic import op
from sqlalchemy import text
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import JSONB

revision = "20260228_0013_unify_connections"
down_revision = "20260228_0012_seed_pack_data"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # -- Add universal connection columns --
    op.add_column(
        "dfminer_connections",
        sa.Column("connector_type", sa.String(50), nullable=False, server_default="ORACLE_FUSION",
                   comment="ORACLE_FUSION, ORACLE_DB, MSSQL, POSTGRESQL, MYSQL, DB2, ORACLE_EBS, SAP_ECC, SALESFORCE, etc."),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("adapter_type", sa.String(50), nullable=False, server_default="BIP_SOAP",
                   comment="BIP_SOAP, REST_API, JDBC, ODBC, SOQL, ODATA, RFC_BAPI"),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("hostname", sa.String(500), nullable=True,
                   comment="Server hostname (for non-Oracle Fusion connections)"),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("port", sa.Integer(), nullable=True),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("database_name", sa.String(200), nullable=True,
                   comment="Database or service name"),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("schema_name", sa.String(200), nullable=True,
                   comment="Default schema to use"),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("connection_string_encrypted", sa.String(1000), nullable=True,
                   comment="Full connection string override (Fernet encrypted)"),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("api_key_encrypted", sa.String(500), nullable=True,
                   comment="API key (Fernet encrypted)"),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("api_key_header", sa.String(100), nullable=False, server_default="X-API-Key",
                   comment="Header name for API key auth"),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("adapter_config", JSONB, nullable=True, server_default="{}",
                   comment="Adapter-specific config: driver, dialect, SSL, SAP client, etc."),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("batch_size", sa.Integer(), nullable=False, server_default="5000",
                   comment="Default batch size for data extraction"),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column(
            "erp_system_id",
            postgresql.UUID(as_uuid=False),
            nullable=True,
            comment="Link to Platform DB erp_systems table",
        ),
    )

    # Index on connector_type for filtering
    op.create_index("ix_dfminer_connections_connector_type", "dfminer_connections", ["connector_type"])
    op.create_index("ix_dfminer_connections_erp_system_id", "dfminer_connections", ["erp_system_id"])

    # -- Backfill existing rows: derive hostname from pod_url --
    conn = op.get_bind()
    conn.execute(text("""
        UPDATE dfminer_connections
        SET connector_type = 'ORACLE_FUSION',
            adapter_type = 'BIP_SOAP',
            hostname = REGEXP_REPLACE(pod_url, '^https?://', '')
        WHERE connector_type = 'ORACLE_FUSION'
    """))


def downgrade() -> None:
    op.drop_index("ix_dfminer_connections_erp_system_id", table_name="dfminer_connections")
    op.drop_index("ix_dfminer_connections_connector_type", table_name="dfminer_connections")
    op.drop_column("dfminer_connections", "erp_system_id")
    op.drop_column("dfminer_connections", "batch_size")
    op.drop_column("dfminer_connections", "adapter_config")
    op.drop_column("dfminer_connections", "api_key_header")
    op.drop_column("dfminer_connections", "api_key_encrypted")
    op.drop_column("dfminer_connections", "connection_string_encrypted")
    op.drop_column("dfminer_connections", "schema_name")
    op.drop_column("dfminer_connections", "database_name")
    op.drop_column("dfminer_connections", "port")
    op.drop_column("dfminer_connections", "hostname")
    op.drop_column("dfminer_connections", "adapter_type")
    op.drop_column("dfminer_connections", "connector_type")
