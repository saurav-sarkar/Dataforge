"""
Wave-Entity Assignment Endpoints
REST API routes for assigning Entity Types to Waves.

Routes are nested under /waves/{wave_id}/entities to reflect the hierarchy.
"""

from typing import Optional, List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.core.database import get_db
from services.wave_entity_assignment_service import WaveEntityAssignmentService
from schemas.wave_entity_assignment import (
    WaveEntityAssignmentCreate,
    WaveEntityAssignmentBulkCreate,
    WaveEntityAssignmentUpdate,
    WaveEntityAssignmentResponse,
    WaveEntityAssignmentListResponse,
    AvailableEntityTypeResponse,
    WaveEntityTreeNode,
    WaveScopeSummary,
)

router = APIRouter()


# ─── List entities assigned to a wave ─────────────────────────────────────────

@router.get(
    "/{wave_id}/entities",
    response_model=WaveEntityAssignmentListResponse,
    summary="List entities assigned to a wave",
    description="Get all entity types assigned to a specific wave with enriched details.",
)
def list_wave_entities(
    wave_id: str,
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status: active|inactive|completed"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return WaveEntityAssignmentService.list_wave_entities(
        db=db, wave_id=wave_id, status_filter=status_filter, skip=skip, limit=limit
    )


# ─── Assign an entity to a wave ───────────────────────────────────────────────

@router.post(
    "/{wave_id}/entities",
    response_model=WaveEntityAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Assign an entity type to a wave",
    description=(
        "Assign a global entity type to a specific wave. "
        "Sub-entities of assigned parent entities are automatically included. "
        "Optionally scope to a specific OpCo (NULL = all OpCos)."
    ),
)
def assign_entity_to_wave(
    wave_id: str,
    data: WaveEntityAssignmentCreate,
    db: Session = Depends(get_db),
):
    assignment = WaveEntityAssignmentService.assign_entity(
        db=db, wave_id=wave_id, data=data
    )
    return WaveEntityAssignmentService._enrich_response(assignment)


# ─── Bulk assign entities to a wave ───────────────────────────────────────────

@router.post(
    "/{wave_id}/entities/bulk",
    response_model=list[WaveEntityAssignmentResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Bulk assign entity types to a wave",
    description="Assign multiple entity types to a wave at once. Duplicates are skipped.",
)
def bulk_assign_entities_to_wave(
    wave_id: str,
    data: WaveEntityAssignmentBulkCreate,
    db: Session = Depends(get_db),
):
    assignments = WaveEntityAssignmentService.bulk_assign_entities(
        db=db,
        wave_id=wave_id,
        entity_type_ids=data.entity_type_ids,
        operating_company_id=data.operating_company_id,
        scope_notes=data.scope_notes,
    )
    return [WaveEntityAssignmentService._enrich_response(a) for a in assignments]


# ─── Update a wave-entity assignment ──────────────────────────────────────────

@router.put(
    "/{wave_id}/entities/{entity_type_id}",
    response_model=WaveEntityAssignmentResponse,
    summary="Update a wave-entity assignment",
    description="Update assignment properties: status, priority, scope notes, target record count.",
)
def update_wave_entity_assignment(
    wave_id: str,
    entity_type_id: str,
    data: WaveEntityAssignmentUpdate,
    db: Session = Depends(get_db),
):
    assignment = WaveEntityAssignmentService.update_assignment(
        db=db, wave_id=wave_id, entity_type_id=entity_type_id, data=data
    )
    return WaveEntityAssignmentService._enrich_response(assignment)


# ─── Remove an entity from a wave ─────────────────────────────────────────────

@router.delete(
    "/{wave_id}/entities/{entity_type_id}",
    summary="Remove an entity from a wave",
    description=(
        "Remove the entity assignment. Blocked if batches exist for this wave+entity. "
        "Use PUT to set status to 'inactive' instead."
    ),
)
def remove_entity_from_wave(
    wave_id: str,
    entity_type_id: str,
    db: Session = Depends(get_db),
):
    return WaveEntityAssignmentService.remove_entity(
        db=db, wave_id=wave_id, entity_type_id=entity_type_id
    )


# ─── List available entities (not yet assigned) ───────────────────────────────

@router.get(
    "/{wave_id}/entities/available",
    response_model=list[AvailableEntityTypeResponse],
    summary="List available entity types for a wave",
    description="List global entity types not yet assigned to this wave.",
)
def list_available_entities(
    wave_id: str,
    erp_system_ids: Optional[List[str]] = Query(None, description="Filter by ERP system IDs (comma-separated)"),
    db: Session = Depends(get_db),
):
    return WaveEntityAssignmentService.list_available_entities(
        db=db, wave_id=wave_id, erp_system_ids=erp_system_ids
    )


# ─── Hierarchical tree view ───────────────────────────────────────────────────

@router.get(
    "/{wave_id}/entities/tree",
    response_model=list[WaveEntityTreeNode],
    summary="Tree view of assigned entities with sub-entities",
    description=(
        "Returns a hierarchical tree of assigned entities. "
        "Parent entities appear at top level; sub-entities auto-appear as children."
    ),
)
def get_wave_entity_tree(
    wave_id: str,
    db: Session = Depends(get_db),
):
    return WaveEntityAssignmentService.get_wave_entity_tree(db=db, wave_id=wave_id)


# ─── Wave scope summary ───────────────────────────────────────────────────────

@router.get(
    "/{wave_id}/scope-summary",
    response_model=WaveScopeSummary,
    summary="Get wave scope summary",
    description="Full summary of wave scope: OpCo count, entity count, sub-entity count, batch/file counts.",
)
def get_wave_scope_summary(
    wave_id: str,
    db: Session = Depends(get_db),
):
    return WaveEntityAssignmentService.get_wave_scope_summary(db=db, wave_id=wave_id)
