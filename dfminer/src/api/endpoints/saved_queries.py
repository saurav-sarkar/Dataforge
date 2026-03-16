"""
DFMiner — Saved Queries Endpoints
CRUD for user-saved SQL queries.
"""
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.schemas.saved_query import (
    SavedQueryCreate,
    SavedQueryUpdate,
    SavedQueryResponse,
)
from src.services.audit_service import AuditService
from src.services.saved_query_service import SavedQueryService

router = APIRouter(prefix="/saved-queries", tags=["saved-queries"])


@router.post("", response_model=SavedQueryResponse, status_code=201)
async def create_saved_query(
    data: SavedQueryCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = SavedQueryService(db)
    record = svc.create(data, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="query.save",
        resource_type="saved_query",
        resource_id=record.id,
        connection_id=data.connection_id,
        details={"name": record.name, "folder": record.folder},
        request=request,
    )

    return SavedQueryResponse.model_validate(record)


@router.get("", response_model=list[SavedQueryResponse])
async def list_saved_queries(
    folder: str | None = Query(None),
    connection_id: str | None = Query(None),
    include_shared: bool = Query(False),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = SavedQueryService(db)
    return [
        SavedQueryResponse.model_validate(q)
        for q in svc.list(
            user_id, folder=folder, connection_id=connection_id,
            include_shared=include_shared,
        )
    ]


@router.get("/{query_id}", response_model=SavedQueryResponse)
async def get_saved_query(
    query_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = SavedQueryService(db)
    return SavedQueryResponse.model_validate(svc.get(query_id, user_id))


@router.put("/{query_id}", response_model=SavedQueryResponse)
async def update_saved_query(
    query_id: str,
    data: SavedQueryUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = SavedQueryService(db)
    record = svc.update(query_id, data, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="query.save",
        resource_type="saved_query",
        resource_id=record.id,
        details={"name": record.name, "fields_changed": list(data.model_dump(exclude_unset=True).keys())},
        request=request,
    )

    return SavedQueryResponse.model_validate(record)


@router.delete("/{query_id}", status_code=204)
async def delete_saved_query(
    query_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = SavedQueryService(db)
    record = svc.get(query_id, user_id)
    name = record.name
    svc.delete(query_id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="query.delete",
        resource_type="saved_query",
        resource_id=query_id,
        details={"name": name},
        request=request,
    )
