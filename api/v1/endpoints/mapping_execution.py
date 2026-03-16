"""
Mapping Execution Endpoints - Phase 5: Data Transform & Load

REST API endpoints for:
- Creating and managing mapping executions
- Monitoring execution progress
- Viewing execution records and errors
- Preview and validation operations
"""

from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

# Correct imports matching database.py
from src.core.database import get_platform_db, get_client_data_db
from api.dependencies.auth import get_current_user_id

from services.mapping_execution_service import MappingExecutionService
from schemas.mapping_execution_schemas import (
    # Request schemas
    ExecuteMappingRequest,
    PreviewMappingRequest,
    ValidateMappingRequest,
    RetryFailedRecordsRequest,
    CancelExecutionRequest,
    ResolveErrorRequest,
    BulkResolveErrorsRequest,
    # Response schemas
    StartExecutionResponse,
    ExecutionProgressResponse,
    ExecutionSummaryResponse,
    MappingExecutionResponse,
    ExecutionListResponse,
    MappingExecutionRecordResponse,
    ExecutionRecordListResponse,
    MappingExecutionErrorResponse,
    ExecutionErrorListResponse,
    PreviewMappingResponse,
    ValidateMappingResponse,
    # Enums
    MappingExecutionStatusEnum,
)

import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/mapping-executions", tags=["Mapping Execution"])


# =============================================================================
# EXECUTION LIFECYCLE ENDPOINTS
# =============================================================================

@router.post(
    "",
    response_model=StartExecutionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start a new mapping execution"
)
def create_execution(
    request: ExecuteMappingRequest,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Create and queue a new mapping execution job.
    
    The execution will be processed asynchronously by Celery workers.
    """
    try:
        service = MappingExecutionService(platform_db, clientdata_db)
        execution = service.create_execution(
            request=request,
            user_id=current_user_id
        )
        
        # Queue for Celery processing
        service.queue_execution(execution.id)

        # Dispatch to Celery task
        from src.workers.tasks.mapping_execution.execution_tasks import execute_mapping_task
        task = execute_mapping_task.delay(str(execution.id))
        execution.celery_task_id = task.id
        platform_db.commit()

        # Resolve table names from clientdata for the response
        source_table_name = ''
        load_table_name = ''
        try:
            from sqlalchemy import text as sa_text
            if execution.source_table_id:
                row = clientdata_db.execute(
                    sa_text("SELECT table_name FROM source_table_definitions WHERE id = :id"),
                    {'id': str(execution.source_table_id)}
                ).mappings().first()
                if row:
                    source_table_name = row['table_name']
            if execution.load_table_id:
                row = clientdata_db.execute(
                    sa_text("SELECT table_name FROM load_table_definitions WHERE id = :id"),
                    {'id': str(execution.load_table_id)}
                ).mappings().first()
                if row:
                    load_table_name = row['table_name']
        except Exception:
            pass

        return StartExecutionResponse(
            success=True,
            execution_id=execution.id,
            celery_task_id=task.id,
            status=MappingExecutionStatusEnum(execution.status),
            message="Execution created and queued for processing",
            source_table=source_table_name,
            load_table=load_table_name,
            estimated_records=execution.total_source_records,
        )
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Failed to create execution", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create execution: {str(e)}"
        )


@router.get(
    "/{execution_id}",
    response_model=MappingExecutionResponse,
    summary="Get execution details"
)
def get_execution(
    execution_id: UUID,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Get details of a specific mapping execution."""
    service = MappingExecutionService(platform_db, clientdata_db)
    execution = service.get_execution(execution_id)
    
    if not execution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution {execution_id} not found"
        )
    
    return execution


@router.get(
    "/{execution_id}/progress",
    response_model=ExecutionProgressResponse,
    summary="Get execution progress"
)
def get_execution_progress(
    execution_id: UUID,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Get current progress of a mapping execution."""
    service = MappingExecutionService(platform_db, clientdata_db)
    progress = service.get_execution_progress(execution_id)
    
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution {execution_id} not found"
        )
    
    return progress


@router.get(
    "",
    response_model=ExecutionListResponse,
    summary="List mapping executions"
)
def list_executions(
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    mapping_id: Optional[UUID] = Query(None, description="Filter by mapping"),
    status: Optional[str] = Query(None, description="Filter by status"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Maximum records to return"),
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """List mapping executions with optional filters."""
    service = MappingExecutionService(platform_db, clientdata_db)
    executions, total = service.list_executions(
        project_id=project_id,
        mapping_id=mapping_id,
        status=status,
        skip=skip,
        limit=limit
    )
    
    return ExecutionListResponse(
        items=[MappingExecutionResponse.model_validate(e) for e in executions],
        total=total,
        skip=skip,
        limit=limit
    )


@router.post(
    "/{execution_id}/cancel",
    response_model=MappingExecutionResponse,
    summary="Cancel an execution"
)
def cancel_execution(
    execution_id: UUID,
    request: CancelExecutionRequest,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Cancel a running or queued execution."""
    try:
        service = MappingExecutionService(platform_db, clientdata_db)
        execution = service.cancel_execution(
            execution_id=execution_id,
            cancelled_by=current_user_id,
            reason=request.reason
        )
        return MappingExecutionResponse.model_validate(execution)
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# =============================================================================
# EXECUTION RECORDS ENDPOINTS
# =============================================================================

@router.get(
    "/{execution_id}/records",
    response_model=ExecutionRecordListResponse,
    summary="List execution records"
)
def list_execution_records(
    execution_id: UUID,
    status: Optional[str] = Query(None, description="Filter by record status"),
    has_errors: Optional[bool] = Query(None, description="Filter by error presence"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """List records processed in an execution."""
    service = MappingExecutionService(platform_db, clientdata_db)
    records, total = service.get_execution_records(
        execution_id=execution_id,
        status=status,
        has_errors=has_errors,
        skip=skip,
        limit=limit
    )
    
    return ExecutionRecordListResponse(
        items=[MappingExecutionRecordResponse.model_validate(r) for r in records],
        total=total,
        skip=skip,
        limit=limit
    )


# =============================================================================
# EXECUTION ERRORS ENDPOINTS
# =============================================================================

@router.get(
    "/{execution_id}/errors",
    response_model=ExecutionErrorListResponse,
    summary="List execution errors"
)
def list_execution_errors(
    execution_id: UUID,
    category: Optional[str] = Query(None, description="Filter by error category"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    is_resolved: Optional[bool] = Query(None, description="Filter by resolution status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """List errors from an execution."""
    service = MappingExecutionService(platform_db, clientdata_db)
    errors, total = service.get_execution_errors(
        execution_id=execution_id,
        category=category,
        severity=severity,
        is_resolved=is_resolved,
        skip=skip,
        limit=limit
    )
    
    return ExecutionErrorListResponse(
        items=[MappingExecutionErrorResponse.model_validate(e) for e in errors],
        total=total,
        skip=skip,
        limit=limit
    )


@router.post(
    "/errors/{error_id}/resolve",
    response_model=MappingExecutionErrorResponse,
    summary="Resolve an error"
)
def resolve_error(
    error_id: UUID,
    request: ResolveErrorRequest,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Mark an error as resolved."""
    try:
        service = MappingExecutionService(platform_db, clientdata_db)
        error = service.resolve_error(
            error_id=error_id,
            resolved_by=current_user_id,
            resolution_action=request.resolution_action,
            resolution_notes=request.resolution_notes
        )
        return MappingExecutionErrorResponse.model_validate(error)
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


# =============================================================================
# PREVIEW AND VALIDATION ENDPOINTS
# =============================================================================

@router.post(
    "/preview",
    response_model=PreviewMappingResponse,
    summary="Preview mapping transformation"
)
def preview_mapping(
    request: PreviewMappingRequest,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Preview transformation results without persisting.
    
    Returns sample records showing source data, transformed data,
    and any validation issues.
    """
    try:
        service = MappingExecutionService(platform_db, clientdata_db)
        return service.preview_mapping(request)
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Preview failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Preview failed: {str(e)}"
        )


@router.post(
    "/validate",
    response_model=ValidateMappingResponse,
    summary="Validate mapping configuration"
)
def validate_mapping(
    request: ValidateMappingRequest,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Validate a mapping configuration.
    
    Performs schema, data, and reference validation checks
    to identify potential issues before execution.
    """
    try:
        service = MappingExecutionService(platform_db, clientdata_db)
        return service.validate_mapping(request)
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Validation failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Validation failed: {str(e)}"
        )


# =============================================================================
# RETRY OPERATIONS
# =============================================================================

@router.post(
    "/{execution_id}/retry-failed",
    response_model=StartExecutionResponse,
    summary="Retry failed records"
)
def retry_failed_records(
    execution_id: UUID,
    request: RetryFailedRecordsRequest,
    platform_db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Create a new execution to retry failed records from a previous execution.
    """
    try:
        # Get original execution
        service = MappingExecutionService(platform_db, clientdata_db)
        original = service._get_execution(execution_id)
        
        if not original:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Execution {execution_id} not found"
            )
        
        # Get failed record IDs
        failed_records, _ = service.get_execution_records(
            execution_id=execution_id,
            status="failed",
            skip=0,
            limit=10000  # Get all failed
        )
        
        if not failed_records:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No failed records to retry"
            )
        
        # Create new execution request for failed records
        retry_request = ExecuteMappingRequest(
            mapping_id=original.mapping_id,
            execution_name=f"Retry: {original.execution_name}",
            execution_mode=request.execution_mode or original.execution_mode,
            source_record_ids=[r.source_record_id for r in failed_records if r.source_record_id],
            batch_size=original.batch_size
        )
        
        retry_execution = service.create_execution(
            request=retry_request,
            user_id=current_user_id
        )
        
        service.queue_execution(retry_execution.id)
        
        return StartExecutionResponse(
            execution_id=retry_execution.id,
            execution_code=retry_execution.execution_code,
            status=MappingExecutionStatusEnum(retry_execution.status),
            message=f"Retry execution created for {len(failed_records)} failed records",
            total_records=len(failed_records),
            estimated_batches=retry_execution.total_batches
        )
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Failed to create retry execution", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create retry execution: {str(e)}"
        )
