"""
Oracle Fusion Loader - Schema Extraction Tasks

Celery tasks for schema extraction from Oracle Fusion endpoints:
- REST API introspection (OPTIONS, GET)
- SOAP WSDL parsing
- Field metadata extraction
- Schema versioning

Location: src/workers/tasks/oracle_fusion/schema_tasks.py
"""
import logging
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from uuid import UUID

import requests
from requests.auth import HTTPBasicAuth
from lxml import etree

from celery import Task
from sqlalchemy.orm import Session

from src.workers.celery_app import celery_app
from src.core.database import get_platform_db

# IMPORTANT: Import ALL model modules to ensure SQLAlchemy mapper can resolve
# all forward references (e.g., FileCatalog → "User"). Without this, the first
# db.query() triggers mapper configuration and fails if any model's string-based
# relationship target hasn't been imported yet.
import src.models.user_models          # noqa: F401 - User model
import src.models.platform_models      # noqa: F401 - Project, Role, etc.
import src.models.organization_models  # noqa: F401 - ERPSystem, ERPModule, etc.
import src.models.file_model           # noqa: F401 - FileCatalog
import src.models.dataset_models       # noqa: F401 - Dataset models
import src.models.governance_models    # noqa: F401 - Governance models
import src.models.table_registry_models  # noqa: F401 - Table registry
import src.models.oracle_fusion_models   # noqa: F401 - All Oracle Fusion models
import src.models.mapping_execution_models  # noqa: F401 - Mapping execution
import src.models.rules_engine_models  # noqa: F401 - Rules engine
import src.models.sign_off_models      # noqa: F401 - Sign-off models
import src.models.transform_models     # noqa: F401 - Transform models
import src.models.osm_validation_models  # noqa: F401 - OSM validation

from src.models.oracle_fusion_models import (
    OracleFusionEndpoint,
    OracleFusionSchema,
)

# Configure logging
logger = logging.getLogger(__name__)


# ========================================
# Custom Task Base Class
# ========================================

class SchemaExtractionTask(Task):
    """Base task for schema extraction operations."""
    
    autoretry_for = (Exception,)
    retry_kwargs = {'max_retries': 3, 'countdown': 10}
    retry_backoff = True
    retry_backoff_max = 600
    retry_jitter = True
    
    def __call__(self, *args, **kwargs):
        start_time = datetime.utcnow()
        
        try:
            result = super().__call__(*args, **kwargs)
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.info(f"Schema task {self.name} completed in {duration:.2f}s")
            return result
            
        except Exception as exc:
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.error(f"Schema task {self.name} failed after {duration:.2f}s: {str(exc)}")
            raise


# ========================================
# REST Schema Extraction
# ========================================

@celery_app.task(
    bind=True,
    base=SchemaExtractionTask,
    name='oracle_fusion.schema_tasks.extract_rest_schema'
)
def extract_rest_schema(
    self,
    endpoint_url: str,
    endpoint_code: str,
    username: str,
    password: str,
    timeout: int = 30
) -> Dict[str, Any]:
    """
    Extract schema from Oracle Fusion REST endpoint.
    
    Uses OPTIONS and GET requests to introspect the endpoint
    and discover field metadata.
    
    Args:
        endpoint_url: REST endpoint URL
        endpoint_code: Unique endpoint code
        username: Oracle username
        password: Oracle password
        timeout: Request timeout in seconds
        
    Returns:
        Dict with extraction results
    """
    logger.info(f"Extracting REST schema for {endpoint_code} from {endpoint_url}")
    
    db = next(get_platform_db())
    
    try:
        # Update task state
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Connecting to Oracle Fusion endpoint...', 'progress': 10}
        )
        
        # 1. Try Oracle Fusion /describe endpoint (preferred - returns full metadata)
        schema_fields = []
        raw_describe_data = None
        
        describe_url = endpoint_url.rstrip('/') + '/describe'
        logger.info(f"Trying Oracle /describe endpoint: {describe_url}")
        
        try:
            describe_response = requests.get(
                describe_url,
                auth=HTTPBasicAuth(username, password),
                timeout=timeout,
                headers={'Accept': 'application/json'}
            )
            
            if describe_response.status_code == 200:
                raw_describe_data = describe_response.json()
                logger.info("Oracle /describe endpoint successful, parsing schema metadata")
                schema_fields.extend(_parse_describe_response(raw_describe_data))
                
        except Exception as e:
            logger.warning(f"/describe request failed: {e}, will try GET fallback")
        
        # 2. GET request with limit=1 — used as schema fallback AND to fetch record count
        sample_response_data = None
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Fetching sample data...' if not schema_fields else 'Fetching record count...', 'progress': 40}
        )

        try:
            get_response = requests.get(
                endpoint_url,
                auth=HTTPBasicAuth(username, password),
                params={'limit': 1, 'offset': 0, 'totalResults': 'true'},
                timeout=timeout,
                headers={'Accept': 'application/json'}
            )

            if get_response.status_code == 200:
                sample_response_data = get_response.json()
                logger.info(f"GET request successful, count={sample_response_data.get('count')}, "
                            f"totalResults={sample_response_data.get('totalResults')}, "
                            f"hasMore={sample_response_data.get('hasMore')}")

                # Use as schema fallback if /describe didn't work
                if not schema_fields:
                    logger.info("Analyzing sample data for field extraction")
                    if 'items' in sample_response_data and len(sample_response_data['items']) > 0:
                        sample_fields = _extract_fields_from_sample(sample_response_data['items'][0])
                        schema_fields.extend(sample_fields)

        except Exception as e:
            logger.warning(f"GET request failed: {e}")
        
        # 3. Remove duplicates and merge field metadata
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Processing field metadata...', 'progress': 70}
        )
        
        unique_fields = _merge_field_metadata(schema_fields)
        
        # 4. Save schema to database
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Saving schema...', 'progress': 90}
        )
        
        schema = _save_schema_to_db(
            db=db,
            endpoint_code=endpoint_code,
            endpoint_url=endpoint_url,
            protocol='REST',
            schema_fields=unique_fields,
            extraction_metadata={
                'endpoint_url': endpoint_url,
                'methods_used': ['DESCRIBE', 'GET'] if raw_describe_data else ['GET'],
                'describe_available': raw_describe_data is not None,
                'sample_data_available': sample_response_data is not None,
                'extraction_method': 'REST_DESCRIBE' if raw_describe_data else 'REST_SAMPLE',
                'total_results': sample_response_data.get('totalResults') if sample_response_data else None,
                'record_count': sample_response_data.get('count') if sample_response_data else None,
                'has_more': sample_response_data.get('hasMore') if sample_response_data else None,
            },
            raw_describe_data=raw_describe_data,
        )
        
        logger.info(f"REST schema extraction completed for {endpoint_code}, found {len(unique_fields)} fields")
        
        return {
            'status': 'success',
            'schema_id': str(schema.id),
            'endpoint_code': endpoint_code,
            'fields_count': len(unique_fields),
            'required_fields': sum(1 for f in unique_fields if f.get('required')),
            'optional_fields': sum(1 for f in unique_fields if not f.get('required')),
            'extraction_timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"REST schema extraction failed for {endpoint_code}: {str(e)}")
        
        # Save error to database
        _save_schema_error(db, endpoint_code, endpoint_url, 'REST', str(e))
        
        return {
            'status': 'error',
            'endpoint_code': endpoint_code,
            'error': str(e),
            'error_type': type(e).__name__
        }
        
    finally:
        db.close()


# ========================================
# SOAP Schema Extraction
# ========================================

@celery_app.task(
    bind=True,
    base=SchemaExtractionTask,
    name='oracle_fusion.schema_tasks.extract_soap_schema'
)
def extract_soap_schema(
    self,
    wsdl_url: str,
    endpoint_code: str,
    operation: str,
    username: str,
    password: str,
    timeout: int = 30
) -> Dict[str, Any]:
    """
    Extract schema from Oracle Fusion SOAP endpoint via WSDL.
    
    Parses WSDL to extract operation parameters and response structure.
    
    Args:
        wsdl_url: SOAP WSDL URL
        endpoint_code: Unique endpoint code
        operation: SOAP operation name
        username: Oracle username
        password: Oracle password
        timeout: Request timeout in seconds
        
    Returns:
        Dict with extraction results
    """
    logger.info(f"Extracting SOAP schema for {endpoint_code} from {wsdl_url}")
    
    db = next(get_platform_db())
    
    try:
        # Update task state
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Fetching WSDL...', 'progress': 10}
        )
        
        # 1. Fetch WSDL
        response = requests.get(
            wsdl_url,
            auth=HTTPBasicAuth(username, password),
            timeout=timeout
        )
        response.raise_for_status()
        
        # 2. Parse WSDL XML
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Parsing WSDL...', 'progress': 40}
        )
        
        root = etree.fromstring(response.content)
        
        # Define namespaces
        namespaces = {
            'wsdl': 'http://schemas.xmlsoap.org/wsdl/',
            'soap': 'http://schemas.xmlsoap.org/wsdl/soap/',
            'xsd': 'http://www.w3.org/2001/XMLSchema'
        }
        
        # 3. Extract schema for the specified operation
        self.update_state(
            state='PROGRESS',
            meta={'status': f'Extracting schema for operation {operation}...', 'progress': 60}
        )
        
        schema_fields = _parse_wsdl_operation(root, operation, namespaces)
        
        # 4. Save schema to database
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Saving schema...', 'progress': 90}
        )
        
        schema = _save_schema_to_db(
            db=db,
            endpoint_code=endpoint_code,
            endpoint_url=wsdl_url,
            protocol='SOAP',
            schema_fields=schema_fields,
            extraction_metadata={
                'wsdl_url': wsdl_url,
                'operation': operation,
                'namespace': root.get('targetNamespace', ''),
                'extraction_method': 'SOAP_WSDL'
            }
        )
        
        logger.info(f"SOAP schema extraction completed for {endpoint_code}, found {len(schema_fields)} fields")
        
        return {
            'status': 'success',
            'schema_id': str(schema.id),
            'endpoint_code': endpoint_code,
            'operation': operation,
            'fields_count': len(schema_fields),
            'required_fields': sum(1 for f in schema_fields if f.get('required')),
            'optional_fields': sum(1 for f in schema_fields if not f.get('required')),
            'extraction_timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"SOAP schema extraction failed for {endpoint_code}: {str(e)}")
        
        # Save error to database
        _save_schema_error(db, endpoint_code, wsdl_url, 'SOAP', str(e))
        
        return {
            'status': 'error',
            'endpoint_code': endpoint_code,
            'error': str(e),
            'error_type': type(e).__name__
        }
        
    finally:
        db.close()


# ========================================
# Generate Endpoint Template
# ========================================

@celery_app.task(
    bind=True,
    base=SchemaExtractionTask,
    name='oracle_fusion.schema_tasks.generate_endpoint_template'
)
def generate_endpoint_template(
    self,
    endpoint_id: str,
    include_optional_fields: bool = False
) -> Dict[str, Any]:
    """
    Generate a template payload from extracted schema.
    
    Creates a sample JSON/XML template with all fields
    that can be used for testing or as a starting point.
    
    Args:
        endpoint_id: Endpoint UUID
        include_optional_fields: Include optional fields in template
        
    Returns:
        Dict with template generation results
    """
    logger.info(f"Generating template for endpoint {endpoint_id}")
    
    db = next(get_platform_db())
    
    try:
        # Get endpoint
        endpoint = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == UUID(endpoint_id)
        ).first()
        
        if not endpoint:
            raise ValueError(f"Endpoint {endpoint_id} not found")
        
        # Get latest schema
        schema = db.query(OracleFusionSchema).filter(
            OracleFusionSchema.endpoint_code == endpoint.endpoint_code,
            OracleFusionSchema.is_latest == True
        ).first()
        
        if not schema:
            raise ValueError(f"No schema found for endpoint {endpoint.endpoint_code}")
        
        # Generate template based on protocol
        if endpoint.protocol == 'REST':
            template = _generate_rest_template(schema, include_optional_fields)
        else:  # SOAP
            template = _generate_soap_template(schema, include_optional_fields)
        
        # Save template to endpoint
        endpoint.sample_payload_template = template
        db.commit()
        
        logger.info(f"Template generated successfully for {endpoint.endpoint_code}")
        
        return {
            'status': 'success',
            'endpoint_id': endpoint_id,
            'endpoint_code': endpoint.endpoint_code,
            'template': template,
            'fields_included': len(template.keys()) if isinstance(template, dict) else 0
        }
        
    except Exception as e:
        logger.error(f"Template generation failed: {str(e)}")
        
        return {
            'status': 'error',
            'endpoint_id': endpoint_id,
            'error': str(e),
            'error_type': type(e).__name__
        }
        
    finally:
        db.close()


# ========================================
# Helper Functions
# ========================================

def _is_field_required(attr: Dict[str, Any]) -> bool:
    """
    Determine if an Oracle /describe field is required using multiple indicators.

    Oracle Fusion REST /describe may express mandatory-ness via:
      - required: true / "true" / "Y"
      - nullable: false / "false" / "N"  (NOT nullable → required)
      - minLength > 0 (non-empty constraint on strings)
      - properties.required / properties.nullable (nested)
    """
    # 1. Explicit 'required' flag
    req = attr.get('required', attr.get('Required'))
    if req is not None:
        if isinstance(req, bool):
            if req:
                return True
        elif str(req).lower() in ('true', 'y', 'yes', '1'):
            return True

    # 2. nullable: false → field is required
    nullable = attr.get('nullable', attr.get('Nullable'))
    if nullable is not None:
        if isinstance(nullable, bool):
            if not nullable:
                return True
        elif str(nullable).lower() in ('false', 'n', 'no', '0'):
            return True

    # 3. minLength > 0 (Oracle sometimes uses this for mandatory strings)
    min_len = attr.get('minLength', attr.get('MinLength'))
    if min_len is not None:
        try:
            if int(min_len) > 0:
                return True
        except (ValueError, TypeError):
            pass

    # 4. Nested 'properties' dict (some Oracle describe variants)
    props = attr.get('properties', attr.get('Properties'))
    if isinstance(props, dict):
        if _is_field_required(props):
            return True

    return False


def _parse_describe_response(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Parse Oracle Fusion /describe endpoint response for field metadata.

    Oracle /describe returns a structure like:
    {
        "Resources": {
            "ResourceName": {
                "attributes": [
                    {"name": "Supplier", "type": "string", "updatable": true, ...},
                    ...
                ],
                "children": { ... }
            }
        }
    }
    """
    fields = []

    try:
        # Navigate to the resource attributes
        # Oracle /describe can have different structures
        resources = data.get('Resources', data.get('resources', {}))

        if isinstance(resources, dict):
            for resource_name, resource_def in resources.items():
                if isinstance(resource_def, dict):
                    attributes = resource_def.get('attributes', resource_def.get('Attributes', []))

                    if isinstance(attributes, list):
                        for attr in attributes:
                            if isinstance(attr, dict):
                                fields.append({
                                    'field_name': attr.get('name', attr.get('Name', '')),
                                    'data_type': _map_oracle_type(attr.get('type', attr.get('Type', 'string'))),
                                    'required': _is_field_required(attr),
                                    'nullable': attr.get('nullable', attr.get('Nullable')),
                                    'insertable': attr.get('insertable', False),
                                    'updatable': attr.get('updatable', attr.get('Updatable', True)),
                                    'max_length': attr.get('maxLength', attr.get('MaxLength')),
                                    'description': attr.get('title', attr.get('Title', '')),
                                    'source': 'describe'
                                })

        # Also handle flat attribute list at top level
        if not fields:
            attributes = data.get('attributes', data.get('Attributes', []))
            if isinstance(attributes, list):
                for attr in attributes:
                    if isinstance(attr, dict):
                        fields.append({
                            'field_name': attr.get('name', attr.get('Name', '')),
                            'data_type': _map_oracle_type(attr.get('type', attr.get('Type', 'string'))),
                            'required': _is_field_required(attr),
                            'nullable': attr.get('nullable', attr.get('Nullable')),
                            'insertable': attr.get('insertable', False),
                            'updatable': attr.get('updatable', attr.get('Updatable', True)),
                            'max_length': attr.get('maxLength', attr.get('MaxLength')),
                            'description': attr.get('title', attr.get('Title', '')),
                            'source': 'describe'
                        })
        
        # If still no fields, try to extract from any nested structure
        if not fields:
            fields = _extract_fields_recursive(data)
            
    except Exception as e:
        logger.warning(f"Failed to parse /describe response: {e}")
    
    logger.info(f"Parsed {len(fields)} fields from /describe response")
    return fields


def _map_oracle_type(oracle_type: str) -> str:
    """Map Oracle Fusion data types to standard types."""
    oracle_type = str(oracle_type).lower()
    
    type_mapping = {
        'string': 'string',
        'number': 'number',
        'integer': 'integer',
        'boolean': 'boolean',
        'date': 'date',
        'datetime': 'datetime',
        'object': 'object',
        'array': 'array',
        'decimal': 'number',
        'long': 'integer',
        'double': 'number',
        'float': 'number',
    }
    
    return type_mapping.get(oracle_type, 'string')


def _extract_fields_recursive(data: Dict[str, Any], prefix: str = '') -> List[Dict[str, Any]]:
    """Recursively extract field-like structures from describe data."""
    fields = []

    for key, value in data.items():
        if key.lower() in ('links', 'actions', 'metadata'):
            continue

        if isinstance(value, dict):
            # Check if this looks like a field definition
            if 'type' in value or 'Type' in value or 'name' in value:
                fields.append({
                    'field_name': value.get('name', key),
                    'data_type': _map_oracle_type(value.get('type', value.get('Type', 'string'))),
                    'required': _is_field_required(value),
                    'description': value.get('title', value.get('description', '')),
                    'source': 'describe_recursive'
                })
            else:
                # Recurse into nested dicts
                fields.extend(_extract_fields_recursive(value, f"{prefix}{key}."))
        elif isinstance(value, list) and value and isinstance(value[0], dict):
            # List of attribute-like objects
            for item in value:
                if 'name' in item or 'Name' in item:
                    fields.append({
                        'field_name': item.get('name', item.get('Name', '')),
                        'data_type': _map_oracle_type(item.get('type', item.get('Type', 'string'))),
                        'required': _is_field_required(item),
                        'description': item.get('title', item.get('Title', '')),
                        'source': 'describe_recursive'
                    })

    return fields


def _parse_options_response(response: requests.Response) -> List[Dict[str, Any]]:
    """Parse OPTIONS response for field metadata."""
    fields = []
    
    try:
        # Try to parse JSON response
        if 'application/json' in response.headers.get('Content-Type', ''):
            data = response.json()
            
            # Look for common metadata structures
            if 'properties' in data:
                for field_name, field_meta in data['properties'].items():
                    fields.append({
                        'field_name': field_name,
                        'data_type': field_meta.get('type', 'string'),
                        'required': field_name in data.get('required', []),
                        'max_length': field_meta.get('maxLength'),
                        'description': field_meta.get('description', '')
                    })
                    
    except Exception as e:
        logger.warning(f"Failed to parse OPTIONS response: {e}")
    
    return fields


def _extract_fields_from_sample(sample_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract field metadata from sample data."""
    fields = []
    
    for field_name, field_value in sample_data.items():
        # Infer data type from value
        data_type = type(field_value).__name__
        if data_type == 'int':
            data_type = 'integer'
        elif data_type == 'float':
            data_type = 'number'
        elif data_type == 'dict':
            data_type = 'object'
        elif data_type == 'list':
            data_type = 'array'
        else:
            data_type = 'string'
        
        fields.append({
            'field_name': field_name,
            'data_type': data_type,
            'required': False,  # Cannot determine from sample data alone
            'sample_value': str(field_value)[:100] if field_value else None
        })
    
    return fields


def _merge_field_metadata(fields: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Merge duplicate fields and combine metadata."""
    field_map = {}
    
    for field in fields:
        field_name = field['field_name']
        
        if field_name not in field_map:
            field_map[field_name] = field
        else:
            # Merge metadata
            existing = field_map[field_name]
            
            # Prefer more specific data types
            if field.get('data_type') and field['data_type'] != 'string':
                existing['data_type'] = field['data_type']
            
            # Required if any source says required
            if field.get('required'):
                existing['required'] = True
            
            # Merge descriptions
            if field.get('description') and not existing.get('description'):
                existing['description'] = field['description']
    
    return list(field_map.values())


def _parse_wsdl_operation(root, operation: str, namespaces: Dict[str, str]) -> List[Dict[str, Any]]:
    """Parse WSDL to extract fields for a specific operation."""
    fields = []
    
    try:
        # Find the operation's message
        # This is a simplified parser - production would need more robust WSDL parsing
        
        # Find operation in portType
        operations = root.findall('.//wsdl:portType/wsdl:operation', namespaces)
        
        for op in operations:
            if op.get('name') == operation:
                # Get input message
                input_elem = op.find('wsdl:input', namespaces)
                if input_elem is not None:
                    message_name = input_elem.get('message', '').split(':')[-1]
                    
                    # Find message definition
                    message = root.find(f'.//wsdl:message[@name="{message_name}"]', namespaces)
                    
                    if message is not None:
                        # Get parts (parameters)
                        parts = message.findall('wsdl:part', namespaces)
                        
                        for part in parts:
                            fields.append({
                                'field_name': part.get('name', ''),
                                'data_type': part.get('type', '').split(':')[-1],
                                'required': True,  # SOAP parameters usually required
                                'description': ''
                            })
                
                break
        
    except Exception as e:
        logger.error(f"Failed to parse WSDL: {e}")
    
    return fields


def _classify_schema_fields(
    schema_fields: List[Dict[str, Any]],
    raw_describe_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Classify extracted fields into writable (POST-insertable),
    updatable (PATCH), and read_only (GET-only) lists.

    Uses the 'updatable' flag from /describe attributes when available.
    Falls back to heuristics: fields ending in Id/Number/Date and not
    marked updatable are likely read-only response fields.
    """
    writable: List[Dict[str, Any]] = []
    read_only: List[Dict[str, Any]] = []

    # If we have raw /describe data, use attribute-level insertable/updatable flags
    if raw_describe_data:
        # Navigate to the first resource's attributes
        resources = raw_describe_data.get('Resources', raw_describe_data.get('resources', {}))
        attrs: Any = []
        if isinstance(resources, dict):
            for _rname, rdef in resources.items():
                if isinstance(rdef, dict):
                    attrs = rdef.get('attributes', rdef.get('Attributes', []))
                    break
        if not attrs:
            attrs = raw_describe_data.get('attributes', raw_describe_data.get('Attributes', []))

        if isinstance(attrs, list):
            for attr in attrs:
                if not isinstance(attr, dict):
                    continue
                field_info = {
                    'name': attr.get('name', attr.get('Name', '')),
                    'type': attr.get('type', attr.get('Type', 'string')),
                    'required': _is_field_required(attr),
                    'insertable': attr.get('insertable', False),
                    'updatable': attr.get('updatable', attr.get('Updatable', False)),
                    'readOnly': attr.get('readOnly', False),
                    'max_length': attr.get('maxLength', attr.get('MaxLength')),
                    'title': attr.get('title', attr.get('Title', '')),
                }
                is_insertable = attr.get('insertable', False)
                is_updatable = attr.get('updatable', attr.get('Updatable', False))
                is_read_only_flag = attr.get('readOnly', False)

                if is_insertable:
                    writable.append(field_info)
                if is_read_only_flag or (not is_insertable and not is_updatable):
                    read_only.append(field_info)
        elif isinstance(attrs, dict):
            for name, info in attrs.items():
                if not isinstance(info, dict):
                    info = {}
                field_info = {
                    'name': name,
                    'type': info.get('type', 'string'),
                    'required': _is_field_required(info),
                    'insertable': info.get('insertable', False),
                    'updatable': info.get('updatable', False),
                    'readOnly': info.get('readOnly', False),
                    'max_length': info.get('maxLength'),
                    'title': info.get('title', ''),
                }
                is_insertable = info.get('insertable', False)
                is_updatable = info.get('updatable', False)
                is_read_only_flag = info.get('readOnly', False)

                if is_insertable:
                    writable.append(field_info)
                if is_read_only_flag or (not is_insertable and not is_updatable):
                    read_only.append(field_info)

        if writable or read_only:
            return {'writable': writable, 'read_only': read_only}

    # Fallback: use the updatable flag from parsed fields
    for f in schema_fields:
        field_info = {
            'name': f.get('field_name', ''),
            'type': f.get('data_type', 'string'),
            'required': f.get('required', False),
            'max_length': f.get('max_length'),
            'description': f.get('description', ''),
        }
        updatable = f.get('updatable')
        if updatable is True:
            writable.append(field_info)
        elif updatable is False:
            read_only.append(field_info)
        else:
            # Unknown — include in writable by default
            writable.append(field_info)

    return {'writable': writable, 'read_only': read_only}


def _save_schema_to_db(
    db: Session,
    endpoint_code: str,
    endpoint_url: str,
    protocol: str,
    schema_fields: List[Dict[str, Any]],
    extraction_metadata: Dict[str, Any],
    raw_describe_data: Optional[Dict[str, Any]] = None,
) -> OracleFusionSchema:
    """Save extracted schema to database."""

    # Mark previous schemas as not latest
    db.query(OracleFusionSchema).filter(
        OracleFusionSchema.endpoint_code == endpoint_code
    ).update({'is_latest': False})

    # Separate required vs optional fields
    required_fields = {f['field_name']: f for f in schema_fields if f.get('required')}
    optional_fields = {f['field_name']: f for f in schema_fields if not f.get('required')}

    # Build fields dict keyed by field_name
    fields_dict = {f['field_name']: f for f in schema_fields}

    # Classify fields into writable / read_only for capture config
    classified = _classify_schema_fields(schema_fields, raw_describe_data)

    # Create new schema with correct column names
    schema = OracleFusionSchema(
        endpoint_code=endpoint_code,
        endpoint_url=endpoint_url,
        protocol=protocol,
        extraction_method=extraction_metadata.get('extraction_method', 'REST_DESCRIBE'),
        raw_schema={
            'fields': schema_fields,
            'metadata': extraction_metadata
        },
        fields=fields_dict,
        required_fields=required_fields if required_fields else None,
        optional_fields=optional_fields if optional_fields else None,
        writable_fields=classified['writable'] or None,
        read_only_fields=classified['read_only'] or None,
        extraction_timestamp=datetime.utcnow(),
        extraction_success=True,
        is_latest=True
    )

    db.add(schema)
    db.commit()
    db.refresh(schema)

    return schema


def _save_schema_error(db: Session, endpoint_code: str, endpoint_url: str, protocol: str, error: str):
    """Save schema extraction error to database."""
    
    schema = OracleFusionSchema(
        endpoint_code=endpoint_code,
        endpoint_url=endpoint_url,
        protocol=protocol,
        raw_schema={'error': error},
        fields={},
        extraction_timestamp=datetime.utcnow(),
        extraction_success=False,
        extraction_error=error,
        is_latest=False
    )
    
    db.add(schema)
    db.commit()


def _generate_rest_template(schema: OracleFusionSchema, include_optional: bool) -> Dict[str, Any]:
    """Generate REST JSON template from schema."""
    template = {}
    
    fields = schema.raw_schema.get('fields', []) if schema.raw_schema else []
    
    for field in fields:
        field_name = field['field_name']
        
        # Skip optional fields if not requested
        if not include_optional and not field.get('required'):
            continue
        
        # Generate sample value based on data type
        data_type = field.get('data_type', 'string')
        
        if data_type == 'string':
            template[field_name] = field.get('sample_value', f'<{field_name}>')
        elif data_type == 'integer':
            template[field_name] = 0
        elif data_type == 'number':
            template[field_name] = 0.0
        elif data_type == 'boolean':
            template[field_name] = False
        elif data_type == 'array':
            template[field_name] = []
        elif data_type == 'object':
            template[field_name] = {}
        else:
            template[field_name] = None
    
    return template


def _generate_soap_template(schema: OracleFusionSchema, include_optional: bool) -> str:
    """Generate SOAP XML template from schema."""
    fields = schema.raw_schema.get('fields', []) if schema.raw_schema else []
    
    # Build XML string
    xml_parts = ['<?xml version="1.0" encoding="UTF-8"?>']
    xml_parts.append('<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/">')
    xml_parts.append('  <soapenv:Body>')
    xml_parts.append(f'    <operation>')
    
    for field in fields:
        if not include_optional and not field.get('required'):
            continue
        
        field_name = field['field_name']
        xml_parts.append(f'      <{field_name}></{field_name}>')
    
    xml_parts.append('    </operation>')
    xml_parts.append('  </soapenv:Body>')
    xml_parts.append('</soapenv:Envelope>')
    
    return '\n'.join(xml_parts)
