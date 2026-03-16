"""
Cross-System Integration Endpoints (Week 23 — Task 23.1)

DFMiner ↔ DASM bridge status and reference table listing.

Location: api/v1/endpoints/cross_system.py
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from api.dependencies.auth import get_current_user
from schemas.cross_system_schemas import (
    CrossSystemBridgeStatusResponse,
    DFMinerRefTableListResponse,
    DFMinerRefTableSummary,
)
from services.cross_system_bridge_service import CrossSystemBridgeService
from api.dependencies import get_client_data_session, get_db

router = APIRouter(prefix="/cross-system", tags=["Cross-System Integration"])


@router.get(
    "/dfminer-ref-tables",
    response_model=DFMinerRefTableListResponse,
)
async def list_dfminer_ref_tables(
    active_only: bool = Query(True, description="Only return active ref tables"),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user=Depends(get_current_user),
):
    """List reference tables exported by DFMiner into Client Data DB."""
    svc = CrossSystemBridgeService(db, clientdata_db)
    tables = svc.list_dfminer_ref_tables(active_only=active_only)
    return DFMinerRefTableListResponse(
        total=len(tables),
        tables=[DFMinerRefTableSummary(**t) for t in tables],
    )


@router.get(
    "/bridge-status",
    response_model=CrossSystemBridgeStatusResponse,
)
async def get_bridge_status(
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user=Depends(get_current_user),
):
    """Get aggregate DFMiner ↔ DASM integration bridge status."""
    svc = CrossSystemBridgeService(db, clientdata_db)
    status = svc.get_bridge_status()
    return CrossSystemBridgeStatusResponse(**status)
