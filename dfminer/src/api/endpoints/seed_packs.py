"""
DFMiner -- Seed Pack Endpoints
Browse and manage pre-defined entity-to-source-object mappings.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.schemas.seed_pack import (
    SeedPackCreate,
    SeedPackListResponse,
    SeedPackResponse,
    SeedPackUpdate,
)
from src.services.audit_service import AuditService
from src.services.seed_pack_service import SeedPackService

router = APIRouter(prefix="/seed-packs", tags=["seed-packs"])


@router.get("", response_model=SeedPackListResponse)
async def list_seed_packs(
    connector_type: str | None = Query(None),
    entity_code: str | None = Query(None),
    domain: str | None = Query(None),
    category: str | None = Query(None),
    erp_system_id: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List seed pack mappings (filterable)."""
    svc = SeedPackService(db)
    items, total = svc.list(
        connector_type=connector_type,
        entity_code=entity_code,
        domain=domain,
        category=category,
        erp_system_id=erp_system_id,
        skip=skip,
        limit=limit,
    )
    return SeedPackListResponse(
        items=[SeedPackResponse.model_validate(m) for m in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/by-system/{connector_type}", response_model=list[SeedPackResponse])
async def list_by_system(
    connector_type: str,
    domain: str | None = Query(None),
    category: str | None = Query(None),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List seed pack mappings for a specific source system."""
    svc = SeedPackService(db)
    items = svc.get_by_system(connector_type, domain=domain, category=category)
    return [SeedPackResponse.model_validate(m) for m in items]


@router.post("", response_model=SeedPackResponse, status_code=201)
async def create_seed_pack(
    data: SeedPackCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Create a custom seed pack mapping."""
    svc = SeedPackService(db)
    mapping = svc.create(data.model_dump(exclude_unset=True), user_id)
    AuditService(db).log(
        user_id=user_id,
        action="seed_pack.create",
        resource_type="seed_pack_mapping",
        resource_id=mapping.id,
        details={
            "connector_type": mapping.connector_type,
            "entity_code": mapping.entity_code,
            "source_object_name": mapping.source_object_name,
        },
        request=request,
        status="success",
    )
    return SeedPackResponse.model_validate(mapping)


@router.patch("/{mapping_id}", response_model=SeedPackResponse)
async def update_seed_pack(
    mapping_id: str,
    data: SeedPackUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Update a custom seed pack mapping (system mappings are immutable)."""
    svc = SeedPackService(db)
    mapping = svc.update(mapping_id, data.model_dump(exclude_unset=True), user_id)
    AuditService(db).log(
        user_id=user_id,
        action="seed_pack.update",
        resource_type="seed_pack_mapping",
        resource_id=mapping_id,
        details={},
        request=request,
        status="success",
    )
    return SeedPackResponse.model_validate(mapping)


@router.delete("/{mapping_id}", status_code=204)
async def delete_seed_pack(
    mapping_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Delete a custom seed pack mapping (system mappings cannot be deleted)."""
    svc = SeedPackService(db)
    svc.delete(mapping_id)
    AuditService(db).log(
        user_id=user_id,
        action="seed_pack.delete",
        resource_type="seed_pack_mapping",
        resource_id=mapping_id,
        details={},
        request=request,
        status="success",
    )
