"""Phase 7 — Composite indexes for hot query patterns.

Revision ID: 20260311_0003_phase7_composite_indexes
Revises: 20260311_0002_phase6_role_profiles_sod_bulk_reviews
Create Date: 2026-03-11
"""
from alembic import op

revision = "20260311_0003_phase7_composite_indexes"
down_revision = "20260311_0002_phase6_role_profiles_sod_bulk_reviews"
branch_labels = None
depends_on = None


def upgrade():
    # Scan results: (scan_id, fusion_user_id) — aggregation in scan detail views
    op.create_index(
        "ix_dfsecure_scan_results_scan_user",
        "dfsecure_security_scan_results",
        ["scan_id", "fusion_user_id"],
    )

    # SoD violations: (scan_id, fusion_user_id) — violation lookup per scan
    op.create_index(
        "ix_dfsecure_sod_violations_scan_user",
        "dfsecure_sod_violations",
        ["scan_id", "fusion_user_id"],
    )

    # Approval requests: (connection_id, status) — filtered listing
    op.create_index(
        "ix_dfsecure_approvals_conn_status",
        "dfsecure_approval_requests",
        ["connection_id", "status"],
    )

    # Bulk operations: (connection_id, status) — filtered listing
    op.create_index(
        "ix_dfsecure_bulk_ops_conn_status",
        "dfsecure_bulk_operations",
        ["connection_id", "status"],
    )

    # Scans: (connection_id, status) — filtered listing
    op.create_index(
        "ix_dfsecure_scans_conn_status",
        "dfsecure_security_scans",
        ["connection_id", "status"],
    )

    # Audit log: (user_id, created_at) — user activity timeline
    op.create_index(
        "ix_dfsecure_audit_user_time",
        "dfsecure_audit_log",
        ["user_id", "created_at"],
    )

    # Role assignments: (connection_id, fusion_user_id) — user assignment lookup
    op.create_index(
        "ix_dfsecure_role_assign_conn_user",
        "dfsecure_role_assignments",
        ["connection_id", "fusion_user_id"],
    )

    # Data access: (connection_id, fusion_user_id) — user data access lookup
    op.create_index(
        "ix_dfsecure_data_access_conn_user",
        "dfsecure_data_access_assignments",
        ["connection_id", "fusion_user_id"],
    )

    # Bulk operation items: (bulk_operation_id, status) — progress tracking
    op.create_index(
        "ix_dfsecure_bulk_items_op_status",
        "dfsecure_bulk_operation_items",
        ["bulk_operation_id", "status"],
    )


def downgrade():
    op.drop_index("ix_dfsecure_bulk_items_op_status")
    op.drop_index("ix_dfsecure_data_access_conn_user")
    op.drop_index("ix_dfsecure_role_assign_conn_user")
    op.drop_index("ix_dfsecure_audit_user_time")
    op.drop_index("ix_dfsecure_scans_conn_status")
    op.drop_index("ix_dfsecure_bulk_ops_conn_status")
    op.drop_index("ix_dfsecure_approvals_conn_status")
    op.drop_index("ix_dfsecure_sod_violations_scan_user")
    op.drop_index("ix_dfsecure_scan_results_scan_user")
