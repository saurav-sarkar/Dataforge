"""
Dataset Version Endpoints
RESTful API endpoints for dataset version management including lifecycle operations.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_required, get_pagination, PaginationParams
from schemas.dataset_version import (
    DatasetVersionCreate,
    DatasetVersionUpdate,
    DatasetVersionResponse,
    DatasetVersionListResponse,
    DatasetVersionStatistics,
    VersionLockRequest,
    VersionStatusUpdate
)
from services.dataset_version_service import DatasetVersionService
from src.models.platform_models import VersionStatus

router = APIRouter()


@router.post(
    "/",
    response_model=DatasetVersionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new dataset version",
    description="Create a new version for a dataset with auto-incrementing version number"
)
async def create_version(
    version: DatasetVersionCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Create a new dataset version.
    
    Version numbers are auto-incremented per dataset.
    
    - **dataset_id**: Parent dataset ID (required)
    - **batch_id**: Source batch ID (optional)
    - **file_id**: Source file ID (optional)
    - **parent_version_id**: Parent version for transformations (optional)
    - **transform_set_id**: Transform set applied (optional)
    - **record_count**: Number of records (optional, default: 0)
    - **column_count**: Number of columns (optional, default: 0)
    - **status**: Version status (optional, default: DRAFT)
    - **notes**: Version notes (optional)
    - **profile_summary**: Profiling data (optional)
    """
    db_version = DatasetVersionService.create_version(db, version, current_user)
    
    # Build response with relationship names
    response = DatasetVersionResponse.model_validate(db_version)
    
    # Add related names
    if db_version.dataset:
        response.dataset_code = db_version.dataset.dataset_code
        response.dataset_name = db_version.dataset.dataset_name
    if db_version.batch:
        response.batch_name = db_version.batch.batch_name
    if db_version.file:
        response.file_name = db_version.file.original_filename
    if db_version.parent_version:
        response.parent_version_number = db_version.parent_version.version_number
    
    # Add computed fields
    response.is_locked = db_version.status == VersionStatus.LOCKED
    response.column_schema_count = len(db_version.columns) if db_version.columns else 0
    
    return response


@router.get(
    "/",
    response_model=DatasetVersionListResponse,
    summary="List all dataset versions",
    description="Get a paginated list of all dataset versions with optional filtering"
)
async def list_versions(
    pagination: PaginationParams = Depends(get_pagination),
    dataset_id: Optional[str] = Query(None, description="Filter by dataset ID"),
    batch_id: Optional[str] = Query(None, description="Filter by batch ID"),
    file_id: Optional[str] = Query(None, description="Filter by file ID"),
    version_status: Optional[VersionStatus] = Query(None, alias="status", description="Filter by version status"),
    project_id: Optional[str] = Query(None, description="Filter by project ID (via dataset)"),
    db: Session = Depends(get_db)
):
    """
    List all dataset versions with pagination and optional filtering.
    
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Maximum number of records to return (default: 100, max: 1000)
    - **dataset_id**: Filter by dataset ID
    - **batch_id**: Filter by batch ID
    - **file_id**: Filter by file ID
    - **status**: Filter by version status (DRAFT, READY, LOCKED, ARCHIVED)
    - **project_id**: Filter by project ID (via dataset relationship)
    """
    versions, total = DatasetVersionService.list_versions(
        db,
        skip=pagination.skip,
        limit=pagination.limit,
        dataset_id=dataset_id,
        batch_id=batch_id,
        file_id=file_id,
        status=version_status,
        project_id=project_id
    )
    
    # Convert to response models with relationship names
    items = []
    for version in versions:
        response = DatasetVersionResponse.model_validate(version)
        
        # Add related names
        if version.dataset:
            response.dataset_code = version.dataset.dataset_code
            response.dataset_name = version.dataset.dataset_name
        if version.batch:
            response.batch_name = version.batch.batch_name
        if version.file:
            response.file_name = version.file.original_filename
        if version.parent_version:
            response.parent_version_number = version.parent_version.version_number
        
        # Add computed fields
        response.is_locked = version.status == VersionStatus.LOCKED
        response.column_schema_count = len(version.columns) if version.columns else 0
        
        items.append(response)
    
    return DatasetVersionListResponse(
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items
    )


@router.get(
    "/{version_id}",
    response_model=DatasetVersionResponse,
    summary="Get dataset version by ID",
    description="Get detailed information about a specific dataset version"
)
async def get_version(
    version_id: str = Path(..., description="Version ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get a dataset version by ID.
    
    Returns detailed version information including:
    - Version number and status
    - Record and column counts
    - Source information (batch, file, parent version)
    - Lock information (if locked)
    - Profiling summary
    """
    version = DatasetVersionService.get_version_or_404(db, version_id)
    
    # Build response with relationship names
    response = DatasetVersionResponse.model_validate(version)
    
    # Add related names
    if version.dataset:
        response.dataset_code = version.dataset.dataset_code
        response.dataset_name = version.dataset.dataset_name
    if version.batch:
        response.batch_name = version.batch.batch_name
    if version.file:
        response.file_name = version.file.original_filename
    if version.parent_version:
        response.parent_version_number = version.parent_version.version_number
    
    # Add computed fields
    response.is_locked = version.status == VersionStatus.LOCKED
    response.column_schema_count = len(version.columns) if version.columns else 0
    
    return response


@router.put(
    "/{version_id}",
    response_model=DatasetVersionResponse,
    summary="Update dataset version",
    description="Update an existing dataset version (DRAFT or READY only)"
)
async def update_version(
    version_id: str = Path(..., description="Version ID (UUID)"),
    version_update: DatasetVersionUpdate = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Update an existing dataset version.
    
    Only DRAFT and READY versions can be updated.
    LOCKED and ARCHIVED versions cannot be modified.
    
    Only provided fields will be updated. Omitted fields remain unchanged.
    
    Common updates:
    - Update record/column counts after profiling
    - Add/update profiling summary
    - Add notes
    """
    db_version = DatasetVersionService.update_version(db, version_id, version_update, current_user)
    
    # Build response with relationship names
    response = DatasetVersionResponse.model_validate(db_version)
    
    # Add related names
    if db_version.dataset:
        response.dataset_code = db_version.dataset.dataset_code
        response.dataset_name = db_version.dataset.dataset_name
    if db_version.batch:
        response.batch_name = db_version.batch.batch_name
    if db_version.file:
        response.file_name = db_version.file.original_filename
    if db_version.parent_version:
        response.parent_version_number = db_version.parent_version.version_number
    
    # Add computed fields
    response.is_locked = db_version.status == VersionStatus.LOCKED
    response.column_schema_count = len(db_version.columns) if db_version.columns else 0
    
    return response


@router.delete(
    "/{version_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete dataset version",
    description="Delete a dataset version (DRAFT or READY only)"
)
async def delete_version(
    version_id: str = Path(..., description="Version ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Delete a dataset version.
    
    ⚠️ **Restrictions**:
    - Can only delete DRAFT or READY versions
    - Cannot delete LOCKED or ARCHIVED versions
    - Cannot delete if version has child versions
    
    Delete child versions first before deleting the parent.
    """
    DatasetVersionService.delete_version(db, version_id)
    return None


@router.post(
    "/{version_id}/status",
    response_model=DatasetVersionResponse,
    summary="Update version status",
    description="Update version status with validation of state transitions"
)
async def update_version_status(
    version_id: str = Path(..., description="Version ID (UUID)"),
    status_update: VersionStatusUpdate = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Update version status with automatic validation of state transitions.
    
    **Valid transitions:**
    - DRAFT → READY, ARCHIVED
    - READY → LOCKED, DRAFT, ARCHIVED
    - LOCKED → ARCHIVED
    - ARCHIVED → (none, final state)
    
    When transitioning to LOCKED:
    - locked_at timestamp is set
    - locked_by is set to current user
    
    Notes are appended to version notes with timestamp.
    """
    db_version = DatasetVersionService.update_version_status(db, version_id, status_update, current_user)
    
    # Build response with relationship names
    response = DatasetVersionResponse.model_validate(db_version)
    
    # Add related names
    if db_version.dataset:
        response.dataset_code = db_version.dataset.dataset_code
        response.dataset_name = db_version.dataset.dataset_name
    if db_version.batch:
        response.batch_name = db_version.batch.batch_name
    if db_version.file:
        response.file_name = db_version.file.original_filename
    if db_version.parent_version:
        response.parent_version_number = db_version.parent_version.version_number
    
    # Add computed fields
    response.is_locked = db_version.status == VersionStatus.LOCKED
    response.column_schema_count = len(db_version.columns) if db_version.columns else 0
    
    return response


@router.post(
    "/{version_id}/lock",
    response_model=DatasetVersionResponse,
    summary="Lock a dataset version",
    description="Lock a READY version to prevent further modifications"
)
async def lock_version(
    version_id: str = Path(..., description="Version ID (UUID)"),
    lock_request: VersionLockRequest = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Lock a dataset version (READY → LOCKED).
    
    Only READY versions can be locked.
    
    Locking a version:
    - Changes status to LOCKED
    - Sets locked_at timestamp
    - Sets locked_by to current user
    - Appends lock notes to version notes
    - Prevents any further modifications
    
    Use this when a version is finalized and should not be changed.
    """
    db_version = DatasetVersionService.lock_version(db, version_id, lock_request, current_user)
    
    # Build response with relationship names
    response = DatasetVersionResponse.model_validate(db_version)
    
    # Add related names
    if db_version.dataset:
        response.dataset_code = db_version.dataset.dataset_code
        response.dataset_name = db_version.dataset.dataset_name
    if db_version.batch:
        response.batch_name = db_version.batch.batch_name
    if db_version.file:
        response.file_name = db_version.file.original_filename
    if db_version.parent_version:
        response.parent_version_number = db_version.parent_version.version_number
    
    # Add computed fields
    response.is_locked = db_version.status == VersionStatus.LOCKED
    response.column_schema_count = len(db_version.columns) if db_version.columns else 0
    
    return response


@router.post(
    "/{version_id}/archive",
    response_model=DatasetVersionResponse,
    summary="Archive a dataset version",
    description="Archive a version (from any status)"
)
async def archive_version(
    version_id: str = Path(..., description="Version ID (UUID)"),
    notes: Optional[str] = Query(None, description="Archive notes"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Archive a dataset version.
    
    Can archive from any status (DRAFT, READY, or LOCKED).
    
    Archiving a version:
    - Changes status to ARCHIVED
    - Appends archive notes
    - Final state (cannot transition from ARCHIVED)
    
    Use this for old versions that should be retained but not actively used.
    """
    db_version = DatasetVersionService.archive_version(db, version_id, current_user, notes)
    
    # Build response with relationship names
    response = DatasetVersionResponse.model_validate(db_version)
    
    # Add related names
    if db_version.dataset:
        response.dataset_code = db_version.dataset.dataset_code
        response.dataset_name = db_version.dataset.dataset_name
    if db_version.batch:
        response.batch_name = db_version.batch.batch_name
    if db_version.file:
        response.file_name = db_version.file.original_filename
    if db_version.parent_version:
        response.parent_version_number = db_version.parent_version.version_number
    
    # Add computed fields
    response.is_locked = db_version.status == VersionStatus.LOCKED
    response.column_schema_count = len(db_version.columns) if db_version.columns else 0
    
    return response


@router.get(
    "/{version_id}/statistics",
    response_model=DatasetVersionStatistics,
    summary="Get version statistics",
    description="Get detailed statistics for a dataset version"
)
async def get_version_statistics(
    version_id: str = Path(..., description="Version ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get dataset version statistics including:
    - Version number and status
    - Record and column counts
    - Column schema count (number of column definitions)
    - Parent version information
    - Lock information
    """
    # Verify version exists
    DatasetVersionService.get_version_or_404(db, version_id)
    
    # Get statistics
    stats = DatasetVersionService.get_version_statistics(db, version_id)
    
    return DatasetVersionStatistics(
        version_id=version_id,
        **stats
    )


# Nested routes under datasets
@router.get(
    "/dataset/{dataset_id}/versions",
    response_model=DatasetVersionListResponse,
    summary="Get all versions for a dataset",
    description="Get all versions belonging to a specific dataset"
)
async def get_dataset_versions(
    dataset_id: str = Path(..., description="Dataset ID (UUID)"),
    pagination: PaginationParams = Depends(get_pagination),
    version_status: Optional[VersionStatus] = Query(None, alias="status", description="Filter by version status"),
    db: Session = Depends(get_db)
):
    """
    Get all versions for a specific dataset.
    
    Returns versions ordered by version number (newest first).
    
    Useful for viewing version history and tracking changes over time.
    """
    versions, total = DatasetVersionService.get_dataset_versions(
        db,
        dataset_id,
        skip=pagination.skip,
        limit=pagination.limit,
        status=version_status
    )
    
    # Convert to response models with relationship names
    items = []
    for version in versions:
        response = DatasetVersionResponse.model_validate(version)
        
        # Add related names
        if version.dataset:
            response.dataset_code = version.dataset.dataset_code
            response.dataset_name = version.dataset.dataset_name
        if version.batch:
            response.batch_name = version.batch.batch_name
        if version.file:
            response.file_name = version.file.original_filename
        if version.parent_version:
            response.parent_version_number = version.parent_version.version_number
        
        # Add computed fields
        response.is_locked = version.status == VersionStatus.LOCKED
        response.column_schema_count = len(version.columns) if version.columns else 0
        
        items.append(response)
    
    return DatasetVersionListResponse(
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items
    )
