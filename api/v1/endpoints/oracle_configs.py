"""
Oracle Config API Endpoints
Manages Oracle Fusion Cloud API configurations
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_platform_db
from services.oracle_config_service import OracleConfigService
from schemas.oracle_config_schemas import (
    OracleAPIConfigCreate,
    OracleAPIConfigUpdate,
    OracleAPIConfigResponse,
    OracleAPIConfigList,
    TestConnectionRequest,
    TestConnectionResponse,
    AuthenticateRequest,
    AuthenticateResponse,
    OracleMetadataResponse
)

router = APIRouter(prefix="/oracle-configs", tags=["Oracle Configs"])


# ============================================================================
# CRUD Endpoints
# ============================================================================

@router.post(
    "",
    response_model=OracleAPIConfigResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Oracle API Config",
    description="Create a new Oracle Fusion Cloud API configuration"
)
def create_oracle_config(
    config: OracleAPIConfigCreate,
    db: Session = Depends(get_platform_db)
):
    """
    Create a new Oracle API configuration.
    
    - **config_name**: Descriptive name for the configuration
    - **oracle_cloud_version**: Oracle Cloud version (e.g., 23B, 24A)
    - **rest_api_version**: REST API version (e.g., 11.13.18.05)
    - **instance_url**: Oracle Cloud instance URL
    - **environment**: DEV, UAT, or PROD
    - **auth_type**: OAUTH, BASIC, or TOKEN
    - **entity_type**: SUPPLIER, CUSTOMER, ITEM, etc.
    """
    return OracleConfigService.create_config(db, config, user_id="admin")


@router.get(
    "",
    response_model=OracleAPIConfigList,
    summary="List Oracle API Configs",
    description="List all Oracle API configurations with filtering and pagination"
)
def list_oracle_configs(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    environment: Optional[str] = Query(None, description="Filter by environment (DEV/UAT/PROD)"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    search: Optional[str] = Query(None, description="Search in config name or instance URL"),
    project_id: Optional[str] = Query(None, description="Filter by project ID"),
    db: Session = Depends(get_platform_db)
):
    """
    List Oracle API configurations with optional filtering.

    **Filters:**
    - **entity_type**: Filter by entity (SUPPLIER, CUSTOMER, etc.)
    - **environment**: Filter by environment (DEV, UAT, PROD)
    - **is_active**: Filter by active status
    - **search**: Search in config name or instance URL
    - **project_id**: Filter by project

    **Pagination:**
    - **skip**: Number of records to skip
    - **limit**: Maximum records to return (1-1000)
    """
    configs, total = OracleConfigService.list_configs(
        db=db,
        skip=skip,
        limit=limit,
        entity_type=entity_type,
        environment=environment,
        is_active=is_active,
        search=search,
        project_id=project_id
    )
    
    return OracleAPIConfigList(
        configs=configs,
        total=total,
        skip=skip,
        limit=limit
    )


@router.get(
    "/{config_id}",
    response_model=OracleAPIConfigResponse,
    summary="Get Oracle API Config",
    description="Get a specific Oracle API configuration by ID"
)
def get_oracle_config(
    config_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Get a specific Oracle API configuration.
    
    Returns complete configuration details including:
    - Connection settings
    - Authentication configuration
    - API endpoints
    - Testing history
    """
    config = OracleConfigService.get_config_or_404(db, config_id)
    return config


@router.put(
    "/{config_id}",
    response_model=OracleAPIConfigResponse,
    summary="Update Oracle API Config",
    description="Update an existing Oracle API configuration"
)
def update_oracle_config(
    config_id: UUID,
    config_update: OracleAPIConfigUpdate,
    db: Session = Depends(get_platform_db)
):
    """
    Update an Oracle API configuration.
    
    Only provided fields will be updated. Omitted fields remain unchanged.
    
    **Note:** Updating credentials will re-encrypt them automatically.
    """
    return OracleConfigService.update_config(
        db=db,
        config_id=config_id,
        config_update=config_update,
        user_id="admin"
    )


@router.delete(
    "/{config_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Oracle API Config",
    description="Delete an Oracle API configuration"
)
def delete_oracle_config(
    config_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Delete an Oracle API configuration.
    
    **Warning:** This will cascade delete:
    - Related payload templates
    - Related load jobs
    - All associated data
    
    Use with caution in production environments.
    """
    OracleConfigService.delete_config(db, config_id)
    return None


# ============================================================================
# Connection & Authentication Endpoints
# ============================================================================

@router.post(
    "/{config_id}/test-connection",
    response_model=TestConnectionResponse,
    summary="Test Oracle Connection",
    description="Test connectivity to Oracle Fusion Cloud API"
)
def test_oracle_connection(
    config_id: UUID,
    request: TestConnectionRequest = TestConnectionRequest(),
    db: Session = Depends(get_platform_db)
):
    """
    Test connection to Oracle Fusion Cloud API.
    
    This endpoint will:
    1. Authenticate with Oracle using configured credentials
    2. Make a test API call to verify connectivity
    3. Measure response time
    4. Update the configuration with test results
    
    **Parameters:**
    - **test_endpoint**: Optional specific endpoint to test
    - **timeout_seconds**: Request timeout (default: 30s)
    
    **Returns:**
    - Connection success/failure status
    - Response time in milliseconds
    - Oracle version information
    - Error details if failed
    """
    return OracleConfigService.test_connection(
        db=db,
        config_id=config_id,
        timeout_seconds=request.timeout_seconds
    )


@router.post(
    "/{config_id}/authenticate",
    response_model=AuthenticateResponse,
    summary="Authenticate with Oracle",
    description="Authenticate and obtain access token from Oracle"
)
def authenticate_oracle(
    config_id: UUID,
    request: AuthenticateRequest = AuthenticateRequest(),
    db: Session = Depends(get_platform_db)
):
    """
    Authenticate with Oracle Fusion Cloud API.
    
    Depending on auth_type configured:
    - **OAUTH**: Obtains OAuth 2.0 access token
    - **BASIC**: Prepares Basic Auth credentials
    - **TOKEN**: Validates static token
    
    **Parameters:**
    - **force_refresh**: Force token refresh even if current token is valid
    
    **Returns:**
    - Authentication success/failure
    - Token obtained status
    - Token expiration time (for OAuth)
    - Error details if failed
    """
    return OracleConfigService.authenticate(
        db=db,
        config_id=config_id,
        force_refresh=request.force_refresh
    )


@router.post(
    "/{config_id}/refresh-token",
    response_model=AuthenticateResponse,
    summary="Refresh Oracle Token",
    description="Force refresh the Oracle authentication token"
)
def refresh_oracle_token(
    config_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Force refresh the Oracle authentication token.
    
    This is useful when:
    - Current token is about to expire
    - Token has been revoked
    - Testing authentication setup
    
    Equivalent to calling authenticate with force_refresh=True
    """
    return OracleConfigService.authenticate(
        db=db,
        config_id=config_id,
        force_refresh=True
    )


# ============================================================================
# Metadata & Query Endpoints
# ============================================================================

@router.get(
    "/{config_id}/metadata",
    response_model=OracleMetadataResponse,
    summary="Get Oracle API Metadata",
    description="Get metadata about Oracle API endpoints and fields"
)
def get_oracle_metadata(
    config_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Get Oracle API metadata for the configured entity.
    
    Returns information about:
    - Available REST endpoints
    - Supported operations (GET, POST, PUT, DELETE)
    - Required and optional fields
    - API documentation links
    - Version compatibility
    
    This is useful for:
    - Understanding API structure
    - Building payload templates
    - Validation rule creation
    """
    return OracleConfigService.get_metadata(db, config_id)


@router.get(
    "/entity/{entity_type}",
    response_model=List[OracleAPIConfigResponse],
    summary="Get Configs by Entity Type",
    description="Get all active Oracle API configurations for a specific entity type"
)
def get_configs_by_entity(
    entity_type: str,
    environment: Optional[str] = Query(None, description="Filter by environment"),
    db: Session = Depends(get_platform_db)
):
    """
    Get all active Oracle API configurations for a specific entity type.
    
    **Use Cases:**
    - Find all Supplier configurations across environments
    - Select configuration for data load
    - Compare settings between DEV/UAT/PROD
    
    **Parameters:**
    - **entity_type**: Entity type (SUPPLIER, CUSTOMER, ITEM, etc.)
    - **environment**: Optional environment filter (DEV, UAT, PROD)
    
    **Returns:** List of active configurations matching criteria
    """
    return OracleConfigService.get_configs_by_entity(
        db=db,
        entity_type=entity_type,
        environment=environment
    )
