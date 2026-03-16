"""DFMiner -- Multi-source support: source connectors, extraction jobs, seed pack mappings

Revision ID: 20260228_0011_source_connector_tables
Revises: 20260228_0010_pgp_key_management
Create Date: 2026-02-28
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "20260228_0011_source_connector_tables"
down_revision = "20260228_0010_pgp_key_management"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── dfminer_source_connectors ─────────────────────────────────────
    op.create_table(
        "dfminer_source_connectors",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        # Identity
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        # Connector & Adapter
        sa.Column("connector_type", sa.String(50), nullable=False),
        sa.Column("adapter_type", sa.String(50), nullable=False),
        # Connection Details
        sa.Column("hostname", sa.String(500), nullable=False),
        sa.Column("port", sa.Integer, nullable=True),
        sa.Column("database_name", sa.String(200), nullable=True),
        sa.Column("schema_name", sa.String(200), nullable=True),
        # Auth
        sa.Column("auth_type", sa.String(50), nullable=False, server_default="BASIC"),
        sa.Column("username", sa.String(200), nullable=True),
        sa.Column("password_encrypted", sa.String(500), nullable=True),
        # OAuth2
        sa.Column("oauth_client_id_encrypted", sa.String(500), nullable=True),
        sa.Column("oauth_client_secret_encrypted", sa.String(500), nullable=True),
        sa.Column("oauth_token_url", sa.String(500), nullable=True),
        sa.Column("oauth_scope", sa.String(200), nullable=True),
        # API Key
        sa.Column("api_key_encrypted", sa.String(500), nullable=True),
        sa.Column("api_key_header", sa.String(100), nullable=True, server_default="X-API-Key"),
        # Connection String
        sa.Column("connection_string_encrypted", sa.String(1000), nullable=True),
        # Adapter Config
        sa.Column("adapter_config", JSONB, nullable=True),
        # Proxy
        sa.Column("proxy_url", sa.String(500), nullable=True),
        sa.Column("proxy_username_encrypted", sa.String(500), nullable=True),
        sa.Column("proxy_password_encrypted", sa.String(500), nullable=True),
        sa.Column("proxy_no_verify_ssl", sa.Boolean, nullable=False, server_default="false"),
        # Query Defaults
        sa.Column("query_timeout_seconds", sa.Integer, nullable=False, server_default="300"),
        sa.Column("max_rows", sa.Integer, nullable=False, server_default="100000"),
        sa.Column("batch_size", sa.Integer, nullable=False, server_default="5000"),
        # DASM Linking
        sa.Column("project_id", UUID(as_uuid=False), nullable=True),
        sa.Column("erp_system_id", UUID(as_uuid=False), nullable=True),
        # Environment
        sa.Column("environment", sa.String(50), nullable=False, server_default="DEV"),
        # Status
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("last_tested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_test_status", sa.String(50), nullable=True),
        sa.Column("last_test_message", sa.Text, nullable=True),
        # MFA
        sa.Column("mfa_enabled", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("mfa_secret_encrypted", sa.String(500), nullable=True),
        # Audit
        sa.Column("created_by", UUID(as_uuid=False), nullable=True),
        sa.Column("updated_by", UUID(as_uuid=False), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dfm_src_conn_type", "dfminer_source_connectors", ["connector_type"])
    op.create_index("ix_dfm_src_conn_project", "dfminer_source_connectors", ["project_id"])
    op.create_index("ix_dfm_src_conn_erp", "dfminer_source_connectors", ["erp_system_id"])
    op.create_index("ix_dfm_src_conn_created_by", "dfminer_source_connectors", ["created_by"])
    op.create_index("ix_dfm_src_conn_created_at", "dfminer_source_connectors", ["created_at"])

    # ── dfminer_extraction_jobs ───────────────────────────────────────
    op.create_table(
        "dfminer_extraction_jobs",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        # Source
        sa.Column("connector_id", UUID(as_uuid=False), nullable=False),
        # DASM Linking
        sa.Column("project_id", UUID(as_uuid=False), nullable=False),
        sa.Column("entity_type_id", UUID(as_uuid=False), nullable=True),
        sa.Column("entity_code", sa.String(100), nullable=True),
        # Extraction Config
        sa.Column("extraction_type", sa.String(50), nullable=False, server_default="query"),
        sa.Column("source_object", sa.String(500), nullable=True),
        sa.Column("extraction_query", sa.Text, nullable=True),
        sa.Column("extraction_filters", JSONB, nullable=True),
        sa.Column("seed_pack_mapping_id", UUID(as_uuid=False), nullable=True),
        # Status
        sa.Column("status", sa.String(50), nullable=False, server_default="pending"),
        # Result
        sa.Column("target_table_name", sa.String(200), nullable=True),
        sa.Column("source_table_def_id", UUID(as_uuid=False), nullable=True),
        sa.Column("row_count", sa.Integer, nullable=True),
        sa.Column("column_count", sa.Integer, nullable=True),
        sa.Column("duration_ms", sa.Integer, nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        # Progress
        sa.Column("progress_pct", sa.Integer, nullable=True, server_default="0"),
        sa.Column("progress_detail", sa.String(500), nullable=True),
        # Celery
        sa.Column("celery_task_id", sa.String(255), nullable=True),
        sa.Column("is_background", sa.Boolean, nullable=False, server_default="true"),
        # Audit
        sa.Column("created_by", UUID(as_uuid=False), nullable=True),
        sa.Column("updated_by", UUID(as_uuid=False), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dfm_ext_job_connector", "dfminer_extraction_jobs", ["connector_id"])
    op.create_index("ix_dfm_ext_job_project", "dfminer_extraction_jobs", ["project_id"])
    op.create_index("ix_dfm_ext_job_status", "dfminer_extraction_jobs", ["status"])
    op.create_index("ix_dfm_ext_job_created_at", "dfminer_extraction_jobs", ["created_at"])

    # ── dfminer_seed_pack_mappings ────────────────────────────────────
    op.create_table(
        "dfminer_seed_pack_mappings",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        # Source System
        sa.Column("connector_type", sa.String(50), nullable=False),
        sa.Column("erp_system_id", UUID(as_uuid=False), nullable=True),
        # Source Object
        sa.Column("source_object_name", sa.String(500), nullable=False),
        sa.Column("source_object_type", sa.String(50), nullable=False, server_default="TABLE"),
        sa.Column("source_module", sa.String(100), nullable=True),
        # Entity Mapping
        sa.Column("entity_type_id", UUID(as_uuid=False), nullable=True),
        sa.Column("entity_code", sa.String(100), nullable=False),
        # Extraction Defaults
        sa.Column("default_query", sa.Text, nullable=True),
        sa.Column("default_columns", JSONB, nullable=True),
        sa.Column("column_mappings", JSONB, nullable=True),
        sa.Column("default_filters", JSONB, nullable=True),
        # Metadata
        sa.Column("expected_row_range", sa.String(50), nullable=True),
        sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("domain", sa.String(100), nullable=True),
        sa.Column("priority", sa.Integer, nullable=False, server_default="100"),
        # Flags
        sa.Column("is_system", sa.Boolean, nullable=False, server_default="true"),
        # Audit
        sa.Column("created_by", UUID(as_uuid=False), nullable=True),
        sa.Column("updated_by", UUID(as_uuid=False), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dfm_seed_pack_type", "dfminer_seed_pack_mappings", ["connector_type"])
    op.create_index("ix_dfm_seed_pack_entity", "dfminer_seed_pack_mappings", ["entity_code"])
    op.create_index("ix_dfm_seed_pack_erp", "dfminer_seed_pack_mappings", ["erp_system_id"])


def downgrade() -> None:
    op.drop_table("dfminer_seed_pack_mappings")
    op.drop_table("dfminer_extraction_jobs")
    op.drop_table("dfminer_source_connectors")
