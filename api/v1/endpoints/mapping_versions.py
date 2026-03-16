"""
Mapping Versions API Endpoints (Phase 3 Enhanced)

REST endpoints for managing mapping versions:
- Create new versions
- List/get versions
- Compare versions
- Baseline versions
- Rollback versions

Location: api/v1/endpoints/mapping_versions.py
"""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from src.core.database import get_db
from api.dependencies import get_client_data_session
from api.dependencies.auth import get_current_user
from src.models.user_models import User
from services.mapping_version_service import MappingVersionService
from schemas.mapping_governance_schemas import (
    MappingVersionCreate,
    MappingVersionResponse,
    MappingVersionDetailResponse,
    VersionCompareResponse,
    BaselineRequest,
    RollbackRequest,
)

import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Mapping Versions"])


# =============================================================================
# VERSION CRUD
# =============================================================================

@router.post(
    "",
    response_model=MappingVersionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new mapping version",
    description="Create a new version snapshot from the current mapping state.",
)
def create_version(
    mapping_id: UUID,
    version_label: Optional[str] = None,
    version_description: Optional[str] = None,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Create a new version from the current mapping state.
    
    - **mapping_id**: UUID of the mapping to version
    - **version_label**: Optional label (e.g., "v1.0", "v1.1-hotfix")
    - **version_description**: Optional description of changes
    """
    service = MappingVersionService(db, clientdata_db=clientdata_db)
    
    try:
        version = service.create_version(
            mapping_id=mapping_id,
            version_label=version_label,
            version_description=version_description,
            created_by=current_user.username,
        )
        
        return MappingVersionResponse.model_validate(version)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error("create_version_error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create version",
        )


@router.get(
    "/{version_id}",
    response_model=MappingVersionDetailResponse,
    summary="Get version details",
    description="Get detailed information about a specific version including snapshots.",
)
def get_version(
    version_id: UUID,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Get detailed version information including field mappings snapshot."""
    service = MappingVersionService(db, clientdata_db=clientdata_db)
    
    version = service.get_version(version_id)
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version {version_id} not found",
        )
    
    return MappingVersionDetailResponse.model_validate(version)


@router.get(
    "/mapping/{mapping_id}",
    response_model=List[MappingVersionResponse],
    summary="List versions for a mapping",
    description="Get all versions for a mapping with pagination.",
)
def list_versions(
    mapping_id: UUID,
    include_superseded: bool = Query(True, description="Include superseded versions"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """List all versions for a mapping."""
    service = MappingVersionService(db, clientdata_db=clientdata_db)
    
    versions, total = service.list_versions(
        mapping_id=mapping_id,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
    )
    
    return [MappingVersionResponse.model_validate(v) for v in versions]


@router.get(
    "/mapping/{mapping_id}/latest",
    response_model=MappingVersionResponse,
    summary="Get latest version",
    description="Get the latest version for a mapping.",
)
def get_latest_version(
    mapping_id: UUID,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Get the latest version for a mapping."""
    service = MappingVersionService(db, clientdata_db=clientdata_db)
    
    version = service._get_latest_version(mapping_id)
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No versions found for mapping {mapping_id}",
        )
    
    return MappingVersionResponse.model_validate(version)


@router.get(
    "/mapping/{mapping_id}/by-number/{version_number}",
    response_model=MappingVersionDetailResponse,
    summary="Get version by number",
    description="Get a specific version by its version number.",
)
def get_version_by_number(
    mapping_id: UUID,
    version_number: int,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Get a version by mapping ID and version number."""
    service = MappingVersionService(db, clientdata_db=clientdata_db)
    
    version = service.get_version_by_number(mapping_id, version_number)
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version {version_number} not found for mapping {mapping_id}",
        )
    
    return MappingVersionDetailResponse.model_validate(version)


# =============================================================================
# VERSION COMPARISON
# =============================================================================

@router.get(
    "/compare",
    response_model=VersionCompareResponse,
    summary="Compare two versions",
    description="Compare two versions and get detailed diff.",
)
def compare_versions(
    version_id_1: UUID = Query(..., description="First version ID"),
    version_id_2: UUID = Query(..., description="Second version ID"),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Compare two versions and return detailed differences.
    
    Returns:
    - Summary of each version
    - Detailed diff (added, removed, modified fields)
    - Change statistics
    """
    service = MappingVersionService(db, clientdata_db=clientdata_db)
    
    try:
        result = service.compare_versions(version_id_1, version_id_2)
        return result
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


# =============================================================================
# BASELINING
# =============================================================================

@router.post(
    "/{version_id}/baseline",
    response_model=MappingVersionResponse,
    summary="Baseline a version",
    description="Mark a version as baselined (approved for use).",
)
def baseline_version(
    version_id: UUID,
    request: BaselineRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Baseline a version.
    
    - Requires all approvals to be complete unless is_forced=True
    - Marks previous baselined versions as superseded
    - Updates mapping's current_version reference
    
    For forced baseline:
    - Set is_forced=True
    - Provide forced_approver (required for audit trail)
    """
    service = MappingVersionService(db, clientdata_db=clientdata_db)
    
    try:
        version = service.baseline_version(
            version_id=version_id,
            request=request,
            baselined_by=current_user.username,
        )
        
        return MappingVersionResponse.model_validate(version)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


# =============================================================================
# ROLLBACK
# =============================================================================

@router.post(
    "/mapping/{mapping_id}/rollback",
    response_model=MappingVersionResponse,
    summary="Rollback to a previous version",
    description="Create a new version with content from a previous version.",
)
def rollback_version(
    mapping_id: UUID,
    request: RollbackRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Rollback a mapping to a previous version.
    
    - Creates a NEW version with content from the target version
    - New version starts in 'draft' status (requires new approval cycle)
    - Preserves all version history (no deletions)
    
    Request:
    - target_version_number: Version number to rollback to
    - rollback_reason: Required explanation (min 10 characters)
    """
    service = MappingVersionService(db, clientdata_db=clientdata_db)
    
    try:
        version = service.rollback_to_version(
            mapping_id=mapping_id,
            request=request,
            rolled_back_by=current_user.username,
        )
        
        return MappingVersionResponse.model_validate(version)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
