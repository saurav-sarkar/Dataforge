"""
DFSecure — Self-Service Access Request Endpoints
End-user portal for requesting role access, browsing catalog, and tracking requests.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.models.approval_request import DFSecureApprovalRequest
from src.models.role_catalog import DFSecureRoleCatalog
from src.models.entity_role_requirement import DFSecureEntityRoleRequirement
from src.services.role_assignment_service import RoleAssignmentService
from src.services.audit_service import AuditService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/access-requests", tags=["Self-Service Access Requests"])

USER_HEADER = "x-user-id"


def _get_user_id(request: Request) -> str:
    return request.headers.get(USER_HEADER) or "system"


# ── Submit Access Request ─────────────────────────

from pydantic import BaseModel, Field


class AccessRequestSubmit(BaseModel):
    connection_id: str
    fusion_user_id: str = Field(..., description="Target user to grant roles to (can be self)")
    role_codes: list[str] = Field(..., min_length=1, description="One or more role codes to request")
    justification: str = Field(..., min_length=5, description="Business justification for the request")
    expires_at: str | None = Field(None, description="Optional ISO datetime for time-bound access")
    expiry_action: str | None = Field(None, description="REMOVE or NOTIFY_ONLY on expiry")


class AccessRequestResult(BaseModel):
    role_code: str
    status: str
    assignment_id: str | None = None
    approval_request_id: str | None = None
    sod_conflicts: list | None = None
    message: str | None = None


class AccessRequestSubmitResponse(BaseModel):
    submitted: int
    results: list[AccessRequestResult]


@router.post("", response_model=AccessRequestSubmitResponse, status_code=201)
def submit_access_request(body: AccessRequestSubmit, request: Request, db: Session = Depends(get_db)):
    """
    Submit a self-service access request for one or more roles.
    Each role goes through Railguard (SoD pre-check + approval routing).
    """
    user_id = _get_user_id(request)
    svc = RoleAssignmentService(db)

    from datetime import datetime
    expires = None
    if body.expires_at:
        expires = datetime.fromisoformat(body.expires_at.replace("Z", "+00:00"))

    results = []
    for role_code in body.role_codes:
        try:
            result = svc.request_assign(
                connection_id=body.connection_id,
                fusion_user_id=body.fusion_user_id,
                role_code=role_code,
                user_id=user_id,
                justification=body.justification,
                expires_at=expires,
                expiry_action=body.expiry_action,
            )
            results.append(AccessRequestResult(
                role_code=role_code,
                status=result.get("status", "UNKNOWN"),
                assignment_id=result.get("assignment_id"),
                approval_request_id=result.get("approval_request_id"),
                sod_conflicts=result.get("sod_conflicts"),
                message=result.get("message"),
            ))
        except Exception as e:
            logger.warning("Access request failed for role %s: %s", role_code, e)
            results.append(AccessRequestResult(
                role_code=role_code,
                status="ERROR",
                message=str(e),
            ))

    AuditService(db).log(
        user_id=user_id,
        action="SELF_SERVICE_ACCESS_REQUEST",
        resource_type="access_request",
        resource_id=body.fusion_user_id,
        connection_id=body.connection_id,
        detail={
            "role_codes": body.role_codes,
            "results": [r.status for r in results],
        },
    )
    db.commit()

    return AccessRequestSubmitResponse(
        submitted=len(results),
        results=results,
    )


# ── My Requests ───────────────────────────────────

class MyRequestItem(BaseModel):
    id: str
    request_type: str
    status: str
    risk_level: str
    target_summary: str | None = None
    justification: str | None = None
    current_stage: int = 1
    total_stages: int = 1
    sod_conflicts: dict | None = None
    created_at: str
    updated_at: str


class MyRequestsResponse(BaseModel):
    items: list[MyRequestItem]
    total: int


@router.get("/my-requests", response_model=MyRequestsResponse)
def list_my_requests(
    request: Request,
    connection_id: str | None = None,
    status: str | None = None,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    """List the authenticated user's own approval requests."""
    user_id = _get_user_id(request)

    q = db.query(DFSecureApprovalRequest).filter(
        DFSecureApprovalRequest.requester_id == user_id,
    )
    if connection_id:
        q = q.filter(DFSecureApprovalRequest.connection_id == connection_id)
    if status:
        q = q.filter(DFSecureApprovalRequest.status == status)

    total = q.count()
    items = q.order_by(DFSecureApprovalRequest.created_at.desc()).offset(skip).limit(limit).all()

    return MyRequestsResponse(
        items=[
            MyRequestItem(
                id=r.id,
                request_type=r.request_type,
                status=r.status,
                risk_level=r.risk_level,
                target_summary=r.target_summary,
                justification=r.justification,
                current_stage=r.current_stage,
                total_stages=r.total_stages,
                sod_conflicts=r.sod_conflicts,
                created_at=r.created_at.isoformat() if r.created_at else "",
                updated_at=r.updated_at.isoformat() if r.updated_at else "",
            )
            for r in items
        ],
        total=total,
    )


# ── Browsable Role Catalog ────────────────────────

class CatalogRoleItem(BaseModel):
    id: str
    role_code: str
    role_name: str
    role_type: str | None = None
    module: str | None = None
    description: str | None = None
    entity_codes: list[str] = []


class CatalogResponse(BaseModel):
    items: list[CatalogRoleItem]
    total: int


@router.get("/catalog", response_model=CatalogResponse)
def browsable_catalog(
    module: str | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """
    Browse the role catalog with entity requirement context.
    Returns roles with the entities they are required for.
    """
    q = db.query(DFSecureRoleCatalog)
    if module:
        q = q.filter(DFSecureRoleCatalog.module == module)
    if search:
        pattern = f"%{search}%"
        q = q.filter(
            DFSecureRoleCatalog.role_code.ilike(pattern)
            | DFSecureRoleCatalog.role_name.ilike(pattern)
            | DFSecureRoleCatalog.description.ilike(pattern)
        )

    total = q.count()
    roles = q.order_by(DFSecureRoleCatalog.module, DFSecureRoleCatalog.role_code).offset(skip).limit(limit).all()

    # Batch-fetch entity requirements for these roles
    role_codes = [r.role_code for r in roles]
    reqs = (
        db.query(DFSecureEntityRoleRequirement.role_code, DFSecureEntityRoleRequirement.entity_code)
        .filter(DFSecureEntityRoleRequirement.role_code.in_(role_codes))
        .all()
    ) if role_codes else []

    # Build role_code → entity_codes map
    req_map: dict[str, list[str]] = {}
    for rc, ec in reqs:
        req_map.setdefault(rc, []).append(ec)

    return CatalogResponse(
        items=[
            CatalogRoleItem(
                id=r.id,
                role_code=r.role_code,
                role_name=r.role_name,
                role_type=r.role_type,
                module=r.module,
                description=r.description,
                entity_codes=req_map.get(r.role_code, []),
            )
            for r in roles
        ],
        total=total,
    )


# ── Withdraw (cancel) a pending request ───────────

@router.post("/{request_id}/withdraw")
def withdraw_request(request_id: str, request: Request, db: Session = Depends(get_db)):
    """Withdraw/cancel a pending access request (requester only)."""
    user_id = _get_user_id(request)

    from src.services.approval_service import ApprovalService
    result = ApprovalService(db).cancel(request_id, user_id)
    if not result:
        raise HTTPException(400, "Cannot withdraw this request (not pending or not your request)")

    AuditService(db).log(
        user_id=user_id,
        action="ACCESS_REQUEST_WITHDRAWN",
        resource_type="approval_request",
        resource_id=request_id,
    )
    db.commit()
    return {"status": "WITHDRAWN", "request_id": request_id}
