"""
DFSecure — Role Assignment Service
Assign/remove Oracle Fusion roles via REST API.
All operations are routed through Railguard.
"""
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.role_assignment import DFSecureRoleAssignment
from src.models.entity_role_requirement import DFSecureEntityRoleRequirement
from src.services.railguard_service import RailguardService
from src.services.fusion_http_client import FusionHTTPClient

logger = logging.getLogger(__name__)


class RoleAssignmentService:
    def __init__(self, db: Session):
        self.db = db

    # ── Queries ────────────────────────────────────

    def get(self, assignment_id: str) -> DFSecureRoleAssignment | None:
        return self.db.query(DFSecureRoleAssignment).filter_by(id=assignment_id).first()

    def list_assignments(
        self,
        connection_id: str | None = None,
        fusion_user_id: str | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[DFSecureRoleAssignment], int]:
        q = self.db.query(DFSecureRoleAssignment)
        if connection_id:
            q = q.filter(DFSecureRoleAssignment.connection_id == connection_id)
        if fusion_user_id:
            q = q.filter(DFSecureRoleAssignment.fusion_user_id == fusion_user_id)
        if status:
            q = q.filter(DFSecureRoleAssignment.assignment_status == status)
        total = q.count()
        items = q.order_by(DFSecureRoleAssignment.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    # ── Railguard-Gated Operations ─────────────────

    def request_assign(
        self,
        connection_id: str,
        fusion_user_id: str,
        role_code: str,
        user_id: str,
        justification: str | None = None,
        expires_at: datetime | None = None,
        expiry_action: str | None = None,
    ) -> dict:
        """Request a role assignment. Goes through Railguard with SoD pre-check."""
        rg = RailguardService(self.db)
        result = rg.evaluate(
            connection_id=connection_id,
            operation_type="ASSIGN_ROLE",
            requester_id=user_id,
            target_fusion_user_id=fusion_user_id,
            target_summary=f"Assign role {role_code} to user",
            operation_payload={"fusion_user_id": fusion_user_id, "role_code": role_code},
            oracle_rest_endpoint="/hcmRestApi/resources/11.13.18.05/roleRequests",
            oracle_rest_method="POST",
            justification=justification,
        )

        approval_request = result["approval_request"]
        sod_conflicts = result.get("sod_conflicts")

        if result["action"] == "BLOCKED":
            return {
                "status": "BLOCKED",
                "message": "Operation is blocked by policy",
                "sod_conflicts": sod_conflicts,
            }

        # Create a pending assignment record with time-bound fields
        assignment = DFSecureRoleAssignment(
            connection_id=connection_id,
            fusion_user_id=fusion_user_id,
            role_code=role_code,
            assignment_status="PENDING_APPROVAL" if result["action"] == "PENDING_APPROVAL" else "APPROVED",
            assigned_by=user_id,
            expires_at=expires_at,
            expiry_action=expiry_action or ("REMOVE" if expires_at else None),
        )
        self.db.add(assignment)
        self.db.flush()

        return {
            "status": result["action"],
            "assignment_id": assignment.id,
            "approval_request_id": approval_request.id if approval_request else None,
            "message": "Auto-approved" if result["action"] == "AUTO_APPROVE" else "Pending approval",
            "sod_conflicts": sod_conflicts,
        }

    def request_remove(
        self,
        assignment_id: str,
        user_id: str,
        justification: str | None = None,
    ) -> dict:
        """Request role removal. Goes through Railguard."""
        assignment = self.get(assignment_id)
        if not assignment:
            return {"status": "ERROR", "message": "Assignment not found"}

        rg = RailguardService(self.db)
        result = rg.evaluate(
            connection_id=assignment.connection_id,
            operation_type="REMOVE_ROLE",
            requester_id=user_id,
            target_fusion_user_id=assignment.fusion_user_id,
            target_summary=f"Remove role {assignment.role_code}",
            operation_payload={"assignment_id": assignment.id, "role_code": assignment.role_code},
            oracle_rest_endpoint=f"/hcmRestApi/resources/11.13.18.05/roleRequests",
            oracle_rest_method="POST",
            justification=justification,
        )

        if result["action"] == "BLOCKED":
            return {"status": "BLOCKED", "message": "Operation is blocked by policy"}

        approval_request = result["approval_request"]
        return {
            "status": result["action"],
            "assignment_id": assignment.id,
            "approval_request_id": approval_request.id if approval_request else None,
        }

    def request_provision_for_entity(
        self,
        connection_id: str,
        fusion_user_id: str,
        entity_code: str,
        user_id: str,
        justification: str | None = None,
        expires_at: datetime | None = None,
        expiry_action: str | None = None,
    ) -> dict:
        """Request all roles needed for an entity. Creates one approval request per role via Railguard (BULK_ROLE_PROVISION)."""
        requirements = (
            self.db.query(DFSecureEntityRoleRequirement)
            .filter_by(entity_code=entity_code, is_active=True)
            .all()
        )

        if not requirements:
            return {"status": "ERROR", "message": f"No requirements found for entity {entity_code}"}

        role_codes = list({r.role_code for r in requirements})

        rg = RailguardService(self.db)
        result = rg.evaluate(
            connection_id=connection_id,
            operation_type="BULK_ROLE_PROVISION",
            requester_id=user_id,
            target_fusion_user_id=fusion_user_id,
            target_summary=f"Provision all {len(role_codes)} roles for entity {entity_code}",
            operation_payload={
                "fusion_user_id": fusion_user_id,
                "entity_code": entity_code,
                "role_codes": role_codes,
            },
            oracle_rest_endpoint="/hcmRestApi/resources/11.13.18.05/roleRequests",
            oracle_rest_method="POST",
            justification=justification,
        )

        if result["action"] == "BLOCKED":
            return {"status": "BLOCKED", "message": "Bulk provisioning is blocked by policy"}

        approval_request = result["approval_request"]

        # Create pending assignment records for each role (with time-bound)
        for rc in role_codes:
            a = DFSecureRoleAssignment(
                connection_id=connection_id,
                fusion_user_id=fusion_user_id,
                role_code=rc,
                assignment_status="PENDING_APPROVAL" if result["action"] == "PENDING_APPROVAL" else "APPROVED",
                assigned_by=user_id,
                expires_at=expires_at,
                expiry_action=expiry_action or ("REMOVE" if expires_at else None),
            )
            self.db.add(a)

        self.db.flush()

        return {
            "status": result["action"],
            "entity_code": entity_code,
            "fusion_user_id": fusion_user_id,
            "roles_requested": len(role_codes),
            "approval_request_id": approval_request.id if approval_request else None,
        }

    def copy_roles_from_user(
        self,
        connection_id: str,
        source_fusion_user_id: str,
        target_fusion_user_id: str,
        user_id: str,
        justification: str | None = None,
        expires_at: datetime | None = None,
        expiry_action: str | None = None,
    ) -> dict:
        """Copy all assigned roles from one user to another. Each role goes through Railguard."""
        # Get all ASSIGNED roles for the source user
        source_assignments = (
            self.db.query(DFSecureRoleAssignment)
            .filter_by(
                connection_id=connection_id,
                fusion_user_id=source_fusion_user_id,
                assignment_status="ASSIGNED",
            )
            .all()
        )

        if not source_assignments:
            return {"status": "ERROR", "message": "Source user has no assigned roles"}

        # Get existing roles for target user to avoid duplicates
        target_roles = {
            a.role_code
            for a in self.db.query(DFSecureRoleAssignment)
            .filter_by(
                connection_id=connection_id,
                fusion_user_id=target_fusion_user_id,
            )
            .filter(DFSecureRoleAssignment.assignment_status.in_(["ASSIGNED", "PENDING_APPROVAL", "APPROVED"]))
            .all()
        }

        results = []
        for sa in source_assignments:
            if sa.role_code in target_roles:
                results.append({"role_code": sa.role_code, "status": "SKIPPED", "message": "Already assigned"})
                continue

            result = self.request_assign(
                connection_id=connection_id,
                fusion_user_id=target_fusion_user_id,
                role_code=sa.role_code,
                user_id=user_id,
                justification=justification or f"Copied from user {source_fusion_user_id}",
                expires_at=expires_at,
                expiry_action=expiry_action,
            )
            results.append({"role_code": sa.role_code, **result})

        return {
            "source_user_id": source_fusion_user_id,
            "target_user_id": target_fusion_user_id,
            "roles_copied": len([r for r in results if r.get("status") != "SKIPPED"]),
            "results": results,
        }

    # ── Execute (after approval) ───────────────────

    async def execute_assign(self, client: FusionHTTPClient, assignment: DFSecureRoleAssignment) -> dict:
        """Execute role assignment against Oracle Fusion REST API."""
        try:
            # Find the user's Oracle ID
            from src.models.fusion_user import DFSecureFusionUser
            user = self.db.query(DFSecureFusionUser).filter_by(id=assignment.fusion_user_id).first()
            if not user:
                assignment.assignment_status = "FAILED"
                assignment.error_message = "Fusion user not found in DFSecure"
                return {"error": assignment.error_message}

            payload = {
                "UserName": user.username,
                "RoleCode": assignment.role_code,
                "RoleMappingType": "Default",
            }

            result = await client.post("/hcmRestApi/resources/11.13.18.05/roleRequests", json=payload)

            assignment.assignment_status = "ASSIGNED"
            assignment.assigned_at = datetime.now(timezone.utc)
            assignment.raw_api_response = result
            if isinstance(result, dict) and result.get("RoleRequestId"):
                assignment.oracle_assignment_id = result["RoleRequestId"]

            logger.info("Role assigned: %s → %s", assignment.role_code, user.username)
            return {"status": "ASSIGNED", "oracle_response": result}

        except Exception as e:
            assignment.assignment_status = "FAILED"
            assignment.error_message = str(e)
            logger.exception("Role assignment failed: %s", e)
            return {"error": str(e)}

    async def execute_remove(self, client: FusionHTTPClient, assignment: DFSecureRoleAssignment) -> dict:
        """Execute role removal against Oracle Fusion REST API."""
        try:
            from src.models.fusion_user import DFSecureFusionUser
            user = self.db.query(DFSecureFusionUser).filter_by(id=assignment.fusion_user_id).first()
            if not user:
                return {"error": "Fusion user not found"}

            payload = {
                "UserName": user.username,
                "RoleCode": assignment.role_code,
                "RoleMappingType": "Default",
                "RemoveFlag": "Y",
            }

            result = await client.post("/hcmRestApi/resources/11.13.18.05/roleRequests", json=payload)

            assignment.assignment_status = "REMOVED"
            assignment.removed_at = datetime.now(timezone.utc)
            assignment.raw_api_response = result

            logger.info("Role removed: %s from %s", assignment.role_code, user.username)
            return {"status": "REMOVED", "oracle_response": result}

        except Exception as e:
            assignment.assignment_status = "FAILED"
            assignment.error_message = str(e)
            logger.exception("Role removal failed: %s", e)
            return {"error": str(e)}
