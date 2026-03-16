"""
API endpoints for OSM address validation/enrichment
Path: api/v1/endpoints/osm_validations.py

MERGED VERSION (2026-01-22):
- Uses MinIO for result storage (fixes database connection issue)
- Preserves file status validation from original implementation
- Preserves presigned URL download option
- Preserves list results endpoint (reading from MinIO)
- Includes all schema imports for backward compatibility

FIX (2026-01-25):
- Fixed download endpoint to return correct OSMValidationDownloadResponse fields
- Added /results/file/{file_id} endpoint for file-based result lookup
- Both task_id and file_id access patterns now supported
"""

import json
import logging
from io import BytesIO
from typing import Any, Dict, List, Optional
from uuid import UUID
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import and_

# Import schemas - preserve all original imports for backward compatibility
from schemas.osm_validation_schemas import (
    ApplyOSMValidationRequest,
    OSMValidationTaskResponse,
    OSMValidationStatusResponse,
    OSMValidationDownloadResponse,
    OSMValidationResultsListResponse,
    AddressColumnMapping,  # NEW (2026-01-25): For explicit column specification
)

# Import dependencies
from api.dependencies.auth import get_current_user
from src.core.database import get_platform_db

# Import models for direct queries
from src.models.file_model import FileCatalog

# Import services
from services.file_catalog_service import FileCatalogService
from services.minio_service import MinIOService

# Celery app for task management
from src.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/validations/osm",
    tags=["osm-validation"],
    responses={404: {"description": "Not found"}}
)

# MinIO paths - use existing bucket with osm-results/ prefix
MINIO_FILES_BUCKET = "dataforge-files"
OSM_RESULTS_PREFIX = "osm-results"


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _get_results_from_minio(execution_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve OSM validation results from MinIO.
    
    Args:
        execution_id: The Celery task ID
        
    Returns:
        Results dict or None if not found
    """
    try:
        minio_service = MinIOService()
        # Results stored in: dataforge-files/osm-results/{execution_id}/results.json
        object_path = f"{OSM_RESULTS_PREFIX}/{execution_id}/results.json"
        
        response = minio_service.client.get_object(minio_service.bucket_name, object_path)
        data = json.loads(response.read().decode('utf-8'))
        response.close()
        response.release_conn()
        
        return data
        
    except Exception as e:
        logger.debug(f"Results not found in MinIO for {execution_id}: {e}")
        return None


def _get_results_by_file_id_from_minio(file_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve OSM validation results from MinIO by file_id.
    Searches all results and returns the most recent one for this file.
    
    Args:
        file_id: The file UUID (as string)
        
    Returns:
        Most recent results dict or None if not found
    """
    try:
        minio_service = MinIOService()
        
        # List all objects in the osm-results/ prefix
        objects = list(minio_service.client.list_objects(
            minio_service.bucket_name,
            prefix=f"{OSM_RESULTS_PREFIX}/",
            recursive=True
        ))
        
        # Find the most recent results for this file_id
        latest_results = None
        latest_timestamp = None
        
        for obj in objects:
            if obj.object_name.endswith('results.json'):
                try:
                    # Extract execution_id from path
                    path_parts = obj.object_name.split('/')
                    if len(path_parts) >= 2:
                        execution_id = path_parts[1]
                    else:
                        continue
                    
                    results = _get_results_from_minio(execution_id)
                    
                    if results and results.get('file_id') == file_id:
                        completed_at = results.get('completed_at')
                        if completed_at and (latest_timestamp is None or completed_at > latest_timestamp):
                            latest_results = results
                            latest_timestamp = completed_at
                except Exception:
                    continue
        
        return latest_results
        
    except Exception as e:
        logger.debug(f"Error searching for results by file_id {file_id}: {e}")
        return None


def _estimate_validation_duration(address_count: int, enable_caching: bool, country_filter: str) -> int:
    """Estimate how long validation will take in seconds."""
    # Base: 1 second per address due to rate limiting
    base_time = address_count * 1.1
    
    # Caching can reduce time by ~30% for repeated addresses
    if enable_caching:
        base_time *= 0.7
    
    # Add overhead for file I/O
    overhead = 10
    
    return int(base_time + overhead)


def _get_status_message(status: str) -> str:
    """Get human-readable status message"""
    messages = {
        "queued": "Task queued, waiting for worker",
        "processing": "Validating addresses with OSM API",
        "completed": "OSM validation completed successfully",
        "failed": "OSM validation failed",
        "rate_limited": "Rate limited by OSM API, will retry automatically"
    }
    return messages.get(status, f"Status: {status}")


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.post(
    "/validate",
    response_model=OSMValidationTaskResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Apply OSM address validation",
    description="""
    Queue an OSM address validation/enrichment task for the specified file.
    
    The validation will:
    1. Load the file from MinIO (from transformed/, cleaned/, or raw/ folder)
    2. Detect address columns (supports multiple address sets per row)
    3. Extract and filter addresses by country
    4. Validate addresses using OSM Nominatim API (rate limited: 1/second)
    5. Handle PO Boxes (flagged but not geocoded)
    6. Preserve Suite/Unit numbers
    7. Enrich addresses with coordinates, OSM IDs, confidence scores
    8. Save enriched file to MinIO /enriched/ folder
    9. Save detailed results JSON to MinIO dataforge-files/osm-results/ path
    
    Returns immediately with a task_id for status tracking.
    """
)
async def apply_osm_validation(
    request: ApplyOSMValidationRequest,
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Apply OSM validation/enrichment to a file
    """
    try:
        # Get user ID safely - handle both Dict and User object
        user_id = getattr(current_user, 'id', None) or current_user.get('id') or current_user.get('user_id')
        logger.info(f"OSM validation requested for file_id={request.file_id} by user={user_id}")
        
        # 1. Validate file exists and is ready for validation
        file_service = FileCatalogService(db)
        file_record = await file_service.get_file(request.file_id, current_user)
        
        if not file_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File {request.file_id} not found"
            )
        
        # 2. Check file status based on source stage (PRESERVED from old implementation)
        transformation_status = getattr(file_record, 'transformation_status', None)
        cleaning_status = getattr(file_record, 'cleaning_status', None)
        
        source_stage = request.source_file_stage or "cleaned"
        
        # Validate that prerequisite processing is complete
        if source_stage == "transformed":
            if transformation_status and transformation_status.lower() not in ("completed", "success"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Transformation not completed for file {request.file_id}. Current status: {transformation_status}"
                )
        elif source_stage == "cleaned":
            if cleaning_status and cleaning_status.lower() not in ("completed", "success"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cleaning not completed for file {request.file_id}. Current status: {cleaning_status}"
                )
        
        # 3. Estimate address count
        estimated_addresses = getattr(file_record, 'row_count', 100) or 100
        
        # 4. Queue the Celery task using send_task (no import needed)
        # Serialize address_columns if provided (convert Pydantic models to dicts)
        address_columns_serialized = None
        if request.address_columns:
            address_columns_serialized = [col.model_dump() for col in request.address_columns]
        
        task = celery_app.send_task(
            'tasks.address_enrichment.osm_validate',
            kwargs={
                'file_id': str(request.file_id),
                'country_filter': request.country_filter or "US",
                'source_file_stage': source_stage,
                'enable_caching': request.enable_caching if request.enable_caching is not None else True,
                'priority': request.priority or 5,
                # NEW PARAMETERS (2026-01-25): Column specification
                'address_columns': address_columns_serialized,
                'auto_detect_columns': request.auto_detect_columns if hasattr(request, 'auto_detect_columns') else True,
                'detection_strictness': request.detection_strictness if hasattr(request, 'detection_strictness') else 'strict',
            },
            queue='osm_validation'
        )
        
        logger.info(f"OSM validation task queued: task_id={task.id}, file_id={request.file_id}")
        
        # 5. Estimate duration
        estimated_duration = _estimate_validation_duration(
            estimated_addresses,
            request.enable_caching if request.enable_caching is not None else True,
            request.country_filter or "US"
        )
        
        return OSMValidationTaskResponse(
            task_id=task.id,
            file_id=request.file_id,
            status="queued",
            message="OSM validation task queued successfully. Use GET /validations/osm/status/{task_id} to track progress.",
            estimated_duration_seconds=estimated_duration,
            addresses_to_validate=estimated_addresses
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error queuing OSM validation task: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to queue OSM validation task: {str(e)}"
        )


@router.get(
    "/status/{task_id}",
    response_model=OSMValidationStatusResponse,
    summary="Get OSM validation status",
    description="""
    Check the status of an OSM validation task.
    
    Status progression:
    - queued → processing → completed/failed
    
    Results are stored in MinIO bucket: osm-results/{task_id}/results.json
    
    Returns detailed information about:
    - Current status
    - Progress percentage
    - Execution timing
    - Addresses validated and enriched
    - Average confidence score
    - API performance metrics
    - Error details (if failed)
    """
)
async def get_osm_validation_status(
    task_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get status of an OSM validation task.
    
    Checks both Celery task state and MinIO for results.
    """
    try:
        logger.info(f"OSM validation status requested for task_id={task_id}")
        
        # 1. Check Celery task state
        task_result = celery_app.AsyncResult(task_id)
        celery_state = task_result.state
        
        # 2. Try to get results from MinIO
        minio_results = _get_results_from_minio(task_id)
        
        # 3. Determine overall status
        if minio_results:
            # Results exist in MinIO - use them as source of truth
            result_status = minio_results.get('status', 'completed')
            
            return OSMValidationStatusResponse(
                task_id=task_id,
                file_id=minio_results.get('file_id'),
                status=result_status,
                message=_get_status_message(result_status),
                progress_percent=100 if result_status == 'completed' else 0,
                
                # Counts
                total_addresses=minio_results.get('addresses_processed', 0),
                addresses_validated=minio_results.get('addresses_validated', 0),
                addresses_enriched=minio_results.get('addresses_validated', 0),
                addresses_failed=minio_results.get('addresses_failed', 0),
                
                # Confidence
                average_confidence=minio_results.get('average_confidence', 0),
                
                # API metrics
                api_calls_made=minio_results.get('api_calls_total', 0),
                cache_hit_rate=minio_results.get('cache_hit_rate', 0),
                average_api_time_ms=int(minio_results.get('api_average_response_time_ms', 0) or 0),
                p95_api_time_ms=int(minio_results.get('api_p95_response_time_ms', 0) or 0),
                
                # Timing
                started_at=minio_results.get('started_at'),
                completed_at=minio_results.get('completed_at'),
                duration_seconds=minio_results.get('total_duration_seconds'),
                
                # Output
                enriched_file_path=minio_results.get('enriched_file_path'),
                
                # Error (if failed)
                error_message=minio_results.get('error'),
            )
        
        # 4. No MinIO results yet - check Celery state
        if celery_state == 'PENDING':
            return OSMValidationStatusResponse(
                task_id=task_id,
                status="queued",
                message=_get_status_message("queued"),
                progress_percent=0,
            )
        
        elif celery_state == 'STARTED' or celery_state == 'PROGRESS':
            meta = task_result.info or {}
            progress = meta.get('progress', 10)
            stage = meta.get('stage', 'processing')
            
            return OSMValidationStatusResponse(
                task_id=task_id,
                status="processing",
                message=f"Processing: {stage}",
                progress_percent=progress,
                total_addresses=meta.get('total_addresses', 0),
                addresses_validated=meta.get('addresses_processed', 0),
            )
        
        elif celery_state == 'SUCCESS':
            result = task_result.result or {}
            return OSMValidationStatusResponse(
                task_id=task_id,
                file_id=result.get('file_id'),
                status="completed",
                message=_get_status_message("completed"),
                progress_percent=100,
                addresses_validated=result.get('addresses_validated', 0),
                average_confidence=result.get('average_confidence', 0),
                enriched_file_path=result.get('enriched_file_path'),
            )
        
        elif celery_state == 'FAILURE':
            error_info = str(task_result.info) if task_result.info else "Unknown error"
            return OSMValidationStatusResponse(
                task_id=task_id,
                status="failed",
                message=_get_status_message("failed"),
                progress_percent=0,
                error_message=error_info,
            )
        
        else:
            return OSMValidationStatusResponse(
                task_id=task_id,
                status=celery_state.lower(),
                message=f"Status: {celery_state}",
                progress_percent=0,
            )
        
    except Exception as e:
        logger.error(f"Error getting OSM validation status: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get validation status: {str(e)}"
        )


@router.get(
    "/results/{task_id}",
    summary="Get full OSM validation results by task_id",
    description="Retrieve the complete validation results JSON from MinIO using the task/execution ID"
)
async def get_osm_validation_results(
    task_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get full validation results from MinIO by task_id.
    
    Returns the complete results.json file with all metrics and timing data.
    """
    try:
        results = _get_results_from_minio(task_id)
        
        if not results:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Results not found for task {task_id}. Task may still be processing."
            )
        
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting OSM validation results: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get validation results: {str(e)}"
        )


@router.get(
    "/results/file/{file_id}",
    response_model=OSMValidationResultsListResponse,
    summary="Get OSM validation results by file_id",
    description="Retrieve the most recent OSM validation results for a specific file"
)
async def get_osm_validation_results_by_file_id(
    file_id: UUID,
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get OSM validation results from MinIO by file_id.
    
    Returns all validation executions for this file.
    """
    try:
        logger.info(f"Fetching OSM validation results for file_id={file_id}")
        
        # 1. Verify file exists
        file_record = db.query(FileCatalog).filter(
            and_(
                FileCatalog.file_id == file_id,
                FileCatalog.is_deleted == False
            )
        ).first()
        
        if not file_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File not found: {file_id}"
            )
        
        # 2. Search MinIO for all results for this file
        minio_service = MinIOService()
        results_list = []
        
        try:
            objects = list(minio_service.client.list_objects(
                minio_service.bucket_name,
                prefix=f"{OSM_RESULTS_PREFIX}/",
                recursive=True
            ))
            
            for obj in objects:
                if obj.object_name.endswith('results.json'):
                    try:
                        path_parts = obj.object_name.split('/')
                        if len(path_parts) >= 2:
                            execution_id = path_parts[1]
                        else:
                            continue
                        
                        results = _get_results_from_minio(execution_id)
                        
                        if results and results.get('file_id') == str(file_id):
                            results_list.append({
                                'execution_id': results.get('execution_id'),
                                'status': results.get('status'),
                                'started_at': results.get('started_at'),
                                'completed_at': results.get('completed_at'),
                                'addresses_validated': results.get('addresses_validated', 0),
                                'addresses_failed': results.get('addresses_failed', 0),
                                'average_confidence': results.get('average_confidence', 0),
                                'total_duration_seconds': results.get('total_duration_seconds'),
                                'enriched_file_path': results.get('enriched_file_path'),
                                'match_types': results.get('match_types', {}),
                                'confidence_distribution': results.get('confidence_distribution', {}),
                            })
                    except Exception as e:
                        logger.debug(f"Error reading result {obj.object_name}: {e}")
                        continue
        except Exception as e:
            logger.warning(f"Error searching MinIO for results: {e}")
        
        # 3. Sort by completion time (most recent first)
        results_list.sort(key=lambda x: x.get('completed_at') or '', reverse=True)
        
        # 4. If no results found, return empty list (not 404)
        return OSMValidationResultsListResponse(
            file_id=file_id,
            total_executions=len(results_list),
            results=results_list
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching validation results by file_id: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch validation results: {str(e)}"
        )


@router.get(
    "/download/{file_id}",
    summary="Get download URL or stream enriched file (by file_id)",
    description="""
    Get a presigned URL or directly download the OSM-enriched file from MinIO.
    
    The enriched file contains:
    - Original data
    - Latitude and longitude coordinates
    - OSM place IDs
    - Confidence scores
    - Match types
    - PO Box flags
    - Formatted addresses
    
    Use ?stream=true to download the file directly through the API (recommended for Docker environments).
    Without stream=true, returns a presigned URL valid for 1 hour.
    """
)
async def download_enriched_file_by_file_id(
    file_id: UUID,
    stream: bool = Query(False, description="Stream file directly through API instead of returning presigned URL"),
    db: Session = Depends(get_platform_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get download URL or stream OSM-enriched file using file_id.
    
    - With stream=false (default): Returns presigned URL for downloading
    - With stream=true: Streams file directly through API (recommended for Docker)
    
    FIXED (2026-01-25): 
    - Added stream=true option for Docker environments
    - Now returns all required fields for OSMValidationDownloadResponse
    """
    try:
        logger.info(f"OSM enriched file download requested for file_id={file_id}, stream={stream}")
        
        # 1. Get file record from database to retrieve original_filename
        file_record = db.query(FileCatalog).filter(
            and_(
                FileCatalog.file_id == file_id,
                FileCatalog.is_deleted == False
            )
        ).first()
        
        if not file_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File not found: {file_id}"
            )
        
        # 2. Get original filename from database record
        original_filename = file_record.original_filename
        
        # 3. Find the enriched file in MinIO
        minio_service = MinIOService()
        enriched_prefix = f"enriched/{file_id}"
        
        objects = list(minio_service.client.list_objects(
            MINIO_FILES_BUCKET,
            prefix=enriched_prefix,
            recursive=True
        ))
        
        if not objects:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No enriched file found for file_id {file_id}. Run OSM validation first."
            )
        
        # 4. Get the enriched file path and size
        enriched_path = objects[0].object_name
        
        # Get file size
        file_size_bytes = None
        try:
            stat = minio_service.client.stat_object(MINIO_FILES_BUCKET, enriched_path)
            file_size_bytes = stat.size
        except Exception:
            pass
        
        # 5. Construct enriched filename from original
        if '.' in original_filename:
            base_name = original_filename.rsplit('.', 1)[0]
        else:
            base_name = original_filename
        enriched_filename = f"{base_name}_osm_enriched.xlsx"
        
        # 6. If stream=true, download and stream the file directly
        if stream:
            logger.info(f"Streaming file directly: {enriched_path}")
            response = minio_service.client.get_object(MINIO_FILES_BUCKET, enriched_path)
            
            return StreamingResponse(
                response,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={
                    "Content-Disposition": f'attachment; filename="{enriched_filename}"',
                    "Content-Length": str(file_size_bytes) if file_size_bytes else ""
                }
            )
        
        # 7. Generate presigned URL with 1 hour expiry (for non-Docker environments)
        url_expiry = timedelta(hours=1)
        expires_at = datetime.now(timezone.utc) + url_expiry
        
        # Use internal MinIO client to generate URL, then replace hostname
        # Note: This may not work in Docker - use stream=true instead
        presigned_url = minio_service.client.presigned_get_object(
            MINIO_FILES_BUCKET,
            enriched_path,
            expires=url_expiry
        )
        
        # Replace internal hostname with external for client access
        import os
        external_host = os.environ.get('MINIO_EXTERNAL_ENDPOINT', 'localhost:9000')
        internal_host = os.environ.get('MINIO_ENDPOINT', 'minio:9000')
        presigned_url = presigned_url.replace(f"http://{internal_host}", f"http://{external_host}")
        
        logger.info(f"Generated presigned URL (replaced {internal_host} -> {external_host})")
        
        # 8. Try to get validation summary from MinIO results
        validation_summary = None
        try:
            results = _get_results_by_file_id_from_minio(str(file_id))
            if results:
                validation_summary = {
                    'addresses_validated': results.get('addresses_validated', 0),
                    'average_confidence': results.get('average_confidence', 0),
                    'po_boxes_detected': results.get('po_boxes_detected', 0),
                    'match_types': results.get('match_types', {})
                }
        except Exception as e:
            logger.debug(f"Could not retrieve validation summary: {e}")
        
        # 9. Return COMPLETE response with ALL required fields
        return OSMValidationDownloadResponse(
            file_id=file_id,
            original_filename=original_filename,
            enriched_filename=enriched_filename,
            download_url=presigned_url,
            file_size_bytes=file_size_bytes,
            validation_summary=validation_summary,
            expires_at=expires_at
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
    "/download/task/{task_id}",
    summary="Download enriched file (by task_id)",
    description="Stream the OSM-enriched Excel file directly"
)
async def download_enriched_file_by_task_id(
    task_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Download the enriched file from MinIO using task_id.
    Streams the file directly to the client.
    """
    try:
        # Get results to find file path
        results = _get_results_from_minio(task_id)
        
        if not results:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Results not found for task {task_id}"
            )
        
        if results.get('status') != 'completed':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Validation not completed. Status: {results.get('status')}"
            )
        
        enriched_path = results.get('enriched_file_path')
        if not enriched_path:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Enriched file path not found in results"
            )
        
        # Download from MinIO
        minio_service = MinIOService()
        response = minio_service.client.get_object(MINIO_FILES_BUCKET, enriched_path)
        
        # Stream the file
        filename = enriched_path.split('/')[-1]
        
        return StreamingResponse(
            response,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading enriched file: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to download file: {str(e)}"
        )


@router.get(
    "/results",
    response_model=OSMValidationResultsListResponse,
    summary="List OSM validation results",
    description="""
    Get a list of OSM validation results with filtering and pagination.
    
    Filter by:
    - file_id: Specific file
    - status: queued, processing, completed, failed
    - min_confidence: Minimum average confidence score
    
    Results are read from MinIO bucket.
    """
)
async def list_osm_validation_results(
    file_id: Optional[UUID] = None,
    status_filter: Optional[str] = None,
    min_confidence: Optional[float] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    List OSM validation results from MinIO.
    """
    try:
        minio_service = MinIOService()
        
        # List all objects in the osm-results/ prefix of existing bucket
        try:
            objects = list(minio_service.client.list_objects(
                minio_service.bucket_name,
                prefix=f"{OSM_RESULTS_PREFIX}/",
                recursive=True
            ))
        except Exception as e:
            # Prefix might not have any objects yet
            logger.warning(f"Could not list results: {e}")
            return OSMValidationResultsListResponse(
                file_id=file_id or UUID('00000000-0000-0000-0000-000000000000'),
                total_executions=0,
                results=[]
            )
        
        # Collect and filter results
        all_results = []
        for obj in objects:
            if obj.object_name.endswith('results.json'):
                try:
                    # Extract execution_id from path: osm-results/{execution_id}/results.json
                    path_parts = obj.object_name.split('/')
                    if len(path_parts) >= 2:
                        execution_id = path_parts[1]  # Index 1 because osm-results/ is index 0
                    else:
                        continue
                    result = _get_results_from_minio(execution_id)
                    
                    if result:
                        # Apply filters
                        if file_id and result.get('file_id') != str(file_id):
                            continue
                        if status_filter and result.get('status') != status_filter:
                            continue
                        if min_confidence and (result.get('average_confidence') or 0) < min_confidence:
                            continue
                        
                        all_results.append({
                            'execution_id': result.get('execution_id'),
                            'file_id': result.get('file_id'),
                            'status': result.get('status'),
                            'started_at': result.get('started_at'),
                            'completed_at': result.get('completed_at'),
                            'addresses_validated': result.get('addresses_validated', 0),
                            'addresses_failed': result.get('addresses_failed', 0),
                            'average_confidence': result.get('average_confidence', 0),
                            'total_duration_seconds': result.get('total_duration_seconds'),
                            'enriched_file_path': result.get('enriched_file_path'),
                        })
                except Exception as e:
                    logger.warning(f"Error reading result {obj.object_name}: {e}")
                    continue
        
        # Sort by start time (most recent first)
        all_results.sort(key=lambda x: x.get('started_at', ''), reverse=True)
        
        # Paginate
        total = len(all_results)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        page_results = all_results[start_idx:end_idx]
        
        # Determine file_id for response (use filter if provided, else use first result's file_id)
        response_file_id = file_id
        if not response_file_id and page_results:
            try:
                response_file_id = UUID(page_results[0].get('file_id'))
            except (ValueError, TypeError):
                response_file_id = UUID('00000000-0000-0000-0000-000000000000')
        elif not response_file_id:
            response_file_id = UUID('00000000-0000-0000-0000-000000000000')
        
        return OSMValidationResultsListResponse(
            file_id=response_file_id,
            total_executions=total,
            results=page_results
        )
        
    except Exception as e:
        logger.error(f"Error listing OSM validation results: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list OSM validation results: {str(e)}"
        )


@router.get(
    "/history",
    summary="Get validation history for a file",
    description="List all OSM validation executions for a specific file"
)
async def get_validation_history(
    file_id: UUID = Query(..., description="File ID to get history for"),
    limit: int = Query(10, ge=1, le=100, description="Maximum results to return"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get validation history for a file.
    
    Lists all OSM validation results stored in MinIO for the given file.
    """
    try:
        minio_service = MinIOService()
        
        # List all objects in the osm-results/ prefix
        try:
            objects = minio_service.client.list_objects(
                minio_service.bucket_name,
                prefix=f"{OSM_RESULTS_PREFIX}/",
                recursive=True
            )
        except Exception:
            return {
                'file_id': str(file_id),
                'total_executions': 0,
                'executions': []
            }
        
        # Filter and collect results for this file
        history = []
        for obj in objects:
            if obj.object_name.endswith('results.json'):
                try:
                    # Extract execution_id from path: osm-results/{execution_id}/results.json
                    path_parts = obj.object_name.split('/')
                    if len(path_parts) >= 2:
                        execution_id = path_parts[1]
                    else:
                        continue
                    results = _get_results_from_minio(execution_id)
                    
                    if results and results.get('file_id') == str(file_id):
                        history.append({
                            'execution_id': results.get('execution_id'),
                            'status': results.get('status'),
                            'started_at': results.get('started_at'),
                            'completed_at': results.get('completed_at'),
                            'addresses_validated': results.get('addresses_validated', 0),
                            'average_confidence': results.get('average_confidence', 0),
                            'po_boxes_detected': results.get('po_boxes_detected', 0),
                            'enriched_file_path': results.get('enriched_file_path'),
                        })
                except Exception:
                    continue
        
        # Sort by start time (most recent first) and limit
        history.sort(key=lambda x: x.get('started_at', ''), reverse=True)
        
        return {
            'file_id': str(file_id),
            'total_executions': len(history),
            'executions': history[:limit]
        }
        
    except Exception as e:
        logger.error(f"Error getting validation history: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get validation history: {str(e)}"
        )
