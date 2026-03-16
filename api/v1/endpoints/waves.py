"""
Wave Endpoints
RESTful API endpoints for wave management.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session
from api.dependencies.auth import get_current_user_id
from api.dependencies import get_db, get_current_user_required, get_pagination, PaginationParams
from schemas.wave import (
    WaveCreate,
    WaveUpdate,
    WaveResponse,
    WaveListResponse
)
from services.wave_service import WaveService

router = APIRouter()


@router.post(
    "/",
    response_model=WaveResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new wave",
    description="Create a new conversion wave within a project"
)
async def create_wave(
    wave: WaveCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """
    Create a new wave.
    
    - **wave_code**: Unique wave code within project (required)
    - **wave_name**: Wave name (required)
    - **project_id**: Parent project ID (required)
    - **cutoff_date**: Data cutoff date (optional)
    - **target_load_date**: Target load date (optional)
    """
    db_wave = WaveService.create_wave(db, wave, current_user)
    
    # Add statistics
    stats = WaveService.get_wave_statistics(db, db_wave.id)
    
    # Convert to response model
    response = WaveResponse.model_validate(db_wave)
    response.batch_count = stats["batch_count"]
    response.dataset_count = stats["dataset_count"]
    
    return response


@router.get(
    "/",
    response_model=WaveListResponse,
    summary="List all waves",
    description="Get a paginated list of all waves with optional filtering"
)
async def list_waves(
    pagination: PaginationParams = Depends(get_pagination),
    project_id: Optional[str] = Query(None, description="Filter by project ID"),
    status_filter: Optional[str] = Query(None, description="Filter by wave status"),
    db: Session = Depends(get_db)
):
    """
    List all waves with pagination and optional filtering.
    
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Maximum number of records to return (default: 100, max: 1000)
    - **project_id**: Filter by project ID
    - **status**: Filter by wave status (PLANNED, IN_PROGRESS, COMPLETED, CANCELLED)
    """
    waves, total = WaveService.list_waves(
        db,
        skip=pagination.skip,
        limit=pagination.limit,
        project_id=project_id,
        status_filter=status_filter
    )
    
    # Convert to response models with statistics
    items = []
    for wave in waves:
        stats = WaveService.get_wave_statistics(db, wave.id)
        response = WaveResponse.model_validate(wave)
        response.batch_count = stats["batch_count"]
        response.dataset_count = stats["dataset_count"]
        items.append(response)
    
    return WaveListResponse(
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items
    )


@router.get(
    "/{wave_id}",
    response_model=WaveResponse,
    summary="Get wave by ID",
    description="Get detailed information about a specific wave"
)
async def get_wave(
    wave_id: str = Path(..., description="Wave ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get a wave by ID.
    
    Returns detailed wave information including statistics.
    """
    wave = WaveService.get_wave_or_404(db, wave_id)
    
    # Add statistics
    stats = WaveService.get_wave_statistics(db, wave.id)
    
    # Convert to response model
    response = WaveResponse.model_validate(wave)
    response.batch_count = stats["batch_count"]
    response.dataset_count = stats["dataset_count"]
    
    return response


@router.get(
    "/by-code/{project_id}/{wave_code}",
    response_model=WaveResponse,
    summary="Get wave by code",
    description="Get wave by unique code within a project"
)
async def get_wave_by_code(
    project_id: str = Path(..., description="Project ID"),
    wave_code: str = Path(..., description="Wave code"),
    db: Session = Depends(get_db)
):
    """
    Get a wave by its unique code within a project.
    """
    wave = WaveService.get_wave_by_code(db, project_id, wave_code)
    
    if not wave:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Wave with code '{wave_code}' not found in project '{project_id}'"
        )
    
    # Add statistics
    stats = WaveService.get_wave_statistics(db, wave.id)
    
    # Convert to response model
    response = WaveResponse.model_validate(wave)
    response.batch_count = stats["batch_count"]
    response.dataset_count = stats["dataset_count"]
    
    return response


@router.put(
    "/{wave_id}",
    response_model=WaveResponse,
    summary="Update wave",
    description="Update an existing wave"
)
async def update_wave(
    wave_id: str = Path(..., description="Wave ID (UUID)"),
    wave_update: WaveUpdate = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """
    Update an existing wave.
    
    Only provided fields will be updated. Omitted fields remain unchanged.
    """
    db_wave = WaveService.update_wave(db, wave_id, wave_update, current_user)
    
    # Add statistics
    stats = WaveService.get_wave_statistics(db, db_wave.id)
    
    # Convert to response model
    response = WaveResponse.model_validate(db_wave)
    response.batch_count = stats["batch_count"]
    response.dataset_count = stats["dataset_count"]
    
    return response


@router.delete(
    "/{wave_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete wave",
    description="Delete a wave and all its related data"
)
async def delete_wave(
    wave_id: str = Path(..., description="Wave ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """
    Delete a wave.
    
    ⚠️ **Warning**: This will permanently delete:
    - The wave
    - All batches in the wave
    - All datasets in the wave
    - All related data
    
    This action cannot be undone.
    """
    WaveService.delete_wave(db, wave_id)
    return None


@router.get(
    "/{wave_id}/statistics",
    summary="Get wave statistics",
    description="Get detailed statistics for a wave"
)
async def get_wave_statistics(
    wave_id: str = Path(..., description="Wave ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get wave statistics including batch count, dataset count, etc.
    """
    # Verify wave exists
    WaveService.get_wave_or_404(db, wave_id)
    
    # Get statistics
    stats = WaveService.get_wave_statistics(db, wave_id)
    
    return {
        "wave_id": wave_id,
        **stats
    }
