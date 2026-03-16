"""Phase 6 — Role Profiles, SoD Rules, Bulk Operations, Access Reviews.

Revision ID: 20260311_0002_phase6_role_profiles_sod_bulk_reviews
Revises: 20260310_0001_initial_dfsecure_schema
Create Date: 2026-03-11
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260311_0002_phase6_role_profiles_sod_bulk_reviews"
down_revision = "20260310_0001_initial_dfsecure_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── Role Profiles ────────────────────────────────────────
    op.create_table(
        "dfsecure_role_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("name", sa.String(200), nullable=False, unique=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("module", sa.String(50), nullable=False),
        sa.Column("is_seeded", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_by", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dfsecure_role_profiles_name", "dfsecure_role_profiles", ["name"])
    op.create_index("ix_dfsecure_role_profiles_module", "dfsecure_role_profiles", ["module"])
    op.create_index("ix_dfsecure_role_profiles_created_at", "dfsecure_role_profiles", ["created_at"])

    op.create_table(
        "dfsecure_role_profile_items",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("profile_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("dfsecure_role_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role_code", sa.String(200), nullable=False),
        sa.Column("role_id", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("is_required", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("display_order", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dfsecure_role_profile_items_profile_id", "dfsecure_role_profile_items", ["profile_id"])

    op.create_table(
        "dfsecure_role_profile_data_access",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("profile_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("dfsecure_role_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("security_context", sa.String(100), nullable=False),
        sa.Column("description", sa.String(200), nullable=True),
        sa.Column("is_required", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("display_order", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dfsecure_role_profile_data_access_profile_id", "dfsecure_role_profile_data_access", ["profile_id"])

    # ── SoD Rules & Violations ───────────────────────────────
    op.create_table(
        "dfsecure_sod_rules",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("role_code_a", sa.String(200), nullable=False),
        sa.Column("role_code_b", sa.String(200), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False, server_default="HIGH"),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("is_seeded", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("role_code_a", "role_code_b", name="uq_sod_rule_pair"),
    )
    op.create_index("ix_dfsecure_sod_rules_role_code_a", "dfsecure_sod_rules", ["role_code_a"])
    op.create_index("ix_dfsecure_sod_rules_role_code_b", "dfsecure_sod_rules", ["role_code_b"])
    op.create_index("ix_dfsecure_sod_rules_category", "dfsecure_sod_rules", ["category"])

    op.create_table(
        "dfsecure_sod_violations",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("scan_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("fusion_user_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("sod_rule_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("role_code_a", sa.String(200), nullable=False),
        sa.Column("role_code_b", sa.String(200), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, server_default="OPEN"),
        sa.Column("acknowledged_by", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("mitigation_notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dfsecure_sod_violations_scan_id", "dfsecure_sod_violations", ["scan_id"])
    op.create_index("ix_dfsecure_sod_violations_fusion_user_id", "dfsecure_sod_violations", ["fusion_user_id"])
    op.create_index("ix_dfsecure_sod_violations_sod_rule_id", "dfsecure_sod_violations", ["sod_rule_id"])

    # ── Bulk Operations ──────────────────────────────────────
    op.create_table(
        "dfsecure_bulk_operations",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("connection_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("operation_type", sa.String(50), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, server_default="PENDING"),
        sa.Column("total_items", sa.Integer, nullable=False, server_default="0"),
        sa.Column("items_processed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("items_succeeded", sa.Integer, nullable=False, server_default="0"),
        sa.Column("items_failed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("source_file_name", sa.String(500), nullable=True),
        sa.Column("source_file_path", sa.String(500), nullable=True),
        sa.Column("result_summary", postgresql.JSONB, nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dfsecure_bulk_operations_connection_id", "dfsecure_bulk_operations", ["connection_id"])
    op.create_index("ix_dfsecure_bulk_operations_status", "dfsecure_bulk_operations", ["status"])
    op.create_index("ix_dfsecure_bulk_operations_created_by", "dfsecure_bulk_operations", ["created_by"])
    op.create_index("ix_dfsecure_bulk_operations_created_at", "dfsecure_bulk_operations", ["created_at"])

    op.create_table(
        "dfsecure_bulk_operation_items",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("bulk_operation_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("fusion_user_id", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("username", sa.String(200), nullable=False),
        sa.Column("role_code", sa.String(200), nullable=False),
        sa.Column("action", sa.String(50), nullable=False, server_default="ASSIGN"),
        sa.Column("status", sa.String(50), nullable=False, server_default="PENDING"),
        sa.Column("approval_request_id", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dfsecure_bulk_operation_items_bulk_op_id", "dfsecure_bulk_operation_items", ["bulk_operation_id"])
    op.create_index("ix_dfsecure_bulk_operation_items_status", "dfsecure_bulk_operation_items", ["status"])
    op.create_index("ix_dfsecure_bulk_operation_items_fusion_user_id", "dfsecure_bulk_operation_items", ["fusion_user_id"])

    # ── Access Reviews ───────────────────────────────────────
    op.create_table(
        "dfsecure_access_reviews",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("connection_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, server_default="DRAFT"),
        sa.Column("review_type", sa.String(50), nullable=False, server_default="FULL"),
        sa.Column("target_modules", postgresql.ARRAY(sa.String), nullable=True),
        sa.Column("target_user_ids", postgresql.ARRAY(postgresql.UUID(as_uuid=False)), nullable=True),
        sa.Column("due_date", sa.Date, nullable=True),
        sa.Column("export_file_path", sa.String(500), nullable=True),
        sa.Column("import_file_path", sa.String(500), nullable=True),
        sa.Column("total_items", sa.Integer, nullable=False, server_default="0"),
        sa.Column("items_certified", sa.Integer, nullable=False, server_default="0"),
        sa.Column("items_revoked", sa.Integer, nullable=False, server_default="0"),
        sa.Column("items_pending", sa.Integer, nullable=False, server_default="0"),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dfsecure_access_reviews_connection_id", "dfsecure_access_reviews", ["connection_id"])
    op.create_index("ix_dfsecure_access_reviews_status", "dfsecure_access_reviews", ["status"])
    op.create_index("ix_dfsecure_access_reviews_created_at", "dfsecure_access_reviews", ["created_at"])


def downgrade() -> None:
    op.drop_table("dfsecure_access_reviews")
    op.drop_table("dfsecure_bulk_operation_items")
    op.drop_table("dfsecure_bulk_operations")
    op.drop_table("dfsecure_sod_violations")
    op.drop_table("dfsecure_sod_rules")
    op.drop_table("dfsecure_role_profile_data_access")
    op.drop_table("dfsecure_role_profile_items")
    op.drop_table("dfsecure_role_profiles")
