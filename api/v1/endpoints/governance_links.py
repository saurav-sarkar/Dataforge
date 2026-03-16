"""
Governance Links API Endpoints - Cross-linking between Issues, Decisions, and Tasks.
"""
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from services.governance_link_service import GovernanceLinkService
from schemas import (
    GovernanceLinkCreate,
    GovernanceLinkResponse,
    GovernanceLinkListResponse,
    GovernanceItemType,
)


router = APIRouter(prefix="/governance-links", tags=["Governance - Links"])


@router.post(
    "",
    response_model=GovernanceLinkResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create governance link",
    description="Create a cross-link between governance items (issues, decisions, tasks)"
)
async def create_link(
    link_data: GovernanceLinkCreate,
    created_by: str = Query(...),
    db: Session = Depends(get_db)
) -> GovernanceLinkResponse:
    """Create a cross-link between governance items."""
    try:
        link_service = GovernanceLinkService(db)

        link = link_service.create_link(
            source_type=link_data.source_type,
            source_id=link_data.source_id,
            target_type=link_data.target_type,
            target_id=link_data.target_id,
            link_type=link_data.link_type,
            created_by=created_by,
            notes=link_data.notes
        )

        enriched = link_service.enrich_link_response(link)
        return GovernanceLinkResponse(**enriched)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create link: {str(e)}"
        )


@router.get(
    "",
    response_model=GovernanceLinkListResponse,
    summary="List links for an item",
    description="List all cross-links for a given governance item"
)
async def list_links(
    item_type: GovernanceItemType = Query(...),
    item_id: UUID = Query(...),
    db: Session = Depends(get_db)
) -> GovernanceLinkListResponse:
    """List all links for a governance item."""
    try:
        link_service = GovernanceLinkService(db)

        links = link_service.list_links_for_item(item_type, item_id)
        enriched = [link_service.enrich_link_response(l) for l in links]

        return GovernanceLinkListResponse(
            items=[GovernanceLinkResponse(**e) for e in enriched],
            total=len(enriched)
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list links: {str(e)}"
        )


@router.delete(
    "/{link_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete governance link",
    description="Remove a cross-link"
)
async def delete_link(
    link_id: UUID,
    db: Session = Depends(get_db)
) -> None:
    """Delete a governance link."""
    try:
        link_service = GovernanceLinkService(db)

        success = link_service.delete_link(link_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Link {link_id} not found"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete link: {str(e)}"
        )
