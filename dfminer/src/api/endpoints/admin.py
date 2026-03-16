"""
DFMiner — Admin Dashboard endpoints.
Query analytics, connection health, rate limit monitoring.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.schemas.admin import (
    AdminDashboardResponse,
    QueryAnalytics,
    ConnectionHealthOverview,
    RateLimitStatus,
)
from src.services.admin_dashboard_service import AdminDashboardService

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/dashboard", response_model=AdminDashboardResponse)
def get_dashboard(
    days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db),
):
    """Full admin dashboard: analytics + health + rate limits."""
    svc = AdminDashboardService(db)
    return svc.get_dashboard(days)


@router.get("/query-analytics", response_model=QueryAnalytics)
def get_query_analytics(
    days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db),
):
    """Query execution analytics over the last N days."""
    svc = AdminDashboardService(db)
    return svc.get_query_analytics(days)


@router.get("/connection-health", response_model=ConnectionHealthOverview)
def get_connection_health(db: Session = Depends(get_db)):
    """Connection health overview."""
    svc = AdminDashboardService(db)
    return svc.get_connection_health()


@router.get("/rate-limit-status", response_model=RateLimitStatus)
def get_rate_limit_status(db: Session = Depends(get_db)):
    """Rate limit configuration and current usage."""
    svc = AdminDashboardService(db)
    return svc.get_rate_limit_status()
