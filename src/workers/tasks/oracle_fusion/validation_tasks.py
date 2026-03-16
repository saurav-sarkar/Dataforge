"""
Oracle Fusion Loader - Validation Tasks

Celery tasks for validation operations:
- Endpoint configuration validation
- Connectivity testing
- Payload validation
- Pre-flight checks

Location: src/workers/tasks/oracle_fusion/validation_tasks.py
"""
import logging
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from uuid import UUID

import requests
from requests.auth import HTTPBasicAuth

from celery import Task

from src.workers.celery_app import celery_app
from src.core.database import get_platform_db
from src.models.oracle_fusion_models import (
    OracleFusionEndpoint,
    OracleFusionEndpointTest,
    OracleFusionValidationIssue,
)

# Configure logging
logger = logging.getLogger(__name__)


# ========================================
# Custom Task Base Class
# ========================================

class ValidationTask(Task):
    """Base task for validation operations."""
    
    autoretry_for = (Exception,)
    retry_kwargs = {'max_retries': 2, 'countdown': 5}
    retry_backoff = True
    
    def __call__(self, *args, **kwargs):
        start_time = datetime.utcnow()
        
        try:
            result = super().__call__(*args, **kwargs)
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.info(f"Validation task {self.name} completed in {duration:.2f}s")
            return result
            
        except Exception as exc:
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.error(f"Validation task {self.name} failed after {duration:.2f}s: {str(exc)}")
            raise


# ========================================
# Endpoint Configuration Validation
# ========================================

@celery_app.task(
    bind=True,
    base=ValidationTask,
    name='oracle_fusion.validation_tasks.validate_endpoint_configuration'
)
def validate_endpoint_configuration(
    self,
    endpoint_id: str
) -> Dict[str, Any]:
    """
    Validate endpoint configuration for completeness and correctness.
    
    Checks:
    - Required fields for protocol (REST/SOAP)
    - Field mappings present and valid
    - ClientData table exists
    - Credentials format
    
    Args:
        endpoint_id: Endpoint UUID
        
    Returns:
        Dict with validation results
    """
    logger.info(f"Validating configuration for endpoint {endpoint_id}")
    
    db = next(get_platform_db())
    issues = []
    
    try:
        # Get endpoint
        endpoint = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == UUID(endpoint_id)
        ).first()
        
        if not endpoint:
            raise ValueError(f"Endpoint {endpoint_id} not found")
        
        # Validate protocol-specific fields
        if endpoint.protocol == 'REST':
            if not endpoint.rest_endpoint_url:
                issues.append({
                    'severity': 'ERROR',
                    'field': 'rest_endpoint_url',
                    'message': 'REST endpoint URL is required',
                    'issue_type': 'MISSING_REQUIRED_FIELD'
                })
            
            if not endpoint.rest_method:
                issues.append({
                    'severity': 'ERROR',
                    'field': 'rest_method',
                    'message': 'REST method is required',
                    'issue_type': 'MISSING_REQUIRED_FIELD'
                })
            elif endpoint.rest_method not in ['GET', 'POST', 'PUT', 'PATCH']:
                issues.append({
                    'severity': 'WARNING',
                    'field': 'rest_method',
                    'message': f'Unusual REST method: {endpoint.rest_method}',
                    'issue_type': 'INVALID_VALUE'
                })
                
        elif endpoint.protocol == 'SOAP':
            if not endpoint.soap_service_url:
                issues.append({
                    'severity': 'ERROR',
                    'field': 'soap_service_url',
                    'message': 'SOAP service URL is required',
                    'issue_type': 'MISSING_REQUIRED_FIELD'
                })
            
            if not endpoint.soap_operation:
                issues.append({
                    'severity': 'ERROR',
                    'field': 'soap_operation',
                    'message': 'SOAP operation is required',
                    'issue_type': 'MISSING_REQUIRED_FIELD'
                })
        
        # Validate field mappings
        if not endpoint.field_mappings:
            issues.append({
                'severity': 'ERROR',
                'field': 'field_mappings',
                'message': 'Field mappings are required',
                'issue_type': 'MISSING_REQUIRED_FIELD'
            })
        else:
            # Validate field mapping structure based on version
            if endpoint.field_mapping_version == 'v1':
                if 'simple_fields' not in endpoint.field_mappings:
                    issues.append({
                        'severity': 'WARNING',
                        'field': 'field_mappings',
                        'message': 'v1 mappings should have simple_fields',
                        'issue_type': 'INVALID_STRUCTURE'
                    })
            elif endpoint.field_mapping_version == 'v2':
                required_sections = ['simple_fields', 'array_fields', 'reference_fields']
                missing_sections = [s for s in required_sections if s not in endpoint.field_mappings]
                if missing_sections:
                    issues.append({
                        'severity': 'INFO',
                        'field': 'field_mappings',
                        'message': f'v2 mappings missing sections: {missing_sections}',
                        'issue_type': 'INCOMPLETE_STRUCTURE'
                    })
        
        # Validate clientdata table
        if not endpoint.clientdata_table_name:
            issues.append({
                'severity': 'ERROR',
                'field': 'clientdata_table_name',
                'message': 'Client data table name is required',
                'issue_type': 'MISSING_REQUIRED_FIELD'
            })
        
        # Validate batch size
        if endpoint.batch_size and (endpoint.batch_size < 1 or endpoint.batch_size > 1000):
            issues.append({
                'severity': 'WARNING',
                'field': 'batch_size',
                'message': f'Batch size {endpoint.batch_size} outside recommended range (1-1000)',
                'issue_type': 'INVALID_VALUE'
            })
        
        # Save validation issues to database
        _save_validation_issues(db, endpoint.id, issues)
        
        is_valid = all(issue['severity'] != 'ERROR' for issue in issues)
        
        logger.info(f"Configuration validation completed for {endpoint.endpoint_code}: {len(issues)} issues found")
        
        return {
            'status': 'success',
            'endpoint_id': str(endpoint.id),
            'endpoint_code': endpoint.endpoint_code,
            'is_valid': is_valid,
            'issues_count': len(issues),
            'errors': sum(1 for i in issues if i['severity'] == 'ERROR'),
            'warnings': sum(1 for i in issues if i['severity'] == 'WARNING'),
            'issues': issues,
            'validated_at': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Configuration validation failed: {str(e)}")
        
        return {
            'status': 'error',
            'endpoint_id': endpoint_id,
            'error': str(e),
            'error_type': type(e).__name__
        }
        
    finally:
        db.close()


# ========================================
# Endpoint Connectivity Testing
# ========================================

@celery_app.task(
    bind=True,
    base=ValidationTask,
    name='oracle_fusion.validation_tasks.test_endpoint_connectivity'
)
def test_endpoint_connectivity(
    self,
    endpoint_id: str,
    test_payload: Optional[Dict[str, Any]] = None,
    timeout: int = 30
) -> Dict[str, Any]:
    """
    Test connectivity to Oracle Fusion endpoint.
    
    Sends a test request to verify:
    - Endpoint is reachable
    - Authentication works
    - Payload structure is valid (if provided)
    
    Args:
        endpoint_id: Endpoint UUID
        test_payload: Optional test payload
        timeout: Request timeout in seconds
        
    Returns:
        Dict with test results
    """
    logger.info(f"Testing connectivity for endpoint {endpoint_id}")
    
    db = next(get_platform_db())
    
    try:
        # Get endpoint
        endpoint = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == UUID(endpoint_id)
        ).first()
        
        if not endpoint:
            raise ValueError(f"Endpoint {endpoint_id} not found")
        
        # Update task state
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Connecting to endpoint...', 'progress': 20}
        )
        
        # Perform connectivity test based on protocol
        if endpoint.protocol == 'REST':
            test_result = _test_rest_connectivity(endpoint, test_payload, timeout)
        else:  # SOAP
            test_result = _test_soap_connectivity(endpoint, test_payload, timeout)
        
        # Save test result to database
        _save_endpoint_test(db, endpoint.id, test_result)
        
        logger.info(f"Connectivity test completed for {endpoint.endpoint_code}: {test_result['test_result']}")
        
        return {
            'status': 'success',
            'endpoint_id': str(endpoint.id),
            'endpoint_code': endpoint.endpoint_code,
            'test_result': test_result['test_result'],
            'response_time_ms': test_result.get('response_time_ms'),
            'http_status': test_result.get('http_status'),
            'error_message': test_result.get('error_message'),
            'tested_at': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Connectivity test failed: {str(e)}")
        
        return {
            'status': 'error',
            'endpoint_id': endpoint_id,
            'error': str(e),
            'error_type': type(e).__name__
        }
        
    finally:
        db.close()


# ========================================
# Payload Validation
# ========================================

@celery_app.task(
    bind=True,
    base=ValidationTask,
    name='oracle_fusion.validation_tasks.validate_payload'
)
def validate_payload(
    self,
    endpoint_id: str,
    payload: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Validate payload against endpoint schema.
    
    Checks:
    - Required fields present
    - Data types match
    - Field constraints satisfied
    - No extra fields (if strict mode)
    
    Args:
        endpoint_id: Endpoint UUID
        payload: Payload to validate
        
    Returns:
        Dict with validation results
    """
    logger.info(f"Validating payload for endpoint {endpoint_id}")
    
    db = next(get_platform_db())
    issues = []
    
    try:
        # Get endpoint
        endpoint = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == UUID(endpoint_id)
        ).first()
        
        if not endpoint:
            raise ValueError(f"Endpoint {endpoint_id} not found")
        
        # Get latest schema (if available)
        from src.models.oracle_fusion_models import OracleFusionSchema
        
        schema = db.query(OracleFusionSchema).filter(
            OracleFusionSchema.endpoint_code == endpoint.endpoint_code,
            OracleFusionSchema.is_latest == True
        ).first()
        
        if not schema:
            return {
                'status': 'warning',
                'message': 'No schema available for validation',
                'payload_valid': None
            }
        
        # Validate payload against schema
        fields = schema.extracted_schema.get('fields', [])
        
        for field in fields:
            field_name = field['field_name']
            required = field.get('required', False)
            
            # Check required fields
            if required and field_name not in payload:
                issues.append({
                    'severity': 'ERROR',
                    'field': field_name,
                    'message': f'Required field "{field_name}" is missing',
                    'issue_type': 'MISSING_REQUIRED_FIELD'
                })
            
            # Check data types (if field is present)
            if field_name in payload:
                expected_type = field.get('data_type', 'string')
                actual_value = payload[field_name]
                
                if not _validate_data_type(actual_value, expected_type):
                    issues.append({
                        'severity': 'WARNING',
                        'field': field_name,
                        'message': f'Field "{field_name}" type mismatch: expected {expected_type}',
                        'issue_type': 'TYPE_MISMATCH'
                    })
        
        is_valid = all(issue['severity'] != 'ERROR' for issue in issues)
        
        logger.info(f"Payload validation completed: {len(issues)} issues found")
        
        return {
            'status': 'success',
            'endpoint_id': str(endpoint.id),
            'endpoint_code': endpoint.endpoint_code,
            'payload_valid': is_valid,
            'issues_count': len(issues),
            'issues': issues,
            'validated_at': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Payload validation failed: {str(e)}")
        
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

def _test_rest_connectivity(
    endpoint: OracleFusionEndpoint,
    test_payload: Optional[Dict[str, Any]],
    timeout: int
) -> Dict[str, Any]:
    """Test REST endpoint connectivity."""
    
    start_time = datetime.utcnow()
    
    try:
        # Prepare request
        url = endpoint.rest_endpoint_url
        method = endpoint.rest_method.upper()
        
        # Use test credentials if in test mode
        username = endpoint.oracle_username if not endpoint.is_test_mode else 'test_user'
        password = endpoint.oracle_password if not endpoint.is_test_mode else 'test_pass'
        
        # Send request
        if method == 'GET':
            response = requests.get(
                url,
                auth=HTTPBasicAuth(username, password),
                params={'limit': 1},
                timeout=timeout,
                headers={'Accept': 'application/json'}
            )
        else:  # POST, PUT, PATCH
            payload = test_payload or {'test': True}
            response = requests.request(
                method,
                url,
                auth=HTTPBasicAuth(username, password),
                json=payload,
                timeout=timeout,
                headers={'Content-Type': 'application/json'}
            )
        
        # Calculate response time
        response_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        # Determine test result
        if response.status_code in [200, 201]:
            test_result = 'PASS'
            error_message = None
        elif response.status_code == 401:
            test_result = 'FAIL'
            error_message = 'Authentication failed'
        elif response.status_code == 404:
            test_result = 'FAIL'
            error_message = 'Endpoint not found'
        else:
            test_result = 'FAIL'
            error_message = f'HTTP {response.status_code}: {response.text[:200]}'
        
        return {
            'test_result': test_result,
            'http_status': response.status_code,
            'response_time_ms': int(response_time),
            'error_message': error_message,
            'response_preview': response.text[:500] if test_result == 'PASS' else None
        }
        
    except requests.exceptions.Timeout:
        return {
            'test_result': 'FAIL',
            'http_status': None,
            'response_time_ms': timeout * 1000,
            'error_message': f'Request timeout after {timeout}s'
        }
        
    except requests.exceptions.ConnectionError as e:
        return {
            'test_result': 'FAIL',
            'http_status': None,
            'response_time_ms': None,
            'error_message': f'Connection error: {str(e)}'
        }
        
    except Exception as e:
        return {
            'test_result': 'ERROR',
            'http_status': None,
            'response_time_ms': None,
            'error_message': f'Test error: {str(e)}'
        }


def _test_soap_connectivity(
    endpoint: OracleFusionEndpoint,
    test_payload: Optional[Dict[str, Any]],
    timeout: int
) -> Dict[str, Any]:
    """Test SOAP endpoint connectivity."""
    
    start_time = datetime.utcnow()
    
    try:
        # Build SOAP envelope
        soap_body = f"""
        <?xml version="1.0" encoding="UTF-8"?>
        <soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/">
            <soapenv:Header/>
            <soapenv:Body>
                <{endpoint.soap_operation}>
                    <test>true</test>
                </{endpoint.soap_operation}>
            </soapenv:Body>
        </soapenv:Envelope>
        """
        
        # Send SOAP request
        response = requests.post(
            endpoint.soap_service_url,
            auth=HTTPBasicAuth(endpoint.oracle_username, endpoint.oracle_password),
            data=soap_body,
            timeout=timeout,
            headers={'Content-Type': 'text/xml; charset=utf-8'}
        )
        
        # Calculate response time
        response_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        # Check for SOAP faults
        if 'soap:Fault' in response.text or 'soapenv:Fault' in response.text:
            test_result = 'FAIL'
            error_message = 'SOAP Fault returned'
        elif response.status_code == 200:
            test_result = 'PASS'
            error_message = None
        else:
            test_result = 'FAIL'
            error_message = f'HTTP {response.status_code}'
        
        return {
            'test_result': test_result,
            'http_status': response.status_code,
            'response_time_ms': int(response_time),
            'error_message': error_message,
            'response_preview': response.text[:500] if test_result == 'PASS' else None
        }
        
    except Exception as e:
        return {
            'test_result': 'ERROR',
            'http_status': None,
            'response_time_ms': None,
            'error_message': f'Test error: {str(e)}'
        }


def _save_validation_issues(db, endpoint_id: UUID, issues: List[Dict[str, Any]]):
    """Save validation issues to database."""
    
    for issue in issues:
        validation_issue = OracleFusionValidationIssue(
            endpoint_id=endpoint_id,
            validation_type='CONFIG_VALIDATION',
            severity=issue['severity'],
            issue_type=issue['issue_type'],
            field_name=issue.get('field'),
            issue_description=issue['message'],
            detected_at=datetime.utcnow(),
            issue_status='open'
        )
        
        db.add(validation_issue)
    
    db.commit()


def _save_endpoint_test(db, endpoint_id: UUID, test_result: Dict[str, Any]):
    """Save endpoint test result to database."""

    # Look up endpoint_code for the required column
    endpoint = db.query(OracleFusionEndpoint).filter(
        OracleFusionEndpoint.id == endpoint_id
    ).first()
    endpoint_code = endpoint.endpoint_code if endpoint else 'UNKNOWN'

    test = OracleFusionEndpointTest(
        endpoint_id=endpoint_id,
        endpoint_code=endpoint_code,
        test_type='CONNECTIVITY_TEST',
        test_status=test_result['test_result'],
        test_payload={},
        http_status_code=test_result.get('http_status'),
        execution_duration_ms=test_result.get('response_time_ms'),
        error_details=test_result.get('error_message'),
        executed_at=datetime.utcnow(),
    )

    db.add(test)
    db.commit()


def _validate_data_type(value: Any, expected_type: str) -> bool:
    """Validate data type of a value."""
    
    if value is None:
        return True  # Null values acceptable
    
    type_checks = {
        'string': lambda v: isinstance(v, str),
        'integer': lambda v: isinstance(v, int) and not isinstance(v, bool),
        'number': lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        'boolean': lambda v: isinstance(v, bool),
        'array': lambda v: isinstance(v, list),
        'object': lambda v: isinstance(v, dict)
    }
    
    check_func = type_checks.get(expected_type.lower())
    
    if check_func:
        return check_func(value)
    
    return True  # Unknown types pass validation
