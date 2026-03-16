"""DFMiner -- File import tracking table

Stores uploaded files (csv, xlsx, xls) parsed into result_data JSONB
for export to reference tables or source tables.

Revision ID: 20260303_0014_file_import
Revises: 20260228_0013_unify_connections
Create Date: 2026-03-03
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "20260303_0014_file_import"
down_revision = "20260228_0013_unify_connections"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dfminer_file_imports",
        sa.Column("id", UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("original_filename", sa.String(500), nullable=False),
        sa.Column("file_format", sa.String(20), nullable=False),
        sa.Column("file_size_bytes", sa.Integer, nullable=False, server_default="0"),
        sa.Column("status", sa.String(20), nullable=False, server_default="parsed"),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("result_data", JSONB, nullable=True),
        sa.Column("row_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("column_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("sheet_name", sa.String(200), nullable=True),
        sa.Column("minio_object_key", sa.String(500), nullable=True),
        sa.Column("uploaded_by", UUID(as_uuid=False), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        # Mixins
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", UUID(as_uuid=False), nullable=True),
        sa.Column("updated_by", UUID(as_uuid=False), nullable=True),
    )

    op.create_index("ix_dfminer_file_imports_uploaded_by", "dfminer_file_imports", ["uploaded_by"])
    op.create_index("ix_dfminer_file_imports_status", "dfminer_file_imports", ["status"])
    op.create_index("ix_dfminer_file_imports_created_at", "dfminer_file_imports", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_dfminer_file_imports_created_at", table_name="dfminer_file_imports")
    op.drop_index("ix_dfminer_file_imports_status", table_name="dfminer_file_imports")
    op.drop_index("ix_dfminer_file_imports_uploaded_by", table_name="dfminer_file_imports")
    op.drop_table("dfminer_file_imports")
