"""
DFSecure — ESS Job Service
Submit and monitor Oracle Fusion ESS (Enterprise Scheduling Service) jobs
for security synchronization.
"""
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.ess_job import DFSecureESSJob
from src.services.railguard_service import RailguardService
from src.services.fusion_http_client import FusionHTTPClient

logger = logging.getLogger(__name__)

# ESS Job templates
ESS_JOB_TEMPLATES = [
    {
        "job_type": "IMPORT_USER_ROLE_SECURITY",
        "job_definition_name": "/oracle/apps/ess/hcm/users/oimInteg/ImportUserAndRoleApplicationSecurityData",
        "description": "Import user and role security data from external sources",
        "category": "Security Sync",
    },
    {
        "job_type": "SYNC_ROLES",
        "job_definition_name": "/oracle/apps/ess/hcm/users/oimInteg/RunUserAndRolesSynchronization",
        "description": "Synchronize roles after changes — required after role assignments",
        "category": "Security Sync",
    },
    {
        "job_type": "SEND_LDAP",
        "job_definition_name": "/oracle/apps/ess/hcm/users/oimInteg/SendPendingLDAPRequests",
        "description": "Process pending user provisioning LDAP requests",
        "category": "User Provisioning",
    },
    {
        "job_type": "RETRIEVE_LDAP",
        "job_definition_name": "/oracle/apps/ess/hcm/users/oimInteg/RetrieveLatestLDAPChanges",
        "description": "Retrieve latest LDAP changes from Oracle Identity Manager",
        "category": "User Provisioning",
    },
    {
        "job_type": "IMPORT_ROLES",
        "job_definition_name": "/oracle/apps/ess/hcm/users/oimInteg/ImportRoles",
        "description": "Import role definitions — required before role sync",
        "category": "Security Sync",
    },
    {
        "job_type": "AUTOPROVISION",
        "job_definition_name": "/oracle/apps/ess/hcm/users/oimInteg/AutoProvisionRolesToUsers",
        "description": "Bulk auto-provisioning of roles to users based on rules",
        "category": "Bulk Operations",
    },
    {
        "job_type": "SECURITY_DIAGNOSTICS",
        "job_definition_name": "/oracle/apps/ess/hcm/users/oimInteg/RunDiagnosticsForSecurityData",
        "description": "Run security diagnostics to check for configuration issues",
        "category": "Diagnostics",
    },
]


class ESSJobService:
    def __init__(self, db: Session):
        self.db = db

    # ── Queries ────────────────────────────────────

    def get(self, job_id: str) -> DFSecureESSJob | None:
        return self.db.query(DFSecureESSJob).filter_by(id=job_id).first()

    def list_jobs(
        self,
        connection_id: str | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[DFSecureESSJob], int]:
        q = self.db.query(DFSecureESSJob)
        if connection_id:
            q = q.filter(DFSecureESSJob.connection_id == connection_id)
        if status:
            q = q.filter(DFSecureESSJob.status == status)
        total = q.count()
        items = q.order_by(DFSecureESSJob.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def get_templates(self) -> list[dict]:
        return ESS_JOB_TEMPLATES

    # ── Submit (Railguard-gated) ───────────────────

    def request_submit(
        self,
        connection_id: str,
        job_type: str,
        user_id: str,
        parameters: dict | None = None,
    ) -> dict:
        template = next((t for t in ESS_JOB_TEMPLATES if t["job_type"] == job_type), None)
        if not template:
            return {"status": "ERROR", "message": f"Unknown job type: {job_type}"}

        rg = RailguardService(self.db)
        result = rg.evaluate(
            connection_id=connection_id,
            operation_type="SUBMIT_ESS_JOB",
            requester_id=user_id,
            target_summary=f"Submit ESS job: {template['description']}",
            operation_payload={"job_type": job_type, "parameters": parameters},
            oracle_rest_endpoint="/fscmRestApi/resources/11.13.18.05/erpintegrations",
            oracle_rest_method="POST",
        )

        if result["action"] == "BLOCKED":
            return {"status": "BLOCKED", "message": "ESS job submission blocked by policy"}

        job = DFSecureESSJob(
            connection_id=connection_id,
            job_type=job_type,
            job_definition_name=template["job_definition_name"],
            status="PENDING_APPROVAL" if result["action"] == "PENDING_APPROVAL" else "READY",
            submitted_by=user_id,
        )
        self.db.add(job)
        self.db.flush()

        approval_request = result["approval_request"]
        return {
            "status": result["action"],
            "job_id": job.id,
            "approval_request_id": approval_request.id if approval_request else None,
        }

    # ── Execute (after approval / auto-approve) ────

    async def execute_submit(self, client: FusionHTTPClient, job: DFSecureESSJob, parameters: dict | None = None) -> dict:
        try:
            job.status = "SUBMITTED"
            job.submitted_at = datetime.now(timezone.utc)

            payload = {
                "OperationName": "submitESSJobRequest",
                "JobPackageName": job.job_definition_name,
                "JobDefName": job.job_definition_name.split("/")[-1],
            }
            if parameters:
                ess_params = ",".join(f"{k}={v}" for k, v in parameters.items())
                payload["ESSParameters"] = ess_params

            result = await client.post("/fscmRestApi/resources/11.13.18.05/erpintegrations", json=payload)

            if isinstance(result, dict):
                request_id = result.get("RequestId") or result.get("ReqstId")
                if request_id:
                    job.ess_request_id = int(request_id)
                    job.status = "RUNNING"

            job.raw_api_response = result
            logger.info("ESS job submitted: %s request_id=%s", job.job_type, job.ess_request_id)
            return {"status": "SUBMITTED", "ess_request_id": job.ess_request_id, "oracle_response": result}

        except Exception as e:
            job.status = "FAILED"
            job.result_message = str(e)
            logger.exception("ESS job submission failed: %s", e)
            return {"error": str(e)}

    async def poll_status(self, client: FusionHTTPClient, job: DFSecureESSJob) -> dict:
        """Poll Oracle for ESS job status."""
        if not job.ess_request_id:
            return {"status": job.status, "message": "No ESS request ID"}

        try:
            result = await client.get(
                f"/fscmRestApi/resources/11.13.18.05/erpintegrations",
                params={"q": f"RequestId={job.ess_request_id}"},
            )

            items = result.get("items", []) if isinstance(result, dict) else []
            if items:
                ess_item = items[0]
                ess_status = ess_item.get("RequestStatus") or ess_item.get("StatusCode")

                # Map Oracle ESS statuses to DFSecure statuses
                status_map = {
                    "SUCCEEDED": "COMPLETED",
                    "COMPLETED": "COMPLETED",
                    "ERROR": "FAILED",
                    "WARNING": "COMPLETED_WITH_WARNING",
                    "RUNNING": "RUNNING",
                    "WAIT": "RUNNING",
                    "READY": "RUNNING",
                    "BLOCKED": "RUNNING",
                    "CANCELLED": "CANCELLED",
                }
                new_status = status_map.get(str(ess_status).upper(), "RUNNING")
                job.status = new_status
                job.raw_api_response = ess_item

                if new_status in ("COMPLETED", "FAILED", "COMPLETED_WITH_WARNING", "CANCELLED"):
                    job.completed_at = datetime.now(timezone.utc)
                    job.result_message = ess_item.get("StatusDetail") or ess_item.get("ErrorText")

                logger.info("ESS job %s poll: %s → %s", job.ess_request_id, ess_status, new_status)
                return {"status": new_status, "ess_status": ess_status}

            return {"status": job.status, "message": "No ESS data returned"}

        except Exception as e:
            logger.warning("ESS poll failed for %s: %s", job.ess_request_id, e)
            return {"status": job.status, "error": str(e)}

    # ── Batch Poll (for Celery Beat) ───────────────

    def get_running_jobs(self) -> list[DFSecureESSJob]:
        return (
            self.db.query(DFSecureESSJob)
            .filter(DFSecureESSJob.status.in_(["RUNNING", "SUBMITTED"]))
            .all()
        )
