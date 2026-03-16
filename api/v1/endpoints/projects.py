"""
Project Endpoints
RESTful API endpoints for project management.
"""

from typing import Optional, List
from fastapi import APIRouter, Depends, Query, Path, status, HTTPException
from sqlalchemy.orm import Session
from api.dependencies.auth import get_current_user_id

from api.dependencies import get_db, get_current_user_required, get_pagination, PaginationParams
from schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectListResponse,
    ProjectERPSystemCreate,
    ProjectERPSystemResponse,
)
from services.project_service import ProjectService

router = APIRouter()


def _build_project_response(db: Session, project) -> ProjectResponse:
    """Build a ProjectResponse with statistics and ERP systems."""
    stats = ProjectService.get_project_statistics(db, project.id)
    response = ProjectResponse.model_validate(project)
    response.wave_count = stats["wave_count"]
    response.dataset_count = stats["dataset_count"]
    response.erp_systems = ProjectService.list_project_erp_systems(db, project.id)
    return response


@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
    description="Create a new data conversion project"
)
async def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    """
    Create a new project.
    
    - **project_code**: Unique project code (required)
    - **project_name**: Project name (required)
    - **client_name**: Client organization name (optional)
    - **target_system**: Target ERP system (optional)
    - **go_live_date**: Planned go-live date (optional)
    """
    db_project = ProjectService.create_project(db, project, current_user)
    return _build_project_response(db, db_project)


@router.get(
    "/",
    response_model=ProjectListResponse,
    summary="List all projects",
    description="Get a paginated list of all projects with optional filtering"
)
async def list_projects(
    pagination: PaginationParams = Depends(get_pagination),
    status_filter: Optional[str] = Query(None, description="Filter by project status"),
    client_name: Optional[str] = Query(None, description="Filter by client name (partial match)"),
    db: Session = Depends(get_db)
):
    """
    List all projects with pagination and optional filtering.

    - **skip**: Number of records to skip (default: 0)
    - **limit**: Maximum number of records to return (default: 100, max: 1000)
    - **status**: Filter by project status (ACTIVE, COMPLETED, ARCHIVED, ON_HOLD)
    - **client_name**: Filter by client name (case-insensitive partial match)
    """
    projects, total = ProjectService.list_projects(
        db,
        skip=pagination.skip,
        limit=pagination.limit,
        status_filter=status_filter,
        client_name=client_name
    )

    items = [_build_project_response(db, p) for p in projects]

    return ProjectListResponse(
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items
    )


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Get project by ID",
    description="Get detailed information about a specific project"
)
async def get_project(
    project_id: str = Path(..., description="Project ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get a project by ID.
    
    Returns detailed project information including statistics.
    """
    project = ProjectService.get_project_or_404(db, project_id)
    return _build_project_response(db, project)


@router.get(
    "/by-code/{project_code}",
    response_model=ProjectResponse,
    summary="Get project by code",
    description="Get project by unique project code"
)
async def get_project_by_code(
    project_code: str = Path(..., description="Project code"),
    db: Session = Depends(get_db)
):
    """
    Get a project by its unique code.
    """
    project = ProjectService.get_project_by_code(db, project_code)
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with code '{project_code}' not found"
        )

    return _build_project_response(db, project)


@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update project",
    description="Update an existing project"
)
async def update_project(
    project_id: str = Path(..., description="Project ID (UUID)"),
    project_update: ProjectUpdate = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Update an existing project.
    
    Only provided fields will be updated. Omitted fields remain unchanged.
    """
    db_project = ProjectService.update_project(db, project_id, project_update, current_user)
    return _build_project_response(db, db_project)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete project",
    description="Delete a project and all its related data"
)
async def delete_project(
    project_id: str = Path(..., description="Project ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Delete a project.
    
    ⚠️ **Warning**: This will permanently delete:
    - The project
    - All waves in the project
    - All batches in the project
    - All datasets in the project
    - All related data
    
    This action cannot be undone.
    """
    ProjectService.delete_project(db, project_id)
    return None


@router.get(
    "/{project_id}/statistics",
    summary="Get project statistics",
    description="Get detailed statistics for a project"
)
async def get_project_statistics(
    project_id: str = Path(..., description="Project ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get project statistics including wave count, dataset count, etc.
    """
    # Verify project exists
    ProjectService.get_project_or_404(db, project_id)
    
    # Get statistics
    stats = ProjectService.get_project_statistics(db, project_id)
    
    return {
        "project_id": project_id,
        **stats
    }


# ═══════════════════════════════════════════════════════════════════════════
# PROJECT ERP SYSTEMS (Multi-Target-System)
# ═══════════════════════════════════════════════════════════════════════════


@router.get(
    "/{project_id}/erp-systems",
    response_model=List[ProjectERPSystemResponse],
    summary="List project ERP systems",
    description="Get all ERP systems assigned to a project"
)
async def list_project_erp_systems(
    project_id: str = Path(..., description="Project ID (UUID)"),
    db: Session = Depends(get_db)
):
    ProjectService.get_project_or_404(db, project_id)
    return ProjectService.list_project_erp_systems(db, project_id)


@router.post(
    "/{project_id}/erp-systems",
    response_model=ProjectERPSystemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Assign ERP system to project",
    description="Add an ERP system to a project's target systems"
)
async def add_project_erp_system(
    project_id: str = Path(..., description="Project ID (UUID)"),
    payload: ProjectERPSystemCreate = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    ProjectService.get_project_or_404(db, project_id)
    return ProjectService.add_project_erp_system(db, project_id, payload, current_user)


@router.delete(
    "/{project_id}/erp-systems/{erp_system_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove ERP system from project",
    description="Remove an ERP system from a project's target systems"
)
async def remove_project_erp_system(
    project_id: str = Path(..., description="Project ID (UUID)"),
    erp_system_id: str = Path(..., description="ERP System ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_id)
):
    ProjectService.get_project_or_404(db, project_id)
    ProjectService.remove_project_erp_system(db, project_id, erp_system_id)
    return None
