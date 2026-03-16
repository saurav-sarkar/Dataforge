"""
DFMiner — Schema Browser API Endpoints
Live introspection of Oracle Fusion schema metadata.
"""
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.schemas.schema import (
    SchemaTablesResponse,
    SchemaColumnsResponse,
    SchemaIndexResponse,
    SchemaPackagesResponse,
    AutocompleteResponse,
)
from src.services.audit_service import AuditService
from src.services.schema_service import SchemaService

router = APIRouter(tags=["schema"])


@router.get(
    "/schema/{connection_id}/tables",
    response_model=SchemaTablesResponse,
)
async def list_tables(
    connection_id: str,
    request: Request,
    search: str | None = Query(None, description="Search filter (table name prefix)"),
    include_views: bool = Query(False, description="Include views in results"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List tables (and optionally views) from the connected Oracle pod."""
    svc = SchemaService(db)
    result = svc.list_tables(
        connection_id, user_id, search=search, include_views=include_views
    )
    AuditService(db).log(
        user_id=user_id,
        action="schema.list_tables",
        resource_type="connection",
        resource_id=connection_id,
        details={
            "search": search,
            "include_views": include_views,
            "result_count": result.total,
            "cached": result.cached,
        },
        request=request,
        status="success",
    )
    return result


@router.get(
    "/schema/{connection_id}/tables/{table_name}/columns",
    response_model=SchemaColumnsResponse,
)
async def list_columns(
    connection_id: str,
    table_name: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List columns for a specific table or view."""
    svc = SchemaService(db)
    return svc.list_columns(connection_id, user_id, table_name)


@router.get(
    "/schema/{connection_id}/tables/{table_name}/indexes",
    response_model=SchemaIndexResponse,
)
async def list_indexes(
    connection_id: str,
    table_name: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List indexes for a specific table (empty on Fusion Cloud SaaS)."""
    svc = SchemaService(db)
    return svc.list_indexes(connection_id, user_id, table_name)


@router.get(
    "/schema/{connection_id}/packages",
    response_model=SchemaPackagesResponse,
)
async def list_packages(
    connection_id: str,
    request: Request,
    search: str | None = Query(None, description="Search filter (object name)"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List packages, procedures, and functions (empty on Fusion Cloud SaaS)."""
    svc = SchemaService(db)
    result = svc.list_packages(connection_id, user_id, search=search)
    AuditService(db).log(
        user_id=user_id,
        action="schema.list_packages",
        resource_type="connection",
        resource_id=connection_id,
        details={
            "search": search,
            "result_count": result.total,
            "cached": result.cached,
        },
        request=request,
        status="success",
    )
    return result


@router.get(
    "/schema/{connection_id}/autocomplete",
    response_model=AutocompleteResponse,
)
async def autocomplete(
    connection_id: str,
    q: str = Query("", description="Search prefix"),
    table: str | None = Query(None, description="Table context for column suggestions"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Get autocomplete suggestions for the SQL editor."""
    svc = SchemaService(db)
    return svc.autocomplete(connection_id, user_id, q, table_context=table)


@router.post(
    "/schema/{connection_id}/refresh",
    response_model=SchemaTablesResponse,
)
async def refresh_schema(
    connection_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Force refresh the schema cache for a connection."""
    svc = SchemaService(db)
    result = svc.refresh_cache(connection_id, user_id)
    AuditService(db).log(
        user_id=user_id,
        action="schema.refresh",
        resource_type="connection",
        resource_id=connection_id,
        details={"result_count": result.total},
        request=request,
        status="success",
    )
    return result
