"""
Wave-OpCo Assignment Endpoints
REST API routes for assigning Operating Companies to Waves.

Routes are nested under /waves/{wave_id}/opcos to reflect the hierarchy.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.core.database import get_db
from services.wave_opco_assignment_service import WaveOpCoAssignmentService
from schemas.wave_opco_assignment import (
    WaveOpCoAssignmentCreate,
    WaveOpCoAssignmentBulkCreate,
    WaveOpCoAssignmentUpdate,
    WaveOpCoAssignmentResponse,
    WaveOpCoAssignmentListResponse,
    AvailableOpCoResponse,
)

router = APIRouter()


# ─── List OpCos assigned to a wave ────────────────────────────────────────────

@router.get(
    "/{wave_id}/opcos",
    response_model=WaveOpCoAssignmentListResponse,
    summary="List OpCos assigned to a wave",
    description="Get all operating companies assigned to a specific wave.",
)
def list_wave_opcos(
    wave_id: str,
    active_only: bool = Query(False, description="Only return active assignments"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return WaveOpCoAssignmentService.list_wave_opcos(
        db=db, wave_id=wave_id, active_only=active_only, skip=skip, limit=limit
    )


# ─── Assign an OpCo to a wave ─────────────────────────────────────────────────

@router.post(
    "/{wave_id}/opcos",
    response_model=WaveOpCoAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Assign an OpCo to a wave",
    description=(
        "Assign an operating company to a specific wave. "
        "The OpCo must belong to the same project as the wave."
    ),
)
def assign_opco_to_wave(
    wave_id: str,
    data: WaveOpCoAssignmentCreate,
    db: Session = Depends(get_db),
):
    assignment = WaveOpCoAssignmentService.assign_opco(
        db=db, wave_id=wave_id, data=data
    )
    return WaveOpCoAssignmentService._enrich_response(assignment)


# ─── Bulk assign OpCos to a wave ──────────────────────────────────────────────

@router.post(
    "/{wave_id}/opcos/bulk",
    response_model=list[WaveOpCoAssignmentResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Bulk assign OpCos to a wave",
    description="Assign multiple operating companies to a wave at once. Duplicates are skipped.",
)
def bulk_assign_opcos_to_wave(
    wave_id: str,
    data: WaveOpCoAssignmentBulkCreate,
    db: Session = Depends(get_db),
):
    assignments = WaveOpCoAssignmentService.bulk_assign_opcos(
        db=db, wave_id=wave_id, opco_ids=data.operating_company_ids, notes=data.notes
    )
    return [WaveOpCoAssignmentService._enrich_response(a) for a in assignments]


# ─── Update a wave-opco assignment ────────────────────────────────────────────

@router.put(
    "/{wave_id}/opcos/{opco_id}",
    response_model=WaveOpCoAssignmentResponse,
    summary="Update a wave-opco assignment",
    description="Update assignment properties like active/inactive toggle and notes.",
)
def update_wave_opco_assignment(
    wave_id: str,
    opco_id: str,
    data: WaveOpCoAssignmentUpdate,
    db: Session = Depends(get_db),
):
    assignment = WaveOpCoAssignmentService.update_assignment(
        db=db, wave_id=wave_id, opco_id=opco_id, data=data
    )
    return WaveOpCoAssignmentService._enrich_response(assignment)


# ─── Remove an OpCo from a wave ───────────────────────────────────────────────

@router.delete(
    "/{wave_id}/opcos/{opco_id}",
    summary="Remove an OpCo from a wave",
    description=(
        "Remove the assignment. Blocked if batches exist for this wave+OpCo. "
        "Use PUT to deactivate instead."
    ),
)
def remove_opco_from_wave(
    wave_id: str,
    opco_id: str,
    db: Session = Depends(get_db),
):
    return WaveOpCoAssignmentService.remove_opco(db=db, wave_id=wave_id, opco_id=opco_id)


# ─── List available OpCos (not yet assigned) ──────────────────────────────────

@router.get(
    "/{wave_id}/opcos/available",
    response_model=list[AvailableOpCoResponse],
    summary="List available OpCos for a wave",
    description="List project operating companies not yet assigned to this wave.",
)
def list_available_opcos(
    wave_id: str,
    db: Session = Depends(get_db),
):
    return WaveOpCoAssignmentService.list_available_opcos(db=db, wave_id=wave_id)
