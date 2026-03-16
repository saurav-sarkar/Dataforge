"""
Dataset Endpoints
RESTful API endpoints for dataset management including versioning and hierarchies.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_required, get_pagination, PaginationParams
from schemas.dataset import (
    DatasetCreate,
    DatasetUpdate,
    DatasetResponse,
    DatasetListResponse,
    DatasetTreeNode,
    DatasetStatistics
)
from services.dataset_service import DatasetService

router = APIRouter()


@router.post(
    "/",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new dataset",
    description="Create a new dataset with optional relationships to OpCo, ERP System/Module, Entity Type, and parent dataset"
)
async def create_dataset(
    dataset: DatasetCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Create a new dataset.
    
    - **dataset_code**: Dataset code - unique per project (required)
    - **dataset_name**: Dataset name (required)
    - **project_id**: Parent project ID (required)
    - **operating_company_id**: Operating company ID (optional)
    - **erp_system_id**: ERP system ID (optional)
    - **erp_module_id**: ERP module ID (optional)
    - **entity_type_id**: Entity type ID (optional)
    - **parent_dataset_id**: Parent dataset ID for hierarchical datasets (optional)
    - **domain**: Domain (optional, deprecated)
    - **entity_type**: Entity type string (optional, deprecated)
    - **description**: Dataset description (optional)
    """
    db_dataset = DatasetService.create_dataset(db, dataset, current_user)
    
    # Build response with relationship names
    response = DatasetResponse.model_validate(db_dataset)
    
    # Add related names
    if db_dataset.project:
        response.project_name = db_dataset.project.project_name
    if db_dataset.operating_company:
        response.opco_name = db_dataset.operating_company.opco_name
    if db_dataset.erp_system:
        response.erp_system_name = db_dataset.erp_system.system_name
    if db_dataset.erp_module:
        response.erp_module_name = db_dataset.erp_module.module_name
    if db_dataset.entity_type_ref:
        response.entity_type_name = db_dataset.entity_type_ref.entity_type_name
    if db_dataset.parent_dataset:
        response.parent_dataset_name = db_dataset.parent_dataset.dataset_name
    
    # Add version count
    response.version_count = len(db_dataset.versions) if db_dataset.versions else 0
    
    return response


@router.get(
    "/",
    response_model=DatasetListResponse,
    summary="List all datasets",
    description="Get a paginated list of all datasets with optional filtering"
)
async def list_datasets(
    pagination: PaginationParams = Depends(get_pagination),
    project_id: Optional[str] = Query(None, description="Filter by project ID"),
    operating_company_id: Optional[str] = Query(None, description="Filter by operating company ID (use 'null' for datasets without OpCo)"),
    erp_system_id: Optional[str] = Query(None, description="Filter by ERP system ID"),
    erp_module_id: Optional[str] = Query(None, description="Filter by ERP module ID"),
    entity_type_id: Optional[str] = Query(None, description="Filter by entity type ID"),
    parent_dataset_id: Optional[str] = Query(None, description="Filter by parent dataset ID (use 'null' for root datasets)"),
    domain: Optional[str] = Query(None, description="Filter by domain (deprecated)"),
    db: Session = Depends(get_db)
):
    """
    List all datasets with pagination and optional filtering.
    
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Maximum number of records to return (default: 100, max: 1000)
    - **project_id**: Filter by project ID
    - **operating_company_id**: Filter by operating company ID (use 'null' for datasets without OpCo)
    - **erp_system_id**: Filter by ERP system ID
    - **erp_module_id**: Filter by ERP module ID
    - **entity_type_id**: Filter by entity type ID
    - **parent_dataset_id**: Filter by parent dataset ID (use 'null' for root datasets)
    - **domain**: Filter by domain (deprecated field)
    """
    datasets, total = DatasetService.list_datasets(
        db,
        skip=pagination.skip,
        limit=pagination.limit,
        project_id=project_id,
        operating_company_id=operating_company_id,
        erp_system_id=erp_system_id,
        erp_module_id=erp_module_id,
        entity_type_id=entity_type_id,
        parent_dataset_id=parent_dataset_id,
        domain=domain
    )
    
    # Convert to response models with relationship names
    items = []
    for dataset in datasets:
        response = DatasetResponse.model_validate(dataset)
        
        # Add related names
        if dataset.project:
            response.project_name = dataset.project.project_name
        if dataset.operating_company:
            response.opco_name = dataset.operating_company.opco_name
        if dataset.erp_system:
            response.erp_system_name = dataset.erp_system.system_name
        if dataset.erp_module:
            response.erp_module_name = dataset.erp_module.module_name
        if dataset.entity_type_ref:
            response.entity_type_name = dataset.entity_type_ref.entity_type_name
        if dataset.parent_dataset:
            response.parent_dataset_name = dataset.parent_dataset.dataset_name
        
        # Add version count
        response.version_count = len(dataset.versions) if dataset.versions else 0
        
        items.append(response)
    
    return DatasetListResponse(
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items
    )


@router.get(
    "/hierarchy",
    response_model=list[DatasetTreeNode],
    summary="Get dataset hierarchy tree",
    description="Get hierarchical tree structure of all datasets"
)
async def get_dataset_hierarchy(
    project_id: Optional[str] = Query(None, description="Filter by project ID"),
    db: Session = Depends(get_db)
):
    """
    Get dataset hierarchy as a tree structure.
    
    Returns root datasets with nested children showing parent-child relationships.
    Useful for visualizing dataset organization and dependencies.
    """
    return DatasetService.get_dataset_tree(db, project_id)


@router.get(
    "/by-code/{project_id}/{dataset_code}",
    response_model=DatasetResponse,
    summary="Get dataset by code",
    description="Get a dataset by project ID and dataset code"
)
async def get_dataset_by_code(
    project_id: str = Path(..., description="Project ID"),
    dataset_code: str = Path(..., description="Dataset code"),
    db: Session = Depends(get_db)
):
    """
    Get a dataset by its code within a specific project.
    
    Dataset codes are unique per project, so both project_id and dataset_code are required.
    """
    dataset = DatasetService.get_dataset_by_code(db, project_id, dataset_code)
    if not dataset:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset with code '{dataset_code}' not found in project '{project_id}'"
        )
    
    # Build response with relationship names
    response = DatasetResponse.model_validate(dataset)
    
    # Add related names
    if dataset.project:
        response.project_name = dataset.project.project_name
    if dataset.operating_company:
        response.opco_name = dataset.operating_company.opco_name
    if dataset.erp_system:
        response.erp_system_name = dataset.erp_system.system_name
    if dataset.erp_module:
        response.erp_module_name = dataset.erp_module.module_name
    if dataset.entity_type_ref:
        response.entity_type_name = dataset.entity_type_ref.entity_type_name
    if dataset.parent_dataset:
        response.parent_dataset_name = dataset.parent_dataset.dataset_name
    
    # Add version count
    response.version_count = len(dataset.versions) if dataset.versions else 0
    
    return response


@router.get(
    "/{dataset_id}",
    response_model=DatasetResponse,
    summary="Get dataset by ID",
    description="Get detailed information about a specific dataset"
)
async def get_dataset(
    dataset_id: str = Path(..., description="Dataset ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get a dataset by ID.
    
    Returns detailed dataset information including all relationships and version tracking.
    """
    dataset = DatasetService.get_dataset_or_404(db, dataset_id)
    
    # Build response with relationship names
    response = DatasetResponse.model_validate(dataset)
    
    # Add related names
    if dataset.project:
        response.project_name = dataset.project.project_name
    if dataset.operating_company:
        response.opco_name = dataset.operating_company.opco_name
    if dataset.erp_system:
        response.erp_system_name = dataset.erp_system.system_name
    if dataset.erp_module:
        response.erp_module_name = dataset.erp_module.module_name
    if dataset.entity_type_ref:
        response.entity_type_name = dataset.entity_type_ref.entity_type_name
    if dataset.parent_dataset:
        response.parent_dataset_name = dataset.parent_dataset.dataset_name
    
    # Add version count
    response.version_count = len(dataset.versions) if dataset.versions else 0
    
    return response


@router.get(
    "/{dataset_id}/children",
    response_model=list[DatasetResponse],
    summary="Get dataset children",
    description="Get all direct children of a dataset"
)
async def get_dataset_children(
    dataset_id: str = Path(..., description="Dataset ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get all direct children of a dataset.
    
    Returns only immediate children, not grandchildren or deeper descendants.
    Use the hierarchy endpoint for full tree structure.
    """
    # Verify parent exists
    DatasetService.get_dataset_or_404(db, dataset_id)
    
    children = DatasetService.get_dataset_children(db, dataset_id)
    
    # Convert to response models with relationship names
    results = []
    for child in children:
        response = DatasetResponse.model_validate(child)
        
        # Add related names
        if child.project:
            response.project_name = child.project.project_name
        if child.operating_company:
            response.opco_name = child.operating_company.opco_name
        if child.erp_system:
            response.erp_system_name = child.erp_system.system_name
        if child.erp_module:
            response.erp_module_name = child.erp_module.module_name
        if child.entity_type_ref:
            response.entity_type_name = child.entity_type_ref.entity_type_name
        if child.parent_dataset:
            response.parent_dataset_name = child.parent_dataset.dataset_name
        
        # Add version count
        response.version_count = len(child.versions) if child.versions else 0
        
        results.append(response)
    
    return results


@router.put(
    "/{dataset_id}",
    response_model=DatasetResponse,
    summary="Update dataset",
    description="Update an existing dataset"
)
async def update_dataset(
    dataset_id: str = Path(..., description="Dataset ID (UUID)"),
    dataset_update: DatasetUpdate = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Update an existing dataset.
    
    Only provided fields will be updated. Omitted fields remain unchanged.
    
    Common updates:
    - Change dataset name or description
    - Assign to operating company, ERP system/module, or entity type
    - Update parent dataset
    - Set ready version
    """
    db_dataset = DatasetService.update_dataset(db, dataset_id, dataset_update, current_user)
    
    # Build response with relationship names
    response = DatasetResponse.model_validate(db_dataset)
    
    # Add related names
    if db_dataset.project:
        response.project_name = db_dataset.project.project_name
    if db_dataset.operating_company:
        response.opco_name = db_dataset.operating_company.opco_name
    if db_dataset.erp_system:
        response.erp_system_name = db_dataset.erp_system.system_name
    if db_dataset.erp_module:
        response.erp_module_name = db_dataset.erp_module.module_name
    if db_dataset.entity_type_ref:
        response.entity_type_name = db_dataset.entity_type_ref.entity_type_name
    if db_dataset.parent_dataset:
        response.parent_dataset_name = db_dataset.parent_dataset.dataset_name
    
    # Add version count
    response.version_count = len(db_dataset.versions) if db_dataset.versions else 0
    
    return response


@router.delete(
    "/{dataset_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete dataset",
    description="Delete a dataset"
)
async def delete_dataset(
    dataset_id: str = Path(..., description="Dataset ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Delete a dataset.
    
    ⚠️ **Restrictions**:
    - Cannot delete if dataset has child datasets
    - Cannot delete if dataset has versions
    
    Delete or reassign children and delete versions first before deleting the dataset.
    """
    DatasetService.delete_dataset(db, dataset_id)
    return None


@router.get(
    "/{dataset_id}/statistics",
    response_model=DatasetStatistics,
    summary="Get dataset statistics",
    description="Get detailed statistics for a dataset"
)
async def get_dataset_statistics(
    dataset_id: str = Path(..., description="Dataset ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get dataset statistics including:
    - Current version number
    - Total version count
    - Ready version number (if set)
    - Child dataset count
    - Total records across all versions
    - Version counts by status (DRAFT, READY, LOCKED, ARCHIVED)
    """
    # Verify dataset exists
    DatasetService.get_dataset_or_404(db, dataset_id)
    
    # Get statistics
    stats = DatasetService.get_dataset_statistics(db, dataset_id)
    
    return DatasetStatistics(
        dataset_id=dataset_id,
        **stats
    )
