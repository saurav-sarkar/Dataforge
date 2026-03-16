"""
DFSecure — Security Scan Service
Orchestrates compliance scans: user × entity → check roles + data access → record results.
"""
import logging
from datetime import datetime, timezone

from sqlalchemy import func, distinct
from sqlalchemy.orm import Session

from src.models.security_scan import DFSecureSecurityScan
from src.models.security_scan_result import DFSecureSecurityScanResult
from src.models.fusion_user import DFSecureFusionUser
from src.models.entity_role_requirement import DFSecureEntityRoleRequirement
from src.services.fusion_http_client import FusionHTTPClient, FusionHTTPError

logger = logging.getLogger(__name__)

USER_ACCOUNTS_PATH = "/hcmRestApi/resources/11.13.18.05/userAccounts"


class SecurityScanService:
    def __init__(self, db: Session):
        self.db = db

    # ── CRUD ────────────────────────────────────────────

    def create_scan(
        self,
        connection_id: str,
        user_id: str | None = None,
        project_id: str | None = None,
        scan_type: str = "FULL",
        target_entity_codes: list[str] | None = None,
        target_user_ids: list[str] | None = None,
    ) -> DFSecureSecurityScan:
        scan = DFSecureSecurityScan(
            connection_id=connection_id,
            project_id=project_id,
            scan_type=scan_type,
            target_entity_codes=target_entity_codes,
            target_user_ids=target_user_ids,
            status="PENDING",
            created_by=user_id,
        )
        self.db.add(scan)
        self.db.flush()
        return scan

    def get(self, scan_id: str) -> DFSecureSecurityScan | None:
        return self.db.query(DFSecureSecurityScan).filter(
            DFSecureSecurityScan.id == scan_id
        ).first()

    def list_scans(
        self,
        connection_id: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[DFSecureSecurityScan], int]:
        q = self.db.query(DFSecureSecurityScan)
        if connection_id:
            q = q.filter(DFSecureSecurityScan.connection_id == connection_id)
        total = q.count()
        items = q.order_by(DFSecureSecurityScan.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def get_results(
        self,
        scan_id: str,
        entity_code: str | None = None,
        fusion_user_id: str | None = None,
        compliance_status: str | None = None,
        skip: int = 0,
        limit: int = 200,
    ) -> tuple[list[DFSecureSecurityScanResult], int]:
        q = self.db.query(DFSecureSecurityScanResult).filter(
            DFSecureSecurityScanResult.scan_id == scan_id
        )
        if entity_code:
            q = q.filter(DFSecureSecurityScanResult.entity_code == entity_code)
        if fusion_user_id:
            q = q.filter(DFSecureSecurityScanResult.fusion_user_id == fusion_user_id)
        if compliance_status:
            q = q.filter(DFSecureSecurityScanResult.compliance_status == compliance_status)
        total = q.count()
        items = q.order_by(
            DFSecureSecurityScanResult.entity_code,
            DFSecureSecurityScanResult.fusion_user_id,
        ).offset(skip).limit(limit).all()
        return items, total

    # ── Dashboard Stats ─────────────────────────────────

    def dashboard(self, connection_id: str | None = None) -> dict:
        q = self.db.query(DFSecureSecurityScan)
        if connection_id:
            q = q.filter(DFSecureSecurityScan.connection_id == connection_id)

        total_scans = q.count()
        last_scan = q.order_by(DFSecureSecurityScan.created_at.desc()).first()

        total_compliant = 0
        total_non_compliant = 0
        total_users_scanned = 0
        if last_scan:
            total_compliant = last_scan.users_compliant or 0
            total_non_compliant = last_scan.users_non_compliant or 0
            total_users_scanned = last_scan.total_users or 0

        # Top missing roles from latest scan
        top_missing: list[dict] = []
        entity_compliance: list[dict] = []
        if last_scan:
            missing_q = (
                self.db.query(
                    DFSecureSecurityScanResult.required_role_code,
                    func.count().label("count"),
                )
                .filter(
                    DFSecureSecurityScanResult.scan_id == last_scan.id,
                    DFSecureSecurityScanResult.has_role.is_(False),
                )
                .group_by(DFSecureSecurityScanResult.required_role_code)
                .order_by(func.count().desc())
                .limit(10)
                .all()
            )
            top_missing = [{"role_code": r.required_role_code, "missing_count": r.count} for r in missing_q]

            entity_q = (
                self.db.query(
                    DFSecureSecurityScanResult.entity_code,
                    func.count(distinct(DFSecureSecurityScanResult.fusion_user_id)).label("total_users"),
                    func.count(distinct(
                        func.nullif(DFSecureSecurityScanResult.compliance_status, "COMPLIANT")
                    )).label("non_compliant_count"),
                )
                .filter(DFSecureSecurityScanResult.scan_id == last_scan.id)
                .group_by(DFSecureSecurityScanResult.entity_code)
                .order_by(DFSecureSecurityScanResult.entity_code)
                .all()
            )
            entity_compliance = [
                {
                    "entity_code": r.entity_code,
                    "total_users": r.total_users,
                    "non_compliant_count": r.non_compliant_count,
                }
                for r in entity_q
            ]

        total = total_compliant + total_non_compliant
        rate = (total_compliant / total * 100) if total > 0 else 0.0

        return {
            "total_scans": total_scans,
            "last_scan_at": last_scan.completed_at if last_scan else None,
            "last_scan_status": last_scan.status if last_scan else None,
            "total_users_scanned": total_users_scanned,
            "users_compliant": total_compliant,
            "users_non_compliant": total_non_compliant,
            "compliance_rate": round(rate, 1),
            "top_missing_roles": top_missing,
            "entity_compliance": entity_compliance,
        }

    # ── Scan Execution ──────────────────────────────────

    async def run_scan(
        self,
        scan: DFSecureSecurityScan,
        client: FusionHTTPClient,
    ) -> DFSecureSecurityScan:
        """
        Execute a compliance scan.

        Algorithm:
        1. Get target users (all or filtered)
        2. Get target entity requirements (all or filtered)
        3. For each user:
           a. Fetch roles from Oracle REST
           b. Fetch data access from Oracle REST
           c. For each requirement: check if user has the role + data access
           d. Record result row
        4. Aggregate stats
        """
        scan.status = "RUNNING"
        scan.started_at = datetime.now(timezone.utc)
        self.db.flush()

        try:
            # 1. Get target users
            users = self._get_target_users(scan)
            if not users:
                scan.status = "COMPLETED"
                scan.completed_at = datetime.now(timezone.utc)
                scan.total_users = 0
                scan.users_compliant = 0
                scan.users_non_compliant = 0
                self.db.flush()
                return scan

            # 2. Get requirements
            requirements = self._get_target_requirements(scan)
            if not requirements:
                scan.status = "COMPLETED"
                scan.completed_at = datetime.now(timezone.utc)
                scan.total_users = len(users)
                scan.users_compliant = len(users)
                scan.users_non_compliant = 0
                self.db.flush()
                return scan

            # 3. Evaluate each user
            compliant_count = 0
            non_compliant_count = 0

            for user in users:
                user_compliant = await self._evaluate_user(
                    client, scan, user, requirements
                )
                if user_compliant:
                    compliant_count += 1
                else:
                    non_compliant_count += 1

                # Flush per user to avoid large transactions
                self.db.flush()

            # 4. SoD check — detect segregation of duties violations
            sod_violations = []
            try:
                from src.services.sod_service import SoDService
                sod_svc = SoDService(self.db)
                user_ids = [u.id for u in users]
                sod_violations = sod_svc.run_scan_sod_check(
                    scan_id=scan.id,
                    fusion_user_ids=user_ids,
                    connection_id=scan.connection_id,
                )
                logger.info("SoD check: %d violations found for scan %s", len(sod_violations), scan.id)
            except Exception as sod_err:
                logger.warning("SoD check failed for scan %s (non-fatal): %s", scan.id, sod_err)

            # 5. Aggregate
            scan.status = "COMPLETED"
            scan.completed_at = datetime.now(timezone.utc)
            scan.total_users = len(users)
            scan.users_compliant = compliant_count
            scan.users_non_compliant = non_compliant_count
            self.db.flush()

            logger.info(
                "Scan %s complete: %d users, %d compliant, %d non-compliant, %d SoD violations",
                scan.id, len(users), compliant_count, non_compliant_count, len(sod_violations),
            )
            return scan

        except Exception as e:
            scan.status = "FAILED"
            scan.completed_at = datetime.now(timezone.utc)
            scan.error_message = str(e)[:500]
            self.db.flush()
            logger.exception("Scan %s failed: %s", scan.id, e)
            raise

    def _get_target_users(self, scan: DFSecureSecurityScan) -> list[DFSecureFusionUser]:
        q = self.db.query(DFSecureFusionUser).filter(
            DFSecureFusionUser.connection_id == scan.connection_id
        )
        if scan.target_user_ids:
            q = q.filter(DFSecureFusionUser.id.in_(scan.target_user_ids))
        return q.all()

    def _get_target_requirements(self, scan: DFSecureSecurityScan) -> list[DFSecureEntityRoleRequirement]:
        q = self.db.query(DFSecureEntityRoleRequirement).filter(
            DFSecureEntityRoleRequirement.is_active.is_(True)
        )
        if scan.target_entity_codes:
            q = q.filter(DFSecureEntityRoleRequirement.entity_code.in_(scan.target_entity_codes))
        return q.order_by(
            DFSecureEntityRoleRequirement.entity_code,
            DFSecureEntityRoleRequirement.display_order,
        ).all()

    async def _evaluate_user(
        self,
        client: FusionHTTPClient,
        scan: DFSecureSecurityScan,
        user: DFSecureFusionUser,
        requirements: list[DFSecureEntityRoleRequirement],
    ) -> bool:
        """Evaluate a single user against all requirements. Returns True if fully compliant."""
        # Fetch user's current roles from Oracle
        user_roles: set[str] = set()
        try:
            if user.fusion_user_id:
                roles_data = await client.get(
                    f"{USER_ACCOUNTS_PATH}/{user.fusion_user_id}/child/UserAccountRoleRequests",
                    params={"onlyData": "true", "limit": 500},
                )
                for r in roles_data.get("items", []):
                    code = r.get("RoleCode") or r.get("RoleName", "")
                    if code:
                        user_roles.add(code)
        except FusionHTTPError as e:
            logger.warning("Failed to fetch roles for user %s: %s", user.username, e)

        # Fetch user's data access
        user_data_access: list[dict] = []
        try:
            if user.fusion_user_id:
                da_data = await client.get(
                    f"{USER_ACCOUNTS_PATH}/{user.fusion_user_id}/child/UserDataSecurityRoles",
                    params={"onlyData": "true", "limit": 500},
                )
                user_data_access = da_data.get("items", [])
        except FusionHTTPError as e:
            logger.warning("Failed to fetch data access for user %s: %s", user.username, e)

        all_compliant = True

        for req in requirements:
            has_role = req.role_code in user_roles
            has_data_access = self._check_data_access(req, user_data_access)

            if has_role and (req.data_access_needed == "NONE" or has_data_access):
                status = "COMPLIANT"
            elif has_role and not has_data_access and req.data_access_needed != "NONE":
                status = "MISSING_DATA_ACCESS"
                all_compliant = False
            elif not has_role:
                status = "MISSING_ROLE"
                all_compliant = False
            else:
                status = "MISSING_ROLE_AND_DATA_ACCESS"
                all_compliant = False

            recommendation = None
            if status == "MISSING_ROLE":
                recommendation = f"Assign role {req.role_code} to user {user.username}"
            elif status == "MISSING_DATA_ACCESS":
                recommendation = f"Setup {req.data_access_needed} data access for user {user.username} (role {req.role_code})"
            elif status == "MISSING_ROLE_AND_DATA_ACCESS":
                recommendation = f"Assign role {req.role_code} and setup {req.data_access_needed} data access for {user.username}"

            result = DFSecureSecurityScanResult(
                scan_id=scan.id,
                fusion_user_id=user.id,
                entity_code=req.entity_code,
                operation_type=req.operation_type,
                required_role_code=req.role_code,
                has_role=has_role,
                has_data_access=has_data_access,
                compliance_status=status,
                recommendation=recommendation,
            )
            self.db.add(result)

        return all_compliant

    @staticmethod
    def _check_data_access(req: DFSecureEntityRoleRequirement, user_data_access: list[dict]) -> bool:
        """Check if user has required data access for this requirement."""
        if req.data_access_needed == "NONE":
            return True

        # If we have data access entries, user has some data security configured
        # More granular checks (specific BU/Ledger/Org) would require matching
        # the data access context against the user's assignments
        if not user_data_access:
            return False

        # For now, if user has any data security roles, assume they have access
        # Phase 4 will add granular BU/Ledger/Org matching
        return len(user_data_access) > 0

    # ── Quick Check ─────────────────────────────────────

    async def quick_check(
        self,
        client: FusionHTTPClient,
        user: DFSecureFusionUser,
        entity_code: str,
    ) -> dict:
        """Quick compliance check: one user × one entity. No scan record created."""
        requirements = self.db.query(DFSecureEntityRoleRequirement).filter(
            DFSecureEntityRoleRequirement.entity_code == entity_code,
            DFSecureEntityRoleRequirement.is_active.is_(True),
        ).order_by(DFSecureEntityRoleRequirement.display_order).all()

        if not requirements:
            return {
                "fusion_user_id": user.id,
                "entity_code": entity_code,
                "entity_name": entity_code,
                "is_compliant": True,
                "missing_roles": [],
                "has_data_access": True,
                "details": [],
            }

        # Fetch roles
        user_roles: set[str] = set()
        if user.fusion_user_id:
            try:
                data = await client.get(
                    f"{USER_ACCOUNTS_PATH}/{user.fusion_user_id}/child/UserAccountRoleRequests",
                    params={"onlyData": "true", "limit": 500},
                )
                for r in data.get("items", []):
                    code = r.get("RoleCode") or r.get("RoleName", "")
                    if code:
                        user_roles.add(code)
            except FusionHTTPError:
                pass

        # Fetch data access
        user_data_access: list[dict] = []
        if user.fusion_user_id:
            try:
                da_data = await client.get(
                    f"{USER_ACCOUNTS_PATH}/{user.fusion_user_id}/child/UserDataSecurityRoles",
                    params={"onlyData": "true", "limit": 500},
                )
                user_data_access = da_data.get("items", [])
            except FusionHTTPError:
                pass

        missing_roles: list[str] = []
        all_compliant = True
        has_all_data_access = True
        details: list[dict] = []

        for req in requirements:
            has_role = req.role_code in user_roles
            has_da = self._check_data_access(req, user_data_access)

            if not has_role:
                missing_roles.append(req.role_code)
                all_compliant = False
            if not has_da and req.data_access_needed != "NONE":
                has_all_data_access = False
                all_compliant = False

            status = "COMPLIANT"
            if not has_role:
                status = "MISSING_ROLE"
            elif not has_da and req.data_access_needed != "NONE":
                status = "MISSING_DATA_ACCESS"

            details.append({
                "entity_code": req.entity_code,
                "operation_type": req.operation_type,
                "required_role_code": req.role_code,
                "role_requirement": req.role_requirement,
                "has_role": has_role,
                "has_data_access": has_da,
                "compliance_status": status,
            })

        return {
            "fusion_user_id": user.id,
            "entity_code": entity_code,
            "entity_name": requirements[0].entity_name,
            "is_compliant": all_compliant,
            "missing_roles": list(set(missing_roles)),
            "has_data_access": has_all_data_access,
            "details": details,
        }
