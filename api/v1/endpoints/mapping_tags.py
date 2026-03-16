"""
Mapping Tags API Endpoints (Phase 3 Enhanced)

REST endpoints for managing mapping tags:
- Add/remove tags
- Bulk tag operations
- Search by tags
- Tag suggestions

Location: api/v1/endpoints/mapping_tags.py
"""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from src.core.database import get_db
from api.dependencies import get_client_data_session
from api.dependencies.auth import get_current_user
from src.models.user_models import User
from services.mapping_tag_service import MappingTagService
from schemas.mapping_governance_schemas import (
    MappingTagCreate,
    MappingTagResponse,
    BulkTagRequest,
)

import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Mapping Tags"])


# =============================================================================
# TAG OPERATIONS
# =============================================================================

@router.post(
    "",
    response_model=MappingTagResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add tag to mapping",
    description="Add a tag to a mapping.",
)
def add_tag(
    request: MappingTagCreate,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Add a tag to a mapping.
    
    Tag types:
    - system: Auto-managed tags (entity_type, erp_module, etc.)
    - custom: User-defined tags
    - metadata: Additional metadata tags
    
    If the tag already exists, returns the existing tag.
    """
    service = MappingTagService(db, clientdata_db=clientdata_db)
    
    tag = service.add_tag(
        data=request,
        created_by=current_user.username,
    )
    
    return MappingTagResponse.model_validate(tag)


@router.post(
    "/mapping/{mapping_id}/bulk",
    response_model=List[MappingTagResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Add multiple tags",
    description="Add multiple tags to a mapping at once.",
)
def add_bulk_tags(
    mapping_id: UUID,
    request: BulkTagRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Add multiple tags to a mapping."""
    service = MappingTagService(db, clientdata_db=clientdata_db)
    
    tags = service.add_bulk_tags(
        mapping_id=mapping_id,
        request=request,
        created_by=current_user.username,
    )
    
    return [MappingTagResponse.model_validate(t) for t in tags]


@router.delete(
    "/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove tag",
    description="Remove a tag from a mapping.",
)
def remove_tag(
    tag_id: UUID,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Remove a tag by ID."""
    service = MappingTagService(db, clientdata_db=clientdata_db)
    
    success = service.remove_tag(tag_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tag {tag_id} not found",
        )


@router.delete(
    "/mapping/{mapping_id}/key/{tag_key}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove tags by key",
    description="Remove all tags with a specific key from a mapping.",
)
def remove_tags_by_key(
    mapping_id: UUID,
    tag_key: str,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Remove all tags with a specific key from a mapping."""
    service = MappingTagService(db, clientdata_db=clientdata_db)
    
    count = service.remove_tags_by_key(mapping_id, tag_key)
    
    logger.info(
        "tags_removed_by_key",
        mapping_id=str(mapping_id),
        tag_key=tag_key,
        count=count,
    )


# =============================================================================
# QUERIES
# =============================================================================

@router.get(
    "/mapping/{mapping_id}",
    response_model=List[MappingTagResponse],
    summary="Get tags for mapping",
    description="Get all tags for a mapping.",
)
def get_tags_for_mapping(
    mapping_id: UUID,
    tag_type: Optional[str] = Query(None, description="Filter by tag type"),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Get all tags for a mapping, optionally filtered by type."""
    service = MappingTagService(db, clientdata_db=clientdata_db)
    
    tags = service.get_tags_for_mapping(
        mapping_id=mapping_id,
        tag_type=tag_type,
    )
    
    return [MappingTagResponse.model_validate(t) for t in tags]


@router.get(
    "/project/{project_id}/search",
    response_model=List[str],
    summary="Find mappings by tag",
    description="Find mapping IDs that have a specific tag.",
)
def find_mappings_by_tag(
    project_id: UUID,
    tag_key: str = Query(..., description="Tag key to search"),
    tag_value: Optional[str] = Query(None, description="Optional tag value"),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Find mapping IDs that have a specific tag.
    
    Returns a list of mapping UUIDs.
    """
    service = MappingTagService(db, clientdata_db=clientdata_db)
    
    mapping_ids = service.find_mappings_by_tag(
        project_id=project_id,
        tag_key=tag_key,
        tag_value=tag_value,
    )
    
    return [str(mid) for mid in mapping_ids]


@router.get(
    "/project/{project_id}/keys",
    response_model=List[str],
    summary="Get all tag keys",
    description="Get all unique tag keys used in a project.",
)
def get_all_tag_keys(
    project_id: UUID,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Get all unique tag keys used in a project."""
    service = MappingTagService(db, clientdata_db=clientdata_db)
    
    keys = service.get_all_tag_keys(project_id)
    return keys


@router.get(
    "/project/{project_id}/key/{tag_key}/values",
    response_model=List[str],
    summary="Get tag values",
    description="Get all unique values for a tag key in a project.",
)
def get_tag_values(
    project_id: UUID,
    tag_key: str,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Get all unique values for a tag key in a project."""
    service = MappingTagService(db, clientdata_db=clientdata_db)
    
    values = service.get_tag_values_for_key(project_id, tag_key)
    return values
