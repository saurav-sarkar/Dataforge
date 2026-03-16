"""
DFSecure — Remediation Endpoints
SoD violation remediation actions + mitigating controls CRUD.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.services.remediation_service import RemediationService

router = APIRouter(prefix="/remediation", tags=["remediation"])


# ── Mitigating Controls CRUD ────────────────────────────

@router.get("/controls")
def list_controls(
    is_active: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    svc = RemediationService(db)
    items, total = svc.list_controls(is_active=is_active, skip=skip, limit=limit)
    return {
        "items": [
            {
                "id": c.id,
                "name": c.name,
                "description": c.description,
                "control_type": c.control_type,
                "frequency": c.frequency,
                "owner_user_id": c.owner_user_id,
                "sox_control_id": c.sox_control_id,
                "is_active": c.is_active,
                "created_at": c.created_at.isoformat(),
            }
            for c in items
        ],
        "total": total,
    }


@router.post("/controls")
def create_control(
    data: dict,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RemediationService(db)
    ctrl = svc.create_control(data, user_id)
    return {"id": ctrl.id, "name": ctrl.name}


@router.put("/controls/{control_id}")
def update_control(
    control_id: str,
    data: dict,
    db: Session = Depends(get_db),
):
    svc = RemediationService(db)
    ctrl = svc.update_control(control_id, data)
    return {"id": ctrl.id, "name": ctrl.name}


@router.delete("/controls/{control_id}")
def delete_control(
    control_id: str,
    db: Session = Depends(get_db),
):
    svc = RemediationService(db)
    svc.delete_control(control_id)
    return {"status": "deleted"}


@router.post("/controls/seed")
def seed_controls(db: Session = Depends(get_db)):
    svc = RemediationService(db)
    return svc.seed_controls()


# ── Remediation Actions ─────────────────────────────────

@router.post("/violations/{violation_id}/remediate")
def assign_remediation(
    violation_id: str,
    data: dict,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = RemediationService(db)
    v = svc.assign_action(
        violation_id=violation_id,
        user_id=user_id,
        action=data["action"],
        deadline=data.get("deadline"),
        assigned_to=data.get("assigned_to"),
        justification=data.get("justification"),
        mitigating_control_id=data.get("mitigating_control_id"),
    )
    return {
        "id": v.id,
        "remediation_action": v.remediation_action,
        "remediation_status": v.remediation_status,
    }


@router.patch("/violations/{violation_id}/remediation-status")
def update_remediation_status(
    violation_id: str,
    data: dict,
    db: Session = Depends(get_db),
):
    svc = RemediationService(db)
    v = svc.update_status(violation_id, data["status"])
    return {"id": v.id, "remediation_status": v.remediation_status}
