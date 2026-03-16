"""
DFSecure — Governance Bridge Endpoints
Proxy list + stats for DFSecure-created DASM Issues.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.services.governance_bridge_service import GovernanceBridgeService

router = APIRouter(prefix="/governance", tags=["governance"])


@router.get("/issues")
def list_governance_issues(
    project_id: str = Query(..., description="DASM project ID to scope issues"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    svc = GovernanceBridgeService(db)
    items, total = svc.list_dfsecure_issues(project_id, skip, limit)
    result = []
    for issue in items:
        result.append({
            "id": str(issue.id),
            "issue_number": issue.issue_number,
            "title": issue.title,
            "description": issue.description,
            "severity": issue.severity.value if hasattr(issue.severity, 'value') else issue.severity,
            "status": issue.status.value if hasattr(issue.status, 'value') else issue.status,
            "source": issue.source.value if hasattr(issue.source, 'value') else issue.source,
            "affected_records": issue.affected_records,
            "affected_data": issue.affected_data,
            "created_at": issue.created_at.isoformat() if issue.created_at else None,
            "resolved_at": issue.resolved_at.isoformat() if issue.resolved_at else None,
        })
    return {"items": result, "total": total, "skip": skip, "limit": limit}


@router.get("/stats")
def governance_stats(
    project_id: str = Query(..., description="DASM project ID"),
    db: Session = Depends(get_db),
):
    svc = GovernanceBridgeService(db)
    return svc.issue_stats(project_id)
