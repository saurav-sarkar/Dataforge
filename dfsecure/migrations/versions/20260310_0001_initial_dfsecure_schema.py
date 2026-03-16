"""Initial DFSecure schema — all 13 tables.

Revision ID: 20260310_0001_initial_dfsecure_schema
Revises:
Create Date: 2026-03-10
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260310_0001_initial_dfsecure_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── connections ──────────────────────────────────────────
    op.create_table(
        "dfsecure_connections",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("dfminer_connection_id", sa.String(36), nullable=True, index=True),
        sa.Column("pod_url", sa.String(500), nullable=True),
        sa.Column("environment", sa.String(50), nullable=True),
        sa.Column("username", sa.String(200), nullable=True),
        sa.Column("password_encrypted", sa.String(500), nullable=True),
        sa.Column("auth_type", sa.String(50), nullable=False, server_default="BASIC"),
        sa.Column("oauth_client_id_encrypted", sa.String(500), nullable=True),
        sa.Column("oauth_client_secret_encrypted", sa.String(500), nullable=True),
        sa.Column("oauth_token_url", sa.String(500), nullable=True),
        sa.Column("proxy_url", sa.String(500), nullable=True),
        sa.Column("project_id", sa.String(36), nullable=True, index=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("last_tested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_test_status", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("created_by", sa.String(36), nullable=True, index=True),
        sa.Column("updated_by", sa.String(36), nullable=True, index=True),
    )

    # ── fusion_users ────────────────────────────────────────
    op.create_table(
        "dfsecure_fusion_users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("connection_id", sa.String(36), nullable=False, index=True),
        sa.Column("fusion_user_id", sa.BigInteger(), nullable=True),
        sa.Column("username", sa.String(200), nullable=False, index=True),
        sa.Column("display_name", sa.String(400), nullable=True),
        sa.Column("email", sa.String(400), nullable=True),
        sa.Column("person_number", sa.String(100), nullable=True),
        sa.Column("business_unit", sa.String(200), nullable=True),
        sa.Column("user_category", sa.String(50), nullable=True),
        sa.Column("account_status", sa.String(50), nullable=True),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("raw_api_response", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    # ── role_catalog ────────────────────────────────────────
    op.create_table(
        "dfsecure_role_catalog",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("role_code", sa.String(200), nullable=False, unique=True, index=True),
        sa.Column("role_name", sa.String(400), nullable=False),
        sa.Column("role_type", sa.String(50), nullable=True),
        sa.Column("module", sa.String(100), nullable=True, index=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_seeded", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("requires_data_access", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("oracle_role_id", sa.BigInteger(), nullable=True),
        sa.Column("raw_api_response", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    # ── entity_role_requirements ────────────────────────────
    op.create_table(
        "dfsecure_entity_role_requirements",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("entity_code", sa.String(100), nullable=False, index=True),
        sa.Column("entity_name", sa.String(200), nullable=False),
        sa.Column("module", sa.String(50), nullable=False, index=True),
        sa.Column("operation_type", sa.String(50), nullable=False),
        sa.Column("operation_name", sa.String(200), nullable=False),
        sa.Column("fbdi_template", sa.String(200), nullable=True),
        sa.Column("ess_job_definition", sa.String(300), nullable=True),
        sa.Column("rest_endpoint", sa.String(500), nullable=True),
        sa.Column("role_id", sa.String(36), nullable=True, index=True),
        sa.Column("role_code", sa.String(200), nullable=False),
        sa.Column("role_requirement", sa.String(20), nullable=False, server_default="REQUIRED"),
        sa.Column("data_access_needed", sa.String(50), nullable=False, server_default="NONE"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    # ── role_assignments ────────────────────────────────────
    op.create_table(
        "dfsecure_role_assignments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("connection_id", sa.String(36), nullable=False, index=True),
        sa.Column("fusion_user_id", sa.String(36), nullable=False, index=True),
        sa.Column("role_id", sa.String(36), nullable=True, index=True),
        sa.Column("role_code", sa.String(200), nullable=False),
        sa.Column("assignment_status", sa.String(50), nullable=False, server_default="PENDING"),
        sa.Column("assigned_by", sa.String(36), nullable=True),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("oracle_assignment_id", sa.BigInteger(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("raw_api_response", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    # ── data_access_assignments ─────────────────────────────
    op.create_table(
        "dfsecure_data_access_assignments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("connection_id", sa.String(36), nullable=False, index=True),
        sa.Column("fusion_user_id", sa.String(36), nullable=False, index=True),
        sa.Column("role_id", sa.String(36), nullable=True),
        sa.Column("security_context", sa.String(100), nullable=False),
        sa.Column("security_value", sa.String(200), nullable=False),
        sa.Column("security_value_id", sa.BigInteger(), nullable=True),
        sa.Column("assignment_status", sa.String(50), nullable=False, server_default="PENDING"),
        sa.Column("assigned_by", sa.String(36), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("raw_api_response", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    # ── security_scans ──────────────────────────────────────
    op.create_table(
        "dfsecure_security_scans",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("connection_id", sa.String(36), nullable=False, index=True),
        sa.Column("project_id", sa.String(36), nullable=True, index=True),
        sa.Column("scan_type", sa.String(50), nullable=False, server_default="FULL"),
        sa.Column("target_entity_codes", postgresql.ARRAY(sa.Text()), nullable=True),
        sa.Column("target_user_ids", postgresql.ARRAY(sa.Text()), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="PENDING"),
        sa.Column("total_users", sa.Integer(), nullable=True),
        sa.Column("users_compliant", sa.Integer(), nullable=True),
        sa.Column("users_non_compliant", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    # ── security_scan_results ───────────────────────────────
    op.create_table(
        "dfsecure_security_scan_results",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("scan_id", sa.String(36), nullable=False, index=True),
        sa.Column("fusion_user_id", sa.String(36), nullable=False, index=True),
        sa.Column("entity_code", sa.String(100), nullable=False),
        sa.Column("operation_type", sa.String(50), nullable=True),
        sa.Column("required_role_code", sa.String(200), nullable=False),
        sa.Column("has_role", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("has_data_access", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("data_access_details", postgresql.JSONB(), nullable=True),
        sa.Column("compliance_status", sa.String(50), nullable=False, server_default="MISSING_ROLE"),
        sa.Column("recommendation", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # ── ess_jobs ────────────────────────────────────────────
    op.create_table(
        "dfsecure_ess_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("connection_id", sa.String(36), nullable=False, index=True),
        sa.Column("job_type", sa.String(50), nullable=False),
        sa.Column("job_definition_name", sa.String(300), nullable=False),
        sa.Column("ess_request_id", sa.BigInteger(), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="SUBMITTED"),
        sa.Column("submitted_by", sa.String(36), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("result_message", sa.Text(), nullable=True),
        sa.Column("raw_api_response", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    # ── audit_log ───────────────────────────────────────────
    op.create_table(
        "dfsecure_audit_log",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), nullable=True, index=True),
        sa.Column("action", sa.String(100), nullable=False, index=True),
        sa.Column("resource_type", sa.String(100), nullable=True),
        sa.Column("resource_id", sa.String(36), nullable=True),
        sa.Column("connection_id", sa.String(36), nullable=True),
        sa.Column("detail", postgresql.JSONB(), nullable=True),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    # ── railguard_policies ──────────────────────────────────
    op.create_table(
        "dfsecure_railguard_policies",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("connection_id", sa.String(36), nullable=False, index=True),
        sa.Column("operation_type", sa.String(50), nullable=False),
        sa.Column("policy", sa.String(30), nullable=False, server_default="REQUIRE_APPROVAL"),
        sa.Column("approver_user_ids", postgresql.ARRAY(sa.String(36)), nullable=True),
        sa.Column("notify_on_auto_approve", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("max_auto_approve_count", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    # ── approval_requests ───────────────────────────────────
    op.create_table(
        "dfsecure_approval_requests",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("connection_id", sa.String(36), nullable=False, index=True),
        sa.Column("policy_id", sa.String(36), nullable=True),
        sa.Column("request_type", sa.String(50), nullable=False, index=True),
        sa.Column("risk_level", sa.String(10), nullable=False, server_default="MEDIUM"),
        sa.Column("status", sa.String(30), nullable=False, server_default="PENDING_APPROVAL", index=True),
        sa.Column("requester_id", sa.String(36), nullable=False, index=True),
        sa.Column("target_fusion_user_id", sa.String(36), nullable=True),
        sa.Column("target_summary", sa.String(500), nullable=True),
        sa.Column("operation_payload", postgresql.JSONB(), nullable=True),
        sa.Column("oracle_rest_endpoint", sa.String(500), nullable=True),
        sa.Column("oracle_rest_method", sa.String(10), nullable=True),
        sa.Column("justification", sa.Text(), nullable=True),
        sa.Column("approver_user_ids", postgresql.ARRAY(sa.String(36)), nullable=True),
        sa.Column("approved_by", sa.String(36), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("second_approver_id", sa.String(36), nullable=True),
        sa.Column("second_approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejected_by", sa.String(36), nullable=True),
        sa.Column("rejected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("execution_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("execution_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("execution_result", postgresql.JSONB(), nullable=True),
        sa.Column("execution_error", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    # ── approval_comments ───────────────────────────────────
    op.create_table(
        "dfsecure_approval_comments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("request_id", sa.String(36), nullable=False, index=True),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("action", sa.String(30), nullable=False, server_default="COMMENT"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("dfsecure_approval_comments")
    op.drop_table("dfsecure_approval_requests")
    op.drop_table("dfsecure_railguard_policies")
    op.drop_table("dfsecure_audit_log")
    op.drop_table("dfsecure_ess_jobs")
    op.drop_table("dfsecure_security_scan_results")
    op.drop_table("dfsecure_security_scans")
    op.drop_table("dfsecure_data_access_assignments")
    op.drop_table("dfsecure_role_assignments")
    op.drop_table("dfsecure_entity_role_requirements")
    op.drop_table("dfsecure_role_catalog")
    op.drop_table("dfsecure_fusion_users")
    op.drop_table("dfsecure_connections")
