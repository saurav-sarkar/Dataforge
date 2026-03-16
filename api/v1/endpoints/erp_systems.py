"""
ERP System Endpoints
RESTful API endpoints for ERP system management.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_pagination, PaginationParams
from schemas.erp_system import (
    ERPSystemCreate,
    ERPSystemUpdate,
    ERPSystemResponse,
    ERPSystemListResponse,
    ERPSystemStatistics
)
from services.erp_system_service import ERPSystemService

router = APIRouter()


@router.post(
    "/",
    response_model=ERPSystemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new ERP system",
    description="Create a new ERP system in the catalog"
)
async def create_erp_system(
    system: ERPSystemCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new ERP system.
    
    - **system_code**: Unique system code (e.g., 'ORACLE_FUSION') (required)
    - **system_name**: Display name (e.g., 'Oracle Fusion Cloud') (required)
    - **vendor**: Vendor name (e.g., 'Oracle') (required)
    - **version**: Version/release (optional)
    - **supports_fbdi**: Supports FBDI (optional, default: false)
    - **supports_rest_api**: Supports REST API (optional, default: false)
    - **supports_soap_api**: Supports SOAP (optional, default: false)
    """
    db_system = ERPSystemService.create_system(db, system)
    
    # Build response
    response = ERPSystemResponse.model_validate(db_system)
    response.module_count = len(db_system.modules) if db_system.modules else 0
    
    return response


@router.get(
    "/",
    response_model=ERPSystemListResponse,
    summary="List all ERP systems",
    description="Get a paginated list of all ERP systems with optional filtering"
)
async def list_erp_systems(
    pagination: PaginationParams = Depends(get_pagination),
    vendor: Optional[str] = Query(None, description="Filter by vendor"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    is_supported: Optional[bool] = Query(None, description="Filter by support status"),
    db: Session = Depends(get_db)
):
    """List all ERP systems with pagination and optional filtering."""
    systems, total = ERPSystemService.list_systems(
        db,
        skip=pagination.skip,
        limit=pagination.limit,
        vendor=vendor,
        is_active=is_active,
        is_supported=is_supported
    )
    
    # Convert to response models
    items = []
    for system in systems:
        response = ERPSystemResponse.model_validate(system)
        response.module_count = len(system.modules) if system.modules else 0
        items.append(response)
    
    return ERPSystemListResponse(
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items
    )


@router.get(
    "/by-code/{system_code}",
    response_model=ERPSystemResponse,
    summary="Get ERP system by code",
    description="Get an ERP system by its unique code"
)
async def get_erp_system_by_code(
    system_code: str = Path(..., description="System code"),
    db: Session = Depends(get_db)
):
    """Get an ERP system by its unique code."""
    system = ERPSystemService.get_system_by_code(db, system_code)
    if not system:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ERP system with code '{system_code}' not found"
        )
    
    response = ERPSystemResponse.model_validate(system)
    response.module_count = len(system.modules) if system.modules else 0
    
    return response


@router.get(
    "/{system_id}",
    response_model=ERPSystemResponse,
    summary="Get ERP system by ID",
    description="Get detailed information about a specific ERP system"
)
async def get_erp_system(
    system_id: str = Path(..., description="System ID (UUID)"),
    db: Session = Depends(get_db)
):
    """Get an ERP system by ID."""
    system = ERPSystemService.get_system_or_404(db, system_id)
    
    response = ERPSystemResponse.model_validate(system)
    response.module_count = len(system.modules) if system.modules else 0
    
    return response


@router.put(
    "/{system_id}",
    response_model=ERPSystemResponse,
    summary="Update ERP system",
    description="Update an existing ERP system"
)
async def update_erp_system(
    system_id: str = Path(..., description="System ID (UUID)"),
    system_update: ERPSystemUpdate = ...,
    db: Session = Depends(get_db)
):
    """Update an existing ERP system."""
    db_system = ERPSystemService.update_system(db, system_id, system_update)
    
    response = ERPSystemResponse.model_validate(db_system)
    response.module_count = len(db_system.modules) if db_system.modules else 0
    
    return response


@router.delete(
    "/{system_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete ERP system",
    description="Delete an ERP system"
)
async def delete_erp_system(
    system_id: str = Path(..., description="System ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Delete an ERP system.
    
    ⚠️ **Restrictions**:
    - Cannot delete if system has modules
    """
    ERPSystemService.delete_system(db, system_id)
    return None


@router.get(
    "/{system_id}/statistics",
    response_model=ERPSystemStatistics,
    summary="Get ERP system statistics",
    description="Get detailed statistics for an ERP system"
)
async def get_erp_system_statistics(
    system_id: str = Path(..., description="System ID (UUID)"),
    db: Session = Depends(get_db)
):
    """Get ERP system statistics including module counts."""
    ERPSystemService.get_system_or_404(db, system_id)
    stats = ERPSystemService.get_system_statistics(db, system_id)
    
    return ERPSystemStatistics(
        system_id=system_id,
        **stats
    )
