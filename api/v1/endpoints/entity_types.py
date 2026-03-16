"""
Entity Type Endpoints
RESTful API endpoints for entity type management including hierarchies.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_required, get_pagination, PaginationParams
from schemas.entity_type import (
    EntityTypeCreate,
    EntityTypeUpdate,
    EntityTypeResponse,
    EntityTypeListResponse,
    EntityTypeTreeNode,
    EntityTypeStatistics
)
from services.entity_type_service import EntityTypeService

router = APIRouter()


@router.post(
    "/",
    response_model=EntityTypeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new entity type",
    description="Create a new entity type in the catalog"
)
async def create_entity_type(
    entity_type: EntityTypeCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Create a new entity type.
    
    - **entity_code**: Unique entity code (e.g., 'SUPPLIER_MASTER') (required)
    - **entity_name**: Display name (e.g., 'Supplier Master Data') (required)
    - **erp_module_id**: ERP module ID (optional)
    - **parent_entity_type_id**: Parent entity type ID (optional)
    - **category**: Category (e.g., 'MASTER', 'TRANSACTION') (optional)
    - **domain**: Business domain (e.g., 'PROCUREMENT') (optional)
    """
    db_entity_type = EntityTypeService.create_entity_type(db, entity_type, current_user)
    
    # Build response
    response = EntityTypeResponse.model_validate(db_entity_type)
    if db_entity_type.erp_module:
        response.erp_module_name = db_entity_type.erp_module.module_name
    if db_entity_type.parent_entity_type:
        response.parent_entity_name = db_entity_type.parent_entity_type.entity_name
    response.child_count = 0
    
    return response


@router.get(
    "/",
    response_model=EntityTypeListResponse,
    summary="List all entity types",
    description="Get a paginated list of all entity types with optional filtering"
)
async def list_entity_types(
    pagination: PaginationParams = Depends(get_pagination),
    erp_module_id: Optional[str] = Query(None, description="Filter by ERP module ID"),
    erp_system_id: Optional[str] = Query(None, description="Filter by ERP system ID (joins through modules)"),
    parent_entity_type_id: Optional[str] = Query(None, description="Filter by parent entity type ID (use 'null' for root types)"),
    category: Optional[str] = Query(None, description="Filter by category"),
    domain: Optional[str] = Query(None, description="Filter by domain"),
    level: Optional[int] = Query(None, description="Filter by hierarchy level (1=root, 2=child)"),
    db: Session = Depends(get_db)
):
    """List all entity types with pagination and optional filtering."""
    entity_types, total = EntityTypeService.list_entity_types(
        db,
        skip=pagination.skip,
        limit=pagination.limit,
        erp_module_id=erp_module_id,
        parent_entity_type_id=parent_entity_type_id,
        category=category,
        domain=domain,
        level=level,
        erp_system_id=erp_system_id
    )
    
    # Convert to response models
    items = []
    for entity_type in entity_types:
        response = EntityTypeResponse.model_validate(entity_type)
        if entity_type.erp_module:
            response.erp_module_name = entity_type.erp_module.module_name
        if entity_type.parent_entity_type:
            response.parent_entity_name = entity_type.parent_entity_type.entity_name
        # Count children
        from sqlalchemy import func
        from src.models.organization_models import EntityType
        child_count = db.query(func.count(EntityType.id)).filter(
            EntityType.parent_entity_type_id == entity_type.id
        ).scalar() or 0
        response.child_count = child_count
        items.append(response)
    
    return EntityTypeListResponse(
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items
    )


@router.get(
    "/hierarchy",
    response_model=list[EntityTypeTreeNode],
    summary="Get entity type hierarchy tree",
    description="Get hierarchical tree structure of all entity types"
)
async def get_entity_type_hierarchy(
    erp_module_id: Optional[str] = Query(None, description="Filter by ERP module ID"),
    erp_system_id: Optional[str] = Query(None, description="Filter by ERP system ID (joins through modules)"),
    db: Session = Depends(get_db)
):
    """Get entity type hierarchy as a tree structure."""
    return EntityTypeService.get_entity_type_tree(db, erp_module_id, erp_system_id)


@router.get(
    "/by-code/{entity_code}",
    response_model=EntityTypeResponse,
    summary="Get entity type by code",
    description="Get an entity type by its unique code"
)
async def get_entity_type_by_code(
    entity_code: str = Path(..., description="Entity code"),
    db: Session = Depends(get_db)
):
    """Get an entity type by its unique code."""
    entity_type = EntityTypeService.get_entity_type_by_code(db, entity_code)
    if not entity_type:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Entity type with code '{entity_code}' not found"
        )
    
    response = EntityTypeResponse.model_validate(entity_type)
    if entity_type.erp_module:
        response.erp_module_name = entity_type.erp_module.module_name
    if entity_type.parent_entity_type:
        response.parent_entity_name = entity_type.parent_entity_type.entity_name
    # Count children
    from sqlalchemy import func
    from src.models.organization_models import EntityType
    child_count = db.query(func.count(EntityType.id)).filter(
        EntityType.parent_entity_type_id == entity_type.id
    ).scalar() or 0
    response.child_count = child_count
    
    return response


@router.get(
    "/{entity_type_id}",
    response_model=EntityTypeResponse,
    summary="Get entity type by ID",
    description="Get detailed information about a specific entity type"
)
async def get_entity_type(
    entity_type_id: str = Path(..., description="Entity Type ID (UUID)"),
    db: Session = Depends(get_db)
):
    """Get an entity type by ID."""
    entity_type = EntityTypeService.get_entity_type_or_404(db, entity_type_id)
    
    response = EntityTypeResponse.model_validate(entity_type)
    if entity_type.erp_module:
        response.erp_module_name = entity_type.erp_module.module_name
    if entity_type.parent_entity_type:
        response.parent_entity_name = entity_type.parent_entity_type.entity_name
    # Count children
    from sqlalchemy import func
    from src.models.organization_models import EntityType
    child_count = db.query(func.count(EntityType.id)).filter(
        EntityType.parent_entity_type_id == entity_type.id
    ).scalar() or 0
    response.child_count = child_count
    
    return response


@router.get(
    "/{entity_type_id}/children",
    response_model=list[EntityTypeResponse],
    summary="Get entity type children",
    description="Get all direct children of an entity type"
)
async def get_entity_type_children(
    entity_type_id: str = Path(..., description="Entity Type ID (UUID)"),
    db: Session = Depends(get_db)
):
    """Get all direct children of an entity type."""
    EntityTypeService.get_entity_type_or_404(db, entity_type_id)
    children = EntityTypeService.get_entity_type_children(db, entity_type_id)
    
    results = []
    for child in children:
        response = EntityTypeResponse.model_validate(child)
        if child.erp_module:
            response.erp_module_name = child.erp_module.module_name
        if child.parent_entity_type:
            response.parent_entity_name = child.parent_entity_type.entity_name
        response.child_count = 0
        results.append(response)
    
    return results


@router.put(
    "/{entity_type_id}",
    response_model=EntityTypeResponse,
    summary="Update entity type",
    description="Update an existing entity type"
)
async def update_entity_type(
    entity_type_id: str = Path(..., description="Entity Type ID (UUID)"),
    entity_type_update: EntityTypeUpdate = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """Update an existing entity type."""
    db_entity_type = EntityTypeService.update_entity_type(db, entity_type_id, entity_type_update, current_user)
    
    response = EntityTypeResponse.model_validate(db_entity_type)
    if db_entity_type.erp_module:
        response.erp_module_name = db_entity_type.erp_module.module_name
    if db_entity_type.parent_entity_type:
        response.parent_entity_name = db_entity_type.parent_entity_type.entity_name
    # Count children
    from sqlalchemy import func
    from src.models.organization_models import EntityType
    child_count = db.query(func.count(EntityType.id)).filter(
        EntityType.parent_entity_type_id == db_entity_type.id
    ).scalar() or 0
    response.child_count = child_count
    
    return response


@router.delete(
    "/{entity_type_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete entity type",
    description="Delete an entity type"
)
async def delete_entity_type(
    entity_type_id: str = Path(..., description="Entity Type ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Delete an entity type.
    
    ⚠️ **Restrictions**:
    - Cannot delete if entity type has child entity types
    """
    EntityTypeService.delete_entity_type(db, entity_type_id)
    return None


@router.get(
    "/{entity_type_id}/statistics",
    response_model=EntityTypeStatistics,
    summary="Get entity type statistics",
    description="Get detailed statistics for an entity type"
)
async def get_entity_type_statistics(
    entity_type_id: str = Path(..., description="Entity Type ID (UUID)"),
    db: Session = Depends(get_db)
):
    """Get entity type statistics including child entity type counts."""
    EntityTypeService.get_entity_type_or_404(db, entity_type_id)
    stats = EntityTypeService.get_entity_type_statistics(db, entity_type_id)
    
    return EntityTypeStatistics(
        entity_type_id=entity_type_id,
        **stats
    )
