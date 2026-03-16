"""
Rule Category Endpoints
RESTful API endpoints for rule category management.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_required, get_pagination, PaginationParams
from schemas.rules_engine_schemas import (
    RuleCategoryCreate,
    RuleCategoryUpdate,
    RuleCategoryResponse
)
from services.rule_category_service import RuleCategoryService

router = APIRouter()


@router.post(
    "/",
    response_model=RuleCategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new rule category",
    description="Create a new rule category for organizing rules"
)
async def create_category(
    category: RuleCategoryCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Create a new rule category.
    
    - **category_code**: Unique category code (e.g., ADDR_VAL, DATA_QUAL)
    - **category_name**: Display name for the category
    - **description**: Optional description
    - **parent_category_id**: Optional parent category for hierarchy
    """
    service = RuleCategoryService(db)
    db_category = service.create_category(category, created_by=current_user)
    
    return RuleCategoryResponse.model_validate(db_category)


@router.get(
    "/",
    response_model=list[RuleCategoryResponse],
    summary="List all rule categories",
    description="Get a list of all rule categories with optional filtering"
)
async def list_categories(
    pagination: PaginationParams = Depends(get_pagination),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    db: Session = Depends(get_db)
):
    """
    List all rule categories with pagination and optional filtering.
    
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Maximum number of records to return (default: 100, max: 1000)
    - **is_active**: Filter by active/inactive status
    """
    service = RuleCategoryService(db)
    categories = service.list_categories(
        skip=pagination.skip,
        limit=pagination.limit,
        is_active=is_active
    )

    # Compute rule counts per category in one query
    from sqlalchemy import func
    from src.models.rule_model import Rule
    counts = dict(
        db.query(Rule.category_id, func.count(Rule.id))
        .group_by(Rule.category_id)
        .all()
    )

    results = []
    for cat in categories:
        data = RuleCategoryResponse.model_validate(cat)
        data.rule_count = counts.get(cat.id, 0)
        results.append(data)

    return results


@router.get(
    "/{category_id}",
    response_model=RuleCategoryResponse,
    summary="Get category by ID",
    description="Get detailed information about a specific rule category"
)
async def get_category(
    category_id: str = Path(..., description="Category ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get a rule category by ID.
    """
    service = RuleCategoryService(db)
    category = service.get_category(category_id)
    
    if not category:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with ID '{category_id}' not found"
        )
    
    return RuleCategoryResponse.model_validate(category)


@router.get(
    "/by-code/{category_code}",
    response_model=RuleCategoryResponse,
    summary="Get category by code",
    description="Get rule category by unique category code"
)
async def get_category_by_code(
    category_code: str = Path(..., description="Category code"),
    db: Session = Depends(get_db)
):
    """
    Get a rule category by its unique code.
    """
    service = RuleCategoryService(db)
    category = service.get_category_by_code(category_code)
    
    if not category:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with code '{category_code}' not found"
        )
    
    return RuleCategoryResponse.model_validate(category)


@router.put(
    "/{category_id}",
    response_model=RuleCategoryResponse,
    summary="Update category",
    description="Update an existing rule category"
)
async def update_category(
    category_id: str = Path(..., description="Category ID (UUID)"),
    category_update: RuleCategoryUpdate = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Update an existing rule category.
    
    Only provided fields will be updated. Omitted fields remain unchanged.
    """
    service = RuleCategoryService(db)
    db_category = service.update_category(category_id, category_update, updated_by=current_user)
    
    if not db_category:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with ID '{category_id}' not found"
        )
    
    return RuleCategoryResponse.model_validate(db_category)


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete category",
    description="Delete a rule category (soft delete by default)"
)
async def delete_category(
    category_id: str = Path(..., description="Category ID (UUID)"),
    hard_delete: bool = Query(False, description="Permanently delete vs soft delete"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Delete a rule category.
    
    By default, performs a soft delete (deactivates the category).
    Use hard_delete=true for permanent deletion.
    
    ⚠️ **Warning**: Hard delete will permanently remove the category.
    This action cannot be undone.
    """
    service = RuleCategoryService(db)
    success = service.delete_category(category_id, deleted_by=current_user, hard_delete=hard_delete)
    
    if not success:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with ID '{category_id}' not found"
        )
    
    return None


@router.post(
    "/{category_id}/activate",
    response_model=RuleCategoryResponse,
    summary="Activate category",
    description="Activate a deactivated rule category"
)
async def activate_category(
    category_id: str = Path(..., description="Category ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Activate a deactivated rule category.
    """
    service = RuleCategoryService(db)
    category = service.activate_category(category_id, activated_by=current_user)
    
    if not category:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with ID '{category_id}' not found"
        )
    
    return RuleCategoryResponse.model_validate(category)


@router.post(
    "/{category_id}/deactivate",
    response_model=RuleCategoryResponse,
    summary="Deactivate category",
    description="Deactivate a rule category (soft delete)"
)
async def deactivate_category(
    category_id: str = Path(..., description="Category ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Deactivate a rule category (soft delete).
    """
    service = RuleCategoryService(db)
    category = service.deactivate_category(category_id, deactivated_by=current_user)
    
    if not category:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with ID '{category_id}' not found"
        )
    
    return RuleCategoryResponse.model_validate(category)


@router.get(
    "/{category_id}/statistics",
    summary="Get category statistics",
    description="Get detailed statistics for a rule category"
)
async def get_category_statistics(
    category_id: str = Path(..., description="Category ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get category statistics including rule counts.
    """
    service = RuleCategoryService(db)
    
    # Verify category exists
    category = service.get_category(category_id)
    if not category:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with ID '{category_id}' not found"
        )
    
    # Get statistics
    stats = service.get_category_statistics(category_id)
    
    return {
        "category_id": category_id,
        **stats
    }
