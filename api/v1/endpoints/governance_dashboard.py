"""
Governance Dashboard API Endpoints — Combined stats, aging, workload, search.
"""
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from services.governance_dashboard_service import GovernanceDashboardService


router = APIRouter(prefix="/governance-dashboard", tags=["Governance - Dashboard"])


@router.get(
    "/statistics",
    summary="Combined governance statistics",
    description="Get combined issue + decision + task statistics for a project",
)
async def get_combined_statistics(
    project_id: UUID = Query(...),
    wave_id: Optional[UUID] = Query(None),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Combined statistics across all governance item types."""
    try:
        svc = GovernanceDashboardService(db)
        return svc.get_combined_statistics(project_id, wave_id, days)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get combined statistics: {str(e)}",
        )


@router.get(
    "/aging-summary",
    summary="Aging summary",
    description="Get aging summary with bucket distribution for open governance items",
)
async def get_aging_summary(
    project_id: UUID = Query(...),
    db: Session = Depends(get_db),
):
    """Aging summary with buckets and breach counts."""
    try:
        svc = GovernanceDashboardService(db)
        return svc.get_aging_summary(project_id)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get aging summary: {str(e)}",
        )


@router.get(
    "/workload",
    summary="Assignee workload",
    description="Get workload distribution by assignee for open governance items",
)
async def get_assignee_workload(
    project_id: UUID = Query(...),
    db: Session = Depends(get_db),
):
    """Assignee workload grouped by item type."""
    try:
        svc = GovernanceDashboardService(db)
        return svc.get_assignee_workload(project_id)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get workload: {str(e)}",
        )


@router.get(
    "/search",
    summary="Unified search",
    description="Search across issues, decisions, and tasks by title, number, or description",
)
async def unified_search(
    project_id: UUID = Query(...),
    q: str = Query(..., min_length=1),
    item_types: Optional[str] = Query(None, description="Comma-separated: issue,decision,task"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Unified search across all governance item types."""
    try:
        types_list = None
        if item_types:
            types_list = [t.strip() for t in item_types.split(',')]

        svc = GovernanceDashboardService(db)
        return svc.unified_search(project_id, q, types_list, skip, limit)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to search: {str(e)}",
        )
