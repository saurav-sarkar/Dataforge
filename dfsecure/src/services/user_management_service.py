"""
DFSecure — User Management Service
Create, update, suspend/reactivate Oracle Fusion users via REST API.
All operations routed through Railguard.
"""
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.fusion_user import DFSecureFusionUser
from src.services.railguard_service import RailguardService
from src.services.fusion_http_client import FusionHTTPClient

logger = logging.getLogger(__name__)


class UserManagementService:
    def __init__(self, db: Session):
        self.db = db

    def request_create_user(
        self,
        connection_id: str,
        username: str,
        person_number: str | None,
        requester_id: str,
        justification: str | None = None,
    ) -> dict:
        rg = RailguardService(self.db)
        result = rg.evaluate(
            connection_id=connection_id,
            operation_type="CREATE_USER",
            requester_id=requester_id,
            target_summary=f"Create Oracle Fusion user: {username}",
            operation_payload={"username": username, "person_number": person_number},
            oracle_rest_endpoint="/hcmRestApi/resources/11.13.18.05/userAccounts",
            oracle_rest_method="POST",
            justification=justification,
        )
        if result["action"] == "BLOCKED":
            return {"status": "BLOCKED", "message": "User creation is blocked by policy"}
        approval_request = result["approval_request"]
        return {
            "status": result["action"],
            "approval_request_id": approval_request.id if approval_request else None,
            "message": "Auto-approved" if result["action"] == "AUTO_APPROVE" else "Pending approval",
        }

    def request_update_user(
        self,
        connection_id: str,
        fusion_user_id: str,
        updates: dict,
        requester_id: str,
        justification: str | None = None,
    ) -> dict:
        user = self.db.query(DFSecureFusionUser).filter_by(id=fusion_user_id).first()
        if not user:
            return {"status": "ERROR", "message": "User not found"}

        rg = RailguardService(self.db)
        result = rg.evaluate(
            connection_id=connection_id,
            operation_type="UPDATE_USER",
            requester_id=requester_id,
            target_fusion_user_id=fusion_user_id,
            target_summary=f"Update user: {user.username}",
            operation_payload={"fusion_user_id": fusion_user_id, "updates": updates},
            oracle_rest_endpoint=f"/hcmRestApi/resources/11.13.18.05/userAccounts/{user.fusion_user_id}",
            oracle_rest_method="PATCH",
            justification=justification,
        )
        if result["action"] == "BLOCKED":
            return {"status": "BLOCKED", "message": "User update is blocked by policy"}
        approval_request = result["approval_request"]
        return {
            "status": result["action"],
            "approval_request_id": approval_request.id if approval_request else None,
        }

    def request_suspend_user(
        self,
        connection_id: str,
        fusion_user_id: str,
        requester_id: str,
        justification: str | None = None,
    ) -> dict:
        user = self.db.query(DFSecureFusionUser).filter_by(id=fusion_user_id).first()
        if not user:
            return {"status": "ERROR", "message": "User not found"}

        rg = RailguardService(self.db)
        result = rg.evaluate(
            connection_id=connection_id,
            operation_type="SUSPEND_USER",
            requester_id=requester_id,
            target_fusion_user_id=fusion_user_id,
            target_summary=f"Suspend user: {user.username}",
            operation_payload={"fusion_user_id": fusion_user_id, "action": "suspend"},
            oracle_rest_endpoint=f"/hcmRestApi/resources/11.13.18.05/userAccounts/{user.fusion_user_id}",
            oracle_rest_method="PATCH",
            justification=justification,
        )
        if result["action"] == "BLOCKED":
            return {"status": "BLOCKED", "message": "User suspension is blocked by policy"}
        approval_request = result["approval_request"]
        return {
            "status": result["action"],
            "approval_request_id": approval_request.id if approval_request else None,
        }

    # ── Execute (after approval) ───────────────────

    async def execute_create_user(self, client: FusionHTTPClient, payload: dict) -> dict:
        try:
            api_payload = {
                "Username": payload["username"],
            }
            if payload.get("person_number"):
                api_payload["PersonNumber"] = payload["person_number"]

            result = await client.post("/hcmRestApi/resources/11.13.18.05/userAccounts", json=api_payload)
            logger.info("User created: %s", payload["username"])
            return {"status": "CREATED", "oracle_response": result}
        except Exception as e:
            logger.exception("User creation failed: %s", e)
            return {"error": str(e)}

    async def execute_update_user(self, client: FusionHTTPClient, oracle_user_id: int, updates: dict) -> dict:
        try:
            result = await client.patch(
                f"/hcmRestApi/resources/11.13.18.05/userAccounts/{oracle_user_id}",
                json=updates,
            )
            logger.info("User updated: %s", oracle_user_id)
            return {"status": "UPDATED", "oracle_response": result}
        except Exception as e:
            logger.exception("User update failed: %s", e)
            return {"error": str(e)}

    async def execute_suspend_user(self, client: FusionHTTPClient, oracle_user_id: int) -> dict:
        try:
            result = await client.patch(
                f"/hcmRestApi/resources/11.13.18.05/userAccounts/{oracle_user_id}",
                json={"SuspendedFlag": "Y"},
            )
            logger.info("User suspended: %s", oracle_user_id)
            return {"status": "SUSPENDED", "oracle_response": result}
        except Exception as e:
            logger.exception("User suspension failed: %s", e)
            return {"error": str(e)}

    async def execute_reactivate_user(self, client: FusionHTTPClient, oracle_user_id: int) -> dict:
        try:
            result = await client.patch(
                f"/hcmRestApi/resources/11.13.18.05/userAccounts/{oracle_user_id}",
                json={"SuspendedFlag": "N"},
            )
            logger.info("User reactivated: %s", oracle_user_id)
            return {"status": "REACTIVATED", "oracle_response": result}
        except Exception as e:
            logger.exception("User reactivation failed: %s", e)
            return {"error": str(e)}
