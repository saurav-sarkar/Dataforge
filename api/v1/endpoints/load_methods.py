"""
Load Method Management Endpoints
RESTful API endpoints for configuring and executing data loads.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_required
from schemas.load_method import (
    EntityTypeLoadMethodsResponse,
    UpdateLoadMethodConfigRequest,
    ConfigureLoadRequest,
    LoadConfigurationResponse,
    GenerateFBDIRequest,
    GenerateFBDIResponse,
    ExecuteLoadRequest,
    ExecuteLoadResponse,
    LoadStatusResponse
)
from services.load_method_service import LoadMethodService

router = APIRouter()


@router.get(
    "/entity-types/{entity_type_id}/load-methods",
    response_model=EntityTypeLoadMethodsResponse,
    summary="Get supported load methods for entity type",
    description="Get all supported load methods and configurations for an entity type"
)
async def get_entity_type_load_methods(
    entity_type_id: str = Path(..., description="Entity Type ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get all supported load methods for an entity type.
    
    Returns:
    - Default load method
    - List of supported methods (FBDI, REST_API, HDL, etc.)
    - Configuration for each method (templates, endpoints, etc.)
    
    Use this to determine which load methods are available for a specific entity type.
    """
    result = LoadMethodService.get_entity_type_load_methods(db, entity_type_id)
    return EntityTypeLoadMethodsResponse(**result)


@router.put(
    "/entity-types/{entity_type_id}/load-methods",
    response_model=EntityTypeLoadMethodsResponse,
    summary="Update entity type load method configuration",
    description="Update load method configuration for an entity type"
)
async def update_entity_type_load_methods(
    entity_type_id: str = Path(..., description="Entity Type ID (UUID)"),
    update: UpdateLoadMethodConfigRequest = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Update load method configuration for an entity type.
    
    You can update:
    - Default load method
    - Supported load methods list
    - Configuration for each method
    
    Example configuration for Oracle Fusion Suppliers:
    ```json
    {
      "default_load_method": "FBDI",
      "supported_load_methods": ["FBDI", "REST_API", "SOAP"],
      "load_method_configs": {
        "FBDI": {
          "template_name": "SupplierImportTemplate.xlsm",
          "import_process": "ImportSuppliers",
          "max_batch_size": 10000
        },
        "REST_API": {
          "endpoint": "/fscmRestApi/resources/11.13.18.05/suppliers",
          "batch_size": 100
        }
      }
    }
    ```
    """
    entity_type = LoadMethodService.update_entity_type_load_config(
        db, entity_type_id, update, current_user
    )
    
    result = LoadMethodService.get_entity_type_load_methods(db, entity_type_id)
    return EntityTypeLoadMethodsResponse(**result)


@router.post(
    "/dataset-versions/{version_id}/configure-load",
    response_model=LoadConfigurationResponse,
    summary="Configure load method for dataset version",
    description="Configure which load method to use for a specific dataset version"
)
async def configure_version_load(
    version_id: str = Path(..., description="Dataset Version ID (UUID)"),
    config: ConfigureLoadRequest = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Configure load method and parameters for a dataset version.
    
    This sets up how the data will be loaded into the ERP system.
    
    **FBDI Configuration Example:**
    ```json
    {
      "load_method": "FBDI",
      "template_name": "SupplierImportTemplate.xlsm",
      "import_process": "ImportSuppliers",
      "batch_size": 5000,
      "notification_email": "data-team@company.com",
      "auto_submit": true
    }
    ```
    
    **REST API Configuration Example:**
    ```json
    {
      "load_method": "REST_API",
      "endpoint": "/fscmRestApi/resources/11.13.18.05/suppliers",
      "method": "POST",
      "batch_size": 100
    }
    ```
    
    **HDL Configuration Example:**
    ```json
    {
      "load_method": "HDL",
      "business_object": "Worker",
      "batch_size": 50000
    }
    ```
    """
    version = LoadMethodService.configure_version_load(db, version_id, config, current_user)
    
    from datetime import timezone
    return LoadConfigurationResponse(
        version_id=version.id,
        version_number=version.version_number,
        dataset_code=version.dataset.dataset_code if version.dataset else "unknown",
        load_method=version.load_method,
        load_config=version.load_config or {},
        configured_at=version.updated_at,
        configured_by=current_user
    )


@router.post(
    "/dataset-versions/{version_id}/generate-fbdi",
    response_model=GenerateFBDIResponse,
    summary="Generate FBDI file",
    description="Generate FBDI Excel file for a dataset version"
)
async def generate_fbdi_file(
    version_id: str = Path(..., description="Dataset Version ID (UUID)"),
    request: Optional[GenerateFBDIRequest] = None,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Generate FBDI Excel file for a dataset version.
    
    This creates a properly formatted FBDI template with:
    - Data from the dataset version
    - Validation sheet (optional)
    - ZIP compression (optional)
    
    The file is saved to object storage and can be downloaded or uploaded to Oracle Fusion.
    
    **Prerequisites:**
    - Version must have load_method configured as 'FBDI'
    - FBDI template must be configured
    
    **Generated File:**
    - Excel file with data formatted for Oracle Fusion
    - Optional validation sheet for data quality checks
    - Optional ZIP compression for easier upload
    """
    if not request:
        request = GenerateFBDIRequest()
    
    result = LoadMethodService.generate_fbdi_file(
        db,
        version_id,
        include_validation=request.include_validation,
        compress=request.compress,
        file_name=request.file_name
    )
    
    return GenerateFBDIResponse(**result)


@router.post(
    "/dataset-versions/{version_id}/execute-load",
    response_model=ExecuteLoadResponse,
    summary="Execute data load",
    description="Execute the configured data load for a dataset version"
)
async def execute_load(
    version_id: str = Path(..., description="Dataset Version ID (UUID)"),
    execute_request: Optional[ExecuteLoadRequest] = None,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Execute data load for a dataset version.
    
    This initiates the actual load process:
    
    **For FBDI:**
    1. Generates FBDI file if not already generated
    2. Uploads file to Oracle Fusion
    3. Submits import process
    4. Returns job ID for monitoring
    
    **For REST API:**
    1. Makes REST API calls with data
    2. Handles batching and pagination
    3. Tracks success/failure counts
    
    **For HDL:**
    1. Generates HDL file
    2. Uploads to Oracle Fusion
    3. Submits HDL load process
    
    **Prerequisites:**
    - Version status must be READY
    - Load method must be configured
    
    **Options:**
    - `auto_submit`: Automatically submit import process (default: false)
    - `validate_only`: Only validate data, don't import (default: false)
    - `batch_name`: Custom batch name for tracking
    - `notification_email`: Email for completion notification
    """
    if not execute_request:
        execute_request = ExecuteLoadRequest()
    
    result = LoadMethodService.execute_load(db, version_id, execute_request, current_user)
    
    return ExecuteLoadResponse(**result)


@router.get(
    "/dataset-versions/{version_id}/load-status",
    response_model=LoadStatusResponse,
    summary="Get load execution status",
    description="Get the current status of a data load execution"
)
async def get_load_status(
    version_id: str = Path(..., description="Dataset Version ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get load execution status for a dataset version.
    
    Returns:
    - Load method used
    - Current status (PENDING, RUNNING, COMPLETED, FAILED)
    - Job ID for tracking in ERP
    - Start and completion timestamps
    - Record counts (processed, success, failed)
    - Duration
    - Error message if failed
    
    Use this to monitor long-running load processes.
    
    **Status Values:**
    - `PENDING`: Load initiated, waiting to start
    - `RUNNING`: Load in progress
    - `COMPLETED`: Load finished successfully
    - `FAILED`: Load failed with errors
    """
    result = LoadMethodService.get_load_status(db, version_id)
    
    return LoadStatusResponse(**result)
