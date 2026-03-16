"""
Deployment Environments API Endpoints (Phase 3 Enhanced)

REST endpoints for managing deployment environments:
- CRUD operations
- Standard environment creation
- Environment ordering

Location: api/v1/endpoints/deployment_environments.py
"""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from src.core.database import get_db
from api.dependencies.auth import get_current_user
from src.models.user_models import User
from services.deployment_environment_service import DeploymentEnvironmentService
from schemas.mapping_governance_schemas import (
    DeploymentEnvironmentCreate,
    DeploymentEnvironmentUpdate,
    DeploymentEnvironmentResponse,
)

import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/deployment-environments", tags=["Deployment Environments"])


# =============================================================================
# CRUD OPERATIONS
# =============================================================================

@router.post(
    "",
    response_model=DeploymentEnvironmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create deployment environment",
    description="Create a new deployment environment.",
)
def create_environment(
    request: DeploymentEnvironmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a new deployment environment.
    
    Environment types:
    - development: DEV environments
    - testing: SIT, UAT environments
    - staging: PREPROD environments
    - production: PROD environments
    """
    service = DeploymentEnvironmentService(db)
    
    try:
        environment = service.create(
            data=request,
            created_by=current_user.username,
        )
        
        return DeploymentEnvironmentResponse.model_validate(environment)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get(
    "/{environment_id}",
    response_model=DeploymentEnvironmentResponse,
    summary="Get deployment environment",
    description="Get a specific deployment environment.",
)
def get_environment(
    environment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a deployment environment by ID."""
    service = DeploymentEnvironmentService(db)
    
    environment = service.get(environment_id)
    if not environment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Environment {environment_id} not found",
        )
    
    return DeploymentEnvironmentResponse.model_validate(environment)


@router.get(
    "/project/{project_id}",
    response_model=List[DeploymentEnvironmentResponse],
    summary="List deployment environments",
    description="List all deployment environments for a project.",
)
def list_environments(
    project_id: UUID,
    active_only: bool = Query(True, description="Only active environments"),
    include_production: bool = Query(True, description="Include production environments"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all environments for a project, ordered by sequence."""
    service = DeploymentEnvironmentService(db)
    
    environments = service.list(
        project_id=project_id,
        active_only=active_only,
        include_production=include_production,
    )
    
    return [DeploymentEnvironmentResponse.model_validate(e) for e in environments]


@router.get(
    "/project/{project_id}/by-code/{environment_code}",
    response_model=DeploymentEnvironmentResponse,
    summary="Get environment by code",
    description="Get an environment by project and code.",
)
def get_environment_by_code(
    project_id: UUID,
    environment_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get an environment by project and code."""
    service = DeploymentEnvironmentService(db)
    
    environment = service.get_by_code(project_id, environment_code)
    if not environment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Environment with code '{environment_code}' not found",
        )
    
    return DeploymentEnvironmentResponse.model_validate(environment)


@router.patch(
    "/{environment_id}",
    response_model=DeploymentEnvironmentResponse,
    summary="Update deployment environment",
    description="Update a deployment environment.",
)
def update_environment(
    environment_id: UUID,
    request: DeploymentEnvironmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a deployment environment."""
    service = DeploymentEnvironmentService(db)
    
    environment = service.update(environment_id, request)
    if not environment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Environment {environment_id} not found",
        )
    
    return DeploymentEnvironmentResponse.model_validate(environment)


@router.delete(
    "/{environment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete deployment environment",
    description="Soft delete a deployment environment.",
)
def delete_environment(
    environment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Soft delete an environment (sets is_active=False)."""
    service = DeploymentEnvironmentService(db)
    
    success = service.delete(environment_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Environment {environment_id} not found",
        )


# =============================================================================
# STANDARD ENVIRONMENTS
# =============================================================================

@router.post(
    "/project/{project_id}/create-standard",
    response_model=List[DeploymentEnvironmentResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create standard environments",
    description="Create standard environments (DEV1, DEV2, SIT, UAT, PREPROD, PROD) for a project.",
)
def create_standard_environments(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create standard environments for a project.
    
    Creates:
    - DEV1, DEV2: Development environments
    - SIT: System Integration Testing
    - UAT: User Acceptance Testing
    - PREPROD: Pre-Production
    - PROD: Production
    
    Skips any environments that already exist.
    """
    service = DeploymentEnvironmentService(db)
    
    environments = service.create_standard_environments(
        project_id=project_id,
        created_by=current_user.username,
    )
    
    return [DeploymentEnvironmentResponse.model_validate(e) for e in environments]


# =============================================================================
# ORDERING
# =============================================================================

@router.post(
    "/project/{project_id}/reorder",
    response_model=List[DeploymentEnvironmentResponse],
    summary="Reorder environments",
    description="Reorder environments within a project.",
)
def reorder_environments(
    project_id: UUID,
    environment_order: List[UUID],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Reorder environments.
    
    Provide a list of environment IDs in the desired order.
    Environments not in the list will keep their current order.
    """
    service = DeploymentEnvironmentService(db)
    
    environments = service.reorder_environments(
        project_id=project_id,
        environment_order=environment_order,
    )
    
    return [DeploymentEnvironmentResponse.model_validate(e) for e in environments]
