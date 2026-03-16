"""
Batch Endpoints
RESTful API endpoints for batch management including file tracking and statistics.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_required, get_pagination, PaginationParams
from schemas.batch import (
    BatchCreate,
    BatchUpdate,
    BatchResponse,
    BatchListResponse,
    BatchStatistics
)
from services.batch_service import BatchService
from src.models.platform_models import BatchStatus

router = APIRouter()


@router.post(
    "/",
    response_model=BatchResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new batch",
    description="Create a new batch for file upload tracking"
)
async def create_batch(
    batch: BatchCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Create a new batch.
    
    - **batch_name**: Batch name (required)
    - **project_id**: Parent project ID (required)
    - **received_date**: Date batch was received (required)
    - **wave_id**: Wave ID (optional)
    - **operating_company_id**: Operating company ID (optional)
    - **source_system**: Source system name (optional)
    - **extract_date**: Data extraction date (optional)
    """
    db_batch = BatchService.create_batch(db, batch, current_user)
    
    # Build response with relationship names
    response = BatchResponse.model_validate(db_batch)
    
    # Add related names
    if db_batch.project:
        response.project_name = db_batch.project.project_name
    if db_batch.wave:
        response.wave_name = db_batch.wave.wave_name
    if db_batch.operating_company:
        response.opco_name = db_batch.operating_company.opco_name
    
    return response


@router.get(
    "/",
    response_model=BatchListResponse,
    summary="List all batches",
    description="Get a paginated list of all batches with optional filtering"
)
async def list_batches(
    pagination: PaginationParams = Depends(get_pagination),
    project_id: Optional[str] = Query(None, description="Filter by project ID"),
    wave_id: Optional[str] = Query(None, description="Filter by wave ID (use 'null' for batches without wave)"),
    operating_company_id: Optional[str] = Query(None, description="Filter by operating company ID (use 'null' for batches without OpCo)"),
    status: Optional[BatchStatus] = Query(None, description="Filter by batch status"),
    db: Session = Depends(get_db)
):
    """
    List all batches with pagination and optional filtering.
    
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Maximum number of records to return (default: 100, max: 1000)
    - **project_id**: Filter by project ID
    - **wave_id**: Filter by wave ID (use 'null' for batches not assigned to a wave)
    - **operating_company_id**: Filter by operating company ID (use 'null' for batches without OpCo)
    - **status**: Filter by batch status (RECEIVED, PROCESSING, COMPLETED, FAILED)
    """
    batches, total = BatchService.list_batches(
        db,
        skip=pagination.skip,
        limit=pagination.limit,
        project_id=project_id,
        wave_id=wave_id,
        operating_company_id=operating_company_id,
        status=status
    )
    
    # Convert to response models with relationship names
    items = []
    for batch in batches:
        response = BatchResponse.model_validate(batch)
        
        # Add related names
        if batch.project:
            response.project_name = batch.project.project_name
        if batch.wave:
            response.wave_name = batch.wave.wave_name
        if batch.operating_company:
            response.opco_name = batch.operating_company.opco_name
        
        items.append(response)
    
    return BatchListResponse(
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items
    )


@router.get(
    "/{batch_id}",
    response_model=BatchResponse,
    summary="Get batch by ID",
    description="Get detailed information about a specific batch"
)
async def get_batch(
    batch_id: str = Path(..., description="Batch ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get a batch by ID.
    
    Returns detailed batch information including statistics and related entity names.
    """
    batch = BatchService.get_batch_or_404(db, batch_id)
    
    # Build response with relationship names
    response = BatchResponse.model_validate(batch)
    
    # Add related names
    if batch.project:
        response.project_name = batch.project.project_name
    if batch.wave:
        response.wave_name = batch.wave.wave_name
    if batch.operating_company:
        response.opco_name = batch.operating_company.opco_name
    
    return response


@router.put(
    "/{batch_id}",
    response_model=BatchResponse,
    summary="Update batch",
    description="Update an existing batch"
)
async def update_batch(
    batch_id: str = Path(..., description="Batch ID (UUID)"),
    batch_update: BatchUpdate = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Update an existing batch.
    
    Only provided fields will be updated. Omitted fields remain unchanged.
    
    Common updates:
    - Change batch status (RECEIVED → PROCESSING → COMPLETED/FAILED)
    - Assign to a wave
    - Assign to an operating company
    - Update notes
    """
    db_batch = BatchService.update_batch(db, batch_id, batch_update, current_user)
    
    # Build response with relationship names
    response = BatchResponse.model_validate(db_batch)
    
    # Add related names
    if db_batch.project:
        response.project_name = db_batch.project.project_name
    if db_batch.wave:
        response.wave_name = db_batch.wave.wave_name
    if db_batch.operating_company:
        response.opco_name = db_batch.operating_company.opco_name
    
    return response


@router.delete(
    "/{batch_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete batch",
    description="Delete a batch"
)
async def delete_batch(
    batch_id: str = Path(..., description="Batch ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Delete a batch.
    
    ⚠️ **Restrictions**:
    - Cannot delete if batch has associated datasets
    - Associated files will be cascade deleted
    
    Delete or reassign datasets first before deleting the batch.
    """
    BatchService.delete_batch(db, batch_id)
    return None


@router.get(
    "/{batch_id}/statistics",
    response_model=BatchStatistics,
    summary="Get batch statistics",
    description="Get detailed statistics for a batch"
)
async def get_batch_statistics(
    batch_id: str = Path(..., description="Batch ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get batch statistics including:
    - File count and total record count
    - File counts by status (INGESTED, PROCESSING, COMPLETED, FAILED)
    - Dataset count (datasets created from this batch)
    """
    # Verify batch exists
    BatchService.get_batch_or_404(db, batch_id)
    
    # Get statistics
    stats = BatchService.get_batch_statistics(db, batch_id)
    
    return BatchStatistics(
        batch_id=batch_id,
        **stats
    )


@router.post(
    "/{batch_id}/recalculate-statistics",
    response_model=BatchResponse,
    summary="Recalculate batch statistics",
    description="Recalculate file count and total record count from actual files"
)
async def recalculate_batch_statistics(
    batch_id: str = Path(..., description="Batch ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Recalculate and update batch statistics from actual files.
    
    This endpoint:
    - Counts all files in the batch
    - Sums up total records across all files
    - Updates the batch's file_count and total_record_count fields
    
    Useful after files are added, removed, or updated.
    """
    db_batch = BatchService.update_batch_statistics(db, batch_id)
    
    # Build response with relationship names
    response = BatchResponse.model_validate(db_batch)
    
    # Add related names
    if db_batch.project:
        response.project_name = db_batch.project.project_name
    if db_batch.wave:
        response.wave_name = db_batch.wave.wave_name
    if db_batch.operating_company:
        response.opco_name = db_batch.operating_company.opco_name
    
    return response
