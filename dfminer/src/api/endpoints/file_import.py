"""
DFMiner — File Import Endpoints
Upload csv/xlsx/xls → parse → preview → export to ref/source tables.
"""
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_client_data_db, get_db
from src.schemas.export import SaveAsRefTableResponse, SaveAsSourceTableResponse
from src.schemas.file_import import (
    CreateRefTableFromFileRequest,
    CreateSourceTableFromFileRequest,
    FileImportListResponse,
    FileImportPreviewResponse,
    FileImportResponse,
)
from src.services.audit_service import AuditService
from src.services.file_import_service import FileImportService
from src.services.ref_table_service import RefTableService
from src.services.source_extraction_service import SourceExtractionService

router = APIRouter(prefix="/file-imports", tags=["file-imports"])


@router.post("", response_model=FileImportResponse, status_code=201)
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    sheet_name: str | None = Form(None),
    display_name: str | None = Form(None),
    description: str | None = Form(None),
    save_to_minio: bool = Form(False),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Upload and parse a file (csv, xlsx, xls)."""
    svc = FileImportService(db)
    result = await svc.upload_and_parse(
        file=file,
        user_id=user_id,
        sheet_name=sheet_name,
        display_name=display_name,
        description=description,
        save_to_minio=save_to_minio,
    )

    AuditService(db).log(
        user_id=user_id,
        action="file_import.upload",
        resource_type="file_import",
        resource_id=result["id"],
        connection_id=None,
        details={
            "filename": result["original_filename"],
            "format": result["file_format"],
            "row_count": result["row_count"],
            "column_count": result["column_count"],
            "save_to_minio": save_to_minio,
        },
        request=request,
        status="success",
    )

    return FileImportResponse(**result)


@router.get("", response_model=FileImportListResponse)
async def list_imports(
    status_filter: str | None = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List file imports for the current user."""
    svc = FileImportService(db)
    return svc.list_imports(user_id=user_id, status_filter=status_filter, skip=skip, limit=limit)


@router.get("/{import_id}", response_model=FileImportResponse)
async def get_import(
    import_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Get a single file import detail."""
    svc = FileImportService(db)
    record = svc.get_import(import_id, user_id)
    columns = record.result_data.get("columns", []) if record.result_data else []
    return FileImportResponse(
        id=record.id,
        original_filename=record.original_filename,
        file_format=record.file_format,
        file_size_bytes=record.file_size_bytes,
        status=record.status,
        row_count=record.row_count,
        column_count=record.column_count,
        columns=columns,
        sheet_name=record.sheet_name,
        minio_object_key=record.minio_object_key,
        display_name=record.display_name,
        message="",
    )


@router.get("/{import_id}/preview", response_model=FileImportPreviewResponse)
async def preview_import(
    import_id: str,
    rows: int = Query(100, ge=1, le=5000, alias="rows"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Preview first N rows of a file import."""
    svc = FileImportService(db)
    record = svc.get_import(import_id, user_id)
    if not record.result_data:
        return FileImportPreviewResponse(
            id=record.id,
            original_filename=record.original_filename,
            columns=[],
            rows=[],
            total_rows=0,
            preview_rows=0,
        )

    all_columns = record.result_data.get("columns", [])
    all_rows = record.result_data.get("rows", [])
    preview = all_rows[:rows]

    return FileImportPreviewResponse(
        id=record.id,
        original_filename=record.original_filename,
        columns=all_columns,
        rows=preview,
        total_rows=len(all_rows),
        preview_rows=len(preview),
    )


@router.delete("/{import_id}", status_code=204)
async def delete_import(
    import_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Delete a file import."""
    svc = FileImportService(db)
    svc.delete_import(import_id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="file_import.delete",
        resource_type="file_import",
        resource_id=import_id,
        connection_id=None,
        details={},
        request=request,
        status="success",
    )


@router.post("/{import_id}/to-reference-table", response_model=SaveAsRefTableResponse)
async def create_ref_table_from_file(
    import_id: str,
    req: CreateRefTableFromFileRequest,
    request: Request,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_db),
    user_id: str = Depends(get_current_user_id),
):
    """Create a reference table from an uploaded file's parsed data."""
    fi_svc = FileImportService(db)
    record = fi_svc.get_import(import_id, user_id)

    if record.status != "parsed":
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File import is not parsed (status: {record.status})",
        )
    if not record.result_data:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File import has no result data",
        )

    columns = record.result_data.get("columns", [])
    rows = record.result_data.get("rows", [])

    ref_svc = RefTableService(db, clientdata_db)
    result = ref_svc.create_reference_table_from_data(
        columns=columns,
        rows=rows,
        table_name=req.table_name,
        user_id=user_id,
        project_id=req.project_id,
        display_name=req.display_name,
        description=req.description,
        key_columns=req.key_columns,
        oracle_environment=req.oracle_environment,
        wave_id=req.wave_id,
        operating_company_id=req.operating_company_id,
        batch_id=req.batch_id,
        sub_entity_id=req.sub_entity_id,
        entity_type_id=req.entity_type_id,
        erp_system_id=req.erp_system_id,
        connector_type=req.connector_type,
        source_system_name=req.source_system_name,
    )

    # Mark file import as exported
    record.status = "exported"
    db.flush()

    AuditService(db).log(
        user_id=user_id,
        action="file_import.to_reference_table",
        resource_type="reference_table",
        resource_id=result["ref_table_id"],
        connection_id=None,
        details={
            "file_import_id": import_id,
            "table_name": result["table_name"],
            "project_id": req.project_id,
            "is_global": req.project_id is None,
            "column_count": result["column_count"],
            "row_count": result["row_count"],
        },
        request=request,
        status="success",
    )

    return SaveAsRefTableResponse(**result)


@router.post("/{import_id}/to-source-table", response_model=SaveAsSourceTableResponse)
async def create_source_table_from_file(
    import_id: str,
    req: CreateSourceTableFromFileRequest,
    request: Request,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_db),
    user_id: str = Depends(get_current_user_id),
):
    """Create a source table from an uploaded file's parsed data."""
    fi_svc = FileImportService(db)
    record = fi_svc.get_import(import_id, user_id)

    if record.status not in ("parsed", "exported"):
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File import is not ready (status: {record.status})",
        )
    if not record.result_data:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File import has no result data",
        )

    columns = record.result_data.get("columns", [])
    rows = record.result_data.get("rows", [])

    src_svc = SourceExtractionService(db, clientdata_db)
    result = src_svc.create_source_table_from_data(
        columns=columns,
        rows=rows,
        project_id=req.project_id,
        entity_code=req.entity_code,
        user_id=user_id,
        entity_type_id=req.entity_type_id,
        table_name_override=req.table_name_override,
        display_name=req.display_name,
        description=req.description,
        wave_id=req.wave_id,
        operating_company_id=req.operating_company_id,
        batch_id=req.batch_id,
        sub_entity_id=req.sub_entity_id,
        erp_system_id=req.erp_system_id,
        connector_type=req.connector_type,
        source_system_name=req.source_system_name,
    )

    # Mark file import as exported
    record.status = "exported"
    db.flush()

    AuditService(db).log(
        user_id=user_id,
        action="file_import.to_source_table",
        resource_type="source_table",
        resource_id=result.get("source_table_def_id"),
        connection_id=None,
        details={
            "file_import_id": import_id,
            "table_name": result.get("table_name"),
            "project_id": req.project_id,
            "entity_code": req.entity_code,
            "row_count": result.get("row_count"),
        },
        request=request,
        status="success",
    )

    return SaveAsSourceTableResponse(**result)
