"""
DFSecure — Railguard Policy & Approval Endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.services.railguard_service import RailguardService
from src.services.approval_service import ApprovalService
from src.services.audit_service import AuditService
from src.schemas.railguard import (
    RailguardPolicyCreate,
    RailguardPolicyUpdate,
    RailguardPolicyResponse,
    RailguardPolicyListResponse,
    RailguardDefaultsResponse,
    RailguardDefaultPolicy,
    ApprovalSubmitRequest,
    ApprovalRequestResponse,
    ApprovalRequestListResponse,
    ApprovalActionRequest,
    ApprovalRejectRequest,
    ApprovalCommentCreate,
    ApprovalCommentResponse,
    ApprovalCommentListResponse,
    ApprovalDashboardResponse,
)

router = APIRouter(tags=["railguard"])


def _get_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown").split(",")[0].strip()


# ── Railguard Policies ────────────────────────────

@router.get("/railguard/policies", response_model=RailguardPolicyListResponse)
def list_policies(
    connection_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RailguardService(db)
    items = svc.list_policies(connection_id)
    return RailguardPolicyListResponse(
        items=[RailguardPolicyResponse.model_validate(p) for p in items],
        total=len(items),
    )


@router.post("/railguard/policies", response_model=RailguardPolicyResponse)
def create_policy(
    data: RailguardPolicyCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RailguardService(db)
    policy = svc.create_policy(**data.model_dump())
    AuditService(db).log(
        user_id=user_id, action="RAILGUARD_POLICY_CREATED",
        resource_type="railguard_policy", resource_id=policy.id,
        connection_id=data.connection_id,
        detail={"operation_type": data.operation_type, "policy": data.policy},
        ip_address=_get_ip(request),
    )
    db.commit()
    return RailguardPolicyResponse.model_validate(policy)


@router.patch("/railguard/policies/{policy_id}", response_model=RailguardPolicyResponse)
def update_policy(
    policy_id: str,
    data: RailguardPolicyUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RailguardService(db)
    policy = svc.update_policy(policy_id, **data.model_dump(exclude_unset=True))
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    AuditService(db).log(
        user_id=user_id, action="RAILGUARD_POLICY_UPDATED",
        resource_type="railguard_policy", resource_id=policy_id,
        ip_address=_get_ip(request),
    )
    db.commit()
    return RailguardPolicyResponse.model_validate(policy)


@router.get("/railguard/policies/defaults", response_model=RailguardDefaultsResponse)
def get_defaults(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RailguardService(db)
    items = svc.get_defaults()
    return RailguardDefaultsResponse(items=[RailguardDefaultPolicy(**d) for d in items])


@router.post("/railguard/policies/seed")
def seed_defaults(
    connection_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RailguardService(db)
    created = svc.seed_defaults(connection_id)
    AuditService(db).log(
        user_id=user_id, action="RAILGUARD_POLICIES_SEEDED",
        resource_type="railguard_policy", connection_id=connection_id,
        detail={"created": len(created)},
        ip_address=_get_ip(request),
    )
    db.commit()
    return {"created": len(created), "message": f"Seeded {len(created)} default policies"}


# ── Approval Requests ─────────────────────────────

@router.get("/approvals", response_model=ApprovalRequestListResponse)
def list_approvals(
    connection_id: str | None = None,
    status: str | None = None,
    filter: str | None = None,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ApprovalService(db)
    kwargs = {"connection_id": connection_id, "status": status, "skip": skip, "limit": limit}
    if filter == "my-requests":
        kwargs["requester_id"] = user_id
    elif filter == "pending-my-approval":
        kwargs["approver_id"] = user_id
        kwargs["status"] = "PENDING_APPROVAL"
    items, total = svc.list_requests(**kwargs)
    return ApprovalRequestListResponse(
        items=[ApprovalRequestResponse.model_validate(r) for r in items],
        total=total,
    )


@router.get("/approvals/dashboard", response_model=ApprovalDashboardResponse)
def approval_dashboard(
    connection_id: str | None = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ApprovalService(db)
    data = svc.dashboard(user_id, connection_id)
    data["recent_requests"] = [ApprovalRequestResponse.model_validate(r) for r in data["recent_requests"]]
    return ApprovalDashboardResponse(**data)


@router.get("/approvals/{request_id}", response_model=ApprovalRequestResponse)
def get_approval(
    request_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ApprovalService(db)
    req = svc.get(request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Approval request not found")
    return ApprovalRequestResponse.model_validate(req)


@router.post("/approvals/{request_id}/approve", response_model=ApprovalRequestResponse)
def approve_request(
    request_id: str,
    data: ApprovalActionRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ApprovalService(db)
    req = svc.approve(request_id, user_id, data.comment)
    if not req:
        raise HTTPException(status_code=400, detail="Cannot approve this request")
    AuditService(db).log(
        user_id=user_id, action="APPROVAL_GRANTED",
        resource_type="approval_request", resource_id=request_id,
        connection_id=req.connection_id,
        detail={"request_type": req.request_type},
        ip_address=_get_ip(request),
    )
    db.commit()
    return ApprovalRequestResponse.model_validate(req)


@router.post("/approvals/{request_id}/reject", response_model=ApprovalRequestResponse)
def reject_request(
    request_id: str,
    data: ApprovalRejectRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ApprovalService(db)
    req = svc.reject(request_id, user_id, data.reason, data.comment)
    if not req:
        raise HTTPException(status_code=400, detail="Cannot reject this request")
    AuditService(db).log(
        user_id=user_id, action="APPROVAL_REJECTED",
        resource_type="approval_request", resource_id=request_id,
        connection_id=req.connection_id,
        detail={"request_type": req.request_type, "reason": data.reason},
        ip_address=_get_ip(request),
    )
    db.commit()
    return ApprovalRequestResponse.model_validate(req)


@router.post("/approvals/{request_id}/request-changes", response_model=ApprovalRequestResponse)
def request_changes(
    request_id: str,
    data: ApprovalCommentCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ApprovalService(db)
    req = svc.request_changes(request_id, user_id, data.comment)
    if not req:
        raise HTTPException(status_code=400, detail="Cannot request changes")
    db.commit()
    return ApprovalRequestResponse.model_validate(req)


@router.post("/approvals/{request_id}/cancel", response_model=ApprovalRequestResponse)
def cancel_request(
    request_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ApprovalService(db)
    req = svc.cancel(request_id, user_id)
    if not req:
        raise HTTPException(status_code=400, detail="Cannot cancel this request")
    db.commit()
    return ApprovalRequestResponse.model_validate(req)


@router.post("/approvals/{request_id}/resubmit", response_model=ApprovalRequestResponse)
def resubmit_request(
    request_id: str,
    data: ApprovalSubmitRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ApprovalService(db)
    req = svc.resubmit(request_id, user_id, data.operation_payload, data.justification)
    if not req:
        raise HTTPException(status_code=400, detail="Cannot resubmit this request")
    db.commit()
    return ApprovalRequestResponse.model_validate(req)


@router.get("/approvals/{request_id}/comments", response_model=ApprovalCommentListResponse)
def list_comments(
    request_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ApprovalService(db)
    items = svc.get_comments(request_id)
    return ApprovalCommentListResponse(items=[ApprovalCommentResponse.model_validate(c) for c in items])


@router.post("/approvals/{request_id}/comments", response_model=ApprovalCommentResponse)
def add_comment(
    request_id: str,
    data: ApprovalCommentCreate,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ApprovalService(db)
    req = svc.get(request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Approval request not found")
    c = svc.add_comment(request_id, user_id, data.comment)
    db.commit()
    return ApprovalCommentResponse.model_validate(c)
