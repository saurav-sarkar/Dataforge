"""DFMiner — PGP key management table

Revision ID: 20260228_0010_pgp_key_management
Revises: 20260228_0009_git_integration
Create Date: 2026-02-28
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "20260228_0010_pgp_key_management"
down_revision = "20260228_0009_git_integration"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dfminer_pgp_keys",
        sa.Column("id", UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("user_id", UUID(as_uuid=False), nullable=False),
        sa.Column("key_label", sa.String(200), nullable=False),
        sa.Column("fingerprint", sa.String(50), nullable=False),
        sa.Column("key_id", sa.String(20), nullable=False),
        sa.Column("algorithm", sa.String(20), nullable=False, server_default="RSA"),
        sa.Column("key_size", sa.Integer(), nullable=False, server_default=sa.text("4096")),
        sa.Column("public_key_armor", sa.Text(), nullable=False),
        sa.Column("uid_name", sa.String(200), nullable=True),
        sa.Column("uid_email", sa.String(200), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dfminer_pgp_keys_user_id", "dfminer_pgp_keys", ["user_id"])
    op.create_index("ix_dfminer_pgp_keys_fingerprint", "dfminer_pgp_keys", ["fingerprint"], unique=True)
    op.create_index("ix_dfminer_pgp_keys_key_id", "dfminer_pgp_keys", ["key_id"])
    op.create_index("ix_dfminer_pgp_keys_created_at", "dfminer_pgp_keys", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_dfminer_pgp_keys_created_at", table_name="dfminer_pgp_keys")
    op.drop_index("ix_dfminer_pgp_keys_key_id", table_name="dfminer_pgp_keys")
    op.drop_index("ix_dfminer_pgp_keys_fingerprint", table_name="dfminer_pgp_keys")
    op.drop_index("ix_dfminer_pgp_keys_user_id", table_name="dfminer_pgp_keys")
    op.drop_table("dfminer_pgp_keys")
