"""
Load Orchestration Endpoints — Phase 6: Parent-Child Load Orchestration
Entity-wise sequenced loading with dependency resolution.
"""
import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.core.database import get_platform_db, get_client_data_db
from schemas.load_orchestration_schemas import (
    LoadSequenceResponse,
    LoadSequenceEntityResponse,
    StartOrchestrationRequest,
    OrchestrationResponse,
    OrchestrationStatusResponse,
)
from services.load_orchestration_service import LoadOrchestrationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/load-orchestrations", tags=["Load Orchestration"])


@router.get("/sequence", response_model=LoadSequenceResponse)
def get_load_sequence(
    project_id: UUID = Query(..., description="Project ID"),
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
):
    """
    Get entity load sequence for a project.
    Returns endpoints sorted by load_sequence with load table details,
    pending record counts, and dependency info.
    """
    service = LoadOrchestrationService(platform_db, clientdata_db)
    entities = service.get_load_sequence(project_id)
    return LoadSequenceResponse(
        project_id=project_id,
        entities=[LoadSequenceEntityResponse(**e) for e in entities],
        total=len(entities),
    )


@router.post("", response_model=OrchestrationResponse)
def start_orchestration(
    request: StartOrchestrationRequest,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
):
    """
    Start orchestrated multi-entity load.
    Builds dependency graph, dispatches Celery task for sequential execution.
    Parent loads execute first, Oracle IDs cascade to child load tables.
    """
    service = LoadOrchestrationService(platform_db, clientdata_db)
    result = service.start_orchestration(
        project_id=request.project_id,
        entity_ids=request.entity_ids,
        execution_mode=request.execution_mode,
        batch_size=request.batch_size,
        dry_run=request.dry_run,
        skip_approval_check=request.skip_approval_check,
    )
    return OrchestrationResponse(**result)


@router.get("/{orchestration_id}/status", response_model=OrchestrationStatusResponse)
def get_orchestration_status(
    orchestration_id: str,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
):
    """Get orchestration progress (polls Celery task state)."""
    service = LoadOrchestrationService(platform_db, clientdata_db)
    result = service.get_orchestration_status(orchestration_id)
    return OrchestrationStatusResponse(**result)


@router.post("/{orchestration_id}/cancel")
def cancel_orchestration(
    orchestration_id: str,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
):
    """Cancel a running orchestration (revokes the Celery task)."""
    from src.workers.celery_app import celery_app
    celery_app.control.revoke(orchestration_id, terminate=True)
    return {"orchestration_id": orchestration_id, "status": "cancelled"}
