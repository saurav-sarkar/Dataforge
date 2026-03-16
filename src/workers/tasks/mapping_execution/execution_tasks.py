"""
Mapping Execution Celery Tasks - Phase 5: Data Transform & Load

Synchronous Celery worker task for executing source-to-load mapping
transformations. Reads from source (or latest transformation) table,
applies field mappings + transforms + reference lookups, writes to
load table. All tracking in Platform DB; data in Client Data DB.
"""

import re
import traceback
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Dict, Any, List
from uuid import UUID, uuid4
import time


def _jsonify(v: Any) -> Any:
    """Convert non-JSON-serializable DB values to JSON-safe types."""
    if v is None:
        return v
    if isinstance(v, UUID):
        return str(v)
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, bytes):
        return v.decode('utf-8', errors='replace')
    return v

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.workers.celery_app import celery_app
from src.models.mapping_execution_models import (
    MappingExecution, MappingExecutionRecord, MappingExecutionError,
    MappingExecutionStatus, RecordExecutionStatus, ErrorCategory, ErrorSeverity
)
from src.models.table_registry_clientdata_models import (
    SourceTableDefinition, LoadTableDefinition, SourceToLoadMapping,
    FieldMappingDetail,
)
from src.models.transformation_table_model import TransformationTableDefinition
from services.field_transform_service import FieldTransformService, TransformError
from services.reference_lookup_service import ReferenceLookupService, LookupError

import structlog

logger = structlog.get_logger(__name__)

# Safe identifier regex — prevents SQL injection in dynamic column/table names
_IDENT_RE = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]{0,62}$')


def _safe_ident(name: str) -> str:
    """Validate and quote a SQL identifier."""
    if not _IDENT_RE.match(name):
        raise ValueError(f"Invalid SQL identifier: {name}")
    return f'"{name}"'


# ═══════════════════════════════════════════════════════════════════════════════
# Helpers: serialize FieldMappingDetail ORM → JSONB dicts
# ═══════════════════════════════════════════════════════════════════════════════

def _serialize_field_mappings(mapping: SourceToLoadMapping) -> Dict[str, Any]:
    """
    Convert ORM FieldMappingDetail relationship → flat dict keyed by target field.
    Returns: { "TargetField": "source_field" | { source_field, transform, ... }, ... }
    """
    result = {}
    for fm in mapping.field_mappings:
        if fm.mapping_type == 'direct' and fm.source_field_name:
            result[fm.target_field_name] = fm.source_field_name
        elif fm.mapping_type == 'constant' and fm.constant_value is not None:
            result[fm.target_field_name] = {'constant': fm.constant_value}
        else:
            entry: Dict[str, Any] = {}
            if fm.source_field_name:
                entry['source_field'] = fm.source_field_name
            if fm.source_fields:
                entry['source_fields'] = fm.source_fields
            if fm.transformation_rule:
                entry['transform'] = fm.transformation_rule
            if fm.constant_value is not None:
                entry['constant'] = fm.constant_value
            result[fm.target_field_name] = entry
    return result


def _serialize_transform_rules(mapping: SourceToLoadMapping) -> Dict[str, Any]:
    """Extract transformation rules keyed by target field."""
    rules = {}
    for fm in mapping.field_mappings:
        if fm.transformation_rule:
            rules[fm.target_field_name] = fm.transformation_rule
    return rules


def _serialize_reference_joins(mapping: SourceToLoadMapping) -> Dict[str, Any]:
    """Extract reference lookup configs keyed by target field."""
    joins = {}
    for fm in mapping.field_mappings:
        if fm.lookup_config:
            joins[fm.target_field_name] = fm.lookup_config
    return joins


def _serialize_default_values(mapping: SourceToLoadMapping) -> Dict[str, str]:
    """Extract default values keyed by target field."""
    defaults = {}
    for fm in mapping.field_mappings:
        if fm.default_value is not None:
            defaults[fm.target_field_name] = fm.default_value
    return defaults


def _get_required_target_fields(
    load_table: LoadTableDefinition,
) -> List[str]:
    """Compute required fields from load table column_definitions."""
    required = []
    skip = {'_load_id', '_src_id', '_execution_id', '_load_status', '_created_at', '_loaded_at'}
    if load_table.column_definitions:
        for col in load_table.column_definitions:
            name = col.get('name', '')
            if col.get('nullable') is False and name not in skip:
                required.append(name)
    return required


def _get_effective_source_table(
    clientdata_db: Session,
    source_table_id: str,
) -> str:
    """
    If a completed transformation iteration exists for this source table,
    use its physical table name instead of the raw source table.
    Falls back to the source table's own table_name.
    """
    # Check for latest completed transformation iteration
    trn = (
        clientdata_db.query(TransformationTableDefinition)
        .filter(
            TransformationTableDefinition.source_table_id == source_table_id,
            TransformationTableDefinition.status == 'completed',
            TransformationTableDefinition.is_latest == True,  # noqa: E712
        )
        .order_by(TransformationTableDefinition.iteration_number.desc())
        .first()
    )
    if trn and trn.table_name:
        logger.info(
            "Using transformation table as source",
            trn_table=trn.table_name,
            iteration=trn.iteration_number,
            source_table_id=source_table_id,
        )
        return trn.table_name

    # Fallback: raw source table
    src = (
        clientdata_db.query(SourceTableDefinition)
        .filter(SourceTableDefinition.id == source_table_id)
        .first()
    )
    if src:
        return src.table_name
    raise ValueError(f"Source table {source_table_id} not found")


# ═══════════════════════════════════════════════════════════════════════════════
# Main Celery Task
# ═══════════════════════════════════════════════════════════════════════════════

@celery_app.task(
    name='mapping_execution.execute_mapping',
    bind=True,
    max_retries=3,
    soft_time_limit=7200,  # 2 hours
    time_limit=7500,
    acks_late=True
)
def execute_mapping_task(
    self,
    execution_id: str,
    retry_parent_id: Optional[str] = None
):
    """
    Execute a mapping transformation job (sync — no asyncio).

    1. Loads the mapping configuration
    2. Reads source/transformation table data in batches
    3. Transforms each record (field mapping, rules, lookups, defaults)
    4. Writes to load table
    5. Tracks progress and errors
    """
    from src.core.database import db_config

    logger.info("Starting mapping execution", execution_id=execution_id)

    platform_db = next(db_config.get_platform_session())
    clientdata_db = next(db_config.get_client_data_session())

    try:
        result = _execute_mapping(
            platform_db, clientdata_db, execution_id, retry_parent_id, self
        )
        return result
    except Exception as e:
        logger.error("Mapping execution failed", execution_id=execution_id, error=str(e))
        _mark_execution_failed(platform_db, execution_id, str(e))
        raise
    finally:
        platform_db.close()
        clientdata_db.close()


def _execute_mapping(
    platform_db: Session,
    clientdata_db: Session,
    execution_id: str,
    retry_parent_id: Optional[str],
    task
) -> Dict[str, Any]:
    """Synchronous mapping execution implementation."""

    transform_service = FieldTransformService()

    # ── Load execution record ─────────────────────────────────────
    execution = (
        platform_db.query(MappingExecution)
        .filter(MappingExecution.id == UUID(execution_id))
        .first()
    )
    if not execution:
        raise ValueError(f"Execution {execution_id} not found")

    # Mark as running
    execution.status = MappingExecutionStatus.RUNNING.value
    execution.started_at = datetime.utcnow()
    platform_db.commit()

    # ── Load mapping configuration (Client Data DB) ───────────────
    mapping = (
        clientdata_db.query(SourceToLoadMapping)
        .filter(SourceToLoadMapping.id == execution.mapping_id)
        .first()
    )
    if not mapping:
        raise ValueError(f"Mapping {execution.mapping_id} not found")

    source_table = (
        clientdata_db.query(SourceTableDefinition)
        .filter(SourceTableDefinition.id == execution.source_table_id)
        .first()
    )
    load_table = (
        clientdata_db.query(LoadTableDefinition)
        .filter(LoadTableDefinition.id == execution.load_table_id)
        .first()
    )
    if not source_table or not load_table:
        raise ValueError("Source or load table definition not found")

    # ── Resolve effective source table (transformation iteration?) ─
    effective_source = _get_effective_source_table(
        clientdata_db, str(execution.source_table_id)
    )

    # ── Initialize services ───────────────────────────────────────
    lookup_service = ReferenceLookupService(platform_db, clientdata_db)

    # ── Get config snapshots (already JSONB on MappingExecution) ──
    # If snapshots are empty, serialize from current mapping ORM
    field_mappings = execution.field_mappings_snapshot
    if not field_mappings:
        field_mappings = _serialize_field_mappings(mapping)
        execution.field_mappings_snapshot = field_mappings

    transform_rules = execution.transform_rules_snapshot
    if not transform_rules:
        transform_rules = _serialize_transform_rules(mapping)
        execution.transform_rules_snapshot = transform_rules

    reference_joins = execution.reference_joins_snapshot
    if not reference_joins:
        reference_joins = _serialize_reference_joins(mapping)
        execution.reference_joins_snapshot = reference_joins

    default_values = execution.default_values_snapshot
    if not default_values:
        default_values = _serialize_default_values(mapping)
        execution.default_values_snapshot = default_values

    # Store output table name
    execution.output_load_table = load_table.table_name
    platform_db.commit()

    # ── Required fields from load table schema ────────────────────
    required_target_fields = _get_required_target_fields(load_table)

    # ── Batch processing ──────────────────────────────────────────
    batch_size = execution.batch_size or 1000
    total_records = execution.total_source_records or 0
    records_processed = 0
    records_transformed = 0
    records_skipped = 0
    records_failed = 0
    batch_number = 0

    total_transform_time = 0.0
    total_lookup_time = 0.0

    offset = 0

    while offset < total_records:
        batch_number += 1

        # Check for cancellation
        platform_db.refresh(execution)
        if execution.status == MappingExecutionStatus.CANCELLED.value:
            logger.info("Execution cancelled", execution_id=execution_id)
            break

        # Fetch batch from effective source table (parameterized offset/limit)
        batch_query = text(f'''
            SELECT * FROM "{effective_source}"
            ORDER BY "_src_id"
            OFFSET :off LIMIT :lim
        ''')
        batch_result = clientdata_db.execute(
            batch_query, {"off": offset, "lim": batch_size}
        )
        batch_rows = [
            {k: _jsonify(v) for k, v in row.items()}
            for row in batch_result.mappings().all()
        ]

        if not batch_rows:
            break

        # Process each record in the batch
        transformed_records: List[Dict[str, Any]] = []

        for row_idx, source_data in enumerate(batch_rows):
            record_start_time = time.time()

            try:
                # Create execution record for tracking
                exec_record = MappingExecutionRecord(
                    execution_id=execution.id,
                    source_table_name=effective_source,
                    source_record_id=source_data.get('_src_id'),
                    source_row_number=offset + row_idx + 1,
                    source_data=source_data,
                    status=RecordExecutionStatus.TRANSFORMING.value,
                    batch_number=batch_number,
                    processing_order=offset + row_idx + 1,
                    transform_started_at=datetime.utcnow()
                )
                platform_db.add(exec_record)
                platform_db.flush()

                # ── Step 1: Apply field mappings ──────────────────
                transform_start = time.time()
                transformed_data: Dict[str, Any] = {}
                applied_transforms: List[Dict] = []

                for target_field, mapping_config in field_mappings.items():
                    if isinstance(mapping_config, str):
                        # Simple direct mapping: target ← source column
                        transformed_data[target_field] = source_data.get(mapping_config)
                    elif isinstance(mapping_config, dict):
                        if 'constant' in mapping_config:
                            transformed_data[target_field] = mapping_config['constant']
                            continue

                        source_field = mapping_config.get('source_field')
                        transform = mapping_config.get('transform')

                        value = source_data.get(source_field) if source_field else None

                        if transform:
                            try:
                                value = transform_service.apply_rules(value, transform)
                                applied_transforms.append({
                                    "target": target_field,
                                    "transform": transform
                                })
                            except TransformError as te:
                                _log_error(
                                    platform_db, execution.id, exec_record.id,
                                    ErrorCategory.TRANSFORM_ERROR,
                                    f"Transform failed: {te.message}",
                                    source_field=source_field,
                                    target_field=target_field,
                                    source_value=source_data.get(source_field),
                                    source_row_number=offset + row_idx + 1,
                                    batch_number=batch_number
                                )
                                value = source_data.get(source_field)

                        transformed_data[target_field] = value

                transform_time = (time.time() - transform_start) * 1000
                total_transform_time += transform_time

                # ── Step 2: Apply transform rules ─────────────────
                if transform_rules:
                    for field, rules in transform_rules.items():
                        if field in transformed_data:
                            try:
                                original_val = transformed_data[field]
                                transformed_data[field] = transform_service.apply_rules(
                                    original_val, rules
                                )
                                if transformed_data[field] != original_val:
                                    applied_transforms.append({
                                        "target": field,
                                        "type": "transform_rule",
                                        "rules": rules
                                    })
                            except TransformError as te:
                                _log_error(
                                    platform_db, execution.id, exec_record.id,
                                    ErrorCategory.TRANSFORM_ERROR,
                                    f"Transform rule failed on {field}: {te.message}",
                                    source_field=field,
                                    target_field=field,
                                    transform_rule_name=getattr(te, 'transform_name', None),
                                    source_row_number=offset + row_idx + 1,
                                    batch_number=batch_number
                                )

                # ── Step 3: Reference lookups ─────────────────────
                lookup_start = time.time()
                lookup_results: Dict[str, Any] = {}
                if reference_joins:
                    for ref_name, ref_config in reference_joins.items():
                        try:
                            ref_table = ref_config.get('reference_table')
                            lookup_key_col = ref_config.get('lookup_key')
                            source_field = ref_config.get('source_field')
                            return_field = ref_config.get('return_field') or ref_config.get('value_field')

                            if source_field and source_field in source_data:
                                lookup_val = source_data[source_field]
                                result = lookup_service.lookup(
                                    table_name=ref_table,
                                    lookup_key=lookup_key_col,
                                    lookup_value=lookup_val,
                                    return_field=return_field,
                                )
                                if result is not None:
                                    lookup_results[ref_name] = result
                                    # Apply mapped fields from lookup
                                    for tgt, lkp_field in ref_config.get('field_mappings', {}).items():
                                        if isinstance(result, dict) and lkp_field in result:
                                            transformed_data[tgt] = result[lkp_field]
                                        elif not isinstance(result, dict):
                                            transformed_data[ref_name] = result
                        except LookupError as le:
                            _log_error(
                                platform_db, execution.id, exec_record.id,
                                ErrorCategory.LOOKUP_ERROR,
                                f"Lookup failed: {le.message}",
                                lookup_table=le.lookup_name,
                                lookup_key=str(le.lookup_key),
                                source_row_number=offset + row_idx + 1,
                                batch_number=batch_number
                            )

                lookup_time = (time.time() - lookup_start) * 1000
                total_lookup_time += lookup_time

                # ── Step 4: Apply default values ──────────────────
                if default_values:
                    for field, default_val in default_values.items():
                        if field not in transformed_data or transformed_data[field] is None:
                            transformed_data[field] = default_val

                # ── Step 5: Validate ──────────────────────────────
                validation_errors: List[str] = []
                for req_field in required_target_fields:
                    if req_field not in transformed_data or transformed_data[req_field] is None:
                        validation_errors.append(f"Required field '{req_field}' is missing")

                # ── Update execution record ───────────────────────
                if validation_errors:
                    exec_record.status = RecordExecutionStatus.FAILED.value
                    exec_record.has_errors = True
                    exec_record.error_count = len(validation_errors)
                    records_failed += 1
                    for err in validation_errors:
                        _log_error(
                            platform_db, execution.id, exec_record.id,
                            ErrorCategory.VALIDATION_ERROR, err,
                            source_row_number=offset + row_idx + 1,
                            batch_number=batch_number
                        )
                else:
                    exec_record.status = RecordExecutionStatus.TRANSFORMED.value
                    records_transformed += 1
                    transformed_records.append({
                        'exec_record': exec_record,
                        'data': transformed_data,
                    })

                exec_record.transformed_data = transformed_data
                exec_record.lookup_results = lookup_results or None
                exec_record.applied_transforms = applied_transforms or None
                exec_record.validation_passed = len(validation_errors) == 0
                exec_record.validation_errors = {"errors": validation_errors} if validation_errors else None
                exec_record.transform_completed_at = datetime.utcnow()
                exec_record.transform_duration_ms = transform_time
                exec_record.lookup_duration_ms = lookup_time

                records_processed += 1

            except Exception as e:
                records_failed += 1
                records_processed += 1
                logger.error(
                    "Record processing failed",
                    row=offset + row_idx + 1,
                    error=str(e)
                )
                _log_error(
                    platform_db, execution.id, None,
                    ErrorCategory.SYSTEM_ERROR, str(e),
                    source_row_number=offset + row_idx + 1,
                    batch_number=batch_number,
                    stack_trace=traceback.format_exc()
                )

                if execution.max_errors_before_abort and records_failed >= execution.max_errors_before_abort:
                    execution.status = MappingExecutionStatus.FAILED.value
                    execution.status_message = f"Aborted: exceeded {execution.max_errors_before_abort} errors"
                    break

        # ── Write batch to load table ─────────────────────────────
        if transformed_records:
            _write_to_load_table(
                clientdata_db, load_table, transformed_records, execution.id
            )

        # ── Update progress ───────────────────────────────────────
        execution.records_processed = records_processed
        execution.records_transformed = records_transformed
        execution.records_skipped = records_skipped
        execution.records_failed = records_failed
        execution.current_batch = batch_number

        if total_records > 0:
            execution.progress_percent = (records_processed / total_records) * 100

        if records_processed > 0:
            execution.avg_transform_time_ms = total_transform_time / records_processed
            execution.avg_lookup_time_ms = total_lookup_time / records_processed

            elapsed = (datetime.utcnow() - execution.started_at).total_seconds()
            if elapsed > 0:
                execution.records_per_second = records_processed / elapsed

        platform_db.commit()

        # Celery state update
        task.update_state(
            state='PROGRESS',
            meta={
                'current': records_processed,
                'total': total_records,
                'percent': execution.progress_percent
            }
        )

        offset += batch_size

        if execution.max_errors_before_abort and records_failed >= execution.max_errors_before_abort:
            break

    # ══════════════════════════════════════════════════════════════
    # Finalize
    # ══════════════════════════════════════════════════════════════
    execution.completed_at = datetime.utcnow()
    execution.duration_seconds = (execution.completed_at - execution.started_at).total_seconds()
    execution.output_row_count = records_transformed

    if execution.status != MappingExecutionStatus.CANCELLED.value:
        if records_failed == 0:
            execution.status = MappingExecutionStatus.COMPLETED.value
        elif records_transformed > 0:
            execution.status = MappingExecutionStatus.COMPLETED_WITH_ERRORS.value
        else:
            execution.status = MappingExecutionStatus.FAILED.value

    error_summary = _build_error_summary(platform_db, execution.id)
    execution.error_summary = error_summary
    execution.error_categories = error_summary.get('by_category', {})

    platform_db.commit()

    logger.info(
        "Mapping execution completed",
        execution_id=execution_id,
        status=execution.status,
        records_processed=records_processed,
        records_transformed=records_transformed,
        records_failed=records_failed,
        duration_seconds=execution.duration_seconds,
        effective_source=effective_source,
    )

    return {
        'execution_id': execution_id,
        'status': execution.status,
        'records_processed': records_processed,
        'records_transformed': records_transformed,
        'records_failed': records_failed,
        'duration_seconds': float(execution.duration_seconds) if execution.duration_seconds else None,
        'effective_source_table': effective_source,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════════════

def _write_to_load_table(
    clientdata_db: Session,
    load_table: LoadTableDefinition,
    transformed_records: List[Dict],
    execution_id: UUID
):
    """Write transformed records to the load table."""
    if not transformed_records:
        return

    load_table_name = load_table.table_name

    for item in transformed_records:
        exec_record = item['exec_record']
        data = item['data']

        # Standard tracking columns
        data['_src_id'] = str(exec_record.source_record_id) if exec_record.source_record_id else None
        data['_execution_id'] = str(execution_id)
        data['_load_status'] = 'pending'
        data['_created_at'] = datetime.utcnow().isoformat()

        # Build dynamic INSERT with parameterized values
        columns = []
        param_names = []
        params: Dict[str, Any] = {}

        # Always include _load_id as generated UUID
        columns.append('"_load_id"')
        param_names.append('gen_random_uuid()')

        for col, val in data.items():
            safe_col = f'"{col}"'
            param_key = f"p_{col.replace(' ', '_').replace('-', '_')}"
            columns.append(safe_col)
            param_names.append(f":{param_key}")
            params[param_key] = val

        insert_query = text(f'''
            INSERT INTO "{load_table_name}"
            ({', '.join(columns)})
            VALUES ({', '.join(param_names)})
            RETURNING "_load_id"
        ''')

        try:
            result = clientdata_db.execute(insert_query, params)
            load_id = result.scalar()
            exec_record.load_record_id = load_id
            exec_record.load_table_name = load_table_name
        except Exception as e:
            logger.error("Failed to insert to load table", error=str(e), row=exec_record.source_row_number)
            exec_record.status = RecordExecutionStatus.FAILED.value
            exec_record.status_message = f"Insert failed: {str(e)}"

    clientdata_db.commit()


def _log_error(
    db: Session,
    execution_id: UUID,
    record_id: Optional[UUID],
    category: ErrorCategory,
    message: str,
    severity: ErrorSeverity = ErrorSeverity.ERROR,
    **kwargs
):
    """Helper to log an execution error."""
    error = MappingExecutionError(
        id=uuid4(),
        execution_id=execution_id,
        record_id=record_id,
        error_category=category.value,
        error_severity=severity.value,
        error_message=message,
        source_field=kwargs.get('source_field'),
        target_field=kwargs.get('target_field'),
        source_value=str(kwargs.get('source_value')) if kwargs.get('source_value') else None,
        source_row_number=kwargs.get('source_row_number'),
        batch_number=kwargs.get('batch_number'),
        transform_rule_name=kwargs.get('transform_rule_name'),
        lookup_table=kwargs.get('lookup_table'),
        lookup_key=kwargs.get('lookup_key'),
        stack_trace=kwargs.get('stack_trace')
    )
    db.add(error)


def _build_error_summary(db: Session, execution_id: UUID) -> Dict[str, Any]:
    """Build error summary for an execution."""
    from sqlalchemy import func

    cat_result = db.query(
        MappingExecutionError.error_category,
        func.count(MappingExecutionError.id)
    ).filter(
        MappingExecutionError.execution_id == execution_id
    ).group_by(MappingExecutionError.error_category).all()
    by_category = {row[0]: row[1] for row in cat_result}

    sev_result = db.query(
        MappingExecutionError.error_severity,
        func.count(MappingExecutionError.id)
    ).filter(
        MappingExecutionError.execution_id == execution_id
    ).group_by(MappingExecutionError.error_severity).all()
    by_severity = {row[0]: row[1] for row in sev_result}

    total = sum(by_category.values())

    return {
        'total_errors': total,
        'by_category': by_category,
        'by_severity': by_severity
    }


def _mark_execution_failed(
    platform_db: Session,
    execution_id: str,
    error_message: str
):
    """Mark execution as failed."""
    try:
        platform_db.rollback()
    except Exception:
        pass
    execution = (
        platform_db.query(MappingExecution)
        .filter(MappingExecution.id == UUID(execution_id))
        .first()
    )
    if execution:
        execution.status = MappingExecutionStatus.FAILED.value
        execution.status_message = error_message
        execution.completed_at = datetime.utcnow()
        execution.last_error = error_message
        platform_db.commit()
