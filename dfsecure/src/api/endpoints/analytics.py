"""
DFSecure — Analytics Endpoints
Time-series security metrics for dashboards.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/compliance-trend")
def compliance_trend(
    days: int = Query(30, ge=7, le=365),
    connection_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Compliance rate over time from scan history."""
    return AnalyticsService(db).compliance_trend(days, connection_id)


@router.get("/assignment-trend")
def assignment_trend(
    days: int = Query(30, ge=7, le=365),
    connection_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Role assignment counts by day."""
    return AnalyticsService(db).assignment_trend(days, connection_id)


@router.get("/sod-trend")
def sod_trend(
    days: int = Query(30, ge=7, le=365),
    connection_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """SoD violations over time."""
    return AnalyticsService(db).sod_trend(days, connection_id)


@router.get("/top-roles")
def top_roles(
    limit: int = Query(10, ge=5, le=50),
    connection_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Most assigned roles."""
    return AnalyticsService(db).top_roles(limit, connection_id)


@router.get("/risk-distribution")
def risk_distribution(
    connection_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Risk score histogram."""
    return AnalyticsService(db).risk_distribution(connection_id)
