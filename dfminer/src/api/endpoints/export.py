"""
DFMiner — Export Endpoints
  - Send to DASM (MinIO + FileCatalog) — optional, user-initiated
  - Save as Reference Table (Client Data DB) — primary export action
"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db, get_client_data_db
from src.schemas.export import (
    SendToDASMRequest,
    SendToDASMResponse,
    SaveAsRefTableRequest,
    SaveAsRefTableResponse,
    SaveAsSourceTableRequest,
    SaveAsSourceTableResponse,
)
from src.services.audit_service import AuditService
from src.services.dasm_export_service import DASMExportService
from src.services.ref_table_service import RefTableService
from src.services.source_extraction_service import SourceExtractionService

router = APIRouter(prefix="/export", tags=["export"])


@router.post("/to-reference-table", response_model=SaveAsRefTableResponse)
async def save_as_reference_table(
    req: SaveAsRefTableRequest,
    request: Request,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Save DFMiner query results as a reference table in the Client Data DB.

    This is the primary export action. The table is:
    - Created in the Client Data database (public schema)
    - Prefixed with `ref_dfm_` to avoid collisions
    - Registered in `reference_table_definitions` for DASM discovery
    - Drop-and-recreated on re-export with the same table name
    """
    svc = RefTableService(db, clientdata_db)
    result = svc.create_reference_table(
        query_id=req.query_id,
        table_name=req.table_name,
        user_id=user_id,
        display_name=req.display_name,
        description=req.description,
        project_id=req.project_id,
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

    AuditService(db).log(
        user_id=user_id,
        action="export.to_reference_table",
        resource_type="reference_table",
        resource_id=result["ref_table_id"],
        connection_id=None,
        details={
            "query_id": req.query_id,
            "table_name": result["table_name"],
            "project_id": req.project_id,
            "column_count": result["column_count"],
            "row_count": result["row_count"],
            "key_columns": req.key_columns,
        },
        request=request,
        status="success",
    )

    return SaveAsRefTableResponse(**result)


@router.post("/to-dasm", response_model=SendToDASMResponse)
async def send_to_dasm(
    req: SendToDASMRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Export a completed DFMiner query result to DASM file catalog (via MinIO).

    This is an optional, user-initiated export action.
    For the default export, use POST /export/to-reference-table.
    """
    svc = DASMExportService(db)
    result = svc.send_to_dasm(req, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="export.send_to_dasm",
        resource_type="query",
        resource_id=req.query_id,
        connection_id=None,
        details={
            "project_id": req.project_id,
            "project_code": req.project_code,
            "entity_type_id": req.entity_type_id,
            "file_id": result.file_id,
            "rows_exported": result.rows_exported,
            "file_size_bytes": result.file_size_bytes,
            "minio_object_key": result.minio_object_key,
        },
        request=request,
        status="success" if result.success else "failed",
    )

    return result


@router.post("/to-source-table", response_model=SaveAsSourceTableResponse)
async def save_as_source_table(
    req: SaveAsSourceTableRequest,
    request: Request,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Save DFMiner query results as a source table in the Client Data DB.

    This bridges the existing Oracle Fusion query flow with DASM's
    source table pipeline (src_dfm_* tables registered in source_table_definitions).
    """
    svc = SourceExtractionService(db, clientdata_db)
    result = svc.extract_from_query_result(
        query_id=req.query_id,
        project_id=req.project_id,
        entity_type_id=req.entity_type_id,
        entity_code=req.entity_code,
        user_id=user_id,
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

    AuditService(db).log(
        user_id=user_id,
        action="export.to_source_table",
        resource_type="source_table",
        resource_id=result.get("source_table_def_id"),
        connection_id=None,
        details={
            "query_id": req.query_id,
            "table_name": result.get("table_name"),
            "project_id": req.project_id,
            "entity_code": req.entity_code,
            "row_count": result.get("row_count"),
        },
        request=request,
        status="success",
    )

    return SaveAsSourceTableResponse(**result)
