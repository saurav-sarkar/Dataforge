"""
Oracle Fusion Loader REST API Endpoints

Complete REST API for Oracle Fusion Loader:
- Endpoint management (CRUD)
- Schema extraction
- Load orchestration
- Validation

Location: api/v1/endpoints/oracle_fusion_endpoints.py
"""
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from src.core.database import get_platform_db
from api.dependencies import get_client_data_session
from services.oracle_fusion_service import OracleFusionService
from schemas.oracle_fusion_schemas import (
    # Endpoint schemas
    OracleFusionEndpointCreate,
    OracleFusionEndpointUpdate,
    OracleFusionEndpointResponse,
    # Summary schemas
    EndpointSummaryResponse,
    # Schema schemas
    OracleFusionSchemaResponse,
    SchemaExtractionRequest,
    SchemaExtractionResponse,
    # Response capture schemas
    ResponseCaptureSuggestResponse,
    # Data fetch schemas
    OracleDataFetchRequest,
    OracleDataFetchResponse,
    # Promote schemas
    PromoteToReferenceRequest,
    PromoteToReferenceResponse,
    # Load execution schemas
    BulkLoadRequest,
    BulkLoadResponse,
    OracleFusionLoadExecutionResponse,
    # Validation schemas
    OracleFusionValidationIssueResponse,
    # Reference data schemas
    OracleFusionReferenceDataResponse,
)

# Create router
router = APIRouter(
    prefix="/oracle-fusion",
    tags=["Oracle Fusion Loader"],
    responses={
        404: {"description": "Not found"},
        500: {"description": "Internal server error"}
    }
)

# ========================================
# Endpoint Management (CRUD)
# ========================================

@router.post(
    "/endpoints/bulk-configure",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Bulk-configure endpoints from templates",
    description="Create multiple endpoints at once from template data, skipping any that already exist"
)
def bulk_configure_endpoints(
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_platform_db),
):
    """
    Bulk-create endpoints from templates.

    Body: { endpoints: [ { endpoint_code, endpoint_name, description, protocol,
      rest_endpoint_url, rest_method, clientdata_table_name, load_sequence,
      project_id, erp_system_id, erp_module_id, entity_type_id } ] }
    """
    from src.models.oracle_fusion_models import OracleFusionEndpoint

    items = payload.get("endpoints", [])
    created = 0
    skipped = 0
    errors = []

    # Pre-load existing endpoint codes for this project to skip duplicates
    project_id = items[0].get("project_id") if items else None
    existing_codes: set = set()
    if project_id:
        rows = db.query(OracleFusionEndpoint.endpoint_code).filter(
            OracleFusionEndpoint.project_id == project_id,
        ).all()
        existing_codes = {r[0] for r in rows}

    for item in items:
        code = item.get("endpoint_code", "")
        if code in existing_codes:
            skipped += 1
            continue
        try:
            ep = OracleFusionEndpoint(
                endpoint_code=code,
                endpoint_name=item.get("endpoint_name", code),
                description=item.get("description"),
                project_id=item.get("project_id"),
                erp_system_id=item.get("erp_system_id"),
                erp_module_id=item.get("erp_module_id"),
                entity_type_id=item.get("entity_type_id"),
                protocol=item.get("protocol", "REST"),
                rest_endpoint_url=item.get("rest_endpoint_url"),
                rest_method=item.get("rest_method", "GET"),
                clientdata_table_name=item.get("clientdata_table_name", ""),
                clientdata_schema_name="public",
                field_mapping_version="v1",
                field_mappings=item.get("field_mappings", {}),
                load_sequence=item.get("load_sequence"),
                batch_size=100,
                max_parallel_threads=5,
                retry_count=3,
                retry_delay_seconds=5,
                timeout_seconds=300,
                is_active=True,
                is_test_mode=False,
                created_by="system",
            )
            db.add(ep)
            db.flush()
            existing_codes.add(code)
            created += 1
        except Exception as e:
            db.rollback()
            errors.append(f"{code}: {str(e)}")

    if created > 0:
        db.commit()

    return {"created": created, "skipped": skipped, "errors": errors}


@router.post(
    "/endpoints",
    response_model=OracleFusionEndpointResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Oracle Fusion endpoint",
    description="Create a new Oracle Fusion endpoint configuration for data loading"
)
def create_endpoint(
    endpoint_data: OracleFusionEndpointCreate,
    db: Session = Depends(get_platform_db),
    # current_user: str = Depends(get_current_user)  # Add auth when ready
):
    """
    Create a new Oracle Fusion endpoint configuration.
    
    **Parameters:**
    - **endpoint_code**: Unique identifier for the endpoint
    - **endpoint_name**: Human-readable name
    - **protocol**: REST or SOAP
    - **clientdata_table_name**: Source table in ClientData DB
    - **field_mappings**: Mapping configuration (v1 or v2)
    
    **Returns:**
    - Created endpoint configuration
    """
    try:
        endpoint = OracleFusionService.create_endpoint(
            db=db,
            endpoint_data=endpoint_data,
            created_by="system"  # Replace with current_user when auth is ready
        )
        return endpoint
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create endpoint: {str(e)}"
        )


@router.get(
    "/endpoints/summary",
    response_model=EndpointSummaryResponse,
    summary="Get endpoint summary by module/entity",
    description="Get hierarchical summary of configured endpoints for a project and ERP system"
)
def get_endpoint_summary(
    project_id: UUID = Query(..., description="Project ID"),
    erp_system_id: Optional[UUID] = Query(None, description="ERP system ID (defaults to first project ERP)"),
    wave_id: Optional[UUID] = Query(None, description="Filter to entities assigned to this wave"),
    db: Session = Depends(get_platform_db)
):
    """
    Returns endpoint counts grouped by module -> entity -> sub-entity.

    **Query Parameters:**
    - **project_id**: Required — project to summarise
    - **erp_system_id**: Optional — specific ERP system (defaults to project's first)
    - **wave_id**: Optional — only show entities assigned to this wave

    **Returns:**
    - Hierarchical summary with endpoint counts per module/entity
    """
    result = OracleFusionService.get_endpoint_summary(
        db=db,
        project_id=project_id,
        erp_system_id=erp_system_id,
        wave_id=wave_id,
    )
    return result


@router.get(
    "/endpoints/{endpoint_id}",
    response_model=OracleFusionEndpointResponse,
    summary="Get endpoint by ID",
    description="Retrieve Oracle Fusion endpoint configuration by ID"
)
def get_endpoint(
    endpoint_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Get endpoint configuration by ID.
    
    **Parameters:**
    - **endpoint_id**: UUID of the endpoint
    
    **Returns:**
    - Endpoint configuration
    """
    endpoint = OracleFusionService.get_endpoint_by_id(db, endpoint_id)
    
    if not endpoint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Endpoint with ID '{endpoint_id}' not found"
        )
    
    return endpoint


@router.get(
    "/endpoints/code/{endpoint_code}",
    response_model=OracleFusionEndpointResponse,
    summary="Get endpoint by code",
    description="Retrieve Oracle Fusion endpoint configuration by unique code"
)
def get_endpoint_by_code(
    endpoint_code: str,
    db: Session = Depends(get_platform_db)
):
    """
    Get endpoint configuration by code.
    
    **Parameters:**
    - **endpoint_code**: Unique endpoint code
    
    **Returns:**
    - Endpoint configuration
    """
    endpoint = OracleFusionService.get_endpoint_by_code(db, endpoint_code)
    
    if not endpoint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Endpoint with code '{endpoint_code}' not found"
        )
    
    return endpoint


@router.get(
    "/endpoints",
    response_model=List[OracleFusionEndpointResponse],
    summary="List endpoints",
    description="List all Oracle Fusion endpoint configurations with optional filters"
)
def list_endpoints(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    protocol: Optional[str] = Query(None, description="Filter by protocol (REST/SOAP)"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    entity_type_id: Optional[UUID] = Query(None, description="Filter by entity type"),
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    erp_system_id: Optional[UUID] = Query(None, description="Filter by ERP system"),
    erp_module_id: Optional[UUID] = Query(None, description="Filter by ERP module (domain)"),
    wave_id: Optional[UUID] = Query(None, description="Filter to entities assigned to this wave"),
    db: Session = Depends(get_platform_db)
):
    """
    List endpoint configurations with optional filters.

    **Query Parameters:**
    - **skip**: Pagination offset (default: 0)
    - **limit**: Maximum results (default: 100, max: 1000)
    - **protocol**: Filter by REST or SOAP
    - **is_active**: Filter by active status
    - **entity_type_id**: Filter by entity type
    - **project_id**: Filter by project
    - **erp_system_id**: Filter by ERP system
    - **erp_module_id**: Filter by ERP module (domain)
    - **wave_id**: Filter to entities assigned to this wave

    **Returns:**
    - List of endpoint configurations
    """
    endpoints = OracleFusionService.list_endpoints(
        db=db,
        skip=skip,
        limit=limit,
        protocol=protocol,
        is_active=is_active,
        entity_type_id=entity_type_id,
        project_id=project_id,
        erp_system_id=erp_system_id,
        erp_module_id=erp_module_id,
        wave_id=wave_id,
    )

    return endpoints


@router.put(
    "/endpoints/{endpoint_id}",
    response_model=OracleFusionEndpointResponse,
    summary="Update endpoint",
    description="Update Oracle Fusion endpoint configuration"
)
def update_endpoint(
    endpoint_id: UUID,
    endpoint_data: OracleFusionEndpointUpdate,
    db: Session = Depends(get_platform_db)
):
    """
    Update endpoint configuration.
    
    **Parameters:**
    - **endpoint_id**: UUID of the endpoint to update
    - **endpoint_data**: Fields to update (only provided fields will be updated)
    
    **Returns:**
    - Updated endpoint configuration
    """
    endpoint = OracleFusionService.update_endpoint(
        db=db,
        endpoint_id=endpoint_id,
        endpoint_data=endpoint_data
    )
    
    if not endpoint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Endpoint with ID '{endpoint_id}' not found"
        )
    
    return endpoint


@router.delete(
    "/endpoints/{endpoint_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete endpoint",
    description="Delete Oracle Fusion endpoint configuration"
)
def delete_endpoint(
    endpoint_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Delete endpoint configuration.
    
    **Parameters:**
    - **endpoint_id**: UUID of the endpoint to delete
    
    **Returns:**
    - 204 No Content on success
    """
    deleted = OracleFusionService.delete_endpoint(db, endpoint_id)
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Endpoint with ID '{endpoint_id}' not found"
        )
    
    return None


# ========================================
# Schema Extraction API
# ========================================

@router.post(
    "/schemas/extract",
    response_model=SchemaExtractionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Extract endpoint schema",
    description="Trigger asynchronous schema extraction from Oracle Fusion endpoint"
)
def extract_schema(
    extraction_request: SchemaExtractionRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Trigger schema extraction task.

    Credentials are resolved from the project's oracle_api_configs table.
    The frontend only needs to send endpoint_url, protocol, endpoint_code,
    and optionally project_id.

    **Parameters:**
    - **endpoint_url**: Oracle Fusion endpoint URL
    - **protocol**: REST or SOAP
    - **endpoint_code**: Unique code for this endpoint
    - **project_id**: (optional) Project ID to resolve credentials from config

    **Returns:**
    - Task ID and status for tracking

    **Note:** Use GET /schemas/{endpoint_code} to retrieve extracted schema
    """
    try:
        result = OracleFusionService.trigger_schema_extraction(
            db=db,
            extraction_request=extraction_request,
            user="system"
        )

        return SchemaExtractionResponse(
            schema_id=None,  # Will be populated when extraction completes
            endpoint_code=result['endpoint_code'],
            status="pending",
            message="Schema extraction task queued. Use GET /schemas/{endpoint_code} to retrieve results.",
            extraction_success=False,  # Not yet complete
            extraction_error=None,
            celery_task_id=result['task_id'],
            fields_count=None,
            required_fields_count=None,
            optional_fields_count=None
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to trigger schema extraction: {str(e)}"
        )


@router.get(
    "/schemas/{endpoint_code}",
    response_model=OracleFusionSchemaResponse,
    summary="Get latest schema",
    description="Get the latest extracted schema for an endpoint"
)
def get_latest_schema(
    endpoint_code: str,
    db: Session = Depends(get_platform_db)
):
    """
    Get latest schema for endpoint.
    
    **Parameters:**
    - **endpoint_code**: Unique endpoint code
    
    **Returns:**
    - Latest schema extraction results
    """
    schema = OracleFusionService.get_latest_schema(db, endpoint_code)
    
    if not schema:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No schema found for endpoint '{endpoint_code}'"
        )
    
    return schema


@router.get(
    "/schemas",
    response_model=List[OracleFusionSchemaResponse],
    summary="List schemas",
    description="List extracted schemas with optional endpoint filter"
)
def list_schemas(
    endpoint_code: Optional[str] = Query(None, description="Filter by endpoint code"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_platform_db)
):
    """
    List extracted schemas.
    
    **Query Parameters:**
    - **endpoint_code**: Filter by endpoint
    - **skip**: Pagination offset
    - **limit**: Maximum results
    
    **Returns:**
    - List of schema extractions
    """
    schemas = OracleFusionService.list_schemas(
        db=db,
        endpoint_code=endpoint_code,
        skip=skip,
        limit=limit
    )
    
    return schemas


# ========================================
# Response Capture Configuration API
# ========================================

@router.get(
    "/endpoints/{endpoint_id}/suggest-capture-config",
    response_model=ResponseCaptureSuggestResponse,
    summary="Suggest response capture config",
    description="Auto-suggest a response capture configuration from the endpoint's extracted schema"
)
def suggest_capture_config(
    endpoint_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Auto-suggest response capture configuration for an endpoint.

    Analyzes the endpoint's extracted schema to identify:
    - Fields Oracle generates in POST responses (IDs, numbers, dates)
    - Fields available only via GET for enrichment
    - A suggested reference table structure

    **Parameters:**
    - **endpoint_id**: UUID of the endpoint

    **Returns:**
    - Suggested capture config with POST capture fields and GET enrichment options
    """
    try:
        result = OracleFusionService.suggest_capture_config(
            db=db,
            endpoint_id=endpoint_id,
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to suggest capture config: {str(e)}"
        )


# ========================================
# Data Fetch API (Preview Oracle Records)
# ========================================

@router.post(
    "/data/fetch",
    response_model=OracleDataFetchResponse,
    summary="Fetch data from Oracle endpoint",
    description="Fetch records from an Oracle Fusion REST endpoint for preview"
)
def fetch_oracle_data(
    fetch_request: OracleDataFetchRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Fetch data from Oracle Fusion REST endpoint.

    Resolves credentials from stored config, proxies GET request to Oracle,
    and returns the records. Use `only_count=true` to get just the total count.

    **Parameters:**
    - **endpoint_url**: Oracle REST endpoint URL
    - **endpoint_code**: Endpoint code
    - **project_id**: Project ID for credential resolution
    - **oracle_environment**: Environment (DEV1, DEV2, etc.)
    - **limit**: Max records to fetch (default 100)
    - **offset**: Pagination offset (default 0)
    - **only_count**: Only fetch count, no records

    **Returns:**
    - Records from Oracle with total count and pagination info
    """
    try:
        result = OracleFusionService.fetch_oracle_data(
            db=db,
            fetch_request=fetch_request,
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Data fetch failed: {str(e)}"
        )


# ========================================
# Promote to Reference Table
# ========================================

@router.post(
    "/data/promote-reference",
    response_model=PromoteToReferenceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Promote fetched data to reference table",
    description="Save fetched Oracle data as a permanent reference table in Client Data DB"
)
def promote_to_reference_table(
    promote_request: PromoteToReferenceRequest,
    db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    """
    Promote fetched Oracle data to a reference table.

    Creates a new table in Client Data DB with the provided data,
    registers it in reference_table_definitions for future use.
    """
    try:
        result = OracleFusionService.promote_data_to_reference_table(
            db=db,
            clientdata_db=clientdata_db,
            promote_request=promote_request,
        )

        if not result['success']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get('error_message', 'Failed to promote data')
            )

        return PromoteToReferenceResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Promote failed: {str(e)}"
        )


# ========================================
# Load Orchestration API
# ========================================

@router.post(
    "/loads/execute",
    response_model=BulkLoadResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Execute bulk load",
    description="Trigger asynchronous bulk data load to Oracle Fusion"
)
def execute_bulk_load(
    load_request: BulkLoadRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Trigger bulk data load task.
    
    This endpoint queues an asynchronous task to load data from ClientData DB
    to Oracle Fusion using the configured endpoint.
    
    **Parameters:**
    - **endpoint_code**: Endpoint to use for loading
    - **execution_mode**: serial or parallel
    - **thread_count**: Number of parallel threads (if parallel)
    - **dataset_version_id**: Optional dataset version
    - **project_id**: Optional project association
    - **batch_id**: Optional batch association
    
    **Returns:**
    - Execution ID and task ID for tracking
    
    **Note:** Use GET /loads/{execution_id} to monitor progress
    """
    try:
        result = OracleFusionService.trigger_bulk_load(
            db=db,
            load_request=load_request,
            user="system"
        )
        
        return BulkLoadResponse(
            execution_id=UUID(result['execution_id']),
            status=result['status'],
            message=result['message'],
            celery_task_id=result['task_id'],
            total_records=None,  # Will be populated as task progresses
            estimated_duration_minutes=None
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to trigger load: {str(e)}"
        )


@router.get(
    "/loads/{execution_id}",
    response_model=OracleFusionLoadExecutionResponse,
    summary="Get load execution",
    description="Get load execution status and statistics"
)
def get_load_execution(
    execution_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Get load execution details.
    
    **Parameters:**
    - **execution_id**: UUID of the load execution
    
    **Returns:**
    - Execution status, progress, and statistics
    """
    execution = OracleFusionService.get_load_execution(db, execution_id)
    
    if not execution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Load execution with ID '{execution_id}' not found"
        )
    
    return execution


@router.get(
    "/loads",
    response_model=List[OracleFusionLoadExecutionResponse],
    summary="List load executions",
    description="List load executions with optional filters"
)
def list_load_executions(
    endpoint_id: Optional[UUID] = Query(None, description="Filter by endpoint"),
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    status: Optional[str] = Query(None, description="Filter by status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_platform_db)
):
    """
    List load executions with filters.
    
    **Query Parameters:**
    - **endpoint_id**: Filter by endpoint
    - **project_id**: Filter by project
    - **status**: Filter by execution status
    - **skip**: Pagination offset
    - **limit**: Maximum results
    
    **Returns:**
    - List of load executions
    """
    executions = OracleFusionService.list_load_executions(
        db=db,
        endpoint_id=endpoint_id,
        project_id=project_id,
        status=status,
        skip=skip,
        limit=limit
    )
    
    return executions


@router.get(
    "/loads/{execution_id}/details",
    response_model=List[dict],  # Using dict for now, create proper schema if needed
    summary="Get load details",
    description="Get record-level details for a load execution"
)
def get_load_details(
    execution_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_platform_db)
):
    """
    Get record-level load details.
    
    **Parameters:**
    - **execution_id**: UUID of the load execution
    - **skip**: Pagination offset
    - **limit**: Maximum results
    
    **Returns:**
    - List of individual record load results
    """
    # Verify execution exists
    execution = OracleFusionService.get_load_execution(db, execution_id)
    if not execution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Load execution with ID '{execution_id}' not found"
        )
    
    details = OracleFusionService.get_load_details(
        db=db,
        execution_id=execution_id,
        skip=skip,
        limit=limit
    )
    
    # Convert to dict for response (create proper schema if needed)
    return [
        {
            'id': str(detail.id),
            'source_record_id': detail.source_record_id,
            'load_status': detail.load_status,
            'error_message': detail.error_message,
            'retry_count': detail.retry_count,
            'created_at': detail.created_at.isoformat() if detail.created_at else None
        }
        for detail in details
    ]


# ========================================
# Validation API
# ========================================

@router.post(
    "/validate/endpoint/{endpoint_id}",
    response_model=dict,  # Validation result schema
    summary="Validate endpoint configuration",
    description="Validate endpoint configuration for completeness and correctness"
)
def validate_endpoint_config(
    endpoint_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Validate endpoint configuration.
    
    Checks:
    - Required fields for protocol (REST/SOAP)
    - Field mappings present
    - ClientData table configured
    
    **Parameters:**
    - **endpoint_id**: UUID of endpoint to validate
    
    **Returns:**
    - Validation results with any issues found
    """
    try:
        result = OracleFusionService.validate_endpoint_configuration(db, endpoint_id)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Validation failed: {str(e)}"
        )


@router.post(
    "/validate/test/{endpoint_id}",
    response_model=dict,  # Test result schema
    status_code=status.HTTP_202_ACCEPTED,
    summary="Test endpoint connectivity",
    description="Test connectivity to Oracle Fusion endpoint with sample payload"
)
def test_endpoint(
    endpoint_id: UUID,
    test_payload: dict,
    db: Session = Depends(get_platform_db)
):
    """
    Test endpoint connectivity.
    
    Sends a test payload to verify:
    - Endpoint is reachable
    - Authentication works
    - Payload structure is valid
    
    **Parameters:**
    - **endpoint_id**: UUID of endpoint to test
    - **test_payload**: Sample payload for testing
    
    **Returns:**
    - Task ID for async test execution
    """
    try:
        result = OracleFusionService.trigger_endpoint_test(
            db=db,
            endpoint_id=endpoint_id,
            test_payload=test_payload,
            user="system"
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Test failed: {str(e)}"
        )


@router.get(
    "/validate/issues",
    response_model=List[OracleFusionValidationIssueResponse],
    summary="List validation issues",
    description="List validation issues with optional filters"
)
def list_validation_issues(
    endpoint_id: Optional[UUID] = Query(None, description="Filter by endpoint"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    status: Optional[str] = Query(None, description="Filter by issue status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_platform_db)
):
    """
    List validation issues.
    
    **Query Parameters:**
    - **endpoint_id**: Filter by endpoint
    - **severity**: Filter by severity (ERROR, WARNING, INFO)
    - **status**: Filter by issue status (open, resolved)
    - **skip**: Pagination offset
    - **limit**: Maximum results
    
    **Returns:**
    - List of validation issues
    """
    issues = OracleFusionService.list_validation_issues(
        db=db,
        endpoint_id=endpoint_id,
        severity=severity,
        status=status,
        skip=skip,
        limit=limit
    )
    
    return issues


# ========================================
# Reference Data API
# ========================================

@router.get(
    "/reference-data/{endpoint_code}/{source_record_id}",
    response_model=OracleFusionReferenceDataResponse,
    summary="Get reference data",
    description="Get Oracle IDs for a source record"
)
def get_reference_data(
    endpoint_code: str,
    source_record_id: str,
    db: Session = Depends(get_platform_db)
):
    """
    Get Oracle reference data for a source record.
    
    **Parameters:**
    - **endpoint_code**: Endpoint code
    - **source_record_id**: Source system record ID
    
    **Returns:**
    - Oracle IDs (Party ID, Supplier ID, etc.)
    """
    refdata = OracleFusionService.get_reference_data(
        db=db,
        endpoint_code=endpoint_code,
        source_record_id=source_record_id
    )
    
    if not refdata:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No reference data found for {endpoint_code}/{source_record_id}"
        )
    
    return refdata


@router.get(
    "/reference-data",
    response_model=List[OracleFusionReferenceDataResponse],
    summary="List reference data",
    description="List Oracle reference data with filters"
)
def list_reference_data(
    endpoint_code: Optional[str] = Query(None, description="Filter by endpoint"),
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_platform_db)
):
    """
    List reference data.
    
    **Query Parameters:**
    - **endpoint_code**: Filter by endpoint
    - **entity_type**: Filter by entity type
    - **project_id**: Filter by project
    - **skip**: Pagination offset
    - **limit**: Maximum results
    
    **Returns:**
    - List of reference data entries
    """
    refdata_list = OracleFusionService.list_reference_data(
        db=db,
        endpoint_code=endpoint_code,
        entity_type=entity_type,
        project_id=project_id,
        skip=skip,
        limit=limit
    )
    
    return refdata_list


# ========================================
# Health Check
# ========================================

@router.get(
    "/health",
    tags=["Health"],
    summary="Health check",
    description="Check Oracle Fusion Loader API health"
)
def health_check():
    """
    Health check endpoint.
    
    **Returns:**
    - Service status
    """
    return {
        'status': 'healthy',
        'service': 'Oracle Fusion Loader API',
        'version': '1.0.0'
    }
