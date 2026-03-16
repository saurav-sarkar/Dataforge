"""
DFMiner — Connection CRUD Endpoints
All mutating actions are audit-logged.
Supports universal connection types (Oracle Fusion, PostgreSQL, MSSQL, etc.).
"""
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.schemas.connection import (
    ConnectionCreate,
    ConnectionUpdate,
    ConnectionResponse,
    ConnectionTestResponse,
    ConnectionFromConfig,
    OracleConfigSummary,
    SchemaBrowseTablesResponse,
    SchemaBrowseColumnsResponse,
    SchemaTableItem,
    SchemaColumnItem,
)
from src.services.audit_service import AuditService
from src.services.connection_service import ConnectionService, list_oracle_configs

router = APIRouter(prefix="/connections", tags=["connections"])


@router.get("/oracle-configs", response_model=list[OracleConfigSummary])
async def get_oracle_configs(
    db: Session = Depends(get_db),
    _user_id: str = Depends(get_current_user_id),
):
    """List available Oracle API configs from Platform DB (no secrets)."""
    return list_oracle_configs(db)


@router.post("/from-config", response_model=ConnectionResponse, status_code=201)
async def create_from_config(
    data: ConnectionFromConfig,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Create a DFMiner connection from an existing Oracle API config."""
    svc = ConnectionService(db)
    conn = svc.create_from_config(data, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="connection.create",
        resource_type="connection",
        resource_id=conn.id,
        details={
            "name": conn.name,
            "pod_url": conn.pod_url,
            "oracle_config_id": data.oracle_config_id,
            "source": "from_config",
        },
        request=request,
    )

    return ConnectionResponse.model_validate(conn)


@router.post("", response_model=ConnectionResponse, status_code=201)
async def create_connection(
    data: ConnectionCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    conn = svc.create(data, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="connection.create",
        resource_type="connection",
        resource_id=conn.id,
        details={
            "name": conn.name,
            "connector_type": conn.connector_type,
            "environment": conn.environment,
            "auth_type": conn.auth_type,
        },
        request=request,
    )

    return ConnectionResponse.model_validate(conn)


@router.get("", response_model=list[ConnectionResponse])
async def list_connections(
    project_id: str | None = Query(None),
    connector_type: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    connections = svc.list(
        user_id, project_id=project_id, connector_type=connector_type,
        skip=skip, limit=limit,
    )
    return [ConnectionResponse.model_validate(c) for c in connections]


@router.get("/{connection_id}", response_model=ConnectionResponse)
async def get_connection(
    connection_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    conn = svc.get(connection_id, user_id)
    return ConnectionResponse.model_validate(conn)


@router.put("/{connection_id}", response_model=ConnectionResponse)
async def update_connection(
    connection_id: str,
    data: ConnectionUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    conn = svc.update(connection_id, data, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="connection.update",
        resource_type="connection",
        resource_id=conn.id,
        details={
            "name": conn.name,
            "fields_changed": list(data.model_dump(exclude_unset=True).keys()),
        },
        request=request,
    )

    return ConnectionResponse.model_validate(conn)


@router.delete("/{connection_id}", status_code=204)
async def delete_connection(
    connection_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    conn = svc.get(connection_id, user_id)
    conn_name = conn.name

    svc.delete(connection_id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="connection.delete",
        resource_type="connection",
        resource_id=connection_id,
        details={"name": conn_name},
        request=request,
    )


@router.post("/{connection_id}/test", response_model=ConnectionTestResponse)
async def test_connection(
    connection_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    result = svc.test(connection_id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="connection.test",
        resource_type="connection",
        resource_id=connection_id,
        connection_id=connection_id,
        details={
            "success": result.success,
            "duration_ms": result.duration_ms,
        },
        request=request,
        status="success" if result.success else "failed",
        error_message=result.message if not result.success else None,
    )

    # Auto-trigger Vanna AI training on successful connection test
    if result.success:
        try:
            from src.core.config import settings
            if settings.VANNA_ENABLED:
                from src.workers.training_tasks import train_vanna_all_task
                task = train_vanna_all_task.delay(connection_id, user_id)
                result.vanna_training_task_id = task.id
        except Exception:
            pass  # Don't fail test because training couldn't be queued

    return result


# ─── Schema Browse Endpoints ───────────────────────────────────────────────
# These use the adapter framework to browse tables/columns for any connection type.
# For Oracle Fusion, the existing BIP schema cache is preferred (see schema endpoints).
# These endpoints are the fallback / universal option.


@router.get(
    "/{connection_id}/schema/tables",
    response_model=SchemaBrowseTablesResponse,
)
async def browse_schema_tables(
    connection_id: str,
    search: str | None = Query(None, max_length=200),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Browse tables in a connection's source system via adapter."""
    svc = ConnectionService(db)
    conn = svc.get(connection_id, user_id)

    from src.adapters import get_adapter
    params = svc.build_adapter_params(conn)
    adapter = get_adapter(conn.connector_type, params)

    try:
        schema_info = adapter.get_tables(search=search)
    finally:
        adapter.close()

    tables = [
        SchemaTableItem(
            name=t["name"],
            type=t.get("type", "TABLE"),
            schema_name=t.get("schema"),
            row_estimate=t.get("row_estimate"),
            comment=t.get("comment"),
        )
        for t in schema_info.tables
    ]

    return SchemaBrowseTablesResponse(
        tables=tables,
        total_count=schema_info.total_count,
    )


@router.get(
    "/{connection_id}/schema/columns/{table_name}",
    response_model=SchemaBrowseColumnsResponse,
)
async def browse_schema_columns(
    connection_id: str,
    table_name: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Browse columns for a specific table via adapter."""
    svc = ConnectionService(db)
    conn = svc.get(connection_id, user_id)

    from src.adapters import get_adapter
    params = svc.build_adapter_params(conn)
    adapter = get_adapter(conn.connector_type, params)

    try:
        col_info = adapter.get_columns(table_name)
    finally:
        adapter.close()

    columns = [
        SchemaColumnItem(
            name=c["name"],
            data_type=c.get("data_type", "TEXT"),
            nullable=c.get("nullable", True),
            max_length=c.get("max_length"),
            comment=c.get("comment"),
        )
        for c in col_info.columns
    ]

    return SchemaBrowseColumnsResponse(
        table_name=col_info.table_name,
        columns=columns,
    )
