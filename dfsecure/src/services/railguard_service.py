"""
DFSecure — Railguard Policy Engine
Intercepts high-risk Oracle Fusion operations, evaluates policies, and routes
through approval workflow or auto-approves based on configuration.
"""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.railguard_policy import DFSecureRailguardPolicy
from src.models.approval_request import DFSecureApprovalRequest
from src.services.sod_service import SoDService

logger = logging.getLogger(__name__)

# Default policies for each operation type
DEFAULT_POLICIES = [
    {"operation_type": "CREATE_USER", "policy": "REQUIRE_APPROVAL", "risk_level": "HIGH", "description": "Create a new user account in Oracle Fusion"},
    {"operation_type": "UPDATE_USER", "policy": "REQUIRE_APPROVAL", "risk_level": "MEDIUM", "description": "Update user attributes in Oracle Fusion"},
    {"operation_type": "SUSPEND_USER", "policy": "REQUIRE_APPROVAL", "risk_level": "HIGH", "description": "Suspend a user account in Oracle Fusion"},
    {"operation_type": "ASSIGN_ROLE", "policy": "REQUIRE_APPROVAL", "risk_level": "MEDIUM", "description": "Assign a job role to a user"},
    {"operation_type": "REMOVE_ROLE", "policy": "REQUIRE_APPROVAL", "risk_level": "MEDIUM", "description": "Remove a job role from a user"},
    {"operation_type": "ASSIGN_DATA_ACCESS", "policy": "REQUIRE_APPROVAL", "risk_level": "MEDIUM", "description": "Assign data access (BU/Ledger/Org) to a user"},
    {"operation_type": "REMOVE_DATA_ACCESS", "policy": "REQUIRE_APPROVAL", "risk_level": "MEDIUM", "description": "Remove data access from a user"},
    {"operation_type": "BULK_ROLE_PROVISION", "policy": "REQUIRE_APPROVAL", "risk_level": "HIGH", "description": "Bulk-assign all roles for an entity to a user"},
    {"operation_type": "SUBMIT_ESS_JOB", "policy": "AUTO_APPROVE", "risk_level": "LOW", "description": "Submit a security synchronization ESS job"},
]


class RailguardService:
    def __init__(self, db: Session):
        self.db = db

    # ── Policy CRUD ────────────────────────────────

    def get_policy(self, policy_id: str) -> DFSecureRailguardPolicy | None:
        return self.db.query(DFSecureRailguardPolicy).filter_by(id=policy_id).first()

    def list_policies(self, connection_id: str) -> list[DFSecureRailguardPolicy]:
        return (
            self.db.query(DFSecureRailguardPolicy)
            .filter_by(connection_id=connection_id)
            .order_by(DFSecureRailguardPolicy.operation_type)
            .all()
        )

    def create_policy(self, **kwargs) -> DFSecureRailguardPolicy:
        policy = DFSecureRailguardPolicy(**kwargs)
        self.db.add(policy)
        self.db.flush()
        return policy

    def update_policy(self, policy_id: str, **kwargs) -> DFSecureRailguardPolicy | None:
        policy = self.get_policy(policy_id)
        if not policy:
            return None
        for k, v in kwargs.items():
            if v is not None:
                setattr(policy, k, v)
        self.db.flush()
        return policy

    def get_defaults(self) -> list[dict]:
        return DEFAULT_POLICIES

    def seed_defaults(self, connection_id: str) -> list[DFSecureRailguardPolicy]:
        """Create default policies for a connection if none exist."""
        existing = self.list_policies(connection_id)
        existing_ops = {p.operation_type for p in existing}
        created = []
        for dp in DEFAULT_POLICIES:
            if dp["operation_type"] not in existing_ops:
                policy = DFSecureRailguardPolicy(
                    connection_id=connection_id,
                    operation_type=dp["operation_type"],
                    policy=dp["policy"],
                    is_active=True,
                )
                self.db.add(policy)
                created.append(policy)
        self.db.flush()
        return created

    # ── Policy Evaluation ──────────────────────────

    def evaluate(
        self,
        connection_id: str,
        operation_type: str,
        requester_id: str,
        target_fusion_user_id: str | None = None,
        target_summary: str | None = None,
        operation_payload: dict | None = None,
        oracle_rest_endpoint: str | None = None,
        oracle_rest_method: str | None = None,
        justification: str | None = None,
    ) -> dict:
        """
        Evaluate Railguard policy for an operation.

        Returns:
            {
                "action": "AUTO_APPROVE" | "PENDING_APPROVAL" | "BLOCKED",
                "policy": <policy obj or None>,
                "approval_request": <request obj or None>,
                "risk_level": str,
            }
        """
        # ── v2: Pre-Provisioning SoD Check ──────────────
        sod_conflicts = None
        if operation_type in ("ASSIGN_ROLE", "BULK_ROLE_PROVISION") and operation_payload:
            sod_svc = SoDService(self.db)
            target_user = target_fusion_user_id or operation_payload.get("fusion_user_id")
            role_codes = operation_payload.get("role_codes") or (
                [operation_payload["role_code"]] if operation_payload.get("role_code") else []
            )
            all_conflicts = []
            for rc in role_codes:
                conflicts = sod_svc.pre_check(
                    fusion_user_id=target_user,
                    role_code=rc,
                    connection_id=connection_id,
                )
                all_conflicts.extend(conflicts)
            if all_conflicts:
                sod_conflicts = all_conflicts

        # Find policy for this connection + operation
        policy = (
            self.db.query(DFSecureRailguardPolicy)
            .filter_by(connection_id=connection_id, operation_type=operation_type, is_active=True)
            .first()
        )

        # Default risk level from DEFAULT_POLICIES
        risk_level = "MEDIUM"
        for dp in DEFAULT_POLICIES:
            if dp["operation_type"] == operation_type:
                risk_level = dp["risk_level"]
                break

        policy_mode = policy.policy if policy else "REQUIRE_APPROVAL"

        # v2: SoD BLOCK enforcement
        sod_enforcement = policy.sod_enforcement_mode if policy else "WARN"
        if sod_conflicts and sod_enforcement == "BLOCK":
            logger.warning(
                "Railguard SoD BLOCK: %s on connection %s — %d conflict(s)",
                operation_type, connection_id, len(sod_conflicts),
            )
            return {
                "action": "BLOCKED",
                "policy": policy,
                "approval_request": None,
                "risk_level": risk_level,
                "sod_conflicts": sod_conflicts,
            }

        # BLOCKED → reject immediately
        if policy_mode == "BLOCKED":
            logger.info("Railguard BLOCKED: %s on connection %s", operation_type, connection_id)
            return {"action": "BLOCKED", "policy": policy, "approval_request": None, "risk_level": risk_level}

        # AUTO_APPROVE → check rate limit, then auto-approve
        if policy_mode == "AUTO_APPROVE":
            if policy and policy.max_auto_approve_count:
                hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
                count = (
                    self.db.query(func.count(DFSecureApprovalRequest.id))
                    .filter(
                        DFSecureApprovalRequest.connection_id == connection_id,
                        DFSecureApprovalRequest.request_type == operation_type,
                        DFSecureApprovalRequest.status == "AUTO_APPROVED",
                        DFSecureApprovalRequest.created_at >= hour_ago,
                    )
                    .scalar()
                )
                if count >= policy.max_auto_approve_count:
                    logger.warning("Auto-approve rate limit hit for %s: %d/%d", operation_type, count, policy.max_auto_approve_count)
                    # Fall through to create approval request
                    policy_mode = "REQUIRE_APPROVAL"

        if policy_mode == "AUTO_APPROVE":
            # Create auto-approved request for audit trail
            request = DFSecureApprovalRequest(
                connection_id=connection_id,
                policy_id=policy.id if policy else None,
                request_type=operation_type,
                risk_level=risk_level,
                status="AUTO_APPROVED",
                requester_id=requester_id,
                target_fusion_user_id=target_fusion_user_id,
                target_summary=target_summary,
                operation_payload=operation_payload,
                oracle_rest_endpoint=oracle_rest_endpoint,
                oracle_rest_method=oracle_rest_method,
                justification=justification,
                approved_by=requester_id,
                approved_at=datetime.now(timezone.utc),
                sod_conflicts=sod_conflicts,
            )
            self.db.add(request)
            self.db.flush()
            logger.info("Railguard AUTO_APPROVE: %s request=%s", operation_type, request.id)
            return {"action": "AUTO_APPROVE", "policy": policy, "approval_request": request, "risk_level": risk_level, "sod_conflicts": sod_conflicts}

        # REQUIRE_APPROVAL or REQUIRE_DUAL_APPROVAL → create pending request
        approver_ids = policy.approver_user_ids if policy else None
        expires_at = datetime.now(timezone.utc) + timedelta(hours=72)  # 3-day expiry

        # v2: Determine multi-stage routing
        from src.models.approval_stage import DFSecureApprovalStage
        stages = []
        if policy:
            stages = (
                self.db.query(DFSecureApprovalStage)
                .filter_by(policy_id=policy.id)
                .order_by(DFSecureApprovalStage.stage_order)
                .all()
            )
        total_stages = len(stages) if stages else 1
        # If stages exist, first stage approvers override policy-level approvers
        if stages:
            approver_ids = stages[0].approver_user_ids

        request = DFSecureApprovalRequest(
            connection_id=connection_id,
            policy_id=policy.id if policy else None,
            request_type=operation_type,
            risk_level=risk_level,
            status="PENDING_APPROVAL",
            requester_id=requester_id,
            target_fusion_user_id=target_fusion_user_id,
            target_summary=target_summary,
            operation_payload=operation_payload,
            oracle_rest_endpoint=oracle_rest_endpoint,
            oracle_rest_method=oracle_rest_method,
            justification=justification,
            approver_user_ids=approver_ids,
            expires_at=expires_at,
            sod_conflicts=sod_conflicts,
            current_stage=1,
            total_stages=total_stages,
        )
        self.db.add(request)
        self.db.flush()

        logger.info("Railguard %s: %s request=%s stages=%d", policy_mode, operation_type, request.id, total_stages)

        # Notify first-stage approvers (or policy-level approvers if no stages)
        try:
            from src.services.approval_service import ApprovalService
            if stages:
                ApprovalService(self.db)._notify_stage_approvers(request, 1)
            else:
                ApprovalService(self.db).notify_approval_pending(request)
        except Exception as e:
            logger.warning("Failed to notify approvers: %s", e)

        # v2: Create governance issue for the approval request
        try:
            from src.services.governance_bridge_service import GovernanceBridgeService
            from src.models.connection import DFSecureConnection
            conn = self.db.query(DFSecureConnection).filter_by(id=connection_id).first()
            if conn:
                gov_svc = GovernanceBridgeService(self.db)
                result_gov = gov_svc.create_approval_issue(conn, request)
                if result_gov:
                    request.governance_issue_id = result_gov[0]
                    request.governance_issue_number = result_gov[1]
                    self.db.flush()
        except Exception as e:
            logger.warning("Failed to create governance issue for approval: %s", e)

        return {"action": "PENDING_APPROVAL", "policy": policy, "approval_request": request, "risk_level": risk_level, "sod_conflicts": sod_conflicts}
