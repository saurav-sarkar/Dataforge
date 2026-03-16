"""
Column Alias API Endpoints — CRUD for column name equivalence groups.

NO prefix here — router.py adds /column-aliases.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from schemas.column_alias_schemas import (
    ColumnAliasGroupCreate,
    ColumnAliasGroupUpdate,
    ColumnAliasGroupResponse,
    ColumnAliasEntryBase,
    ColumnAliasEntryResponse,
    AutoMapRequest,
    AutoMapResponse,
)
from services.column_alias_service import ColumnAliasService

router = APIRouter(tags=["Column Aliases"])


@router.get(
    "",
    response_model=list[ColumnAliasGroupResponse],
    summary="List all alias groups with entries",
)
async def list_groups(db: Session = Depends(get_db)):
    svc = ColumnAliasService(db)
    groups = svc.list_groups()
    return [ColumnAliasGroupResponse.model_validate(g) for g in groups]


@router.get(
    "/{group_id}",
    response_model=ColumnAliasGroupResponse,
    summary="Get a single alias group",
)
async def get_group(group_id: UUID, db: Session = Depends(get_db)):
    svc = ColumnAliasService(db)
    group = svc.get_group(group_id)
    if not group:
        raise HTTPException(status_code=404, detail=f"Group {group_id} not found")
    return ColumnAliasGroupResponse.model_validate(group)


@router.post(
    "",
    response_model=ColumnAliasGroupResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create alias group with entries",
)
async def create_group(data: ColumnAliasGroupCreate, db: Session = Depends(get_db)):
    svc = ColumnAliasService(db)
    group = svc.create_group(
        group_name=data.group_name,
        description=data.description,
        entries=data.entries,
    )
    return ColumnAliasGroupResponse.model_validate(group)


@router.put(
    "/{group_id}",
    response_model=ColumnAliasGroupResponse,
    summary="Update alias group name/description",
)
async def update_group(
    group_id: UUID,
    data: ColumnAliasGroupUpdate,
    db: Session = Depends(get_db),
):
    svc = ColumnAliasService(db)
    group = svc.update_group(group_id, data.model_dump(exclude_unset=True))
    if not group:
        raise HTTPException(status_code=404, detail=f"Group {group_id} not found")
    return ColumnAliasGroupResponse.model_validate(group)


@router.delete(
    "/{group_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete alias group (cascades entries)",
)
async def delete_group(group_id: UUID, db: Session = Depends(get_db)):
    svc = ColumnAliasService(db)
    if not svc.delete_group(group_id):
        raise HTTPException(status_code=404, detail=f"Group {group_id} not found")


@router.post(
    "/{group_id}/entries",
    response_model=ColumnAliasEntryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add an entry to a group",
)
async def add_entry(
    group_id: UUID,
    data: ColumnAliasEntryBase,
    db: Session = Depends(get_db),
):
    svc = ColumnAliasService(db)
    entry = svc.add_entry(group_id, data.col_name)
    return ColumnAliasEntryResponse.model_validate(entry)


@router.delete(
    "/{group_id}/entries/{entry_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove an entry from a group",
)
async def remove_entry(
    group_id: UUID,
    entry_id: UUID,
    db: Session = Depends(get_db),
):
    svc = ColumnAliasService(db)
    if not svc.remove_entry(group_id, entry_id):
        raise HTTPException(status_code=404, detail=f"Entry {entry_id} not found in group {group_id}")


@router.post(
    "/auto-map",
    response_model=AutoMapResponse,
    summary="Auto-map file columns into alias thesaurus",
)
async def auto_map_columns(
    data: AutoMapRequest,
    db: Session = Depends(get_db),
):
    """
    Read a profiled file's column names and create alias groups for each
    column not already in the thesaurus. Returns created/skipped counts.
    """
    from src.models.qualification_models import QualificationProfile

    profile = db.query(QualificationProfile).filter(
        QualificationProfile.file_id == data.file_id
    ).first()
    if not profile:
        raise HTTPException(
            status_code=404,
            detail=f"No profile found for file {data.file_id}. Run qualification first.",
        )

    col_profiles = profile.column_profiles or []
    column_names = [cp.get('col_name', '') for cp in col_profiles if cp.get('col_name')]

    if not column_names:
        raise HTTPException(
            status_code=400,
            detail="Profile has no column data to auto-map.",
        )

    svc = ColumnAliasService(db)
    result = svc.auto_map_from_profile(column_names, entity_label=data.entity_label)
    return result
