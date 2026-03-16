"""
DFMiner -- Source Connector Endpoints
CRUD + test connectivity + schema browsing for universal source connectors.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from src.adapters import list_adapters
from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.schemas.source_connector import (
    ConnectionTestResponse,
    ConnectorTypeInfo,
    SchemaColumnsResponse,
    SchemaTablesResponse,
    SourceConnectorCreate,
    SourceConnectorListResponse,
    SourceConnectorResponse,
    SourceConnectorUpdate,
)
from src.services.audit_service import AuditService
from src.services.source_connector_service import SourceConnectorService

router = APIRouter(prefix="/source-connectors", tags=["source-connectors"])


@router.get("/types", response_model=list[ConnectorTypeInfo])
async def list_connector_types():
    """List all registered connector/adapter types."""
    return list_adapters()


@router.post("", response_model=SourceConnectorResponse, status_code=201)
async def create_connector(
    data: SourceConnectorCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Create a new source connector."""
    svc = SourceConnectorService(db)
    conn = svc.create(data.model_dump(exclude_unset=True), user_id)
    AuditService(db).log(
        user_id=user_id,
        action="source_connector.create",
        resource_type="source_connector",
        resource_id=conn.id,
        details={"name": conn.name, "connector_type": conn.connector_type},
        request=request,
        status="success",
    )
    return SourceConnectorResponse.model_validate(conn)


@router.get("", response_model=SourceConnectorListResponse)
async def list_connectors(
    project_id: str | None = Query(None),
    connector_type: str | None = Query(None),
    is_active: bool | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List source connectors."""
    svc = SourceConnectorService(db)
    items, total = svc.list(
        project_id=project_id,
        connector_type=connector_type,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )
    return SourceConnectorListResponse(
        items=[SourceConnectorResponse.model_validate(c) for c in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{connector_id}", response_model=SourceConnectorResponse)
async def get_connector(
    connector_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Get a source connector by ID."""
    svc = SourceConnectorService(db)
    return SourceConnectorResponse.model_validate(svc.get(connector_id))


@router.patch("/{connector_id}", response_model=SourceConnectorResponse)
async def update_connector(
    connector_id: str,
    data: SourceConnectorUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Update a source connector."""
    svc = SourceConnectorService(db)
    conn = svc.update(connector_id, data.model_dump(exclude_unset=True), user_id)
    AuditService(db).log(
        user_id=user_id,
        action="source_connector.update",
        resource_type="source_connector",
        resource_id=conn.id,
        details={"name": conn.name},
        request=request,
        status="success",
    )
    return SourceConnectorResponse.model_validate(conn)


@router.delete("/{connector_id}", status_code=204)
async def delete_connector(
    connector_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Delete a source connector."""
    svc = SourceConnectorService(db)
    svc.delete(connector_id)
    AuditService(db).log(
        user_id=user_id,
        action="source_connector.delete",
        resource_type="source_connector",
        resource_id=connector_id,
        details={},
        request=request,
        status="success",
    )


@router.post("/{connector_id}/test", response_model=ConnectionTestResponse)
async def test_connector(
    connector_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Test connectivity for a source connector."""
    svc = SourceConnectorService(db)
    result = svc.test_connection(connector_id, user_id)
    AuditService(db).log(
        user_id=user_id,
        action="source_connector.test",
        resource_type="source_connector",
        resource_id=connector_id,
        details={"success": result["success"], "latency_ms": result.get("latency_ms")},
        request=request,
        status="success" if result["success"] else "failed",
    )
    return ConnectionTestResponse(**result)


@router.get("/{connector_id}/schema/tables", response_model=SchemaTablesResponse)
async def browse_tables(
    connector_id: str,
    search: str | None = Query(None, max_length=200),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Browse available tables/objects in the source system."""
    svc = SourceConnectorService(db)
    return SchemaTablesResponse(**svc.get_tables(connector_id, search))


@router.get(
    "/{connector_id}/schema/columns/{table_name:path}",
    response_model=SchemaColumnsResponse,
)
async def browse_columns(
    connector_id: str,
    table_name: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Get column metadata for a specific table/object."""
    svc = SourceConnectorService(db)
    return SchemaColumnsResponse(**svc.get_columns(connector_id, table_name))
