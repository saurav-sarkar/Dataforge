"""
API Endpoints for Table Registry and Generation

This module provides REST API endpoints for:
- Load table generation from Oracle API schemas (Phase 1)
- Reference data extraction from Oracle Fusion (Phase 1)
- Source table generation from uploaded files (Phase 2)
- Source table data management (Phase 2)
- Table registry queries

Location: api/v1/endpoints/table_registry.py
"""
import json as _json

from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from fastapi.responses import StreamingResponse
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import text

from src.core.database import get_db
from api.dependencies import get_client_data_session, get_current_user_id
from api.dependencies.auth import get_current_user
from src.models.user_models import User
from src.models.table_registry_clientdata_models import SourceTableDefinition
from src.models.transformation_table_model import TransformationTableDefinition

from schemas.table_registry_schemas import (
    # Load Table schemas
    LoadTableDefinitionCreate,
    LoadTableDefinitionUpdate,
    LoadTableDefinitionResponse,
    GenerateLoadTableRequest,
    GenerateLoadTableResponse,
    
    # Reference Table schemas
    ReferenceTableDefinitionCreate,
    ReferenceTableDefinitionUpdate,
    ReferenceTableDefinitionResponse,
    ExtractReferenceDataRequest,
    ExtractReferenceDataResponse,
    
    # Source Table schemas (Phase 1)
    SourceTableDefinitionCreate,
    SourceTableDefinitionUpdate,
    SourceTableDefinitionResponse,
    
    # Mapping schemas
    SourceToLoadMappingCreate,
    SourceToLoadMappingUpdate,
    SourceToLoadMappingResponse,
    MappingSubmitForReview,
    MappingApproval,
    MappingValidationResult,

    # Phase 4 Mapping CRUD schemas
    CreateMappingRequest,
    FieldMappingBulkItem,
    FieldMappingBulkSaveRequest,
    
    # Phase 2 Source Table Generation schemas
    GenerateSourceTableRequest,
    GenerateSourceTableResponse,
    PreviewSourceTableRequest,
    PreviewSourceTableResponse,
    ExtractSchemaRequest,
    ExtractSchemaResponse,
    ReloadSourceTableResponse,
    DropSourceTableResponse,
    QuerySourceTableResponse,
    
    # Common
    TableGenerationStatus,
    ExtractionStatus
)
from services.load_table_generation_service import LoadTableGenerationService
from services.reference_data_extraction_service import ReferenceDataExtractionService
from src.core.logging import get_logger

# Phase 2 imports (optional - will work without them if services not yet deployed)
try:
    from services.source_table_generation_service import SourceTableGenerationService
    from services.source_schema_extractor import SourceSchemaExtractor
    PHASE2_AVAILABLE = True
except ImportError:
    PHASE2_AVAILABLE = False

logger = get_logger(__name__)

router = APIRouter(tags=["Table Registry"])


# =============================================================================
# LOAD TABLE ENDPOINTS (Phase 1)
# =============================================================================

@router.post(
    "/load-tables/generate",
    response_model=GenerateLoadTableResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate load table from endpoint schema",
    description="Creates a new load table in clientdata database based on the extracted Oracle API schema"
)
def generate_load_table(
    request: GenerateLoadTableRequest,
    platform_db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user)
):
    """Generate a load table for an Oracle Fusion endpoint"""
    try:
        service = LoadTableGenerationService(platform_db, clientdata_db)
        
        result = service.generate_load_table_from_endpoint(
            endpoint_id=request.endpoint_id,
            project_id=request.project_id,
            table_name_override=request.table_name_override,
            include_standard_columns=request.include_standard_columns,
            created_by=current_user.username if current_user else None
        )
        
        if not result.get('success'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get('error_message', 'Failed to generate load table')
            )
        
        return GenerateLoadTableResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating load table: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.post(
    "/load-tables/{endpoint_id}/preview",
    summary="Preview load table DDL",
    description="Preview the DDL that would be generated without creating the table"
)
def preview_load_table_ddl(
    endpoint_id: UUID,
    table_name_override: Optional[str] = Query(None, description="Custom table name"),
    include_standard_columns: bool = Query(True, description="Include standard tracking columns"),
    platform_db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session)
) -> Dict[str, Any]:
    """Preview DDL without creating the table"""
    try:
        service = LoadTableGenerationService(platform_db, clientdata_db)
        
        result = service.preview_load_table_ddl(
            endpoint_id=endpoint_id,
            table_name_override=table_name_override,
            include_standard_columns=include_standard_columns
        )
        
        if not result.get('success'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get('error_message')
            )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error previewing load table DDL: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.get(
    "/load-tables",
    response_model=List[LoadTableDefinitionResponse],
    summary="List load table definitions",
    description="List all load table definitions with optional filters"
)
def list_load_tables(
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    endpoint_id: Optional[UUID] = Query(None, description="Filter by endpoint"),
    is_active: bool = Query(True, description="Filter by active status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    clientdata_db: Session = Depends(get_client_data_session)
) -> List[LoadTableDefinitionResponse]:
    """List load table definitions"""
    try:
        query = text("""
            SELECT * FROM load_table_definitions
            WHERE (:project_id IS NULL OR project_id = :project_id)
              AND (:endpoint_id IS NULL OR endpoint_id = :endpoint_id)
              AND is_active = :is_active
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :skip
        """)

        result = clientdata_db.execute(
            query,
            {
                'project_id': str(project_id) if project_id else None,
                'endpoint_id': str(endpoint_id) if endpoint_id else None,
                'is_active': is_active,
                'limit': limit,
                'skip': skip
            }
        )
        
        rows = result.mappings().all()
        return [LoadTableDefinitionResponse(**dict(row)) for row in rows]
        
    except Exception as e:
        logger.error(f"Error listing load tables: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.get(
    "/load-tables/{load_table_id}",
    response_model=LoadTableDefinitionResponse,
    summary="Get load table definition",
    description="Get a specific load table definition by ID"
)
def get_load_table(
    load_table_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session)
) -> LoadTableDefinitionResponse:
    """Get a specific load table definition"""
    try:
        query = text("SELECT * FROM load_table_definitions WHERE id = :id")
        result = clientdata_db.execute(query, {'id': str(load_table_id)})
        row = result.mappings().first()
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Load table {load_table_id} not found"
            )
        
        return LoadTableDefinitionResponse(**dict(row))
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting load table: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.get(
    "/load-tables/{load_table_id}/data",
    summary="Query load table data",
    description="Query data from a load table with pagination and status filtering"
)
def query_load_table_data(
    load_table_id: UUID,
    load_status: Optional[str] = Query(None, description="Filter: pending, success, failed"),
    columns: Optional[str] = Query(None, description="Comma-separated column names"),
    order_by: Optional[str] = Query("_src_id", description="Column to order by"),
    limit: int = Query(100, ge=1, le=500, description="Row limit"),
    offset: int = Query(0, ge=0, description="Row offset"),
    clientdata_db: Session = Depends(get_client_data_session)
) -> Dict[str, Any]:
    """Query data from a load table with status filtering and pagination"""
    try:
        # Get load table definition
        def_query = text("""
            SELECT table_name, column_definitions
            FROM load_table_definitions
            WHERE id = :id AND is_active = true
        """)
        result = clientdata_db.execute(def_query, {'id': str(load_table_id)})
        table_def = result.mappings().first()

        if not table_def:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Load table {load_table_id} not found"
            )

        table_name = table_def['table_name']

        # Parse columns
        if columns:
            col_list = [c.strip() for c in columns.split(',')]
            col_select = ', '.join([f'"{c}"' for c in col_list])
        else:
            col_select = '*'

        # Build WHERE clause
        where_parts = []
        params: Dict[str, Any] = {'limit': limit, 'offset': offset}

        if load_status and load_status != 'all':
            where_parts.append('"_load_status" = :load_status')
            params['load_status'] = load_status

        where_clause = f"WHERE {' AND '.join(where_parts)}" if where_parts else ""

        # Count total rows (with filters)
        count_query = text(f'SELECT COUNT(*) as cnt FROM "{table_name}" {where_clause}')
        total_rows = clientdata_db.execute(count_query, params).scalar() or 0

        # Count by status
        status_count_query = text(f"""
            SELECT
                COUNT(*) FILTER (WHERE "_load_status" = 'pending') as pending,
                COUNT(*) FILTER (WHERE "_load_status" = 'success') as success,
                COUNT(*) FILTER (WHERE "_load_status" = 'failed') as failed,
                COUNT(*) as total
            FROM "{table_name}"
        """)
        status_row = clientdata_db.execute(status_count_query).mappings().first()
        status_counts = {
            'pending': status_row['pending'] if status_row else 0,
            'success': status_row['success'] if status_row else 0,
            'failed': status_row['failed'] if status_row else 0,
        }

        # Query data
        data_query = text(f"""
            SELECT {col_select}
            FROM "{table_name}"
            {where_clause}
            ORDER BY "{order_by}" ASC
            LIMIT :limit OFFSET :offset
        """)
        data_result = clientdata_db.execute(data_query, params)
        rows = [dict(row) for row in data_result.mappings().all()]

        # Serialize non-JSON-safe types
        for row in rows:
            for key, value in row.items():
                if hasattr(value, 'isoformat'):
                    row[key] = value.isoformat()
                elif hasattr(value, 'hex'):
                    row[key] = str(value)

        # Get column list from first row or column_definitions
        col_names = list(rows[0].keys()) if rows else []
        if not col_names and table_def['column_definitions']:
            col_defs = table_def['column_definitions']
            if isinstance(col_defs, str):
                col_defs = _json.loads(col_defs)
            if isinstance(col_defs, list):
                col_names = [c.get('name', '') for c in col_defs]

        return {
            'table_name': table_name,
            'rows': rows,
            'total_rows': total_rows,
            'columns': col_names,
            'status_counts': status_counts,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error querying load table data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


# =============================================================================
# REFERENCE DATA ENDPOINTS (Phase 1)
# =============================================================================

@router.get(
    "/reference-data/extractable-objects",
    summary="List extractable reference objects",
    description="List all Oracle Fusion objects that can be extracted as reference data"
)
def list_extractable_objects() -> List[Dict[str, Any]]:
    """List available objects for reference data extraction"""
    # Common Oracle Fusion reference objects
    return [
        {
            "object_name": "HZ_PARTIES",
            "description": "Trading Partners (Customers, Suppliers, etc.)",
            "common_fields": ["PartyId", "PartyNumber", "PartyName", "PartyType", "Status"],
            "api_endpoint": "/fscmRestApi/resources/latest/tradingCommunityParties"
        },
        {
            "object_name": "HZ_PARTY_SITES",
            "description": "Party Site Addresses",
            "common_fields": ["PartySiteId", "PartySiteNumber", "LocationId", "Status"],
            "api_endpoint": "/fscmRestApi/resources/latest/tradingCommunityPartySites"
        },
        {
            "object_name": "HZ_CUST_ACCOUNTS",
            "description": "Customer Accounts",
            "common_fields": ["CustomerAccountId", "AccountNumber", "PartyId", "AccountName", "Status"],
            "api_endpoint": "/fscmRestApi/resources/latest/customerAccounts"
        },
        {
            "object_name": "AP_SUPPLIERS",
            "description": "Suppliers",
            "common_fields": ["SupplierId", "Supplier", "SupplierNumber", "Status"],
            "api_endpoint": "/fscmRestApi/resources/latest/suppliers"
        },
        {
            "object_name": "AP_SUPPLIER_SITES",
            "description": "Supplier Sites",
            "common_fields": ["SupplierSiteId", "SupplierSite", "SupplierId", "Status"],
            "api_endpoint": "/fscmRestApi/resources/latest/supplierSites"
        },
        {
            "object_name": "FND_TERRITORIES",
            "description": "Country/Territory Reference",
            "common_fields": ["TerritoryCode", "TerritoryShortName", "Description"],
            "api_endpoint": "/fscmRestApi/resources/latest/territories"
        },
        {
            "object_name": "FND_LOOKUP_VALUES",
            "description": "Lookup Values",
            "common_fields": ["LookupType", "LookupCode", "Meaning", "Description", "EnabledFlag"],
            "api_endpoint": "/fscmRestApi/resources/latest/lookups"
        },
        {
            "object_name": "AP_TERMS",
            "description": "Payment Terms",
            "common_fields": ["TermId", "Name", "Description", "StartDateActive", "EndDateActive"],
            "api_endpoint": "/fscmRestApi/resources/latest/paymentTerms"
        }
    ]


@router.post(
    "/reference-data/extract",
    response_model=ExtractReferenceDataResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Extract reference data",
    description="Extract reference data from Oracle Fusion and create a reference table"
)
def extract_reference_data(
    request: ExtractReferenceDataRequest,
    platform_db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user)
) -> ExtractReferenceDataResponse:
    """Extract reference data from Oracle Fusion"""
    try:
        service = ReferenceDataExtractionService(platform_db, clientdata_db)
        
        result = service.extract_reference_data(
            oracle_api_config_id=request.config_id,
            oracle_object_name=request.object_name,
            project_id=getattr(request, 'project_id', None),
            extraction_filters=getattr(request, 'extraction_filters', None),
            extraction_fields=getattr(request, 'extraction_fields', None),
            table_name_override=request.table_name_override,
            created_by=current_user.username if current_user else None
        )
        
        if not result.get('success'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get('error_message', 'Failed to extract reference data')
            )
        
        return ExtractReferenceDataResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error extracting reference data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.get(
    "/reference-data/tables",
    response_model=List[ReferenceTableDefinitionResponse],
    summary="List reference table definitions",
    description="List all reference table definitions with optional filters"
)
def list_reference_tables(
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    object_name: Optional[str] = Query(None, description="Filter by Oracle object name"),
    reference_type: Optional[str] = Query(None, description="Filter by type (oracle_data, oracle_response, response_capture, dfminer_query)"),
    is_active: bool = Query(True, description="Filter by active status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    clientdata_db: Session = Depends(get_client_data_session)
) -> List[ReferenceTableDefinitionResponse]:
    """List reference table definitions"""
    try:
        query = text("""
            SELECT *
            FROM reference_table_definitions
            WHERE (:project_id IS NULL OR project_id = :project_id)
              AND (:object_name IS NULL OR source_object_name = :object_name)
              AND (:reference_type IS NULL OR reference_type = :reference_type)
              AND is_active = :is_active
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :skip
        """)

        result = clientdata_db.execute(
            query,
            {
                'project_id': str(project_id) if project_id else None,
                'object_name': object_name,
                'reference_type': reference_type,
                'is_active': is_active,
                'limit': limit,
                'skip': skip
            }
        )
        
        rows = result.mappings().all()
        return [ReferenceTableDefinitionResponse(**dict(row)) for row in rows]
        
    except Exception as e:
        logger.error(f"Error listing reference tables: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.get(
    "/reference-data/tables/{reference_table_id}",
    response_model=ReferenceTableDefinitionResponse,
    summary="Get reference table definition",
    description="Get a specific reference table definition by ID"
)
def get_reference_table(
    reference_table_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session)
) -> ReferenceTableDefinitionResponse:
    """Get a specific reference table definition"""
    try:
        query = text("SELECT * FROM reference_table_definitions WHERE id = :id")
        result = clientdata_db.execute(query, {'id': str(reference_table_id)})
        row = result.mappings().first()
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Reference table {reference_table_id} not found"
            )
        
        return ReferenceTableDefinitionResponse(**dict(row))
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting reference table: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.post(
    "/reference-data/tables/{reference_table_id}/refresh",
    response_model=ExtractReferenceDataResponse,
    summary="Refresh reference table",
    description="Re-extract reference data from Oracle and update the table"
)
def refresh_reference_table(
    reference_table_id: UUID,
    platform_db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user)
) -> ExtractReferenceDataResponse:
    """Refresh reference table with fresh data from Oracle"""
    try:
        service = ReferenceDataExtractionService(platform_db, clientdata_db)
        
        result = service.refresh_reference_table(
            reference_table_id=reference_table_id,
            created_by=current_user.username if current_user else None
        )
        
        if not result.get('success'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get('error_message', 'Failed to refresh reference table')
            )
        
        return ExtractReferenceDataResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error refreshing reference table: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


# =============================================================================
# REFERENCE TABLE DATA QUERY
# =============================================================================

@router.get(
    "/reference-data/tables/{reference_table_id}/data",
    response_model=QuerySourceTableResponse,
    summary="Query reference table data",
    description="Query data from a reference table with pagination"
)
def query_reference_table_data(
    reference_table_id: UUID,
    columns: Optional[str] = Query(None, description="Comma-separated column names"),
    search: Optional[str] = Query(None, description="Search across all text columns"),
    order_by: Optional[str] = Query(None, description="Column to order by"),
    order_desc: bool = Query(False, description="Order descending"),
    limit: int = Query(100, ge=1, le=10000, description="Row limit"),
    offset: int = Query(0, ge=0, description="Row offset"),
    clientdata_db: Session = Depends(get_client_data_session)
) -> QuerySourceTableResponse:
    """Query data from a reference table"""
    try:
        # Get reference table definition
        def_query = text("""
            SELECT table_name, column_definitions, row_count
            FROM reference_table_definitions
            WHERE id = :id AND is_active = true
        """)
        result = clientdata_db.execute(def_query, {'id': str(reference_table_id)})
        table_def = result.mappings().first()

        if not table_def:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Reference table {reference_table_id} not found"
            )

        table_name = table_def['table_name']
        total_rows = table_def['row_count'] or 0

        # Parse columns
        if columns:
            col_list = [c.strip() for c in columns.split(',')]
            col_select = ', '.join([f'"{c}"' for c in col_list])
        else:
            col_select = '*'

        # Build ORDER BY
        order_clause = ""
        if order_by:
            order_direction = "DESC" if order_desc else "ASC"
            order_clause = f'ORDER BY "{order_by}" {order_direction}'

        # Build query
        data_query = text(f"""
            SELECT {col_select}
            FROM "{table_name}"
            {order_clause}
            LIMIT :limit OFFSET :offset
        """)

        data_result = clientdata_db.execute(data_query, {
            'limit': limit,
            'offset': offset
        })

        rows = [dict(row) for row in data_result.mappings().all()]

        # Convert UUID and datetime for JSON serialization
        for row in rows:
            for key, value in row.items():
                if hasattr(value, 'isoformat'):
                    row[key] = value.isoformat()
                elif hasattr(value, 'hex'):
                    row[key] = str(value)

        return QuerySourceTableResponse(
            success=True,
            table_name=table_name,
            rows=rows,
            row_count=len(rows),
            total_rows=total_rows,
            columns=list(rows[0].keys()) if rows else []
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error querying reference table data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


# =============================================================================
# SOURCE TABLE ENDPOINTS (Phase 1 - List/Get)
# =============================================================================

@router.get(
    "/source-tables",
    summary="List source table definitions",
    description="List all source table definitions with optional filters"
)
def list_source_tables(
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    entity_name: Optional[str] = Query(None, description="Filter by entity name"),
    is_active: bool = Query(True, description="Filter by active status"),
    include_transforms: bool = Query(False, description="Include latest transformation table info"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    clientdata_db: Session = Depends(get_client_data_session)
) -> List[Dict[str, Any]]:
    """List source table definitions, optionally enriched with transformation table info."""
    try:
        query = clientdata_db.query(SourceTableDefinition).filter(
            SourceTableDefinition.is_active == is_active
        )
        if project_id:
            query = query.filter(SourceTableDefinition.project_id == project_id)
        if entity_name:
            query = query.filter(SourceTableDefinition.display_name.ilike(f'%{entity_name}%'))

        rows = query.order_by(SourceTableDefinition.created_at.desc()).offset(skip).limit(limit).all()

        if not include_transforms:
            return [SourceTableDefinitionResponse.model_validate(row) for row in rows]

        # Enrich with latest transformation table for each source
        source_ids = [str(row.id) for row in rows]
        trn_map: Dict[str, TransformationTableDefinition] = {}
        if source_ids:
            # Query all transformation tables first (no filter on source_id)
            # to handle UUID format mismatches between DBs
            trn_rows = clientdata_db.query(TransformationTableDefinition).filter(
                TransformationTableDefinition.is_latest == True,
                TransformationTableDefinition.is_active == True,
            ).all()
            source_id_set = set(source_ids)
            for trn in trn_rows:
                trn_src = str(trn.source_table_id)
                if trn_src in source_id_set:
                    trn_map[trn_src] = trn

        results = []
        for row in rows:
            data = SourceTableDefinitionResponse.model_validate(row).model_dump()
            trn = trn_map.get(str(row.id))
            if trn:
                data['transform_table_name'] = trn.table_name
                data['transform_display_name'] = trn.display_name
                data['transform_status'] = trn.status
                data['transform_iteration'] = trn.iteration_number
                data['transform_row_count'] = trn.row_count
            else:
                data['transform_table_name'] = None
            results.append(data)
        return results

    except Exception as e:
        logger.error(f"Error listing source tables: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.get(
    "/source-tables/{source_table_id}",
    response_model=SourceTableDefinitionResponse,
    summary="Get source table definition",
    description="Get a specific source table definition by ID"
)
def get_source_table(
    source_table_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session)
) -> SourceTableDefinitionResponse:
    """Get a specific source table definition"""
    try:
        row = clientdata_db.query(SourceTableDefinition).filter(
            SourceTableDefinition.id == source_table_id
        ).first()

        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Source table {source_table_id} not found"
            )

        return SourceTableDefinitionResponse.model_validate(row)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting source table: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


# =============================================================================
# SOURCE TABLE ENDPOINTS (Phase 2 - Generation)
# =============================================================================

@router.post(
    "/source-tables/generate",
    response_model=GenerateSourceTableResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate source table from file",
    description="Creates a source table in clientdata from a transformed file in MinIO"
)
def generate_source_table(
    request: GenerateSourceTableRequest,
    platform_db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user)
) -> GenerateSourceTableResponse:
    """Generate a source table from an uploaded file"""
    if not PHASE2_AVAILABLE:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Phase 2 services not yet deployed. Please deploy source_table_generation_service.py and source_schema_extractor.py"
        )
    
    try:
        service = SourceTableGenerationService(platform_db, clientdata_db)
        
        result = service.generate_source_table_from_file(
            file_id=request.file_id,
            project_id=request.project_id,
            entity_name=request.entity_name,
            table_name_override=request.table_name_override,
            version=request.version,
            load_data=request.load_data,
            created_by=current_user.username if current_user else None
        )
        
        if not result.get('success'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get('error_message', 'Failed to generate source table')
            )
        
        return GenerateSourceTableResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating source table: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.post(
    "/source-tables/preview",
    response_model=PreviewSourceTableResponse,
    summary="Preview source table DDL",
    description="Preview the DDL that would be generated without creating the table"
)
def preview_source_table_ddl(
    request: PreviewSourceTableRequest,
    platform_db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session)
) -> PreviewSourceTableResponse:
    """Preview source table DDL without creating"""
    if not PHASE2_AVAILABLE:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Phase 2 services not yet deployed"
        )
    
    try:
        service = SourceTableGenerationService(platform_db, clientdata_db)
        
        result = service.preview_source_table_ddl(
            file_id=request.file_id,
            project_id=request.project_id,
            entity_name=request.entity_name,
            table_name_override=request.table_name_override,
            version=request.version
        )
        
        if not result.get('success'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get('error_message')
            )
        
        return PreviewSourceTableResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error previewing source table DDL: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.post(
    "/source-tables/extract-schema",
    response_model=ExtractSchemaResponse,
    summary="Extract schema from file",
    description="Extract column schema from a file without creating a table"
)
def extract_file_schema(
    request: ExtractSchemaRequest,
    platform_db: Session = Depends(get_db)
) -> ExtractSchemaResponse:
    """Extract schema from a file for preview"""
    if not PHASE2_AVAILABLE:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Phase 2 services not yet deployed"
        )
    
    try:
        # Get file info
        file_query = text("""
            SELECT storage_path, minio_path, file_type
            FROM file_catalog
            WHERE file_id = :file_id AND is_deleted = false
        """)
        result = platform_db.execute(file_query, {'file_id': str(request.file_id)})
        file_info = result.mappings().first()
        
        if not file_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File {request.file_id} not found"
            )
        
        file_path = file_info['storage_path'] or file_info['minio_path']
        file_type = file_info['file_type']
        
        # Extract schema
        extractor = SourceSchemaExtractor()
        schema_result = extractor.extract_schema_from_file(
            file_path=file_path,
            file_type=file_type,
            sheet_name=request.sheet_name,
            sample_rows=request.sample_rows,
            header_row=request.header_row
        )
        
        if not schema_result.get('success'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=schema_result.get('error_message', 'Schema extraction failed')
            )
        
        return ExtractSchemaResponse(
            success=True,
            file_id=str(request.file_id),
            columns=schema_result.get('columns'),
            row_count=schema_result.get('row_count'),
            column_count=schema_result.get('column_count'),
            sample_data=schema_result.get('sample_data'),
            file_hash=schema_result.get('file_hash'),
            extracted_at=schema_result.get('extracted_at')
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error extracting schema: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.post(
    "/source-tables/{source_table_id}/reload",
    response_model=ReloadSourceTableResponse,
    summary="Reload source table data",
    description="Reload data into an existing source table from its source file"
)
def reload_source_table(
    source_table_id: UUID,
    truncate_first: bool = Query(True, description="Truncate existing data first"),
    platform_db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user)
) -> ReloadSourceTableResponse:
    """Reload source table data from source file"""
    if not PHASE2_AVAILABLE:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Phase 2 services not yet deployed"
        )
    
    try:
        service = SourceTableGenerationService(platform_db, clientdata_db)
        
        result = service.reload_source_table_data(
            source_table_id=source_table_id,
            truncate_first=truncate_first
        )
        
        if not result.get('success'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get('error_message', 'Failed to reload source table')
            )
        
        return ReloadSourceTableResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reloading source table: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.delete(
    "/source-tables/{source_table_id}",
    response_model=DropSourceTableResponse,
    summary="Drop source table",
    description="Drop a source table and mark its definition as inactive"
)
def drop_source_table(
    source_table_id: UUID,
    force: bool = Query(False, description="Force drop even if mappings exist"),
    platform_db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user)
) -> DropSourceTableResponse:
    """Drop a source table"""
    if not PHASE2_AVAILABLE:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Phase 2 services not yet deployed"
        )
    
    try:
        service = SourceTableGenerationService(platform_db, clientdata_db)
        
        result = service.drop_source_table(
            source_table_id=source_table_id,
            force=force
        )
        
        if not result.get('success'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get('error_message', 'Failed to drop source table')
            )
        
        return DropSourceTableResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error dropping source table: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


@router.get(
    "/source-tables/{source_table_id}/data",
    response_model=QuerySourceTableResponse,
    summary="Query source table data",
    description="Query data from a source table with pagination"
)
def query_source_table_data(
    source_table_id: UUID,
    columns: Optional[str] = Query(None, description="Comma-separated column names"),
    order_by: Optional[str] = Query("_src_row_num", description="Column to order by"),
    order_desc: bool = Query(False, description="Order descending"),
    limit: int = Query(100, ge=1, le=10000, description="Row limit"),
    offset: int = Query(0, ge=0, description="Row offset"),
    clientdata_db: Session = Depends(get_client_data_session)
) -> QuerySourceTableResponse:
    """Query data from a source table"""
    try:
        # Get source table definition (Client Data DB)
        def_query = text("""
            SELECT table_name, column_definitions, row_count
            FROM source_table_definitions
            WHERE id = :id AND is_active = true
        """)
        result = clientdata_db.execute(def_query, {'id': str(source_table_id)})
        table_def = result.mappings().first()
        
        if not table_def:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Source table {source_table_id} not found"
            )
        
        table_name = table_def['table_name']
        total_rows = table_def['row_count'] or 0
        
        # Parse columns
        if columns:
            col_list = [c.strip() for c in columns.split(',')]
            col_select = ', '.join([f'"{c}"' for c in col_list])
        else:
            col_select = '*'
        
        # Build query
        order_direction = "DESC" if order_desc else "ASC"
        data_query = text(f"""
            SELECT {col_select}
            FROM "{table_name}"
            ORDER BY "{order_by}" {order_direction}
            LIMIT :limit OFFSET :offset
        """)
        
        data_result = clientdata_db.execute(data_query, {
            'limit': limit,
            'offset': offset
        })
        
        rows = [dict(row) for row in data_result.mappings().all()]
        
        # Convert UUID and datetime for JSON serialization
        for row in rows:
            for key, value in row.items():
                if hasattr(value, 'isoformat'):
                    row[key] = value.isoformat()
                elif hasattr(value, 'hex'):
                    row[key] = str(value)
        
        return QuerySourceTableResponse(
            success=True,
            table_name=table_name,
            rows=rows,
            row_count=len(rows),
            total_rows=total_rows,
            columns=list(rows[0].keys()) if rows else []
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error querying source table data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


# =============================================================================
# TABLE REGISTRY SUMMARY
# =============================================================================

@router.get(
    "/tables/summary",
    summary="Get table registry summary",
    description="Get counts of all table types in the registry"
)
def get_table_registry_summary(
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    clientdata_db: Session = Depends(get_client_data_session)
) -> Dict[str, Any]:
    """Get summary counts for all table types"""
    try:
        # Count source tables (Client Data DB)
        source_query = text("""
            SELECT
                COUNT(*) as total,
                0 as created
            FROM source_table_definitions
            WHERE is_active = true
              AND (:project_id IS NULL OR project_id = :project_id)
        """)
        source_result = clientdata_db.execute(source_query, {'project_id': str(project_id) if project_id else None})
        source_row = source_result.mappings().first()

        # Count load tables (Client Data DB)
        load_query = text("""
            SELECT
                COUNT(*) as total,
                0 as created
            FROM load_table_definitions
            WHERE is_active = true
        """)
        load_result = clientdata_db.execute(load_query)
        load_row = load_result.mappings().first()

        # Count reference tables (Client Data DB)
        ref_query = text("""
            SELECT
                COUNT(*) as total,
                0 as completed
            FROM reference_table_definitions
            WHERE is_active = true
        """)
        ref_result = clientdata_db.execute(ref_query)
        ref_row = ref_result.mappings().first()

        # Count mappings (Client Data DB)
        mapping_query = text("""
            SELECT
                COUNT(*) as total,
                COUNT(*) FILTER (WHERE mapping_status = 'active') as active
            FROM source_to_load_mappings
            WHERE (:project_id IS NULL OR project_id = :project_id)
        """)
        mapping_result = clientdata_db.execute(mapping_query, {'project_id': str(project_id) if project_id else None})
        mapping_row = mapping_result.mappings().first()
        
        return {
            'project_id': str(project_id) if project_id else None,
            'source_tables': {
                'total': source_row['total'] if source_row else 0,
                'created': source_row['created'] if source_row else 0
            },
            'load_tables': {
                'total': load_row['total'] if load_row else 0,
                'created': load_row['created'] if load_row else 0
            },
            'reference_tables': {
                'total': ref_row['total'] if ref_row else 0,
                'completed': ref_row['completed'] if ref_row else 0
            },
            'mappings': {
                'total': mapping_row['total'] if mapping_row else 0,
                'active': mapping_row['active'] if mapping_row else 0
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting table registry summary: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


# =============================================================================
# MAPPING CRUD ENDPOINTS (Phase 4)
# =============================================================================

STANDARD_COLUMN_PREFIXES = ("_load_", "_src_", "_oracle_")


@router.post(
    "/mappings",
    status_code=status.HTTP_201_CREATED,
    summary="Create source-to-load mapping",
    description="Creates a mapping header and auto-scaffolds field mapping details from load table columns"
)
def create_mapping(
    request_body: CreateMappingRequest,
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Create a mapping and auto-scaffold field mapping details from load table columns"""
    try:
        # Validate source table exists
        src_q = text("SELECT id, table_name, column_definitions FROM source_table_definitions WHERE id = :id AND is_active = true")
        src_row = clientdata_db.execute(src_q, {'id': str(request_body.source_table_id)}).mappings().first()
        if not src_row:
            raise HTTPException(status_code=404, detail="Source table not found")

        # Validate load table exists
        load_q = text("SELECT id, table_name, column_definitions FROM load_table_definitions WHERE id = :id AND is_active = true")
        load_row = clientdata_db.execute(load_q, {'id': str(request_body.load_table_id)}).mappings().first()
        if not load_row:
            raise HTTPException(status_code=404, detail="Load table not found")

        # Create mapping header
        insert_mapping = text("""
            INSERT INTO source_to_load_mappings
                (project_id, source_table_id, load_table_id, mapping_name, description,
                 mapping_status, total_target_fields, mapped_fields_count, mapping_percentage,
                 created_by)
            VALUES
                (:project_id, :source_table_id, :load_table_id, :mapping_name, :description,
                 'draft', :total_target_fields, 0, 0,
                 :created_by)
            RETURNING id, created_at
        """)

        # Parse load table columns — skip standard tracking columns
        load_columns = load_row['column_definitions'] or []
        if isinstance(load_columns, list):
            target_columns = [
                col for col in load_columns
                if not any(col.get('name', '').startswith(p) for p in STANDARD_COLUMN_PREFIXES)
            ]
        else:
            target_columns = []

        result = clientdata_db.execute(insert_mapping, {
            'project_id': str(request_body.project_id),
            'source_table_id': str(request_body.source_table_id),
            'load_table_id': str(request_body.load_table_id),
            'mapping_name': request_body.mapping_name,
            'description': request_body.description,
            'total_target_fields': len(target_columns),
            'created_by': current_user.username if current_user else None,
        })
        mapping_row = result.mappings().first()
        mapping_id = str(mapping_row['id'])

        # Auto-scaffold field mapping details from load table columns
        for col in target_columns:
            col_name = col.get('name', '')
            col_type = col.get('type', col.get('data_type', 'VARCHAR'))
            # Check is_required first (from load table gen), fall back to nullable
            is_req = col.get('is_required', col.get('is_required_by_api', not col.get('nullable', True)))

            clientdata_db.execute(text("""
                INSERT INTO field_mapping_details
                    (table_mapping_id, target_field_name, target_field_type,
                     is_required, mapping_type, is_mapped)
                VALUES
                    (:mapping_id, :target_name, :target_type,
                     :is_required, 'unmapped', false)
            """), {
                'mapping_id': mapping_id,
                'target_name': col_name,
                'target_type': col_type,
                'is_required': is_req,
            })

        clientdata_db.commit()

        return {
            'id': mapping_id,
            'mapping_name': request_body.mapping_name,
            'description': request_body.description,
            'project_id': str(request_body.project_id),
            'source_table_id': str(request_body.source_table_id),
            'load_table_id': str(request_body.load_table_id),
            'source_table_name': src_row['table_name'],
            'load_table_name': load_row['table_name'],
            'status': 'draft',
            'total_target_fields': len(target_columns),
            'mapped_fields_count': 0,
            'mapping_percentage': 0,
            'created_at': str(mapping_row['created_at']),
        }

    except HTTPException:
        raise
    except Exception as e:
        clientdata_db.rollback()
        logger.error(f"Error creating mapping: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.get(
    "/mappings",
    summary="List source-to-load mappings",
    description="List mappings with optional project/source/load/status filters"
)
def list_mappings(
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    source_table_id: Optional[UUID] = Query(None, description="Filter by source table"),
    load_table_id: Optional[UUID] = Query(None, description="Filter by load table"),
    entity_type_id: Optional[UUID] = Query(None, description="Filter by entity type"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by mapping status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    clientdata_db: Session = Depends(get_client_data_session)
) -> List[Dict[str, Any]]:
    """List mappings with joined table names"""
    try:
        q = text("""
            SELECT
                m.id, m.project_id, m.source_table_id, m.load_table_id,
                m.mapping_name, m.description, m.mapping_status AS status,
                m.total_target_fields, m.mapped_fields_count, m.mapping_percentage,
                m.is_active, m.created_by, m.created_at, m.updated_at,
                m.entity_type_id,
                s.table_name AS source_table_name, s.display_name AS source_display_name,
                l.table_name AS load_table_name, l.display_name AS load_display_name
            FROM source_to_load_mappings m
            JOIN source_table_definitions s ON m.source_table_id = s.id
            JOIN load_table_definitions l ON m.load_table_id = l.id
            WHERE m.is_active = true
              AND (:project_id IS NULL OR m.project_id = :project_id)
              AND (:source_table_id IS NULL OR m.source_table_id = :source_table_id)
              AND (:load_table_id IS NULL OR m.load_table_id = :load_table_id)
              AND (:entity_type_id IS NULL OR m.entity_type_id = :entity_type_id OR m.entity_type_id IS NULL)
              AND (:status IS NULL OR m.mapping_status = :status)
            ORDER BY m.created_at DESC
            LIMIT :limit OFFSET :skip
        """)

        rows = clientdata_db.execute(q, {
            'project_id': str(project_id) if project_id else None,
            'source_table_id': str(source_table_id) if source_table_id else None,
            'load_table_id': str(load_table_id) if load_table_id else None,
            'entity_type_id': str(entity_type_id) if entity_type_id else None,
            'status': status_filter,
            'limit': limit,
            'skip': skip,
        }).mappings().all()

        results = []
        for row in rows:
            d = dict(row)
            for key, value in d.items():
                if hasattr(value, 'hex'):
                    d[key] = str(value)
                elif hasattr(value, 'isoformat'):
                    d[key] = value.isoformat()
            results.append(d)

        return results

    except Exception as e:
        logger.error(f"Error listing mappings: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.get(
    "/mappings/{mapping_id}",
    summary="Get mapping detail",
    description="Get a mapping header with source/load table info"
)
def get_mapping(
    mapping_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session)
) -> Dict[str, Any]:
    """Get a single mapping with table metadata"""
    try:
        q = text("""
            SELECT
                m.id, m.project_id, m.source_table_id, m.load_table_id,
                m.mapping_name, m.description, m.mapping_status AS status,
                m.total_target_fields, m.mapped_fields_count, m.mapping_percentage,
                m.is_active, m.created_by, m.approved_by, m.approved_at,
                m.created_at, m.updated_at,
                m.additional_source_table_ids, m.reference_table_ids,
                s.table_name AS source_table_name, s.display_name AS source_display_name,
                s.column_definitions AS source_columns,
                l.table_name AS load_table_name, l.display_name AS load_display_name,
                l.column_definitions AS load_columns
            FROM source_to_load_mappings m
            JOIN source_table_definitions s ON m.source_table_id = s.id
            JOIN load_table_definitions l ON m.load_table_id = l.id
            WHERE m.id = :id
        """)

        row = clientdata_db.execute(q, {'id': str(mapping_id)}).mappings().first()
        if not row:
            raise HTTPException(status_code=404, detail=f"Mapping {mapping_id} not found")

        d = dict(row)
        for key, value in d.items():
            if hasattr(value, 'hex'):
                d[key] = str(value)
            elif hasattr(value, 'isoformat'):
                d[key] = value.isoformat()
        return d

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting mapping: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.put(
    "/mappings/{mapping_id}",
    summary="Update mapping header",
    description="Update mapping name, description, or status"
)
def update_mapping(
    mapping_id: UUID,
    body: SourceToLoadMappingUpdate,
    clientdata_db: Session = Depends(get_client_data_session)
) -> Dict[str, Any]:
    """Update a mapping header"""
    try:
        # Build SET clauses dynamically
        updates = body.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(status_code=400, detail="No fields to update")

        # Translate schema field names to model columns
        column_map = {'status': 'mapping_status'}
        set_parts = []
        params: Dict[str, Any] = {'id': str(mapping_id)}
        for key, value in updates.items():
            col = column_map.get(key, key)
            set_parts.append(f"{col} = :{col}")
            params[col] = str(value) if hasattr(value, 'hex') else value

        set_parts.append("updated_at = NOW()")
        set_clause = ", ".join(set_parts)

        q = text(f"""
            UPDATE source_to_load_mappings
            SET {set_clause}
            WHERE id = :id AND is_active = true
            RETURNING id, mapping_name, mapping_status AS status, updated_at
        """)

        result = clientdata_db.execute(q, params)
        row = result.mappings().first()
        if not row:
            raise HTTPException(status_code=404, detail=f"Mapping {mapping_id} not found")

        clientdata_db.commit()

        d = dict(row)
        for key, value in d.items():
            if hasattr(value, 'hex'):
                d[key] = str(value)
            elif hasattr(value, 'isoformat'):
                d[key] = value.isoformat()
        return d

    except HTTPException:
        raise
    except Exception as e:
        clientdata_db.rollback()
        logger.error(f"Error updating mapping: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.delete(
    "/mappings/{mapping_id}",
    summary="Delete mapping (soft)",
    description="Soft-delete a mapping and its field details"
)
def delete_mapping(
    mapping_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session)
) -> Dict[str, Any]:
    """Soft-delete a mapping"""
    try:
        q = text("""
            UPDATE source_to_load_mappings
            SET is_active = false, updated_at = NOW()
            WHERE id = :id AND is_active = true
            RETURNING id, mapping_name
        """)
        row = clientdata_db.execute(q, {'id': str(mapping_id)}).mappings().first()
        if not row:
            raise HTTPException(status_code=404, detail=f"Mapping {mapping_id} not found")

        clientdata_db.commit()
        return {'success': True, 'id': str(row['id']), 'mapping_name': row['mapping_name']}

    except HTTPException:
        raise
    except Exception as e:
        clientdata_db.rollback()
        logger.error(f"Error deleting mapping: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


# =============================================================================
# FIELD MAPPING DETAIL ENDPOINTS (Phase 4)
# =============================================================================

@router.get(
    "/mappings/{mapping_id}/field-mappings",
    summary="List field mapping details",
    description="Get all field-level mappings for a source-to-load mapping"
)
def get_field_mappings(
    mapping_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session)
) -> List[Dict[str, Any]]:
    """Get all field mapping details for a mapping"""
    try:
        q = text("""
            SELECT
                id, table_mapping_id, target_field_name, target_field_type,
                is_required, mapping_type, source_field_name, source_fields,
                transformation_rule, reference_table_id, lookup_config,
                constant_value, default_value, ai_suggested, ai_confidence,
                ai_reasoning, is_mapped, is_validated, created_at, updated_at
            FROM field_mapping_details
            WHERE table_mapping_id = :mapping_id
            ORDER BY target_field_name
        """)

        rows = clientdata_db.execute(q, {'mapping_id': str(mapping_id)}).mappings().all()

        results = []
        for row in rows:
            d = dict(row)
            for key, value in d.items():
                if hasattr(value, 'hex'):
                    d[key] = str(value)
                elif hasattr(value, 'isoformat'):
                    d[key] = value.isoformat()
            results.append(d)

        return results

    except Exception as e:
        logger.error(f"Error getting field mappings: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.put(
    "/mappings/{mapping_id}/field-mappings",
    summary="Bulk save field mappings",
    description="Replace all field-level mappings for a mapping. Auto-updates completeness metrics."
)
def save_field_mappings(
    mapping_id: UUID,
    body: FieldMappingBulkSaveRequest,
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Bulk save field mappings — upsert all items, update completeness"""
    try:
        # Verify mapping exists
        check = text("SELECT id FROM source_to_load_mappings WHERE id = :id AND is_active = true")
        if not clientdata_db.execute(check, {'id': str(mapping_id)}).first():
            raise HTTPException(status_code=404, detail=f"Mapping {mapping_id} not found")

        # Delete existing field mappings for this mapping
        clientdata_db.execute(
            text("DELETE FROM field_mapping_details WHERE table_mapping_id = :mid"),
            {'mid': str(mapping_id)}
        )

        # Insert all field mappings
        mapped_count = 0
        total_count = len(body.field_mappings)

        for item in body.field_mappings:
            is_mapped = bool(
                item.mapping_type != 'unmapped'
                and (item.source_field_name or item.constant_value or item.default_value or item.source_fields)
            )
            if is_mapped:
                mapped_count += 1

            # Serialize JSONB fields properly
            _lookup = _json.dumps(item.lookup_config) if item.lookup_config else None
            _transform = _json.dumps(item.transformation_rule) if item.transformation_rule else None
            _source_fields = _json.dumps(item.source_fields) if item.source_fields else None

            clientdata_db.execute(text("""
                INSERT INTO field_mapping_details
                    (table_mapping_id, target_field_name, target_field_type,
                     is_required, mapping_type, source_field_name,
                     constant_value, default_value, lookup_config,
                     transformation_rule, reference_table_id,
                     source_fields, is_mapped, is_validated)
                VALUES
                    (:mid, :target_name, :target_type,
                     :is_required, :mapping_type, :source_name,
                     :constant_value, :default_value, CAST(:lookup_config AS jsonb),
                     CAST(:transformation_rule AS jsonb), :reference_table_id,
                     CAST(:source_fields AS jsonb), :is_mapped, false)
            """), {
                'mid': str(mapping_id),
                'target_name': item.target_field_name,
                'target_type': item.target_field_type,
                'is_required': item.is_required,
                'mapping_type': item.mapping_type,
                'source_name': item.source_field_name,
                'constant_value': item.constant_value,
                'default_value': item.default_value,
                'lookup_config': _lookup,
                'transformation_rule': _transform,
                'reference_table_id': str(item.reference_table_id) if item.reference_table_id else None,
                'source_fields': _source_fields,
                'is_mapped': is_mapped,
            })

        # Update mapping completeness metrics
        pct = round((mapped_count / total_count * 100)) if total_count > 0 else 0
        clientdata_db.execute(text("""
            UPDATE source_to_load_mappings
            SET total_target_fields = :total,
                mapped_fields_count = :mapped,
                mapping_percentage = :pct,
                updated_at = NOW()
            WHERE id = :id
        """), {
            'total': total_count,
            'mapped': mapped_count,
            'pct': pct,
            'id': str(mapping_id),
        })

        clientdata_db.commit()

        return {
            'success': True,
            'mapping_id': str(mapping_id),
            'total_fields': total_count,
            'mapped_fields': mapped_count,
            'mapping_percentage': pct,
        }

    except HTTPException:
        raise
    except Exception as e:
        clientdata_db.rollback()
        logger.error(f"Error saving field mappings: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.post(
    "/mappings/{mapping_id}/validate",
    summary="Validate mapping completeness",
    description="Check mapping for unmapped required fields and compute coverage"
)
def validate_mapping(
    mapping_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session)
) -> Dict[str, Any]:
    """Validate mapping completeness and report issues"""
    try:
        # Get field mappings
        fields_q = text("""
            SELECT target_field_name, is_required, mapping_type,
                   source_field_name, constant_value, default_value, is_mapped
            FROM field_mapping_details
            WHERE table_mapping_id = :mid
        """)
        fields = clientdata_db.execute(fields_q, {'mid': str(mapping_id)}).mappings().all()

        if not fields:
            raise HTTPException(status_code=404, detail="No field mappings found for this mapping")

        errors = []
        warnings = []
        unmapped_required = []
        unmapped_fields = []
        mapped_count = 0

        for f in fields:
            is_mapped = f['is_mapped']
            if is_mapped:
                mapped_count += 1
            else:
                unmapped_fields.append(f['target_field_name'])
                if f['is_required']:
                    unmapped_required.append(f['target_field_name'])
                    errors.append({
                        'field': f['target_field_name'],
                        'message': 'Required target field is not mapped'
                    })

        total = len(fields)
        pct = round((mapped_count / total * 100), 1) if total > 0 else 0.0
        is_valid = len(errors) == 0

        if pct < 50:
            warnings.append({'message': f'Mapping coverage is low ({pct}%)'})

        # Update mapping metrics
        clientdata_db.execute(text("""
            UPDATE source_to_load_mappings
            SET mapped_fields_count = :mapped,
                mapping_percentage = :pct,
                updated_at = NOW()
            WHERE id = :mid
        """), {'mapped': mapped_count, 'pct': int(pct), 'mid': str(mapping_id)})
        clientdata_db.commit()

        return {
            'is_valid': is_valid,
            'errors': errors,
            'warnings': warnings,
            'unmapped_required_fields': unmapped_required,
            'unmapped_source_fields': unmapped_fields,
            'mapping_coverage_percent': pct,
            'total_fields': total,
            'mapped_fields': mapped_count,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating mapping: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


# ── Auto Map: intelligent field matching ──────────────────────────────────

@router.post("/mappings/{mapping_id}/auto-map")
def auto_map_fields(
    mapping_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Run the Auto Mapper engine on a mapping.

    Reads source + load column definitions, computes best-match suggestions
    for every target field, and bulk-saves them as field_mapping_details
    with ai_suggested=true and ai_confidence scores.

    The mapping status stays 'draft' so the user can review and modify.
    """
    try:
        # Load mapping header
        row = clientdata_db.execute(text("""
            SELECT m.id, m.source_table_id, m.load_table_id, m.mapping_status
            FROM source_to_load_mappings m
            WHERE m.id = :mid AND m.is_active = true
        """), {'mid': str(mapping_id)}).mappings().first()

        if not row:
            raise HTTPException(status_code=404, detail="Mapping not found")
        if row['mapping_status'] == 'locked':
            raise HTTPException(status_code=400, detail="Mapping is locked — unlock before re-mapping")

        # Load source column definitions
        src = clientdata_db.execute(text("""
            SELECT column_definitions FROM source_table_definitions
            WHERE id = :sid AND is_active = true
        """), {'sid': str(row['source_table_id'])}).mappings().first()
        if not src:
            raise HTTPException(status_code=404, detail="Source table not found")

        # Load target (load) column definitions
        ldt = clientdata_db.execute(text("""
            SELECT column_definitions FROM load_table_definitions
            WHERE id = :lid AND is_active = true
        """), {'lid': str(row['load_table_id'])}).mappings().first()
        if not ldt:
            raise HTTPException(status_code=404, detail="Load table not found")

        # Parse column defs
        source_cols = _parse_column_defs(src['column_definitions'])
        target_cols = _parse_column_defs(ldt['column_definitions'])

        # Build thesaurus alias lookup from Platform DB
        from services.column_alias_service import ColumnAliasService
        alias_lookup = ColumnAliasService(db).build_alias_lookup()

        # Run auto-mapper with thesaurus
        from services.auto_mapper_service import AutoMapperService
        mapper = AutoMapperService(alias_lookup=alias_lookup)
        suggestions = mapper.auto_map(source_cols, target_cols)

        # Delete existing field mappings and insert suggestions
        clientdata_db.execute(text(
            "DELETE FROM field_mapping_details WHERE table_mapping_id = :mid"
        ), {'mid': str(mapping_id)})

        mapped_count = 0
        for s in suggestions:
            is_mapped = s['mapping_type'] != 'unmapped'
            if is_mapped:
                mapped_count += 1

            clientdata_db.execute(text("""
                INSERT INTO field_mapping_details
                    (table_mapping_id, target_field_name, target_field_type,
                     source_field_name, mapping_type, is_required,
                     ai_suggested, ai_confidence, ai_reasoning,
                     is_mapped, is_validated)
                VALUES
                    (:mid, :tfn, :tft, :sfn, :mt, :req,
                     :ai_s, :ai_c, :ai_r, :im, false)
            """), {
                'mid': str(mapping_id),
                'tfn': s['target_field_name'],
                'tft': s['target_field_type'],
                'sfn': s['source_field_name'],
                'mt': s['mapping_type'],
                'req': s['is_required'],
                'ai_s': s['ai_suggested'],
                'ai_c': s['ai_confidence'],
                'ai_r': s['ai_reasoning'],
                'im': is_mapped,
            })

        total = len(suggestions)
        pct = round((mapped_count / total * 100)) if total > 0 else 0

        # Update mapping metrics (keep status as draft)
        clientdata_db.execute(text("""
            UPDATE source_to_load_mappings
            SET total_target_fields = :total,
                mapped_fields_count = :mapped,
                mapping_percentage = :pct,
                ai_suggested = true,
                updated_at = NOW()
            WHERE id = :mid
        """), {'total': total, 'mapped': mapped_count, 'pct': pct, 'mid': str(mapping_id)})
        clientdata_db.commit()

        return {
            'success': True,
            'mapping_id': str(mapping_id),
            'total_fields': total,
            'auto_mapped': mapped_count,
            'unmapped': total - mapped_count,
            'mapping_percentage': pct,
            'suggestions': suggestions,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Auto-map failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Auto-map failed: {str(e)}")


def _parse_column_defs(col_defs) -> list:
    """Normalize column_definitions (list or dict) into a flat list of dicts."""
    if isinstance(col_defs, list):
        return col_defs
    if isinstance(col_defs, dict):
        return [
            {'name': k, **(v if isinstance(v, dict) else {'data_type': 'TEXT'})}
            for k, v in col_defs.items()
        ]
    return []


# ── Lock / Unlock mapping ────────────────────────────────────────────────

@router.post("/mappings/{mapping_id}/lock")
def lock_mapping(
    mapping_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session),
    current_user_id: str = Depends(get_current_user_id),
):
    """
    Lock a mapping — prevents further edits.
    Status moves to 'locked'. Mapping can be used for load table population.
    """
    try:
        row = clientdata_db.execute(text("""
            SELECT id, mapping_status, mapped_fields_count, total_target_fields
            FROM source_to_load_mappings
            WHERE id = :mid AND is_active = true
        """), {'mid': str(mapping_id)}).mappings().first()

        if not row:
            raise HTTPException(status_code=404, detail="Mapping not found")
        if row['mapping_status'] == 'locked':
            raise HTTPException(status_code=400, detail="Mapping is already locked")

        clientdata_db.execute(text("""
            UPDATE source_to_load_mappings
            SET mapping_status = 'locked',
                approved_by = :user,
                approved_at = NOW(),
                updated_at = NOW()
            WHERE id = :mid
        """), {'mid': str(mapping_id), 'user': current_user_id})
        clientdata_db.commit()

        return {
            'success': True,
            'mapping_id': str(mapping_id),
            'status': 'locked',
            'message': 'Mapping locked successfully',
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/mappings/{mapping_id}/unlock")
def unlock_mapping(
    mapping_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session),
    current_user_id: str = Depends(get_current_user_id),
):
    """Unlock a mapping — allows edits again. Status moves back to 'draft'."""
    try:
        row = clientdata_db.execute(text("""
            SELECT id, mapping_status FROM source_to_load_mappings
            WHERE id = :mid AND is_active = true
        """), {'mid': str(mapping_id)}).mappings().first()

        if not row:
            raise HTTPException(status_code=404, detail="Mapping not found")
        if row['mapping_status'] != 'locked':
            raise HTTPException(status_code=400, detail="Mapping is not locked")

        clientdata_db.execute(text("""
            UPDATE source_to_load_mappings
            SET mapping_status = 'draft',
                approved_by = NULL,
                approved_at = NULL,
                updated_at = NOW()
            WHERE id = :mid
        """), {'mid': str(mapping_id)})
        clientdata_db.commit()

        return {
            'success': True,
            'mapping_id': str(mapping_id),
            'status': 'draft',
            'message': 'Mapping unlocked — edits allowed',
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# MAPPING EXPORT / IMPORT
# =============================================================================

@router.get("/mappings/{mapping_id}/export")
def export_mapping(
    mapping_id: UUID,
    format: str = Query("xlsx", description="Export format: xlsx or csv"),
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Export a mapping's field mappings as Excel (.xlsx) or CSV (.csv)."""
    from services.mapping_export_import_service import MappingExportImportService
    svc = MappingExportImportService(clientdata_db)

    if format == "csv":
        buf, filename = svc.export_csv(mapping_id)
        return StreamingResponse(
            buf,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    else:
        buf, filename = svc.export_excel(mapping_id)
        return StreamingResponse(
            buf,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )


@router.post("/mappings/{mapping_id}/import")
async def import_mapping(
    mapping_id: UUID,
    file: UploadFile = File(...),
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Import field mappings from an Excel (.xlsx) or CSV (.csv) file."""
    from services.mapping_export_import_service import MappingExportImportService
    svc = MappingExportImportService(clientdata_db)

    content = await file.read()
    result = svc.import_file(mapping_id, content, file.filename or "upload.csv")
    return result


# =============================================================================
# MULTI-SOURCE TABLE MANAGEMENT
# =============================================================================

@router.get("/mappings/{mapping_id}/additional-sources")
def get_additional_sources(
    mapping_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Get additional source tables for a mapping."""
    from services.mapping_export_import_service import MappingExportImportService
    svc = MappingExportImportService(clientdata_db)
    return svc.get_additional_source_tables(mapping_id)


@router.post("/mappings/{mapping_id}/additional-sources/{source_table_id}")
def add_additional_source(
    mapping_id: UUID,
    source_table_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Add an additional source table to a mapping."""
    from services.mapping_export_import_service import MappingExportImportService
    svc = MappingExportImportService(clientdata_db)
    return svc.add_source_table(mapping_id, source_table_id)


@router.delete("/mappings/{mapping_id}/additional-sources/{source_table_id}")
def remove_additional_source(
    mapping_id: UUID,
    source_table_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Remove an additional source table from a mapping."""
    from services.mapping_export_import_service import MappingExportImportService
    svc = MappingExportImportService(clientdata_db)
    return svc.remove_source_table(mapping_id, source_table_id)


# =============================================================================
# MULTI-REFERENCE TABLE MANAGEMENT
# =============================================================================

@router.get("/mappings/{mapping_id}/reference-tables")
def get_mapping_reference_tables(
    mapping_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Get reference tables explicitly associated with this mapping."""
    from services.mapping_export_import_service import MappingExportImportService
    svc = MappingExportImportService(clientdata_db)
    return svc.get_mapping_reference_tables(mapping_id)


@router.post("/mappings/{mapping_id}/reference-tables/{reference_table_id}")
def add_mapping_reference_table(
    mapping_id: UUID,
    reference_table_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Associate a reference table with this mapping."""
    from services.mapping_export_import_service import MappingExportImportService
    svc = MappingExportImportService(clientdata_db)
    return svc.add_reference_table(mapping_id, reference_table_id)


@router.delete("/mappings/{mapping_id}/reference-tables/{reference_table_id}")
def remove_mapping_reference_table(
    mapping_id: UUID,
    reference_table_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Remove a reference table association from this mapping."""
    from services.mapping_export_import_service import MappingExportImportService
    svc = MappingExportImportService(clientdata_db)
    return svc.remove_reference_table(mapping_id, reference_table_id)
