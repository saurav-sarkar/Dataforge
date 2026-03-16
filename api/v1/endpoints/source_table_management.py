"""
Source Table Management API Endpoints.

NO prefix here — router.py adds /source-tables.

Endpoints:
  GET    /                       List source tables
  GET    /{id}                   Get table details
  GET    /{id}/data              Paginated table data (rows)
  GET    /{id}/schema            Column definitions (live introspection)
  POST   /{id}/columns           Add new column
  PUT    /{id}/columns/{col}     Rename or change type
  DELETE /{id}/columns/{col}     Drop column
  PUT    /{id}/columns/reorder   Reorder columns
  GET    /{id}/stats             Row count, null stats, etc.
  DELETE /{id}                   Drop table (with confirmation)
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_client_data_session
from schemas.file_promotion_schemas import (
    SourceTableListResponse,
    SourceTableListItem,
    SourceTableDetail,
    SourceTableDataResponse,
    AddColumnRequest,
    RenameColumnRequest,
    ChangeColumnTypeRequest,
    ReorderColumnsRequest,
    SourceTableStatsResponse,
    UpdateRowsRequest,
    UpdateRowsResponse,
    FormatColumnRequest,
    FormatColumnResponse,
)

router = APIRouter(tags=["Source Table Management"])


def _get_service(db, clientdata_db):
    from services.source_table_management_service import SourceTableManagementService
    return SourceTableManagementService(db, clientdata_db)


# ============================================================================
# List / Details
# ============================================================================

@router.get(
    "",
    response_model=SourceTableListResponse,
    summary="List source tables",
)
async def list_source_tables(
    project_id: str = Query(None),
    is_active: bool = Query(True),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    result = svc.list_source_tables(
        project_id=project_id,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )
    return SourceTableListResponse(
        items=[SourceTableListItem(**_serialize_item(i)) for i in result['items']],
        total=result['total'],
        skip=result['skip'],
        limit=result['limit'],
    )


@router.get(
    "/{source_table_id}",
    response_model=SourceTableDetail,
    summary="Get source table details",
)
async def get_table_details(
    source_table_id: str,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    detail = svc.get_table_details(source_table_id)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Source table {source_table_id} not found")
    return SourceTableDetail(**_serialize_item(detail))


# ============================================================================
# Data Preview
# ============================================================================

@router.get(
    "/{source_table_id}/data",
    response_model=SourceTableDataResponse,
    summary="Get paginated table data",
)
async def get_table_data(
    source_table_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=10000),
    search: str = Query(None),
    sort_column: str = Query(None),
    sort_dir: str = Query('asc'),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    try:
        return svc.get_table_data(
            source_table_id=source_table_id,
            page=page,
            page_size=page_size,
            search=search,
            sort_column=sort_column,
            sort_dir=sort_dir,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ============================================================================
# Row Updates
# ============================================================================

@router.patch(
    "/{source_table_id}/rows",
    response_model=UpdateRowsResponse,
    summary="Batch update cells in source table",
)
async def update_rows(
    source_table_id: str,
    req: UpdateRowsRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    try:
        updates = [
            {"row_id": u.row_id, "column": u.column, "value": u.value}
            for u in req.updates
        ]
        count = svc.update_rows(source_table_id, updates)
        return UpdateRowsResponse(updated=count)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/{source_table_id}/format-column",
    response_model=FormatColumnResponse,
    summary="Apply formatting to all rows of a column (server-side)",
)
async def format_column(
    source_table_id: str,
    req: FormatColumnRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    try:
        affected = svc.format_column(source_table_id, req.column, req.operation)
        return FormatColumnResponse(affected=affected)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# Schema Operations
# ============================================================================

@router.get(
    "/{source_table_id}/schema",
    summary="Get live column definitions",
)
async def get_table_schema(
    source_table_id: str,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    try:
        return svc.get_table_schema(source_table_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/{source_table_id}/columns",
    status_code=status.HTTP_201_CREATED,
    summary="Add new column to source table",
)
async def add_column(
    source_table_id: str,
    req: AddColumnRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    try:
        return svc.add_column(
            source_table_id=source_table_id,
            name=req.name,
            data_type=req.data_type,
            nullable=req.nullable,
            default_value=req.default_value,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put(
    "/{source_table_id}/columns/reorder",
    summary="Reorder columns in definitions",
)
async def reorder_columns(
    source_table_id: str,
    req: ReorderColumnsRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    try:
        return svc.reorder_columns(source_table_id, req.ordered_names)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put(
    "/{source_table_id}/columns/{column_name}/rename",
    summary="Rename a column",
)
async def rename_column(
    source_table_id: str,
    column_name: str,
    req: RenameColumnRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    try:
        return svc.rename_column(source_table_id, column_name, req.new_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put(
    "/{source_table_id}/columns/{column_name}/type",
    summary="Change column type",
)
async def change_column_type(
    source_table_id: str,
    column_name: str,
    req: ChangeColumnTypeRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    try:
        return svc.change_column_type(source_table_id, column_name, req.new_type)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete(
    "/{source_table_id}/columns/{column_name}",
    status_code=status.HTTP_200_OK,
    summary="Drop a column from source table",
)
async def drop_column(
    source_table_id: str,
    column_name: str,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    try:
        return svc.drop_column(source_table_id, column_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# Stats
# ============================================================================

@router.get(
    "/{source_table_id}/stats",
    response_model=SourceTableStatsResponse,
    summary="Get table statistics",
)
async def get_table_stats(
    source_table_id: str,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    try:
        return svc.get_table_stats(source_table_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ============================================================================
# Drop Table
# ============================================================================

@router.delete(
    "/{source_table_id}",
    summary="Drop source table",
)
async def drop_table(
    source_table_id: str,
    force: bool = Query(False),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    svc = _get_service(db, clientdata_db)
    result = svc.drop_table(source_table_id, force=force)
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error_message', 'Failed'))
    return result


# ============================================================================
# Helpers
# ============================================================================

def _serialize_item(item: dict) -> dict:
    """Ensure all UUID/datetime fields are serializable."""
    import json
    result = {}
    for k, v in item.items():
        if hasattr(v, 'hex'):  # UUID
            result[k] = str(v)
        elif hasattr(v, 'isoformat'):  # datetime
            result[k] = v.isoformat()
        elif isinstance(v, str):
            result[k] = v
        elif isinstance(v, (list, dict)):
            result[k] = v
        else:
            result[k] = v
    return result
