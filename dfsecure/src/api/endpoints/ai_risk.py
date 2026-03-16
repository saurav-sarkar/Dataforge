"""
DFSecure — AI Risk Assessment Endpoints
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.services.ai_risk_service import AIRiskService
from src.services.audit_service import AuditService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["AI Risk"])


class RiskAssessmentRequest(BaseModel):
    user_id: str


class BatchRiskRequest(BaseModel):
    connection_id: str


class RiskAssessmentResponse(BaseModel):
    user_id: str
    username: str
    risk_score: int
    risk_level: str
    summary: str
    findings: list
    recommended_actions: list
    assessed_at: str


class RiskStatsResponse(BaseModel):
    total_assessed: int
    average_score: Optional[float]
    high_risk_count: int
    critical_count: int
    distribution: dict


@router.post("/risk-assessment", response_model=RiskAssessmentResponse)
async def assess_user_risk(
    req: RiskAssessmentRequest,
    db: Session = Depends(get_db),
):
    """Generate AI risk assessment for a single Oracle Fusion user."""
    svc = AIRiskService(db)
    result = await svc.assess_user(req.user_id)

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    AuditService(db).log(
        user_id=None,
        action="AI_RISK_ASSESSMENT",
        resource_type="fusion_user",
        resource_id=req.user_id,
        detail={"risk_score": result["risk_score"], "risk_level": result["risk_level"]},
    )
    db.commit()

    return result


@router.post("/batch-risk-assessment")
def batch_assess_risk(
    req: BatchRiskRequest,
    db: Session = Depends(get_db),
):
    """Queue batch AI risk assessment for all users on a connection (Celery task)."""
    from src.workers.tasks import batch_risk_assessment_task

    task = batch_risk_assessment_task.delay(req.connection_id)

    AuditService(db).log(
        user_id=None,
        action="AI_BATCH_RISK_ASSESSMENT",
        resource_type="connection",
        resource_id=req.connection_id,
        detail={"task_id": task.id},
    )
    db.commit()

    return {"task_id": task.id, "status": "queued", "connection_id": req.connection_id}


@router.get("/risk-stats", response_model=RiskStatsResponse)
def get_risk_stats(
    connection_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Get aggregate risk statistics across assessed users."""
    svc = AIRiskService(db)
    return svc.get_risk_stats(connection_id)
