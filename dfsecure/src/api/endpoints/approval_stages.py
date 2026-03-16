"""
DFSecure — Approval Stage CRUD Endpoints
Manage multi-stage approval routing per Railguard policy.
"""
import uuid
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.models.approval_stage import DFSecureApprovalStage
from src.schemas.railguard import (
    ApprovalStageCreate,
    ApprovalStageUpdate,
    ApprovalStageResponse,
    ApprovalStageListResponse,
    ApprovalStageReorderRequest,
    ApprovalStageDecisionResponse,
    ApprovalStageDecisionListResponse,
)
from src.services.audit_service import AuditService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/approval-stages", tags=["Approval Stages"])

USER_HEADER = "x-user-id"


def _get_user_id(request) -> str:
    return request.headers.get(USER_HEADER) or "system"


# ── List stages for a policy ──────────────────────────

@router.get("/policy/{policy_id}", response_model=ApprovalStageListResponse)
def list_stages(policy_id: str, db: Session = Depends(get_db)):
    stages = (
        db.query(DFSecureApprovalStage)
        .filter_by(policy_id=policy_id)
        .order_by(DFSecureApprovalStage.stage_order)
        .all()
    )
    return ApprovalStageListResponse(items=stages, total=len(stages))


# ── Create a stage ────────────────────────────────────

@router.post("/policy/{policy_id}", response_model=ApprovalStageResponse, status_code=201)
def create_stage(policy_id: str, body: ApprovalStageCreate, request=None, db: Session = Depends(get_db)):
    from src.models.railguard_policy import DFSecureRailguardPolicy
    policy = db.query(DFSecureRailguardPolicy).filter_by(id=policy_id).first()
    if not policy:
        raise HTTPException(404, "Policy not found")

    # Check for duplicate stage_order
    existing = db.query(DFSecureApprovalStage).filter_by(
        policy_id=policy_id, stage_order=body.stage_order
    ).first()
    if existing:
        raise HTTPException(409, f"Stage order {body.stage_order} already exists for this policy")

    stage = DFSecureApprovalStage(
        id=str(uuid.uuid4()),
        policy_id=policy_id,
        stage_order=body.stage_order,
        stage_name=body.stage_name,
        approver_user_ids=body.approver_user_ids,
        approval_mode=body.approval_mode,
        auto_approve_after_hours=body.auto_approve_after_hours,
    )
    db.add(stage)
    db.flush()

    AuditService(db).log(
        user_id=request.headers.get(USER_HEADER) if request else None,
        action="APPROVAL_STAGE_CREATED",
        resource_type="approval_stage",
        resource_id=stage.id,
        detail={"policy_id": policy_id, "stage_name": body.stage_name, "stage_order": body.stage_order},
    )
    db.commit()
    return stage


# ── Update a stage ────────────────────────────────────

@router.put("/{stage_id}", response_model=ApprovalStageResponse)
def update_stage(stage_id: str, body: ApprovalStageUpdate, request=None, db: Session = Depends(get_db)):
    stage = db.query(DFSecureApprovalStage).filter_by(id=stage_id).first()
    if not stage:
        raise HTTPException(404, "Stage not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(stage, field, value)
    db.flush()

    AuditService(db).log(
        user_id=request.headers.get(USER_HEADER) if request else None,
        action="APPROVAL_STAGE_UPDATED",
        resource_type="approval_stage",
        resource_id=stage_id,
        detail=body.model_dump(exclude_unset=True),
    )
    db.commit()
    return stage


# ── Delete a stage ────────────────────────────────────

@router.delete("/{stage_id}", status_code=204)
def delete_stage(stage_id: str, request=None, db: Session = Depends(get_db)):
    stage = db.query(DFSecureApprovalStage).filter_by(id=stage_id).first()
    if not stage:
        raise HTTPException(404, "Stage not found")

    AuditService(db).log(
        user_id=request.headers.get(USER_HEADER) if request else None,
        action="APPROVAL_STAGE_DELETED",
        resource_type="approval_stage",
        resource_id=stage_id,
        detail={"policy_id": stage.policy_id, "stage_name": stage.stage_name},
    )

    db.delete(stage)
    db.commit()


# ── Reorder stages ────────────────────────────────────

@router.put("/policy/{policy_id}/reorder", response_model=ApprovalStageListResponse)
def reorder_stages(policy_id: str, body: ApprovalStageReorderRequest, request=None, db: Session = Depends(get_db)):
    stages = (
        db.query(DFSecureApprovalStage)
        .filter_by(policy_id=policy_id)
        .all()
    )
    stage_map = {s.id: s for s in stages}

    for idx, stage_id in enumerate(body.stage_ids, start=1):
        if stage_id not in stage_map:
            raise HTTPException(400, f"Stage {stage_id} not found in policy {policy_id}")
        stage_map[stage_id].stage_order = idx

    db.flush()

    AuditService(db).log(
        user_id=request.headers.get(USER_HEADER) if request else None,
        action="APPROVAL_STAGES_REORDERED",
        resource_type="railguard_policy",
        resource_id=policy_id,
        detail={"new_order": body.stage_ids},
    )
    db.commit()

    reordered = sorted(stages, key=lambda s: s.stage_order)
    return ApprovalStageListResponse(items=reordered, total=len(reordered))


# ── Stage decisions for a request ─────────────────────

@router.get("/decisions/{request_id}", response_model=ApprovalStageDecisionListResponse)
def list_stage_decisions(request_id: str, db: Session = Depends(get_db)):
    from src.services.approval_service import ApprovalService
    decisions = ApprovalService(db).get_stage_decisions(request_id)
    return ApprovalStageDecisionListResponse(items=decisions)
