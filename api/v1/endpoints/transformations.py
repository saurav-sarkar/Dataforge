"""
API endpoints for Rules Engine transformations.

Includes both:
  - Legacy file-based endpoints (POST /rules/apply, GET /status, etc.)
  - New source-table-based iteration endpoints (POST /source-table/apply,
    GET /iterations, GET /iteration/{id}/data)

Path: api/v1/endpoints/transformations.py
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from uuid import UUID
import logging

# Import schemas
from schemas.transformation_schemas import (
    ApplyTransformationRequest,
    TransformationTaskResponse,
    TransformationStatusResponse,
    TransformationDownloadResponse,
    TransformationResultsListResponse,
    ApplySourceTableTransformationRequest,
    TransformationIterationResponse,
    TransformationIterationListResponse,
    TransformationDataPreviewResponse,
    TransformationIterationTaskResponse,
)
from schemas.file_promotion_schemas import (
    UpdateRowsRequest,
    UpdateRowsResponse,
    FormatColumnRequest,
    FormatColumnResponse,
)

# Import dependencies
from api.dependencies.auth import get_current_user
from api.dependencies import get_client_data_session
from src.core.database import get_platform_db

# Import services
from services.transformation_service import TransformationService
from services.file_catalog_service import FileCatalogService
from services.minio_service import MinIOService

# Celery task
from src.workers.tasks.transformation import apply_rules_engine_task

logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["transformations"],
    responses={404: {"description": "Not found"}}
)


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.post(
    "/rules/apply",
    response_model=TransformationTaskResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Apply Rules Engine transformation",
    description="""
    Queue a Rules Engine transformation task for the specified file.
    
    The transformation will:
    1. Load the file from MinIO (from raw/ or cleaned/ folder)
    2. Apply entity-aware rules from the Rules Engine
    3. Track detailed timing for each rule
    4. Calculate quality improvements
    5. Save transformed file to MinIO /transformed/ folder
    6. Update file_catalog and transformation_results tables
    
    Returns immediately with a task_id for status tracking.
    """
)
async def apply_transformation(
    request: ApplyTransformationRequest,
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Apply Rules Engine transformation to a file.

    DEPRECATED: Use POST /transformations/source-table/apply instead.
    """
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="Legacy file-based transformation is deprecated. Use POST /transformations/source-table/apply instead."
    )

    try:
        logger.info(f"Transformation requested for file_id={request.file_id} by user={current_user.get('user_id')}")
        
        # 1. Validate file exists and is ready for transformation
        file_service = FileCatalogService(db)
        file_record = await file_service.get_file(request.file_id)
        
        if not file_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File {request.file_id} not found"
            )
        
        # Check file status
        if request.source_file_stage == "cleaned" and file_record.cleaning_status != "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File must be cleaned before transformation. Current cleaning status: {file_record.cleaning_status}"
            )
        
        # Check if transformation is already in progress
        if file_record.transformation_status == "processing":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Transformation already in progress. Task ID: {file_record.transformation_execution_id}"
            )
        
        # 2. Prepare task configuration
        task_config = {
            "file_id": str(request.file_id),
            "entity_types": request.entity_types,
            "use_project_ruleset": request.use_project_ruleset,
            "ruleset_version": request.ruleset_version,
            "source_file_stage": request.source_file_stage,
            "skip_quality_calculation": request.skip_quality_calculation,
            "user_id": current_user.get("user_id"),
            "project_id": file_record.project_id
        }
        
        # 3. Queue Celery task
        task = apply_rules_engine_task.apply_async(
            kwargs=task_config,
            priority=request.priority or 5
        )
        
        logger.info(f"Transformation task queued: task_id={task.id}, file_id={request.file_id}")
        
        # 4. Update file_catalog with task reference
        await file_service.update_file(
            request.file_id,
            {
                "transformation_status": "queued",
                "transformation_execution_id": task.id,
                "transformation_started_at": None  # Will be set when task actually starts
            }
        )
        
        # 5. Estimate duration based on file size and record count
        estimated_duration = _estimate_transformation_duration(
            file_record.record_count,
            len(request.entity_types) if request.entity_types else 3
        )
        
        return TransformationTaskResponse(
            task_id=task.id,
            file_id=request.file_id,
            status="queued",
            message="Transformation task queued successfully. Use GET /transformations/status/{task_id} to track progress.",
            estimated_duration_seconds=estimated_duration
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error queuing transformation task: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to queue transformation task: {str(e)}"
        )


@router.get(
    "/status/{task_id}",
    response_model=TransformationStatusResponse,
    summary="Get transformation status",
    description="""
    Check the status of a transformation task.
    
    Returns detailed information about:
    - Current status (queued, running, completed, failed)
    - Progress percentage
    - Execution timing
    - Records processed and modified
    - Rules applied
    - Quality improvement
    - Slowest rule (for optimization)
    - Error details (if failed)
    """
)
async def get_transformation_status(
    task_id: str,
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get status of a transformation task
    """
    try:
        logger.info(f"Transformation status requested for task_id={task_id}")
        
        # 1. Get task result from Celery
        from src.workers.celery_app import celery_app
        task_result = celery_app.AsyncResult(task_id)
        
        # 2. Get file record from transformation_results table
        transformation_service = TransformationService(db)
        result_record = transformation_service.get_by_execution_id(task_id)
        
        if not result_record:
            # Task might not have created a result record yet
            return TransformationStatusResponse(
                task_id=task_id,
                file_id=UUID(task_result.args[0]) if task_result.args else None,
                status=task_result.state.lower(),
                progress_percent=0,
                current_phase="queued"
            )
        
        # 3. Build response from result record
        response = TransformationStatusResponse(
            task_id=task_id,
            file_id=result_record.file_id,
            status=result_record.execution_status,
            started_at=result_record.execution_started_at,
            completed_at=result_record.execution_completed_at,
            duration_seconds=result_record.execution_duration_ms / 1000 if result_record.execution_duration_ms else None
        )
        
        # Add results if completed
        if result_record.execution_status == "completed":
            response.progress_percent = 100
            response.records_processed = result_record.records_processed
            response.records_modified = result_record.records_modified
            response.rules_applied = result_record.rules_applied_count
            
            # Quality improvement
            if result_record.quality_improvement:
                response.quality_improvement = result_record.quality_improvement.get("overall_improvement")
            
            # Slowest rule (for performance insights)
            if result_record.slowest_rules and len(result_record.slowest_rules) > 0:
                response.slowest_rule = result_record.slowest_rules[0]
            
            # Get file path from file_catalog
            file_service = FileCatalogService(db)
            file_record = await file_service.get_file(result_record.file_id)
            response.transformed_file_path = file_record.transformed_file_path
            
        elif result_record.execution_status == "failed":
            response.error_message = result_record.error_message
            response.error_details = result_record.error_details
            
        elif result_record.execution_status == "running":
            # Calculate progress if available
            if result_record.records_total and result_record.records_processed:
                response.progress_percent = int(
                    (result_record.records_processed / result_record.records_total) * 100
                )
        
        return response
        
    except Exception as e:
        logger.error(f"Error getting transformation status: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get transformation status: {str(e)}"
        )


@router.get(
    "/download/{file_id}",
    response_model=TransformationDownloadResponse,
    summary="Get download URL for transformed file",
    description="""
    Get a presigned URL to download the transformed file from MinIO.
    
    The URL is valid for 1 hour.
    """
)
async def download_transformed_file(
    file_id: UUID,
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get download URL for transformed file
    """
    try:
        logger.info(f"Transformed file download requested for file_id={file_id}")
        
        # 1. Get file record
        file_service = FileCatalogService(db)
        file_record = await file_service.get_file(file_id)
        
        if not file_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File {file_id} not found"
            )
        
        # 2. Check if transformation is completed
        if file_record.transformation_status != "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Transformation not completed. Current status: {file_record.transformation_status}"
            )
        
        if not file_record.transformed_file_path:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transformed file path not found"
            )
        
        # 3. Generate presigned URL from MinIO
        minio_service = MinIOService()
        download_url = await minio_service.get_presigned_url(
            file_record.transformed_file_path,
            expires_seconds=3600  # 1 hour
        )
        
        # 4. Get transformation summary
        transformation_service = TransformationService(db)
        latest_result = transformation_service.get_latest_by_file_id(file_id)
        
        transformation_summary = None
        if latest_result:
            transformation_summary = {
                "records_processed": latest_result.records_processed,
                "records_modified": latest_result.records_modified,
                "rules_applied": latest_result.rules_applied_count,
                "quality_improvement": latest_result.quality_improvement.get("overall_improvement") if latest_result.quality_improvement else None,
                "duration_seconds": latest_result.execution_duration_ms / 1000 if latest_result.execution_duration_ms else None
            }
        
        # 5. Build response
        from datetime import datetime, timedelta
        
        return TransformationDownloadResponse(
            file_id=file_id,
            original_filename=file_record.original_filename,
            transformed_filename=f"{file_record.original_filename.rsplit('.', 1)[0]}_transformed.xlsx",
            download_url=download_url,
            file_size_bytes=file_record.file_size_bytes,
            transformation_summary=transformation_summary,
            expires_at=datetime.utcnow() + timedelta(hours=1)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating download URL: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate download URL: {str(e)}"
        )


@router.get(
    "/results/{file_id}",
    response_model=TransformationResultsListResponse,
    summary="Get all transformation executions for a file",
    description="""
    Retrieve the complete history of all transformation executions for a file.
    
    Useful for:
    - Viewing transformation history
    - Comparing performance across executions
    - Analyzing quality improvements over time
    """
)
async def get_transformation_results(
    file_id: UUID,
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get all transformation results for a file
    """
    try:
        logger.info(f"Transformation results requested for file_id={file_id}")
        
        # Get all transformation results for this file
        transformation_service = TransformationService(db)
        results = transformation_service.get_all_by_file_id(file_id)
        
        # Format results
        formatted_results = []
        for result in results:
            formatted_results.append({
                "execution_id": result.execution_id,
                "execution_timestamp": result.execution_timestamp,
                "status": result.execution_status,
                "records_processed": result.records_processed,
                "records_modified": result.records_modified,
                "rules_applied": result.rules_applied_count,
                "duration_ms": result.execution_duration_ms,
                "quality_improvement": result.quality_improvement.get("overall_improvement") if result.quality_improvement else None,
                "slowest_rule": result.slowest_rules[0] if result.slowest_rules and len(result.slowest_rules) > 0 else None
            })
        
        return TransformationResultsListResponse(
            file_id=file_id,
            total_executions=len(formatted_results),
            results=formatted_results
        )
        
    except Exception as e:
        logger.error(f"Error getting transformation results: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get transformation results: {str(e)}"
        )


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _estimate_transformation_duration(record_count: int, num_entity_types: int) -> int:
    """
    Estimate transformation duration in seconds based on record count and entity types.
    """
    processing_seconds = (record_count / 150) * num_entity_types
    io_overhead = 10 + (record_count / 10000) * 5
    quality_overhead = record_count / 1000
    total_seconds = int(processing_seconds + io_overhead + quality_overhead)
    return max(5, min(600, total_seconds))


# ============================================================================
# ITERATION-BASED ENDPOINTS (Source Table → Transformation Table)
# ============================================================================

@router.post(
    "/source-table/apply",
    response_model=TransformationIterationTaskResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Apply transformation to a source table",
    description="""
    Create a new transformation iteration for a source table.

    - Iteration 1: copies data from the source (src_*) table
    - Iteration N: copies data from the previous transformation table (trn_*_v{N-1})

    Rules execute in WRITE mode on the new trn_* table.
    Source tables remain immutable.
    """,
)
async def apply_source_table_transformation(
    request: ApplySourceTableTransformationRequest,
    db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Queue a transformation iteration for a source table."""
    try:
        user_id = getattr(current_user, 'id', None)

        task = apply_rules_engine_task.apply_async(
            kwargs={
                'source_table_id': str(request.source_table_id),
                'project_id': str(request.project_id),
                'entity_type': request.entity_type,
                'rule_codes': request.rule_codes,
                'executed_by': str(user_id) if user_id else None,
                'entity_type_id': str(request.entity_type_id) if request.entity_type_id else None,
            },
        )

        logger.info(
            f"Transformation task queued: task_id={task.id}, "
            f"source_table={request.source_table_id}"
        )

        return TransformationIterationTaskResponse(
            task_id=task.id,
            source_table_id=str(request.source_table_id),
            status='queued',
            message=(
                'Transformation task queued. '
                'Use GET /transformations/task-status/{task_id} to track progress.'
            ),
        )

    except Exception as e:
        logger.error(f"Error queuing transformation task: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to queue transformation task: {str(e)}",
        )


@router.get(
    "/task-status/{task_id}",
    summary="Get transformation task status (Celery)",
    description="Poll Celery task state for a running transformation.",
)
async def get_transformation_task_status(
    task_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Get Celery task status for a transformation."""
    from src.workers.celery_app import celery_app

    result = celery_app.AsyncResult(task_id)
    meta = result.info if isinstance(result.info, dict) else {}

    if result.state == 'PENDING':
        return {'task_id': task_id, 'status': 'pending', 'progress': 0}
    elif result.state == 'PROGRESS':
        return {'task_id': task_id, 'status': 'progress', **meta}
    elif result.state == 'SUCCESS':
        return {'task_id': task_id, 'status': 'completed', 'result': result.result}
    elif result.state == 'FAILURE':
        return {
            'task_id': task_id,
            'status': 'failed',
            'error': str(result.info),
        }
    else:
        return {'task_id': task_id, 'status': result.state.lower(), **meta}


@router.get(
    "/iterations/{source_table_id}",
    response_model=TransformationIterationListResponse,
    summary="List transformation iterations for a source table",
    description="Get all transformation iterations ordered by iteration_number.",
)
async def list_iterations(
    source_table_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session),
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """List all transformation iterations for a source table."""
    from services.transformation_table_service import TransformationTableService

    trn_service = TransformationTableService(db, clientdata_db)
    iterations = trn_service.get_iterations(str(source_table_id))

    return TransformationIterationListResponse(
        source_table_id=str(source_table_id),
        iterations=[
            TransformationIterationResponse(
                id=str(it.id),
                source_table_id=str(it.source_table_id),
                table_name=it.table_name,
                display_name=it.display_name,
                iteration_number=it.iteration_number,
                previous_iteration_id=str(it.previous_iteration_id) if it.previous_iteration_id else None,
                row_count=it.row_count,
                records_modified=it.records_modified,
                rules_applied=it.rules_applied,
                quality_score_before=it.quality_score_before,
                quality_score_after=it.quality_score_after,
                status=it.status,
                error_message=it.error_message,
                is_latest=it.is_latest,
                duration_seconds=it.duration_seconds,
                created_by=str(it.created_by) if it.created_by else None,
                created_at=it.created_at,
                updated_at=it.updated_at,
            )
            for it in iterations
        ],
        total=len(iterations),
    )


@router.get(
    "/iteration/{iteration_id}",
    response_model=TransformationIterationResponse,
    summary="Get a single transformation iteration",
)
async def get_iteration(
    iteration_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session),
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Get a single transformation iteration by ID."""
    from services.transformation_table_service import TransformationTableService

    trn_service = TransformationTableService(db, clientdata_db)
    it = trn_service.get_iteration(str(iteration_id))

    if not it:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transformation iteration not found: {iteration_id}",
        )

    return TransformationIterationResponse(
        id=str(it.id),
        source_table_id=str(it.source_table_id),
        table_name=it.table_name,
        display_name=it.display_name,
        iteration_number=it.iteration_number,
        previous_iteration_id=str(it.previous_iteration_id) if it.previous_iteration_id else None,
        row_count=it.row_count,
        records_modified=it.records_modified,
        rules_applied=it.rules_applied,
        quality_score_before=it.quality_score_before,
        quality_score_after=it.quality_score_after,
        status=it.status,
        error_message=it.error_message,
        is_latest=it.is_latest,
        duration_seconds=it.duration_seconds,
        created_by=str(it.created_by) if it.created_by else None,
        created_at=it.created_at,
        updated_at=it.updated_at,
    )


@router.get(
    "/iteration/{iteration_id}/data",
    response_model=TransformationDataPreviewResponse,
    summary="Preview data from a transformation table",
    description="Paginated SELECT from the physical trn_* table.",
)
async def get_iteration_data(
    iteration_id: UUID,
    skip: int = Query(default=0, ge=0, description="Rows to skip"),
    limit: int = Query(default=100, ge=1, le=1000, description="Rows to return"),
    clientdata_db: Session = Depends(get_client_data_session),
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Paginated data preview from a trn_* physical table."""
    from services.transformation_table_service import TransformationTableService

    trn_service = TransformationTableService(db, clientdata_db)

    try:
        data = trn_service.get_iteration_data(str(iteration_id), skip=skip, limit=limit)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    return TransformationDataPreviewResponse(**data)


# ============================================================================
# ENSURE STAGING (auto-create transformation table if needed)
# ============================================================================

@router.post(
    "/ensure-staging/{source_table_id}",
    response_model=TransformationIterationResponse,
    summary="Ensure a staging transformation table exists for a source table",
    description="""
    If a latest transformation iteration already exists (status=pending/completed),
    returns it. Otherwise creates iteration v1 by copying from the source table.

    Called automatically when the user opens a source table for cleansing.
    """,
)
async def ensure_staging(
    source_table_id: UUID,
    project_id: UUID = Query(..., description="Project UUID"),
    clientdata_db: Session = Depends(get_client_data_session),
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Ensure a transformation staging table exists."""
    from services.transformation_table_service import TransformationTableService

    trn_service = TransformationTableService(db, clientdata_db)
    user_id = getattr(current_user, 'id', None)

    try:
        it = trn_service.ensure_staging(
            source_table_id=str(source_table_id),
            project_id=str(project_id),
            created_by=str(user_id) if user_id else None,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    return TransformationIterationResponse(
        id=str(it.id),
        source_table_id=str(it.source_table_id),
        table_name=it.table_name,
        display_name=it.display_name,
        iteration_number=it.iteration_number,
        previous_iteration_id=str(it.previous_iteration_id) if it.previous_iteration_id else None,
        row_count=it.row_count,
        records_modified=it.records_modified,
        rules_applied=it.rules_applied,
        quality_score_before=it.quality_score_before,
        quality_score_after=it.quality_score_after,
        status=it.status,
        error_message=it.error_message,
        is_latest=it.is_latest,
        duration_seconds=it.duration_seconds,
        created_by=str(it.created_by) if it.created_by else None,
        created_at=it.created_at,
        updated_at=it.updated_at,
    )


# ============================================================================
# DATA MODIFICATION ON TRANSFORMATION TABLES
# ============================================================================

@router.patch(
    "/iteration/{iteration_id}/rows",
    response_model=UpdateRowsResponse,
    summary="Batch update cells in a transformation table",
)
async def update_transformation_rows(
    iteration_id: UUID,
    req: UpdateRowsRequest,
    clientdata_db: Session = Depends(get_client_data_session),
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Update individual cells in a transformation table (uses _trn_id)."""
    from services.transformation_table_service import TransformationTableService

    trn_service = TransformationTableService(db, clientdata_db)
    updates = [
        {"row_id": u.row_id, "column": u.column, "value": u.value}
        for u in req.updates
    ]
    try:
        count = trn_service.update_rows(str(iteration_id), updates)
        return UpdateRowsResponse(updated=count)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/iteration/{iteration_id}/format-column",
    response_model=FormatColumnResponse,
    summary="Apply formatting to all rows of a column in a transformation table",
)
async def format_transformation_column(
    iteration_id: UUID,
    req: FormatColumnRequest,
    clientdata_db: Session = Depends(get_client_data_session),
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Format a column across all rows in a transformation table."""
    from services.transformation_table_service import TransformationTableService

    trn_service = TransformationTableService(db, clientdata_db)
    try:
        affected = trn_service.format_column(str(iteration_id), req.column, req.operation)
        return FormatColumnResponse(affected=affected)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
