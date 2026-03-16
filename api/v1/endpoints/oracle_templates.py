"""
Oracle Template API Endpoints
Manages Oracle payload templates for data transformation
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status, Body
from sqlalchemy.orm import Session

from api.dependencies import get_platform_db
from services.oracle_template_service import OracleTemplateService
from schemas.oracle_template_schemas import (
    OraclePayloadTemplateCreate,
    OraclePayloadTemplateUpdate,
    OraclePayloadTemplateResponse,
    OraclePayloadTemplateList,
    ValidateTemplateRequest,
    ValidateTemplateResponse,
    PreviewTemplateRequest,
    PreviewTemplateResponse
)

router = APIRouter(prefix="/oracle-templates", tags=["Oracle Templates"])


# ============================================================================
# CRUD Endpoints
# ============================================================================

@router.post(
    "",
    response_model=OraclePayloadTemplateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Oracle Template",
    description="Create a new Oracle payload template for data transformation"
)
def create_oracle_template(
    template: OraclePayloadTemplateCreate,
    db: Session = Depends(get_platform_db)
):
    """
    Create a new Oracle payload template.
    
    A template defines how to transform CSV data into Oracle-ready JSON payloads.
    
    **Key Components:**
    - **payload_template**: JSON structure with ${variable} placeholders
    - **field_mappings**: Maps CSV columns to Oracle JSON paths
    - **required_fields**: List of mandatory CSV columns
    - **optional_fields**: List of optional CSV columns
    - **default_values**: Default values for missing fields
    - **validation_rules**: Oracle-specific validation rules
    
    **Example:**
    ```json
    {
      "template_name": "Supplier with Sites",
      "payload_template": {
        "Supplier": "${supplier_name}",
        "TaxpayerId": "${tax_id}",
        "SupplierSites": [{
          "SupplierSiteName": "${site_name}",
          "SupplierAddress": {
            "City": "${city}"
          }
        }]
      },
      "field_mappings": {
        "supplier_name": "Supplier",
        "tax_id": "TaxpayerId",
        "site_name": "SupplierSites[0].SupplierSiteName",
        "city": "SupplierSites[0].SupplierAddress.City"
      }
    }
    ```
    """
    return OracleTemplateService.create_template(db, template, user_id="admin")


@router.get(
    "",
    response_model=OraclePayloadTemplateList,
    summary="List Oracle Templates",
    description="List all Oracle payload templates with filtering"
)
def list_oracle_templates(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    oracle_cloud_version: Optional[str] = Query(None, description="Filter by Oracle Cloud version"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    search: Optional[str] = Query(None, description="Search in template name or description"),
    db: Session = Depends(get_platform_db)
):
    """
    List Oracle payload templates with optional filtering.
    
    **Filters:**
    - **entity_type**: Filter by entity (SUPPLIER, CUSTOMER, etc.)
    - **oracle_cloud_version**: Filter by Oracle version (23B, 24A, etc.)
    - **is_active**: Filter by active status
    - **search**: Search in template name or description
    """
    templates, total = OracleTemplateService.list_templates(
        db=db,
        skip=skip,
        limit=limit,
        entity_type=entity_type,
        oracle_cloud_version=oracle_cloud_version,
        is_active=is_active,
        search=search
    )
    
    return OraclePayloadTemplateList(
        templates=templates,
        total=total,
        skip=skip,
        limit=limit
    )


@router.get(
    "/{template_id}",
    response_model=OraclePayloadTemplateResponse,
    summary="Get Oracle Template",
    description="Get a specific Oracle payload template by ID"
)
def get_oracle_template(
    template_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Get a specific Oracle payload template.
    
    Returns complete template details including:
    - Payload structure
    - Field mappings
    - Validation rules
    - Default values
    - API version compatibility
    """
    return OracleTemplateService.get_template_or_404(db, template_id)


@router.put(
    "/{template_id}",
    response_model=OraclePayloadTemplateResponse,
    summary="Update Oracle Template",
    description="Update an existing Oracle payload template"
)
def update_oracle_template(
    template_id: UUID,
    template_update: OraclePayloadTemplateUpdate,
    db: Session = Depends(get_platform_db)
):
    """
    Update an Oracle payload template.
    
    Only provided fields will be updated. Omitted fields remain unchanged.
    
    **Note:** If updating payload_template or field_mappings, the template
    structure will be revalidated automatically.
    """
    return OracleTemplateService.update_template(
        db=db,
        template_id=template_id,
        template_update=template_update,
        user_id="admin"
    )


@router.delete(
    "/{template_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Oracle Template",
    description="Delete an Oracle payload template"
)
def delete_oracle_template(
    template_id: UUID,
    db: Session = Depends(get_platform_db)
):
    """
    Delete an Oracle payload template.
    
    **Warning:** This cannot be undone. Templates used in load jobs
    will lose their reference.
    """
    OracleTemplateService.delete_template(db, template_id)
    return None


# ============================================================================
# Validation & Preview Endpoints
# ============================================================================

@router.post(
    "/{template_id}/validate",
    response_model=ValidateTemplateResponse,
    summary="Validate Template",
    description="Validate template against sample data"
)
def validate_oracle_template(
    template_id: UUID,
    request: ValidateTemplateRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Validate an Oracle payload template against sample data.
    
    This endpoint checks:
    - All required fields are present in sample data
    - Field values match expected data types
    - Field lengths don't exceed Oracle limits
    - Values are in valid value sets
    - Template can successfully generate a payload
    
    **Use Cases:**
    - Test template before using in production
    - Validate CSV data structure
    - Debug field mapping issues
    
    **Parameters:**
    - **sample_data**: Sample CSV row data (dict of column:value)
    - **validate_oracle_rules**: Apply Oracle field validation rules
    
    **Returns:**
    - Validation success/failure
    - List of validation errors
    - List of warnings
    - Missing required fields
    - Generated payload (if validation passed)
    """
    return OracleTemplateService.validate_template(
        db=db,
        template_id=template_id,
        sample_data=request.sample_data,
        validate_oracle_rules=request.validate_oracle_rules
    )


@router.post(
    "/{template_id}/preview",
    response_model=PreviewTemplateResponse,
    summary="Preview Template Transformation",
    description="Preview how template transforms sample data to Oracle payloads"
)
def preview_oracle_template(
    template_id: UUID,
    request: PreviewTemplateRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Preview Oracle payload generation with sample data.
    
    This endpoint:
    1. Takes multiple sample CSV rows
    2. Transforms each row using the template
    3. Returns generated Oracle JSON payloads
    4. Includes validation summary (if requested)
    
    **Use Cases:**
    - Test template transformation logic
    - Verify field mappings
    - Preview payload structure before bulk generation
    - Debug data transformation issues
    
    **Parameters:**
    - **sample_data**: List of sample CSV rows (max 10 rows)
    - **include_validation**: Include validation summary in response
    
    **Returns:**
    - Total records processed
    - Generated Oracle JSON payloads
    - Validation summary (if requested)
    - Transformation errors (if any)
    - Warnings
    
    **Limits:**
    - Maximum 10 sample rows per request
    - For larger previews, use the payload generation endpoint
    """
    return OracleTemplateService.preview_template(
        db=db,
        template_id=template_id,
        sample_data=request.sample_data,
        include_validation=request.include_validation
    )


# ============================================================================
# Query Endpoints
# ============================================================================

@router.get(
    "/entity/{entity_type}",
    response_model=List[OraclePayloadTemplateResponse],
    summary="Get Templates by Entity Type",
    description="Get all active Oracle templates for a specific entity type"
)
def get_templates_by_entity(
    entity_type: str,
    oracle_cloud_version: Optional[str] = Query(None, description="Filter by Oracle Cloud version"),
    db: Session = Depends(get_platform_db)
):
    """
    Get all active Oracle payload templates for a specific entity type.
    
    **Use Cases:**
    - Find all Supplier templates
    - Select template for data transformation
    - Compare templates between Oracle versions
    
    **Parameters:**
    - **entity_type**: Entity type (SUPPLIER, CUSTOMER, ITEM, etc.)
    - **oracle_cloud_version**: Optional version filter (23B, 24A, etc.)
    
    **Returns:** List of active templates matching criteria
    """
    return OracleTemplateService.get_templates_by_entity(
        db=db,
        entity_type=entity_type,
        oracle_cloud_version=oracle_cloud_version
    )
