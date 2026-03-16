"""
Mapping Deployments API Endpoints (Phase 3 Enhanced)

REST endpoints for managing mapping deployments:
- Deploy versions to environments
- Activate/deactivate deployments
- Rollback deployments
- Deployment matrix

Location: api/v1/endpoints/mapping_deployments.py
"""
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from src.core.database import get_db
from api.dependencies import get_client_data_session
from api.dependencies.auth import get_current_user
from src.models.user_models import User
from services.mapping_deployment_service import MappingDeploymentService
from schemas.mapping_governance_schemas import (
    DeployToEnvironmentRequest,
    MappingEnvironmentDeploymentResponse,
    ActivateDeploymentRequest,
    RollbackDeploymentRequest,
)

import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Mapping Deployments"])


# =============================================================================
# DEPLOYMENT OPERATIONS
# =============================================================================

@router.post(
    "",
    response_model=MappingEnvironmentDeploymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Deploy version to environment",
    description="Deploy a baselined version to a specific environment.",
)
def deploy_to_environment(
    request: DeployToEnvironmentRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Deploy a version to an environment.
    
    - Version must be baselined
    - Environment must be active
    - Existing active deployment will be deactivated
    - New deployment starts in 'pending' status
    """
    service = MappingDeploymentService(db, clientdata_db=clientdata_db)
    
    try:
        deployment = service.deploy_to_environment(
            request=request,
            deployed_by=current_user.username,
        )
        
        return MappingEnvironmentDeploymentResponse.model_validate(deployment)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post(
    "/{deployment_id}/activate",
    response_model=MappingEnvironmentDeploymentResponse,
    summary="Activate deployment",
    description="Activate a pending deployment.",
)
def activate_deployment(
    deployment_id: UUID,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Activate a deployment.
    
    - Changes status from 'pending' to 'active'
    - Deactivates other active deployments for same mapping/environment
    """
    service = MappingDeploymentService(db, clientdata_db=clientdata_db)
    
    try:
        deployment = service.activate_deployment(
            deployment_id=deployment_id,
            activated_by=current_user.username,
        )
        
        return MappingEnvironmentDeploymentResponse.model_validate(deployment)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post(
    "/{deployment_id}/deactivate",
    response_model=MappingEnvironmentDeploymentResponse,
    summary="Deactivate deployment",
    description="Deactivate an active deployment.",
)
def deactivate_deployment(
    deployment_id: UUID,
    reason: Optional[str] = Query(None, description="Deactivation reason"),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Deactivate an active deployment."""
    service = MappingDeploymentService(db, clientdata_db=clientdata_db)
    
    try:
        deployment = service.deactivate_deployment(
            deployment_id=deployment_id,
            deactivated_by=current_user.username,
            reason=reason,
        )
        
        return MappingEnvironmentDeploymentResponse.model_validate(deployment)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post(
    "/{deployment_id}/rollback",
    response_model=MappingEnvironmentDeploymentResponse,
    summary="Rollback deployment",
    description="Rollback a deployment to a previous version.",
)
def rollback_deployment(
    deployment_id: UUID,
    request: RollbackDeploymentRequest,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Rollback a deployment.
    
    - If target_version_id is specified, activates that version
    - Otherwise, activates the previous version
    - Marks current deployment as 'rolled_back'
    - Creates new active deployment with target version
    """
    service = MappingDeploymentService(db, clientdata_db=clientdata_db)
    
    try:
        deployment = service.rollback_deployment(
            deployment_id=deployment_id,
            request=request,
            rolled_back_by=current_user.username,
        )
        
        return MappingEnvironmentDeploymentResponse.model_validate(deployment)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


# =============================================================================
# QUERIES
# =============================================================================

@router.get(
    "/{deployment_id}",
    response_model=MappingEnvironmentDeploymentResponse,
    summary="Get deployment",
    description="Get a specific deployment by ID.",
)
def get_deployment(
    deployment_id: UUID,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Get a deployment by ID."""
    service = MappingDeploymentService(db, clientdata_db=clientdata_db)
    
    deployment = service.get_deployment(deployment_id)
    if not deployment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Deployment {deployment_id} not found",
        )
    
    return MappingEnvironmentDeploymentResponse.model_validate(deployment)


@router.get(
    "/mapping/{mapping_id}/active/{environment_id}",
    response_model=MappingEnvironmentDeploymentResponse,
    summary="Get active deployment",
    description="Get the active deployment for a mapping in an environment.",
)
def get_active_deployment(
    mapping_id: UUID,
    environment_id: UUID,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """Get the active deployment for a mapping in an environment."""
    service = MappingDeploymentService(db, clientdata_db=clientdata_db)
    
    deployment = service.get_active_deployment(mapping_id, environment_id)
    if not deployment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No active deployment found",
        )
    
    return MappingEnvironmentDeploymentResponse.model_validate(deployment)


@router.get(
    "/mapping/{mapping_id}",
    response_model=List[MappingEnvironmentDeploymentResponse],
    summary="List deployments for mapping",
    description="List all deployments for a mapping.",
)
def list_deployments_for_mapping(
    mapping_id: UUID,
    active_only: bool = Query(False, description="Only active deployments"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """List all deployments for a mapping."""
    service = MappingDeploymentService(db, clientdata_db=clientdata_db)
    
    deployments, total = service.list_deployments_for_mapping(
        mapping_id=mapping_id,
        active_only=active_only,
        limit=limit,
        offset=offset,
    )
    
    return [MappingEnvironmentDeploymentResponse.model_validate(d) for d in deployments]


@router.get(
    "/environment/{environment_id}",
    response_model=List[MappingEnvironmentDeploymentResponse],
    summary="List deployments for environment",
    description="List all deployments for an environment.",
)
def list_deployments_for_environment(
    environment_id: UUID,
    active_only: bool = Query(False, description="Only active deployments"),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """List all deployments for an environment."""
    service = MappingDeploymentService(db, clientdata_db=clientdata_db)
    
    deployments = service.list_deployments_for_environment(
        environment_id=environment_id,
        active_only=active_only,
        limit=limit,
    )
    
    return [MappingEnvironmentDeploymentResponse.model_validate(d) for d in deployments]


@router.get(
    "/project/{project_id}/matrix",
    response_model=Dict[str, Any],
    summary="Get deployment matrix",
    description="Get a matrix of mappings vs environments showing active versions.",
)
def get_deployment_matrix(
    project_id: UUID,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user),
):
    """
    Get deployment matrix for a project.
    
    Returns a matrix showing which version is active in which environment
    for each mapping in the project.
    """
    service = MappingDeploymentService(db, clientdata_db=clientdata_db)
    
    matrix = service.get_deployment_matrix(project_id)
    return matrix
