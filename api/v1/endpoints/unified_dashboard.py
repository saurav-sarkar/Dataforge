"""
Unified AI Dashboard Endpoints (Week 23 — Task 23.2)

Combined DFMiner + DASM AI analytics dashboard.

Location: api/v1/endpoints/unified_dashboard.py
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from api.dependencies.auth import get_current_user
from schemas.unified_dashboard_schemas import (
    DASMAIMappingMetrics,
    DFMinerAIMetrics,
    UnifiedAIDashboardResponse,
)
from services.unified_dashboard_service import UnifiedDashboardService
from api.dependencies import get_client_data_session, get_db

router = APIRouter(prefix="/ai-dashboard", tags=["Unified AI Dashboard"])


@router.get(
    "/unified",
    response_model=UnifiedAIDashboardResponse,
)
async def get_unified_dashboard(
    days: int = Query(30, ge=1, le=365, description="Period in days"),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user=Depends(get_current_user),
):
    """Get unified AI dashboard combining DFMiner + DASM metrics."""
    svc = UnifiedDashboardService(db, clientdata_db)
    result = svc.get_dashboard(days=days)
    return UnifiedAIDashboardResponse(**result)


@router.get(
    "/dfminer-metrics",
    response_model=DFMinerAIMetrics,
)
async def get_dfminer_metrics(
    days: int = Query(30, ge=1, le=365, description="Period in days"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get DFMiner AI query engine metrics."""
    svc = UnifiedDashboardService(db)
    metrics = svc._get_dfminer_metrics(days=days)
    return DFMinerAIMetrics(**metrics)


@router.get(
    "/dasm-mapping-metrics",
    response_model=DASMAIMappingMetrics,
)
async def get_dasm_mapping_metrics(
    days: int = Query(30, ge=1, le=365, description="Period in days"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get DASM AI mapping suggestion metrics."""
    svc = UnifiedDashboardService(db)
    metrics = svc._get_dasm_metrics(days=days)
    return DASMAIMappingMetrics(**metrics)
