"""
Oracle Fusion Loader - Data Load Tasks

Celery tasks for data loading orchestration:
- Single record load
- Batch processing
- Parallel execution
- Reference data capture
- Error recovery

Location: src/workers/tasks/oracle_fusion/load_tasks.py
"""
import logging
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from uuid import UUID

import requests
from requests.auth import HTTPBasicAuth
from sqlalchemy import text

from celery import Task, group, chain

from src.workers.celery_app import celery_app
from src.core.database import get_platform_db, get_client_data_db
from src.models.oracle_fusion_models import (
    OracleFusionEndpoint,
    OracleFusionLoadExecution,
    OracleFusionLoadDetail,
    OracleFusionReferenceData,
)

# Configure logging
logger = logging.getLogger(__name__)


# ========================================
# Custom Task Base Class
# ========================================

class LoadTask(Task):
    """Base task for data load operations."""
    
    autoretry_for = (requests.exceptions.RequestException,)
    retry_kwargs = {'max_retries': 3, 'countdown': 10}
    retry_backoff = True
    retry_backoff_max = 600
    retry_jitter = True
    
    def __call__(self, *args, **kwargs):
        start_time = datetime.utcnow()
        
        try:
            result = super().__call__(*args, **kwargs)
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.info(f"Load task {self.name} completed in {duration:.2f}s")
            return result
            
        except Exception as exc:
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.error(f"Load task {self.name} failed after {duration:.2f}s: {str(exc)}")
            raise


# ========================================
# Single Record Load
# ========================================

@celery_app.task(
    bind=True,
    base=LoadTask,
    name='oracle_fusion.load_tasks.load_single_record'
)
def load_single_record(
    self,
    execution_id: str,
    endpoint_id: str,
    source_record_id: str,
    record_data: Dict[str, Any],
    retry_count: int = 0
) -> Dict[str, Any]:
    """
    Load a single record to Oracle Fusion.
    
    Args:
        execution_id: Load execution UUID
        endpoint_id: Endpoint UUID
        source_record_id: Source system record ID
        record_data: Record data from ClientData DB
        retry_count: Number of previous retry attempts
        
    Returns:
        Dict with load result
    """
    logger.info(f"Loading record {source_record_id} via endpoint {endpoint_id}")
    
    platform_db = next(get_platform_db())
    
    try:
        # Get endpoint configuration
        endpoint = platform_db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == UUID(endpoint_id)
        ).first()
        
        if not endpoint:
            raise ValueError(f"Endpoint {endpoint_id} not found")
        
        # Transform record data according to field mappings
        self.update_state(
            state='PROGRESS',
            meta={'status': f'Transforming record {source_record_id}...'}
        )
        
        payload = _transform_record(record_data, endpoint.field_mappings, endpoint.field_mapping_version)
        
        # Send to Oracle Fusion
        self.update_state(
            state='PROGRESS',
            meta={'status': f'Sending record {source_record_id} to Oracle...'}
        )
        
        if endpoint.protocol == 'REST':
            result = _send_rest_request(endpoint, payload)
        else:  # SOAP
            result = _send_soap_request(endpoint, payload)
        
        # Extract Oracle IDs from response
        oracle_ids = _extract_oracle_ids(result.get('response_data'), endpoint)
        
        # Save load detail
        load_detail = _save_load_detail(
            platform_db,
            execution_id=UUID(execution_id),
            source_record_id=source_record_id,
            load_status='success',
            http_status=result.get('http_status'),
            response_data=result.get('response_data'),
            oracle_ids=oracle_ids,
            retry_count=retry_count
        )
        
        # Save reference data if Oracle IDs captured
        if oracle_ids:
            _save_reference_data(
                platform_db,
                endpoint_code=endpoint.endpoint_code,
                source_record_id=source_record_id,
                oracle_ids=oracle_ids,
                source_data=record_data
            )
        
        logger.info(f"Successfully loaded record {source_record_id}, Oracle IDs: {oracle_ids}")
        
        return {
            'status': 'success',
            'source_record_id': source_record_id,
            'load_detail_id': str(load_detail.id),
            'oracle_ids': oracle_ids,
            'http_status': result.get('http_status')
        }
        
    except Exception as e:
        logger.error(f"Failed to load record {source_record_id}: {str(e)}")
        
        # Save error
        load_detail = _save_load_detail(
            platform_db,
            execution_id=UUID(execution_id),
            source_record_id=source_record_id,
            load_status='failed',
            error_message=str(e),
            retry_count=retry_count
        )
        
        return {
            'status': 'error',
            'source_record_id': source_record_id,
            'load_detail_id': str(load_detail.id),
            'error': str(e),
            'error_type': type(e).__name__
        }
        
    finally:
        platform_db.close()


# ========================================
# Batch Load
# ========================================

@celery_app.task(
    bind=True,
    base=LoadTask,
    name='oracle_fusion.load_tasks.load_batch_records'
)
def load_batch_records(
    self,
    execution_id: str,
    endpoint_id: str,
    record_batch: List[Dict[str, Any]],
    batch_number: int
) -> Dict[str, Any]:
    """
    Load a batch of records to Oracle Fusion.
    
    Processes multiple records in a single API call (if supported)
    or makes multiple calls efficiently.
    
    Args:
        execution_id: Load execution UUID
        endpoint_id: Endpoint UUID
        record_batch: List of records to load
        batch_number: Batch sequence number
        
    Returns:
        Dict with batch load results
    """
    logger.info(f"Loading batch {batch_number} with {len(record_batch)} records via endpoint {endpoint_id}")
    
    platform_db = next(get_platform_db())
    
    try:
        # Get endpoint configuration
        endpoint = platform_db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == UUID(endpoint_id)
        ).first()
        
        if not endpoint:
            raise ValueError(f"Endpoint {endpoint_id} not found")
        
        # Check if endpoint supports bulk operations
        supports_bulk = endpoint.supports_bulk_operations
        
        if supports_bulk:
            # Send all records in one request
            result = _load_batch_bulk(self, execution_id, endpoint, record_batch)
        else:
            # Load records one by one
            result = _load_batch_sequential(self, execution_id, endpoint, record_batch)
        
        logger.info(f"Batch {batch_number} completed: {result['success_count']}/{result['total_count']} successful")
        
        return {
            'status': 'success',
            'batch_number': batch_number,
            'total_count': result['total_count'],
            'success_count': result['success_count'],
            'failed_count': result['failed_count'],
            'results': result['results']
        }
        
    except Exception as e:
        logger.error(f"Batch {batch_number} failed: {str(e)}")
        
        return {
            'status': 'error',
            'batch_number': batch_number,
            'error': str(e),
            'error_type': type(e).__name__
        }
        
    finally:
        platform_db.close()


# ========================================
# Full Load Orchestration
# ========================================

@celery_app.task(
    bind=True,
    base=LoadTask,
    name='oracle_fusion.load_tasks.execute_full_load'
)
def execute_full_load(
    self,
    execution_id: str
) -> Dict[str, Any]:
    """
    Orchestrate a full data load execution.
    
    Steps:
    1. Get execution details
    2. Fetch records from ClientData DB
    3. Create batches
    4. Dispatch load tasks (serial or parallel)
    5. Monitor progress
    6. Update execution status
    
    Args:
        execution_id: Load execution UUID
        
    Returns:
        Dict with execution summary
    """
    logger.info(f"Starting full load execution {execution_id}")
    
    platform_db = next(get_platform_db())
    
    try:
        # Get execution
        execution = platform_db.query(OracleFusionLoadExecution).filter(
            OracleFusionLoadExecution.id == UUID(execution_id)
        ).first()
        
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")
        
        # Update status to running
        execution.status = 'running'
        execution.execution_started_at = datetime.utcnow()
        platform_db.commit()
        
        # Get endpoint
        endpoint = platform_db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == execution.endpoint_id
        ).first()
        
        # Fetch records from ClientData DB
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Fetching records from ClientData DB...', 'progress': 10}
        )
        
        records = _fetch_clientdata_records(
            table_name=endpoint.clientdata_table_name,
            filters=execution.data_filters
        )
        
        total_records = len(records)
        execution.total_records = total_records
        platform_db.commit()
        
        logger.info(f"Fetched {total_records} records for loading")
        
        # Create batches
        batch_size = endpoint.batch_size or 100
        batches = [records[i:i + batch_size] for i in range(0, total_records, batch_size)]
        
        logger.info(f"Created {len(batches)} batches (batch_size={batch_size})")
        
        # Dispatch load tasks
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Dispatching load tasks...', 'progress': 20}
        )
        
        if execution.execution_mode == 'parallel':
            # Parallel execution using Celery group
            job = group(
                load_batch_records.s(
                    execution_id=str(execution.id),
                    endpoint_id=str(endpoint.id),
                    record_batch=batch,
                    batch_number=i + 1
                )
                for i, batch in enumerate(batches)
            )
            
            result = job.apply_async()
            
            # Wait for completion (with timeout)
            batch_results = result.get(timeout=3600)  # 1 hour timeout
            
        else:
            # Serial execution
            batch_results = []
            
            for i, batch in enumerate(batches):
                self.update_state(
                    state='PROGRESS',
                    meta={
                        'status': f'Processing batch {i+1}/{len(batches)}...',
                        'progress': 20 + int((i / len(batches)) * 70)
                    }
                )
                
                result = load_batch_records(
                    execution_id=str(execution.id),
                    endpoint_id=str(endpoint.id),
                    record_batch=batch,
                    batch_number=i + 1
                )
                
                batch_results.append(result)
        
        # Aggregate results
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Finalizing execution...', 'progress': 95}
        )
        
        success_count = sum(r.get('success_count', 0) for r in batch_results)
        failed_count = sum(r.get('failed_count', 0) for r in batch_results)
        
        # Update execution
        execution.records_processed = success_count + failed_count
        execution.records_succeeded = success_count
        execution.records_failed = failed_count
        execution.execution_ended_at = datetime.utcnow()
        execution.status = 'completed' if failed_count == 0 else 'completed_with_errors'
        
        # Calculate duration
        if execution.execution_started_at:
            duration = (execution.execution_ended_at - execution.execution_started_at).total_seconds()
            execution.execution_duration_seconds = int(duration)
        
        platform_db.commit()
        
        logger.info(f"Full load execution {execution_id} completed: {success_count}/{total_records} successful")
        
        return {
            'status': 'success',
            'execution_id': str(execution.id),
            'total_records': total_records,
            'success_count': success_count,
            'failed_count': failed_count,
            'duration_seconds': execution.execution_duration_seconds,
            'execution_status': execution.status
        }
        
    except Exception as e:
        logger.error(f"Full load execution {execution_id} failed: {str(e)}")
        
        # Update execution status
        execution = platform_db.query(OracleFusionLoadExecution).filter(
            OracleFusionLoadExecution.id == UUID(execution_id)
        ).first()
        
        if execution:
            execution.status = 'failed'
            execution.error_summary = str(e)
            execution.execution_ended_at = datetime.utcnow()
            platform_db.commit()
        
        return {
            'status': 'error',
            'execution_id': execution_id,
            'error': str(e),
            'error_type': type(e).__name__
        }
        
    finally:
        platform_db.close()


# ========================================
# Helper Functions
# ========================================

def _transform_record(
    record_data: Dict[str, Any],
    field_mappings: Dict[str, Any],
    mapping_version: str
) -> Dict[str, Any]:
    """Transform record data according to field mappings."""
    
    payload = {}
    
    if mapping_version == 'v1':
        # Simple field-to-field mapping
        simple_fields = field_mappings.get('simple_fields', {})
        
        for oracle_field, source_field in simple_fields.items():
            if source_field in record_data:
                payload[oracle_field] = record_data[source_field]
                
    elif mapping_version == 'v2':
        # Complex mapping with arrays and references
        
        # Simple fields
        simple_fields = field_mappings.get('simple_fields', {})
        for oracle_field, source_field in simple_fields.items():
            if source_field in record_data:
                payload[oracle_field] = record_data[source_field]
        
        # Array fields
        array_fields = field_mappings.get('array_fields', {})
        for oracle_field, array_config in array_fields.items():
            # Array handling logic
            payload[oracle_field] = []
        
        # Reference fields
        reference_fields = field_mappings.get('reference_fields', {})
        for oracle_field, ref_config in reference_fields.items():
            # Reference data lookup
            pass
    
    return payload


def _send_rest_request(endpoint: OracleFusionEndpoint, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Send REST request to Oracle Fusion."""
    
    try:
        response = requests.request(
            method=endpoint.rest_method,
            url=endpoint.rest_endpoint_url,
            auth=HTTPBasicAuth(endpoint.oracle_username, endpoint.oracle_password),
            json=payload,
            timeout=30,
            headers={'Content-Type': 'application/json', 'Accept': 'application/json'}
        )
        
        response.raise_for_status()
        
        return {
            'success': True,
            'http_status': response.status_code,
            'response_data': response.json() if response.content else {}
        }
        
    except requests.exceptions.HTTPError as e:
        return {
            'success': False,
            'http_status': e.response.status_code if e.response else None,
            'error': str(e),
            'response_data': e.response.json() if e.response and e.response.content else {}
        }


def _send_soap_request(endpoint: OracleFusionEndpoint, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Send SOAP request to Oracle Fusion."""
    
    # Build SOAP envelope
    soap_body = _build_soap_envelope(endpoint.soap_operation, payload)
    
    try:
        response = requests.post(
            url=endpoint.soap_service_url,
            auth=HTTPBasicAuth(endpoint.oracle_username, endpoint.oracle_password),
            data=soap_body,
            timeout=30,
            headers={'Content-Type': 'text/xml; charset=utf-8'}
        )
        
        response.raise_for_status()
        
        return {
            'success': True,
            'http_status': response.status_code,
            'response_data': {'soap_response': response.text[:1000]}
        }
        
    except requests.exceptions.HTTPError as e:
        return {
            'success': False,
            'http_status': e.response.status_code if e.response else None,
            'error': str(e)
        }


def _build_soap_envelope(operation: str, payload: Dict[str, Any]) -> str:
    """Build SOAP XML envelope."""
    
    # Simple SOAP envelope builder
    fields_xml = '\n'.join(f'<{k}>{v}</{k}>' for k, v in payload.items())
    
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/">
    <soapenv:Body>
        <{operation}>
            {fields_xml}
        </{operation}>
    </soapenv:Body>
</soapenv:Envelope>"""


def _extract_oracle_ids(response_data: Dict[str, Any], endpoint: OracleFusionEndpoint) -> Optional[Dict[str, str]]:
    """Extract Oracle IDs from API response."""
    
    if not response_data:
        return None
    
    oracle_ids = {}
    
    # Common Oracle ID fields
    id_fields = ['PartyId', 'SupplierId', 'VendorId', 'PersonId', 'WorkerId', 'OrganizationId']
    
    for field in id_fields:
        if field in response_data:
            oracle_ids[field] = str(response_data[field])
    
    return oracle_ids if oracle_ids else None


def _fetch_clientdata_records(table_name: str, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Fetch records from ClientData DB."""
    
    clientdata_db = next(get_client_data_db())
    
    try:
        # Build query
        query = f"SELECT * FROM {table_name}"
        
        if filters:
            # Apply filters (simplified - production would use parameterized queries)
            where_clauses = [f"{k} = '{v}'" for k, v in filters.items()]
            query += f" WHERE {' AND '.join(where_clauses)}"
        
        # Execute query
        result = clientdata_db.execute(text(query))
        
        # Convert to list of dicts
        records = [dict(row._mapping) for row in result]
        
        return records
        
    finally:
        clientdata_db.close()


def _save_load_detail(
    db,
    execution_id: UUID,
    source_record_id: str,
    load_status: str,
    http_status: Optional[int] = None,
    response_data: Optional[Dict[str, Any]] = None,
    oracle_ids: Optional[Dict[str, str]] = None,
    error_message: Optional[str] = None,
    retry_count: int = 0
) -> OracleFusionLoadDetail:
    """Save load detail record."""
    
    detail = OracleFusionLoadDetail(
        execution_id=execution_id,
        source_record_id=source_record_id,
        load_status=load_status,
        http_status_code=http_status,
        response_data=response_data,
        oracle_party_id=oracle_ids.get('PartyId') if oracle_ids else None,
        oracle_supplier_id=oracle_ids.get('SupplierId') if oracle_ids else None,
        oracle_vendor_id=oracle_ids.get('VendorId') if oracle_ids else None,
        error_message=error_message,
        retry_count=retry_count
    )
    
    db.add(detail)
    db.commit()
    db.refresh(detail)
    
    return detail


def _save_reference_data(
    db,
    endpoint_code: str,
    source_record_id: str,
    oracle_ids: Dict[str, str],
    source_data: Dict[str, Any]
):
    """Save Oracle reference data."""
    
    refdata = OracleFusionReferenceData(
        endpoint_code=endpoint_code,
        source_record_id=source_record_id,
        oracle_party_id=oracle_ids.get('PartyId'),
        oracle_supplier_id=oracle_ids.get('SupplierId'),
        oracle_vendor_id=oracle_ids.get('VendorId'),
        source_data_snapshot=source_data,
        is_active=True
    )
    
    db.add(refdata)
    db.commit()


def _load_batch_bulk(task, execution_id: str, endpoint: OracleFusionEndpoint, records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Load batch using bulk API."""
    
    # Transform all records
    payloads = [_transform_record(r, endpoint.field_mappings, endpoint.field_mapping_version) for r in records]
    
    # Send bulk request
    if endpoint.protocol == 'REST':
        result = _send_rest_request(endpoint, {'items': payloads})
    else:
        result = _send_soap_request(endpoint, {'items': payloads})
    
    # Process results (simplified)
    if result.get('success'):
        return {
            'total_count': len(records),
            'success_count': len(records),
            'failed_count': 0,
            'results': [{'status': 'success'} for _ in records]
        }
    else:
        return {
            'total_count': len(records),
            'success_count': 0,
            'failed_count': len(records),
            'results': [{'status': 'failed', 'error': result.get('error')} for _ in records]
        }


def _load_batch_sequential(task, execution_id: str, endpoint: OracleFusionEndpoint, records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Load batch sequentially."""
    
    results = []
    success_count = 0
    failed_count = 0
    
    for i, record in enumerate(records):
        try:
            result = load_single_record(
                execution_id=execution_id,
                endpoint_id=str(endpoint.id),
                source_record_id=str(record.get('id', f'record_{i}')),
                record_data=record
            )
            
            if result['status'] == 'success':
                success_count += 1
            else:
                failed_count += 1
            
            results.append(result)
            
        except Exception as e:
            failed_count += 1
            results.append({'status': 'error', 'error': str(e)})
    
    return {
        'total_count': len(records),
        'success_count': success_count,
        'failed_count': failed_count,
        'results': results
    }
