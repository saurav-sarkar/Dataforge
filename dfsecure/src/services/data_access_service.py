"""
DFSecure — Data Access Service
Assign/remove data security roles (BU, Ledger, Org) via Oracle Fusion REST.
All operations routed through Railguard.
"""
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.data_access_assignment import DFSecureDataAccessAssignment
from src.services.railguard_service import RailguardService
from src.services.fusion_http_client import FusionHTTPClient

logger = logging.getLogger(__name__)


class DataAccessService:
    def __init__(self, db: Session):
        self.db = db

    # ── Queries ────────────────────────────────────

    def get(self, assignment_id: str) -> DFSecureDataAccessAssignment | None:
        return self.db.query(DFSecureDataAccessAssignment).filter_by(id=assignment_id).first()

    def list_assignments(
        self,
        connection_id: str | None = None,
        fusion_user_id: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[DFSecureDataAccessAssignment], int]:
        q = self.db.query(DFSecureDataAccessAssignment)
        if connection_id:
            q = q.filter(DFSecureDataAccessAssignment.connection_id == connection_id)
        if fusion_user_id:
            q = q.filter(DFSecureDataAccessAssignment.fusion_user_id == fusion_user_id)
        total = q.count()
        items = q.order_by(DFSecureDataAccessAssignment.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    # ── Railguard-Gated Operations ─────────────────

    def request_assign(
        self,
        connection_id: str,
        fusion_user_id: str,
        security_context: str,
        security_value: str,
        user_id: str,
        role_id: str | None = None,
        security_value_id: int | None = None,
        justification: str | None = None,
    ) -> dict:
        rg = RailguardService(self.db)
        result = rg.evaluate(
            connection_id=connection_id,
            operation_type="ASSIGN_DATA_ACCESS",
            requester_id=user_id,
            target_fusion_user_id=fusion_user_id,
            target_summary=f"Assign data access: {security_context}={security_value}",
            operation_payload={
                "fusion_user_id": fusion_user_id,
                "security_context": security_context,
                "security_value": security_value,
                "security_value_id": security_value_id,
            },
            oracle_rest_endpoint="/hcmRestApi/resources/11.13.18.05/dataRoleAssignments",
            oracle_rest_method="POST",
            justification=justification,
        )

        if result["action"] == "BLOCKED":
            return {"status": "BLOCKED", "message": "Operation blocked by policy"}

        assignment = DFSecureDataAccessAssignment(
            connection_id=connection_id,
            fusion_user_id=fusion_user_id,
            role_id=role_id,
            security_context=security_context,
            security_value=security_value,
            security_value_id=security_value_id,
            assignment_status="PENDING_APPROVAL" if result["action"] == "PENDING_APPROVAL" else "APPROVED",
            assigned_by=user_id,
        )
        self.db.add(assignment)
        self.db.flush()

        approval_request = result["approval_request"]
        return {
            "status": result["action"],
            "assignment_id": assignment.id,
            "approval_request_id": approval_request.id if approval_request else None,
        }

    def request_remove(
        self,
        assignment_id: str,
        user_id: str,
        justification: str | None = None,
    ) -> dict:
        assignment = self.get(assignment_id)
        if not assignment:
            return {"status": "ERROR", "message": "Assignment not found"}

        rg = RailguardService(self.db)
        result = rg.evaluate(
            connection_id=assignment.connection_id,
            operation_type="REMOVE_DATA_ACCESS",
            requester_id=user_id,
            target_fusion_user_id=assignment.fusion_user_id,
            target_summary=f"Remove data access: {assignment.security_context}={assignment.security_value}",
            operation_payload={"assignment_id": assignment.id},
            oracle_rest_endpoint="/hcmRestApi/resources/11.13.18.05/dataRoleAssignments",
            oracle_rest_method="DELETE",
            justification=justification,
        )

        if result["action"] == "BLOCKED":
            return {"status": "BLOCKED", "message": "Operation blocked by policy"}

        approval_request = result["approval_request"]
        return {
            "status": result["action"],
            "assignment_id": assignment.id,
            "approval_request_id": approval_request.id if approval_request else None,
        }

    # ── Fetch Security Contexts ────────────────────

    async def fetch_business_units(self, client: FusionHTTPClient) -> list[dict]:
        items = await client.get_all_pages("/fscmRestApi/resources/11.13.18.05/businessUnits", limit=500)
        return [{"id": i.get("BusinessUnitId"), "name": i.get("BusinessUnitName"), "code": i.get("BusinessUnit")} for i in items]

    async def fetch_ledgers(self, client: FusionHTTPClient) -> list[dict]:
        items = await client.get_all_pages("/fscmRestApi/resources/11.13.18.05/ledgers", limit=500)
        return [{"id": i.get("LedgerId"), "name": i.get("Name"), "short_name": i.get("ShortName")} for i in items]

    async def fetch_inventory_orgs(self, client: FusionHTTPClient) -> list[dict]:
        items = await client.get_all_pages("/fscmRestApi/resources/11.13.18.05/inventoryOrganizations", limit=500)
        return [{"id": i.get("OrganizationId"), "name": i.get("OrganizationName"), "code": i.get("OrganizationCode")} for i in items]

    async def fetch_contexts(self, client: FusionHTTPClient, context_type: str) -> list[dict]:
        if context_type == "BUSINESS_UNIT":
            return await self.fetch_business_units(client)
        elif context_type == "LEDGER":
            return await self.fetch_ledgers(client)
        elif context_type == "INVENTORY_ORG":
            return await self.fetch_inventory_orgs(client)
        return []

    # ── Execute (after approval) ───────────────────

    async def execute_assign(self, client: FusionHTTPClient, assignment: DFSecureDataAccessAssignment) -> dict:
        try:
            from src.models.fusion_user import DFSecureFusionUser
            user = self.db.query(DFSecureFusionUser).filter_by(id=assignment.fusion_user_id).first()
            if not user:
                assignment.assignment_status = "FAILED"
                assignment.error_message = "Fusion user not found"
                return {"error": assignment.error_message}

            payload = {
                "UserName": user.username,
                "SecurityContext": assignment.security_context,
                "SecurityContextValue": assignment.security_value,
            }
            if assignment.security_value_id:
                payload["SecurityContextValueId"] = assignment.security_value_id

            result = await client.post("/hcmRestApi/resources/11.13.18.05/dataRoleAssignments", json=payload)

            assignment.assignment_status = "ASSIGNED"
            assignment.raw_api_response = result
            logger.info("Data access assigned: %s=%s for %s", assignment.security_context, assignment.security_value, user.username)
            return {"status": "ASSIGNED", "oracle_response": result}

        except Exception as e:
            assignment.assignment_status = "FAILED"
            assignment.error_message = str(e)
            logger.exception("Data access assignment failed: %s", e)
            return {"error": str(e)}
