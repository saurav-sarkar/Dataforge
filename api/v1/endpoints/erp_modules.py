"""
ERP Module Endpoints
RESTful API endpoints for ERP module management including hierarchies.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_pagination, PaginationParams
from schemas.erp_module import (
    ERPModuleCreate,
    ERPModuleUpdate,
    ERPModuleResponse,
    ERPModuleListResponse,
    ERPModuleTreeNode,
    ERPModuleStatistics
)
from services.erp_module_service import ERPModuleService

router = APIRouter()


@router.post(
    "/",
    response_model=ERPModuleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new ERP module",
    description="Create a new ERP module within a system"
)
async def create_erp_module(
    module: ERPModuleCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new ERP module.
    
    - **erp_system_id**: Parent ERP system ID (required)
    - **module_code**: Module code (e.g., 'GL', 'AP') (required)
    - **module_name**: Module name (e.g., 'General Ledger') (required)
    - **parent_module_id**: Parent module ID for sub-modules (optional)
    - **functional_area**: Functional area (optional)
    """
    db_module = ERPModuleService.create_module(db, module)
    
    # Build response
    response = ERPModuleResponse.model_validate(db_module)
    if db_module.erp_system:
        response.erp_system_name = db_module.erp_system.system_name
    if db_module.parent_module:
        response.parent_module_name = db_module.parent_module.module_name
    response.child_count = 0
    
    return response


@router.get(
    "/",
    response_model=ERPModuleListResponse,
    summary="List all ERP modules",
    description="Get a paginated list of all ERP modules with optional filtering"
)
async def list_erp_modules(
    pagination: PaginationParams = Depends(get_pagination),
    erp_system_id: Optional[str] = Query(None, description="Filter by ERP system ID"),
    parent_module_id: Optional[str] = Query(None, description="Filter by parent module ID (use 'null' for root modules)"),
    functional_area: Optional[str] = Query(None, description="Filter by functional area"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    db: Session = Depends(get_db)
):
    """List all ERP modules with pagination and optional filtering."""
    modules, total = ERPModuleService.list_modules(
        db,
        skip=pagination.skip,
        limit=pagination.limit,
        erp_system_id=erp_system_id,
        parent_module_id=parent_module_id,
        functional_area=functional_area,
        is_active=is_active
    )
    
    # Convert to response models
    items = []
    for module in modules:
        response = ERPModuleResponse.model_validate(module)
        if module.erp_system:
            response.erp_system_name = module.erp_system.system_name
        if module.parent_module:
            response.parent_module_name = module.parent_module.module_name
        # Count children
        from sqlalchemy import func
        from src.models.organization_models import ERPModule
        child_count = db.query(func.count(ERPModule.id)).filter(
            ERPModule.parent_module_id == module.id
        ).scalar() or 0
        response.child_count = child_count
        items.append(response)
    
    return ERPModuleListResponse(
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items
    )


@router.get(
    "/hierarchy",
    response_model=list[ERPModuleTreeNode],
    summary="Get ERP module hierarchy tree",
    description="Get hierarchical tree structure of all modules"
)
async def get_erp_module_hierarchy(
    erp_system_id: Optional[str] = Query(None, description="Filter by ERP system ID"),
    db: Session = Depends(get_db)
):
    """Get ERP module hierarchy as a tree structure."""
    return ERPModuleService.get_module_tree(db, erp_system_id)


@router.get(
    "/{module_id}",
    response_model=ERPModuleResponse,
    summary="Get ERP module by ID",
    description="Get detailed information about a specific ERP module"
)
async def get_erp_module(
    module_id: str = Path(..., description="Module ID (UUID)"),
    db: Session = Depends(get_db)
):
    """Get an ERP module by ID."""
    module = ERPModuleService.get_module_or_404(db, module_id)
    
    response = ERPModuleResponse.model_validate(module)
    if module.erp_system:
        response.erp_system_name = module.erp_system.system_name
    if module.parent_module:
        response.parent_module_name = module.parent_module.module_name
    # Count children
    from sqlalchemy import func
    from src.models.organization_models import ERPModule
    child_count = db.query(func.count(ERPModule.id)).filter(
        ERPModule.parent_module_id == module.id
    ).scalar() or 0
    response.child_count = child_count
    
    return response


@router.get(
    "/{module_id}/children",
    response_model=list[ERPModuleResponse],
    summary="Get module children",
    description="Get all direct children of a module"
)
async def get_erp_module_children(
    module_id: str = Path(..., description="Module ID (UUID)"),
    db: Session = Depends(get_db)
):
    """Get all direct children of a module."""
    ERPModuleService.get_module_or_404(db, module_id)
    children = ERPModuleService.get_module_children(db, module_id)
    
    results = []
    for child in children:
        response = ERPModuleResponse.model_validate(child)
        if child.erp_system:
            response.erp_system_name = child.erp_system.system_name
        if child.parent_module:
            response.parent_module_name = child.parent_module.module_name
        response.child_count = 0
        results.append(response)
    
    return results


@router.put(
    "/{module_id}",
    response_model=ERPModuleResponse,
    summary="Update ERP module",
    description="Update an existing ERP module"
)
async def update_erp_module(
    module_id: str = Path(..., description="Module ID (UUID)"),
    module_update: ERPModuleUpdate = ...,
    db: Session = Depends(get_db)
):
    """Update an existing ERP module."""
    db_module = ERPModuleService.update_module(db, module_id, module_update)
    
    response = ERPModuleResponse.model_validate(db_module)
    if db_module.erp_system:
        response.erp_system_name = db_module.erp_system.system_name
    if db_module.parent_module:
        response.parent_module_name = db_module.parent_module.module_name
    # Count children
    from sqlalchemy import func
    from src.models.organization_models import ERPModule
    child_count = db.query(func.count(ERPModule.id)).filter(
        ERPModule.parent_module_id == db_module.id
    ).scalar() or 0
    response.child_count = child_count
    
    return response


@router.delete(
    "/{module_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete ERP module",
    description="Delete an ERP module"
)
async def delete_erp_module(
    module_id: str = Path(..., description="Module ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Delete an ERP module.
    
    ⚠️ **Restrictions**:
    - Cannot delete if module has child modules
    """
    ERPModuleService.delete_module(db, module_id)
    return None


@router.get(
    "/{module_id}/statistics",
    response_model=ERPModuleStatistics,
    summary="Get ERP module statistics",
    description="Get detailed statistics for an ERP module"
)
async def get_erp_module_statistics(
    module_id: str = Path(..., description="Module ID (UUID)"),
    db: Session = Depends(get_db)
):
    """Get ERP module statistics including child module counts."""
    ERPModuleService.get_module_or_404(db, module_id)
    stats = ERPModuleService.get_module_statistics(db, module_id)
    
    return ERPModuleStatistics(
        module_id=module_id,
        **stats
    )
