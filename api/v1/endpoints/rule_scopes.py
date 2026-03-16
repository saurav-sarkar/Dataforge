"""
Rule Scope Endpoints
RESTful API endpoints for rule scope management (GLOBAL, COUNTRY, REGION, OPCO).
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_required, get_pagination, PaginationParams
from schemas.rules_engine_schemas import (
    RuleScopeCreate,
    RuleScopeUpdate,
    RuleScopeResponse
)
from services.rule_scope_service import RuleScopeService

router = APIRouter()


@router.post(
    "/",
    response_model=RuleScopeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new rule scope",
    description="Create a new rule scope (GLOBAL, COUNTRY, REGION, OPCO)"
)
async def create_scope(
    scope: RuleScopeCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Create a new rule scope.
    
    - **scope_code**: Unique scope code (e.g., GLOBAL, US, EMEA, OPCO_123)
    - **scope_type**: Type of scope (GLOBAL, COUNTRY, REGION, OPCO)
    - **country_code**: Required for COUNTRY type
    - **region_code**: Optional for REGION type
    - **opco_code**: Optional for OPCO type
    """
    service = RuleScopeService(db)
    db_scope = service.create_scope(scope)
    
    return RuleScopeResponse.model_validate(db_scope)


@router.get(
    "/",
    response_model=list[RuleScopeResponse],
    summary="List all rule scopes",
    description="Get a list of all rule scopes with optional filtering"
)
async def list_scopes(
    pagination: PaginationParams = Depends(get_pagination),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    scope_type: Optional[str] = Query(None, description="Filter by scope type (GLOBAL, COUNTRY, REGION, OPCO)"),
    country_code: Optional[str] = Query(None, description="Filter by country code"),
    db: Session = Depends(get_db)
):
    """
    List all rule scopes with pagination and optional filtering.
    
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Maximum number of records to return (default: 100, max: 1000)
    - **is_active**: Filter by active/inactive status
    - **scope_type**: Filter by type (GLOBAL, COUNTRY, REGION, OPCO)
    - **country_code**: Filter by country code
    """
    service = RuleScopeService(db)
    scopes = service.list_scopes(
        skip=pagination.skip,
        limit=pagination.limit,
        is_active=is_active,
        scope_type=scope_type,
        country_code=country_code
    )

    # Compute rule counts per scope in one query
    from sqlalchemy import func
    from src.models.rule_model import Rule
    counts = dict(
        db.query(Rule.scope_id, func.count(Rule.id))
        .group_by(Rule.scope_id)
        .all()
    )

    results = []
    for scope in scopes:
        data = RuleScopeResponse.model_validate(scope)
        data.rule_count = counts.get(scope.id, 0)
        results.append(data)

    return results


@router.get(
    "/{scope_id}",
    response_model=RuleScopeResponse,
    summary="Get scope by ID",
    description="Get detailed information about a specific rule scope"
)
async def get_scope(
    scope_id: str = Path(..., description="Scope ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get a rule scope by ID.
    """
    service = RuleScopeService(db)
    scope = service.get_scope(scope_id)
    
    if not scope:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scope with ID '{scope_id}' not found"
        )
    
    return RuleScopeResponse.model_validate(scope)


@router.get(
    "/by-code/{scope_code}",
    response_model=RuleScopeResponse,
    summary="Get scope by code",
    description="Get rule scope by unique scope code"
)
async def get_scope_by_code(
    scope_code: str = Path(..., description="Scope code"),
    db: Session = Depends(get_db)
):
    """
    Get a rule scope by its unique code.
    """
    service = RuleScopeService(db)
    scope = service.get_scope_by_code(scope_code)
    
    if not scope:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scope with code '{scope_code}' not found"
        )
    
    return RuleScopeResponse.model_validate(scope)


@router.get(
    "/country/{country_code}/applicable",
    response_model=list[RuleScopeResponse],
    summary="Get applicable scopes for country",
    description="Get all applicable scopes for a country (GLOBAL + country-specific)"
)
async def get_applicable_scopes_for_country(
    country_code: str = Path(..., description="Country code (e.g., US, GB, IN)"),
    db: Session = Depends(get_db)
):
    """
    Get all applicable scopes for a country.
    
    Returns GLOBAL scope + country-specific scopes.
    
    Example: For "US", returns GLOBAL scope + US scope.
    """
    service = RuleScopeService(db)
    scopes = service.get_applicable_scopes_for_country(country_code)
    
    return [RuleScopeResponse.model_validate(scope) for scope in scopes]


@router.put(
    "/{scope_id}",
    response_model=RuleScopeResponse,
    summary="Update scope",
    description="Update an existing rule scope"
)
async def update_scope(
    scope_id: str = Path(..., description="Scope ID (UUID)"),
    scope_update: RuleScopeUpdate = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Update an existing rule scope.
    
    Only provided fields will be updated. Omitted fields remain unchanged.
    """
    service = RuleScopeService(db)
    db_scope = service.update_scope(scope_id, scope_update)
    
    if not db_scope:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scope with ID '{scope_id}' not found"
        )
    
    return RuleScopeResponse.model_validate(db_scope)


@router.delete(
    "/{scope_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete scope",
    description="Delete a rule scope (soft delete by default)"
)
async def delete_scope(
    scope_id: str = Path(..., description="Scope ID (UUID)"),
    hard_delete: bool = Query(False, description="Permanently delete vs soft delete"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Delete a rule scope.
    
    By default, performs a soft delete (deactivates the scope).
    Use hard_delete=true for permanent deletion.
    
    ⚠️ **Warning**: Hard delete will permanently remove the scope.
    This action cannot be undone.
    """
    service = RuleScopeService(db)
    success = service.delete_scope(scope_id, hard_delete=hard_delete)
    
    if not success:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scope with ID '{scope_id}' not found"
        )
    
    return None


@router.post(
    "/{scope_id}/activate",
    response_model=RuleScopeResponse,
    summary="Activate scope",
    description="Activate a deactivated rule scope"
)
async def activate_scope(
    scope_id: str = Path(..., description="Scope ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Activate a deactivated rule scope.
    """
    service = RuleScopeService(db)
    scope = service.activate_scope(scope_id)
    
    if not scope:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scope with ID '{scope_id}' not found"
        )
    
    return RuleScopeResponse.model_validate(scope)


@router.post(
    "/{scope_id}/deactivate",
    response_model=RuleScopeResponse,
    summary="Deactivate scope",
    description="Deactivate a rule scope (soft delete)"
)
async def deactivate_scope(
    scope_id: str = Path(..., description="Scope ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Deactivate a rule scope (soft delete).
    """
    service = RuleScopeService(db)
    scope = service.deactivate_scope(scope_id)
    
    if not scope:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scope with ID '{scope_id}' not found"
        )
    
    return RuleScopeResponse.model_validate(scope)


@router.get(
    "/{scope_id}/statistics",
    summary="Get scope statistics",
    description="Get detailed statistics for a rule scope"
)
async def get_scope_statistics(
    scope_id: str = Path(..., description="Scope ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get scope statistics including rule counts.
    """
    service = RuleScopeService(db)
    
    # Verify scope exists
    scope = service.get_scope(scope_id)
    if not scope:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scope with ID '{scope_id}' not found"
        )
    
    # Get statistics
    stats = service.get_scope_statistics(scope_id)
    
    return {
        "scope_id": scope_id,
        **stats
    }
