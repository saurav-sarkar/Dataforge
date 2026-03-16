"""
Governance Saved Filters API Endpoints — CRUD for user-saved filter presets.
"""
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from services.governance_filter_service import GovernanceFilterService
from schemas import (
    SavedFilterCreate,
    SavedFilterUpdate,
    SavedFilterResponse,
    SavedFilterListResponse,
    GovernanceItemType,
)


router = APIRouter(prefix="/governance-filters", tags=["Governance - Saved Filters"])


@router.post(
    "",
    response_model=SavedFilterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create saved filter",
)
async def create_saved_filter(
    data: SavedFilterCreate,
    db: Session = Depends(get_db),
) -> SavedFilterResponse:
    """Create a new saved filter preset."""
    try:
        svc = GovernanceFilterService(db)
        saved_filter = svc.create_filter(
            project_id=data.project_id,
            user_id=data.user_id,
            filter_name=data.filter_name,
            item_type=data.item_type,
            filter_config=data.filter_config,
            is_default=data.is_default,
        )
        return SavedFilterResponse.model_validate(saved_filter)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create saved filter: {str(e)}",
        )


@router.get(
    "",
    response_model=SavedFilterListResponse,
    summary="List saved filters",
)
async def list_saved_filters(
    project_id: UUID = Query(..., description="Project ID"),
    user_id: Optional[str] = Query(None, description="Filter by user"),
    item_type: Optional[GovernanceItemType] = Query(None, description="Filter by item type"),
    db: Session = Depends(get_db),
) -> SavedFilterListResponse:
    """List saved filters for a project."""
    try:
        svc = GovernanceFilterService(db)
        filters = svc.list_filters(
            project_id=project_id,
            user_id=user_id,
            item_type=item_type,
        )
        return SavedFilterListResponse(
            items=[SavedFilterResponse.model_validate(f) for f in filters],
            total=len(filters),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list saved filters: {str(e)}",
        )


@router.get(
    "/default",
    response_model=Optional[SavedFilterResponse],
    summary="Get default filter",
)
async def get_default_filter(
    project_id: UUID = Query(..., description="Project ID"),
    user_id: str = Query(..., description="User ID"),
    item_type: GovernanceItemType = Query(..., description="Item type"),
    db: Session = Depends(get_db),
):
    """Get the default saved filter for a user+item_type."""
    try:
        svc = GovernanceFilterService(db)
        saved_filter = svc.get_default_filter(
            project_id=project_id,
            user_id=user_id,
            item_type=item_type,
        )
        if not saved_filter:
            return None
        return SavedFilterResponse.model_validate(saved_filter)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get default filter: {str(e)}",
        )


@router.put(
    "/{filter_id}",
    response_model=SavedFilterResponse,
    summary="Update saved filter",
)
async def update_saved_filter(
    filter_id: UUID,
    data: SavedFilterUpdate,
    db: Session = Depends(get_db),
) -> SavedFilterResponse:
    """Update a saved filter preset."""
    try:
        svc = GovernanceFilterService(db)
        saved_filter = svc.update_filter(
            filter_id=filter_id,
            filter_name=data.filter_name,
            filter_config=data.filter_config,
            is_default=data.is_default,
        )
        return SavedFilterResponse.model_validate(saved_filter)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update saved filter: {str(e)}",
        )


@router.delete(
    "/{filter_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete saved filter",
)
async def delete_saved_filter(
    filter_id: UUID,
    db: Session = Depends(get_db),
):
    """Delete a saved filter preset."""
    try:
        svc = GovernanceFilterService(db)
        svc.delete_filter(filter_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete saved filter: {str(e)}",
        )
