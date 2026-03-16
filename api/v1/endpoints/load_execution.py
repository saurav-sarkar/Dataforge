"""
Load Execution Endpoints — Phase 5B: Oracle POST Execution

REST API endpoints for:
- Triggering Oracle POST loads from load table data
- Monitoring load execution progress
- Viewing per-record load details
- Cancelling and retrying loads
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from src.core.database import get_platform_db, get_client_data_db
from api.dependencies.auth import get_current_user_id

from services.load_execution_service import LoadExecutionService
from services.payload_builder_service import PayloadBuilderService
from schemas.load_execution_schemas import (
    CreateLoadExecutionRequest,
    CancelLoadExecutionRequest,
    RetryFailedLoadRequest,
    StartLoadExecutionResponse,
    LoadExecutionResponse,
    LoadExecutionProgressResponse,
    LoadExecutionListResponse,
    LoadDetailResponse,
    LoadDetailListResponse,
    LoadExecutionStatus,
)

from src.models.oracle_fusion_models import OracleFusionEndpoint, OracleFusionLoadExecution, OracleFusionLoadDetail
from src.models.table_registry_clientdata_models import LoadTableDefinition

import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/load-executions", tags=["Load Execution"])


# =============================================================================
# CREATE + TRIGGER
# =============================================================================

@router.post(
    "",
    response_model=StartLoadExecutionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create and queue an Oracle POST load execution",
)
def create_load_execution(
    request: CreateLoadExecutionRequest,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Create a load execution and dispatch to Celery.
    Reads pending rows from the specified load table and POSTs
    each to the Oracle Fusion endpoint.
    """
    try:
        service = LoadExecutionService(platform_db, clientdata_db)
        execution = service.create_execution(
            endpoint_id=request.endpoint_id,
            load_table_id=request.load_table_id,
            project_id=request.project_id,
            user_id=current_user_id,
            execution_mode=request.execution_mode.value,
            batch_size=request.batch_size,
            dry_run=request.dry_run,
            record_filter=request.record_filter,
            mapping_id=request.mapping_id,
        )

        # Dispatch to Celery
        from src.workers.tasks.oracle_fusion.load_execution_task import execute_oracle_load_task
        task = execute_oracle_load_task.delay(
            execution_id=str(execution.id),
            batch_size=request.batch_size,
            dry_run=request.dry_run,
        )
        execution.celery_task_id = task.id
        execution.status = "queued"
        platform_db.commit()

        return StartLoadExecutionResponse(
            execution_id=execution.id,
            status=LoadExecutionStatus.QUEUED,
            message="Load execution created and queued",
            total_records=execution.total_records,
            celery_task_id=task.id,
        )

    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Failed to create load execution", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create load execution: {str(e)}",
        )


# =============================================================================
# GET / LIST
# =============================================================================

@router.get(
    "/{execution_id}",
    response_model=LoadExecutionResponse,
    summary="Get load execution details",
)
def get_load_execution(
    execution_id: UUID,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id),
):
    service = LoadExecutionService(platform_db, clientdata_db)
    execution = service.get_execution(execution_id)
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    return execution


@router.get(
    "/{execution_id}/progress",
    response_model=LoadExecutionProgressResponse,
    summary="Get load execution progress",
)
def get_load_execution_progress(
    execution_id: UUID,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id),
):
    service = LoadExecutionService(platform_db, clientdata_db)
    execution = service.get_execution(execution_id)
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")

    total = execution.total_records or 0
    processed = execution.records_processed or 0
    progress = (processed / total * 100) if total > 0 else 0

    return LoadExecutionProgressResponse(
        execution_id=execution.id,
        status=execution.status,
        total_records=total,
        records_processed=processed,
        records_succeeded=execution.records_succeeded,
        records_failed=execution.records_failed,
        records_skipped=execution.records_skipped,
        progress_percent=round(progress, 2),
        started_at=execution.started_at,
        estimated_completion=None,
    )


@router.get(
    "",
    response_model=LoadExecutionListResponse,
    summary="List load executions",
)
def list_load_executions(
    project_id: Optional[UUID] = Query(None),
    endpoint_id: Optional[UUID] = Query(None),
    status: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id),
):
    service = LoadExecutionService(platform_db, clientdata_db)
    items, total = service.list_executions(
        project_id=project_id,
        endpoint_id=endpoint_id,
        status=status,
        skip=skip,
        limit=limit,
    )
    return LoadExecutionListResponse(
        items=[LoadExecutionResponse.model_validate(e) for e in items],
        total=total,
        skip=skip,
        limit=limit,
    )


# =============================================================================
# CANCEL
# =============================================================================

@router.post(
    "/{execution_id}/cancel",
    response_model=LoadExecutionResponse,
    summary="Cancel a load execution",
)
def cancel_load_execution(
    execution_id: UUID,
    request: CancelLoadExecutionRequest,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id),
):
    try:
        service = LoadExecutionService(platform_db, clientdata_db)
        execution = service.cancel_execution(execution_id, current_user_id, request.reason)
        return LoadExecutionResponse.model_validate(execution)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# =============================================================================
# LOAD DETAILS (per-record audit)
# =============================================================================

@router.get(
    "/{execution_id}/details",
    response_model=LoadDetailListResponse,
    summary="List per-record load details",
)
def list_load_details(
    execution_id: UUID,
    load_status: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    platform_db: Session = Depends(get_platform_db),
    current_user_id: str = Depends(get_current_user_id),
):
    q = platform_db.query(OracleFusionLoadDetail).filter(
        OracleFusionLoadDetail.execution_id == execution_id
    )
    if load_status:
        q = q.filter(OracleFusionLoadDetail.load_status == load_status)

    total = q.count()
    items = q.order_by(OracleFusionLoadDetail.created_at.asc()).offset(skip).limit(limit).all()

    return LoadDetailListResponse(
        items=[LoadDetailResponse.model_validate(d) for d in items],
        total=total,
        skip=skip,
        limit=limit,
    )


# =============================================================================
# RETRY FAILED
# =============================================================================

@router.post(
    "/{execution_id}/retry-failed",
    response_model=StartLoadExecutionResponse,
    summary="Retry failed records from a previous execution",
)
def retry_failed_records(
    execution_id: UUID,
    request: RetryFailedLoadRequest,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Reset failed records in the load table back to 'pending' status
    and create a new execution to re-process them.
    """
    try:
        service = LoadExecutionService(platform_db, clientdata_db)
        original = service.get_execution(execution_id)
        if not original:
            raise HTTPException(status_code=404, detail="Execution not found")

        # Get endpoint to find load table
        from src.models.oracle_fusion_models import OracleFusionEndpoint
        from src.models.table_registry_clientdata_models import LoadTableDefinition

        endpoint = platform_db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == original.endpoint_id
        ).first()
        if not endpoint:
            raise HTTPException(status_code=404, detail="Endpoint not found")

        load_table = clientdata_db.query(LoadTableDefinition).filter(
            LoadTableDefinition.endpoint_id == endpoint.id,
            LoadTableDefinition.is_active == True,
        ).first()
        if not load_table:
            raise HTTPException(status_code=404, detail="Load table not found")

        # Reset failed rows back to pending
        from sqlalchemy import text
        reset_sql = text(
            f'UPDATE "public"."{load_table.table_name}" '
            f"SET _load_status = 'pending', _error_message = NULL "
            f"WHERE _load_status = 'failed' AND _retry_count < :max_retries"
        )
        result = clientdata_db.execute(reset_sql, {"max_retries": request.max_retries})
        clientdata_db.commit()
        reset_count = result.rowcount

        if reset_count == 0:
            raise ValueError("No failed records eligible for retry")

        # Create new execution
        mode = request.execution_mode.value if request.execution_mode else original.execution_mode
        new_execution = service.create_execution(
            endpoint_id=original.endpoint_id,
            load_table_id=load_table.id,
            project_id=original.project_id,
            user_id=current_user_id,
            execution_mode=mode,
        )

        # Dispatch to Celery
        from src.workers.tasks.oracle_fusion.load_execution_task import execute_oracle_load_task
        task = execute_oracle_load_task.delay(
            execution_id=str(new_execution.id),
        )
        new_execution.celery_task_id = task.id
        new_execution.status = "queued"
        platform_db.commit()

        return StartLoadExecutionResponse(
            execution_id=new_execution.id,
            status=LoadExecutionStatus.QUEUED,
            message=f"Retry execution created for {reset_count} failed records",
            total_records=reset_count,
            celery_task_id=task.id,
        )

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Failed to create retry execution", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# PAYLOAD PREVIEW
# =============================================================================

@router.post(
    "/preview-payload",
    summary="Preview the nested JSON payload that would be POSTed to Oracle",
)
def preview_payload(
    endpoint_id: UUID = Query(..., description="Oracle Fusion endpoint ID"),
    load_table_id: UUID = Query(..., description="Load table ID"),
    sample_size: int = Query(3, ge=1, le=20, description="Number of sample rows to preview"),
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Preview how load table rows will be transformed into nested Oracle REST payloads.
    Shows sample payloads with child nesting, writable field filtering, and trimming applied.
    """
    endpoint = platform_db.query(OracleFusionEndpoint).filter(
        OracleFusionEndpoint.id == endpoint_id,
        OracleFusionEndpoint.is_active == True,
    ).first()
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found or inactive")

    load_table = clientdata_db.query(LoadTableDefinition).filter(
        LoadTableDefinition.id == load_table_id,
        LoadTableDefinition.is_active == True,
    ).first()
    if not load_table:
        raise HTTPException(status_code=404, detail="Load table not found or inactive")

    builder = PayloadBuilderService(platform_db, clientdata_db)
    col_to_api = builder._build_column_api_map(endpoint)

    # Fetch sample pending rows
    from sqlalchemy import text
    sample_sql = text(
        f'SELECT * FROM "public"."{load_table.table_name}" '
        f"WHERE \"_load_status\" = 'pending' "
        f"ORDER BY \"_created_at\" LIMIT :limit"
    )
    result = clientdata_db.execute(sample_sql, {"limit": sample_size})
    rows = [dict(r) for r in result.mappings().all()]

    if not rows:
        return {
            "endpoint_code": endpoint.endpoint_code,
            "endpoint_name": endpoint.endpoint_name,
            "post_url": endpoint.rest_endpoint_url,
            "sample_count": 0,
            "payloads": [],
            "message": "No pending rows in load table",
        }

    # Build preview for each sample row
    previews = []
    for row in rows:
        preview = builder.build_payload_preview(endpoint, row, col_to_api)
        previews.append(preview)

    return {
        "endpoint_code": endpoint.endpoint_code,
        "endpoint_name": endpoint.endpoint_name,
        "post_url": endpoint.rest_endpoint_url,
        "sample_count": len(previews),
        "payloads": previews,
    }
