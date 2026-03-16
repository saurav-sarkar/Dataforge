"""
Governance Labels API Endpoints - CRUD for labels and item-label assignments.
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from services.governance_label_service import GovernanceLabelService
from schemas import (
    GovernanceLabelCreate,
    GovernanceLabelUpdate,
    GovernanceLabelResponse,
    GovernanceLabelListResponse,
    ItemLabelAssign,
    LabelCategory,
    GovernanceItemType,
)


router = APIRouter(prefix="/governance-labels", tags=["Governance - Labels"])


# ============================================================================
# LABEL CRUD
# ============================================================================

@router.post(
    "",
    response_model=GovernanceLabelResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create label",
    description="Create a project-scoped governance label"
)
async def create_label(
    label_data: GovernanceLabelCreate,
    created_by: str = Query(...),
    db: Session = Depends(get_db)
) -> GovernanceLabelResponse:
    """Create a governance label."""
    try:
        label_service = GovernanceLabelService(db)

        label = label_service.create_label(
            project_id=label_data.project_id,
            name=label_data.name,
            created_by=created_by,
            color_hex=label_data.color_hex,
            category=label_data.category,
            icon=label_data.icon,
            description=label_data.description,
            sort_order=label_data.sort_order
        )

        return GovernanceLabelResponse.model_validate(label)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create label: {str(e)}"
        )


@router.get(
    "",
    response_model=GovernanceLabelListResponse,
    summary="List labels",
    description="List labels for a project"
)
async def list_labels(
    project_id: UUID = Query(...),
    category: Optional[LabelCategory] = Query(None),
    is_active: Optional[bool] = Query(None),
    db: Session = Depends(get_db)
) -> GovernanceLabelListResponse:
    """List governance labels for a project."""
    try:
        label_service = GovernanceLabelService(db)

        labels = label_service.list_labels(
            project_id=project_id,
            category=category,
            is_active=is_active
        )

        return GovernanceLabelListResponse(
            items=[GovernanceLabelResponse.model_validate(l) for l in labels],
            total=len(labels)
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list labels: {str(e)}"
        )


@router.put(
    "/{label_id}",
    response_model=GovernanceLabelResponse,
    summary="Update label",
    description="Update a governance label"
)
async def update_label(
    label_id: UUID,
    update_data: GovernanceLabelUpdate,
    db: Session = Depends(get_db)
) -> GovernanceLabelResponse:
    """Update a governance label."""
    try:
        label_service = GovernanceLabelService(db)

        updates = {}
        for field, value in update_data.model_dump(exclude_unset=True).items():
            if value is not None:
                updates[field] = value

        label = label_service.update_label(label_id=label_id, **updates)
        return GovernanceLabelResponse.model_validate(label)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update label: {str(e)}"
        )


@router.delete(
    "/{label_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete label",
    description="Delete a governance label"
)
async def delete_label(
    label_id: UUID,
    db: Session = Depends(get_db)
) -> None:
    """Delete a governance label."""
    try:
        label_service = GovernanceLabelService(db)

        success = label_service.delete_label(label_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Label {label_id} not found"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete label: {str(e)}"
        )


# ============================================================================
# ITEM-LABEL ASSIGNMENTS
# ============================================================================

@router.post(
    "/assign",
    status_code=status.HTTP_201_CREATED,
    summary="Assign label to item",
    description="Assign a label to a governance item (issue, decision, or task)"
)
async def assign_label_to_item(
    assign_data: ItemLabelAssign,
    assigned_by: str = Query(...),
    db: Session = Depends(get_db)
):
    """Assign a label to a governance item."""
    try:
        label_service = GovernanceLabelService(db)

        assignment = label_service.assign_label(
            item_type=assign_data.item_type,
            item_id=assign_data.item_id,
            label_id=assign_data.label_id,
            assigned_by=assigned_by
        )

        return {"id": str(assignment.id), "message": "Label assigned"}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to assign label: {str(e)}"
        )


@router.delete(
    "/assign",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove label from item",
    description="Remove a label from a governance item"
)
async def remove_label_from_item(
    item_type: GovernanceItemType = Query(...),
    item_id: UUID = Query(...),
    label_id: UUID = Query(...),
    db: Session = Depends(get_db)
) -> None:
    """Remove a label from a governance item."""
    try:
        label_service = GovernanceLabelService(db)

        success = label_service.remove_label(item_type, item_id, label_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Label assignment not found"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove label: {str(e)}"
        )


@router.get(
    "/for-item",
    response_model=GovernanceLabelListResponse,
    summary="List labels for item",
    description="List all labels assigned to a governance item"
)
async def list_labels_for_item(
    item_type: GovernanceItemType = Query(...),
    item_id: UUID = Query(...),
    db: Session = Depends(get_db)
) -> GovernanceLabelListResponse:
    """List labels for a governance item."""
    try:
        label_service = GovernanceLabelService(db)

        labels = label_service.list_labels_for_item(item_type, item_id)

        return GovernanceLabelListResponse(
            items=[GovernanceLabelResponse.model_validate(l) for l in labels],
            total=len(labels)
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list labels: {str(e)}"
        )
