"""
Operating Company Endpoints
RESTful API endpoints for operating company management including hierarchical operations.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_id, get_pagination, PaginationParams
from schemas.operating_company import (
    OperatingCompanyCreate,
    OperatingCompanyUpdate,
    OperatingCompanyResponse,
    OperatingCompanyListResponse,
    OperatingCompanyTree
)
from services.operating_company_service import OperatingCompanyService

router = APIRouter()


@router.post(
    "/",
    response_model=OperatingCompanyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new operating company",
    description="Create a new operating company with optional parent relationship"
)
async def create_operating_company(
    opco: OperatingCompanyCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """
    Create a new operating company.
    
    - **opco_code**: Unique operating company code (required)
    - **opco_name**: Operating company name (required)
    - **project_id**: Parent project ID (required)
    - **parent_opco_id**: Parent operating company ID for hierarchy (optional)
    - **legal_entity_name**: Legal entity name (optional)
    - **country**: Country (optional)
    """
    db_opco = OperatingCompanyService.create_operating_company(db, opco, current_user)
    
    # Add statistics
    stats = OperatingCompanyService.get_operating_company_statistics(db, db_opco.id)
    
    # Convert to response model
    response = OperatingCompanyResponse.model_validate(db_opco)
    response.child_count = stats["child_count"]
    response.dataset_count = stats["dataset_count"]
    
    return response


@router.get(
    "/",
    response_model=OperatingCompanyListResponse,
    summary="List all operating companies",
    description="Get a paginated list of all operating companies with optional filtering"
)
async def list_operating_companies(
    pagination: PaginationParams = Depends(get_pagination),
    country: Optional[str] = Query(None, description="Filter by country"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    parent_id: Optional[str] = Query(None, description="Filter by parent operating company ID"),
    db: Session = Depends(get_db)
):
    """
    List all operating companies with pagination and optional filtering.
    
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Maximum number of records to return (default: 100, max: 1000)
    - **country**: Filter by country
    - **is_active**: Filter by active status (true/false)
    - **parent_id**: Filter by parent operating company (null for root companies)
    """
    opcos, total = OperatingCompanyService.list_operating_companies(
        db,
        skip=pagination.skip,
        limit=pagination.limit,
        country=country,
        is_active=is_active,
        parent_id=parent_id
    )
    
    # Convert to response models with statistics
    items = []
    for opco in opcos:
        stats = OperatingCompanyService.get_operating_company_statistics(db, opco.id)
        response = OperatingCompanyResponse.model_validate(opco)
        response.child_count = stats["child_count"]
        response.dataset_count = stats["dataset_count"]
        items.append(response)
    
    return OperatingCompanyListResponse(
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items
    )


@router.get(
    "/hierarchy",
    response_model=list[OperatingCompanyTree],
    summary="Get operating company hierarchy",
    description="Get the complete operating company hierarchy as a tree structure"
)
async def get_operating_company_hierarchy(
    db: Session = Depends(get_db)
):
    """
    Get the complete operating company hierarchy tree.
    
    Returns root-level operating companies with their nested children.
    Useful for displaying organizational structure.
    """
    return OperatingCompanyService.get_hierarchy_tree(db)


@router.get(
    "/{opco_id}",
    response_model=OperatingCompanyResponse,
    summary="Get operating company by ID",
    description="Get detailed information about a specific operating company"
)
async def get_operating_company(
    opco_id: str = Path(..., description="Operating company ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get an operating company by ID.
    
    Returns detailed operating company information including statistics.
    """
    opco = OperatingCompanyService.get_operating_company_or_404(db, opco_id)
    
    # Add statistics
    stats = OperatingCompanyService.get_operating_company_statistics(db, opco.id)
    
    # Convert to response model
    response = OperatingCompanyResponse.model_validate(opco)
    response.child_count = stats["child_count"]
    response.dataset_count = stats["dataset_count"]
    
    return response


@router.get(
    "/by-code/{opco_code}",
    response_model=OperatingCompanyResponse,
    summary="Get operating company by code",
    description="Get operating company by unique code"
)
async def get_operating_company_by_code(
    opco_code: str = Path(..., description="Operating company code"),
    db: Session = Depends(get_db)
):
    """
    Get an operating company by its unique code.
    """
    opco = OperatingCompanyService.get_operating_company_by_code(db, opco_code)
    
    if not opco:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Operating company with code '{opco_code}' not found"
        )
    
    # Add statistics
    stats = OperatingCompanyService.get_operating_company_statistics(db, opco.id)
    
    # Convert to response model
    response = OperatingCompanyResponse.model_validate(opco)
    response.child_count = stats["child_count"]
    response.dataset_count = stats["dataset_count"]
    
    return response


@router.put(
    "/{opco_id}",
    response_model=OperatingCompanyResponse,
    summary="Update operating company",
    description="Update an existing operating company"
)
async def update_operating_company(
    opco_id: str = Path(..., description="Operating company ID (UUID)"),
    opco_update: OperatingCompanyUpdate = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """
    Update an existing operating company.
    
    Only provided fields will be updated. Omitted fields remain unchanged.
    
    ⚠️ **Note**: Changing parent_opco_id will move the company in the hierarchy.
    Circular references are prevented.
    """
    db_opco = OperatingCompanyService.update_operating_company(
        db, opco_id, opco_update, current_user
    )
    
    # Add statistics
    stats = OperatingCompanyService.get_operating_company_statistics(db, db_opco.id)
    
    # Convert to response model
    response = OperatingCompanyResponse.model_validate(db_opco)
    response.child_count = stats["child_count"]
    response.dataset_count = stats["dataset_count"]
    
    return response


@router.delete(
    "/{opco_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete operating company",
    description="Delete an operating company"
)
async def delete_operating_company(
    opco_id: str = Path(..., description="Operating company ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """
    Delete an operating company.
    
    ⚠️ **Restrictions**:
    - Cannot delete if it has child operating companies
    - Cannot delete if it has associated datasets
    
    Delete or reassign children/datasets first.
    """
    OperatingCompanyService.delete_operating_company(db, opco_id)
    return None


@router.get(
    "/{opco_id}/statistics",
    summary="Get operating company statistics",
    description="Get detailed statistics for an operating company"
)
async def get_operating_company_statistics(
    opco_id: str = Path(..., description="Operating company ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get operating company statistics including child count, dataset count, etc.
    """
    # Verify operating company exists
    OperatingCompanyService.get_operating_company_or_404(db, opco_id)
    
    # Get statistics
    stats = OperatingCompanyService.get_operating_company_statistics(db, opco_id)
    
    return {
        "opco_id": opco_id,
        **stats
    }


@router.get(
    "/{opco_id}/children",
    response_model=OperatingCompanyListResponse,
    summary="Get child operating companies",
    description="Get all direct children of an operating company"
)
async def get_child_operating_companies(
    opco_id: str = Path(..., description="Operating company ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get all direct child operating companies.
    
    Returns only immediate children, not grandchildren.
    """
    # Verify parent exists
    OperatingCompanyService.get_operating_company_or_404(db, opco_id)
    
    # Get children
    opcos, total = OperatingCompanyService.list_operating_companies(
        db,
        skip=0,
        limit=1000,  # No pagination for children
        parent_id=opco_id
    )
    
    # Convert to response models with statistics
    items = []
    for opco in opcos:
        stats = OperatingCompanyService.get_operating_company_statistics(db, opco.id)
        response = OperatingCompanyResponse.model_validate(opco)
        response.child_count = stats["child_count"]
        response.dataset_count = stats["dataset_count"]
        items.append(response)
    
    return OperatingCompanyListResponse(
        total=total,
        skip=0,
        limit=1000,
        items=items
    )
