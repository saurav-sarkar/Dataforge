"""
Mapping Execution Service - Phase 5: Data Transform & Load

This service orchestrates the execution of source-to-load mappings:
1. Reads data from source tables (clientdata DB)
2. Applies field mappings and transformations
3. Performs reference data lookups
4. Validates transformed data
5. Writes to load tables (clientdata DB)

Database Architecture:
- Platform DB: Stores execution metadata, records, errors (static schema)
- Client Data DB: Contains dynamically created source/load tables (runtime schema)
"""

import traceback
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy import func as sqla_func
from sqlalchemy.orm import Session

from src.models.mapping_execution_models import (
    MappingExecution, MappingExecutionRecord, MappingExecutionError,
    MappingExecutionStatus, RecordExecutionStatus, ErrorCategory, ErrorSeverity
)
from src.models.table_registry_clientdata_models import (
    SourceTableDefinition, LoadTableDefinition, SourceToLoadMapping,
    FieldMappingDetail,
)
from src.models.transformation_table_model import TransformationTableDefinition
from src.models.mapping_governance_models import MappingVersion
from schemas.mapping_execution_schemas import (
    ExecuteMappingRequest, PreviewMappingRequest, ValidateMappingRequest,
    MappingExecutionResponse, ExecutionProgressResponse, ExecutionSummaryResponse,
    PreviewMappingResponse, PreviewTransformResult, ValidateMappingResponse, ValidationResult,
    MappingExecutionStatusEnum, RecordExecutionStatusEnum
)

import structlog

logger = structlog.get_logger(__name__)


class MappingExecutionService:
    """
    Core service for executing source-to-load mappings.
    
    This service handles:
    - Execution lifecycle management (create, start, pause, cancel)
    - Progress tracking and status updates
    - Error aggregation and reporting
    - Preview and validation modes
    
    Database Sessions:
    - platform_db: For execution metadata (mapping_executions, records, errors tables)
    - clientdata_db: For actual data (dynamically created source_* and load_* tables)
    """

    def __init__(self, platform_db: Session, clientdata_db: Session):
        """
        Initialize the service with both database sessions.
        
        Args:
            platform_db: Session for platform database (execution tracking)
            clientdata_db: Session for client data database (source/load tables)
        """
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db
        self._transform_service = None
        self._lookup_service = None

    @property
    def transform_service(self):
        """Lazy load transform service"""
        if self._transform_service is None:
            from services.field_transform_service import FieldTransformService
            self._transform_service = FieldTransformService()
        return self._transform_service

    @property
    def lookup_service(self):
        """Lazy load lookup service"""
        if self._lookup_service is None:
            from services.reference_lookup_service import ReferenceLookupService
            self._lookup_service = ReferenceLookupService(self.platform_db, self.clientdata_db)
        return self._lookup_service

    # =========================================================================
    # ORM → JSONB SERIALISATION (FieldMappingDetail → dict snapshots)
    # =========================================================================

    @staticmethod
    def _serialize_field_mappings(mapping: SourceToLoadMapping) -> Dict[str, Any]:
        """Convert ORM FieldMappingDetail relationship → flat dict keyed by target field."""
        result: Dict[str, Any] = {}
        for fm in mapping.field_mappings:
            if fm.mapping_type == 'concatenate' and fm.source_fields:
                # Concatenate: pass source_fields dict directly for _apply_transformations
                result[fm.target_field_name] = fm.source_fields
            elif fm.mapping_type == 'direct' and fm.source_field_name:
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

    @staticmethod
    def _serialize_transform_rules(mapping: SourceToLoadMapping) -> Dict[str, Any]:
        """Extract transformation rules keyed by target field."""
        rules: Dict[str, Any] = {}
        for fm in mapping.field_mappings:
            if fm.transformation_rule:
                rules[fm.target_field_name] = fm.transformation_rule
        return rules

    @staticmethod
    def _serialize_reference_joins(mapping: SourceToLoadMapping) -> Dict[str, Any]:
        """Extract reference lookup configs keyed by target field."""
        joins: Dict[str, Any] = {}
        for fm in mapping.field_mappings:
            if fm.lookup_config:
                joins[fm.target_field_name] = fm.lookup_config
        return joins

    @staticmethod
    def _serialize_default_values(mapping: SourceToLoadMapping) -> Dict[str, str]:
        """Extract default values keyed by target field."""
        defaults: Dict[str, str] = {}
        for fm in mapping.field_mappings:
            if fm.default_value is not None:
                defaults[fm.target_field_name] = fm.default_value
        return defaults

    # =========================================================================
    # EXECUTION LIFECYCLE
    # =========================================================================

    def create_execution(
        self,
        request: ExecuteMappingRequest,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None
    ) -> MappingExecution:
        """
        Create a new mapping execution job.
        
        This creates the execution record and prepares it for processing.
        The actual execution happens asynchronously via Celery.
        """
        # Load the mapping configuration from platform DB
        mapping = self._get_mapping(request.mapping_id)
        if not mapping:
            raise ValueError(f"Mapping {request.mapping_id} not found")

        # Load mapping version if specified
        mapping_version = None
        if request.mapping_version_id:
            mapping_version = self._get_mapping_version(request.mapping_version_id)
        elif mapping.current_version_id:
            mapping_version = self._get_mapping_version(mapping.current_version_id)

        # Create execution record in platform DB
        execution = MappingExecution(
            id=uuid4(),
            mapping_id=mapping.id,
            mapping_version_id=mapping_version.id if mapping_version else None,
            project_id=mapping.project_id,
            source_table_id=mapping.source_table_id,
            load_table_id=mapping.load_table_id,
            
            execution_name=request.execution_name or f"Execution {datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            execution_code=f"EXEC-{uuid4().hex[:8].upper()}",
            
            status=MappingExecutionStatus.PENDING.value,
            execution_mode=request.execution_mode.value,
            source_filter=request.source_filter,
            batch_size=request.batch_size,
            max_errors_before_abort=request.max_errors_before_abort,
            
            # Snapshot the configuration for reproducibility
            # (mapping.field_mappings is ORM relationship — serialize to JSONB)
            field_mappings_snapshot=self._serialize_field_mappings(mapping),
            transform_rules_snapshot=self._serialize_transform_rules(mapping),
            reference_joins_snapshot=self._serialize_reference_joins(mapping),
            default_values_snapshot=self._serialize_default_values(mapping),
            
            initiated_by=user_id,
            initiated_by_email=user_email,
        )

        self.platform_db.add(execution)
        self.platform_db.flush()

        # Count source records from clientdata DB
        total_records = self._count_source_records(
            mapping.source_table_id, 
            request.source_filter,
            request.source_record_ids
        )
        
        execution.total_source_records = total_records
        execution.total_batches = (total_records + request.batch_size - 1) // request.batch_size if total_records > 0 else 0
        
        self.platform_db.commit()
        self.platform_db.refresh(execution)

        logger.info(
            "Created mapping execution",
            execution_id=str(execution.id),
            mapping_id=str(mapping.id),
            total_records=total_records
        )

        return execution

    def start_execution(
        self,
        execution_id: UUID,
        celery_task_id: Optional[str] = None
    ) -> MappingExecution:
        """Mark execution as started and record the Celery task ID."""
        execution = self._get_execution(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        execution.status = MappingExecutionStatus.RUNNING.value
        execution.started_at = datetime.utcnow()
        execution.queued_at = execution.queued_at or datetime.utcnow()
        if celery_task_id:
            execution.celery_task_id = celery_task_id

        self.platform_db.commit()
        self.platform_db.refresh(execution)

        logger.info(
            "Started mapping execution",
            execution_id=str(execution_id),
            celery_task_id=celery_task_id
        )

        return execution

    def queue_execution(self, execution_id: UUID) -> MappingExecution:
        """Mark execution as queued (waiting for Celery worker)."""
        execution = self._get_execution(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        execution.status = MappingExecutionStatus.QUEUED.value
        execution.queued_at = datetime.utcnow()

        self.platform_db.commit()
        return execution

    def complete_execution(
        self,
        execution_id: UUID,
        has_errors: bool = False
    ) -> MappingExecution:
        """Mark execution as completed."""
        execution = self._get_execution(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        execution.status = (
            MappingExecutionStatus.COMPLETED_WITH_ERRORS.value 
            if has_errors 
            else MappingExecutionStatus.COMPLETED.value
        )
        execution.completed_at = datetime.utcnow()
        execution.progress_percent = 100.0

        # Calculate duration
        if execution.started_at:
            duration = (execution.completed_at - execution.started_at).total_seconds()
            execution.duration_seconds = duration
            if execution.records_processed > 0 and duration > 0:
                execution.records_per_second = execution.records_processed / duration

        # Build error summary
        error_summary = self._build_error_summary(execution_id)
        execution.error_summary = error_summary
        execution.error_categories = self._get_error_category_counts(execution_id)

        self.platform_db.commit()
        self.platform_db.refresh(execution)

        logger.info(
            "Completed mapping execution",
            execution_id=str(execution_id),
            status=execution.status,
            records_processed=execution.records_processed,
            records_failed=execution.records_failed,
            duration_seconds=execution.duration_seconds
        )

        return execution

    def fail_execution(
        self,
        execution_id: UUID,
        error_message: str
    ) -> MappingExecution:
        """Mark execution as failed with error message."""
        execution = self._get_execution(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        execution.status = MappingExecutionStatus.FAILED.value
        execution.completed_at = datetime.utcnow()
        execution.status_message = error_message
        execution.last_error = error_message

        if execution.started_at:
            execution.duration_seconds = (
                execution.completed_at - execution.started_at
            ).total_seconds()

        self.platform_db.commit()
        self.platform_db.refresh(execution)

        logger.error(
            "Mapping execution failed",
            execution_id=str(execution_id),
            error=error_message
        )

        return execution

    def cancel_execution(
        self,
        execution_id: UUID,
        cancelled_by: Optional[str] = None,
        reason: Optional[str] = None
    ) -> MappingExecution:
        """Cancel a running or queued execution."""
        execution = self._get_execution(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        if execution.status not in [
            MappingExecutionStatus.PENDING.value,
            MappingExecutionStatus.QUEUED.value,
            MappingExecutionStatus.RUNNING.value,
            MappingExecutionStatus.PAUSED.value
        ]:
            raise ValueError(f"Cannot cancel execution in status {execution.status}")

        execution.status = MappingExecutionStatus.CANCELLED.value
        execution.cancelled_at = datetime.utcnow()
        execution.cancelled_by = cancelled_by
        execution.cancellation_reason = reason
        execution.completed_at = datetime.utcnow()

        self.platform_db.commit()
        self.platform_db.refresh(execution)

        logger.info(
            "Cancelled mapping execution",
            execution_id=str(execution_id),
            cancelled_by=cancelled_by
        )

        return execution

    # =========================================================================
    # EXECUTION PROCESSING
    # =========================================================================

    def execute_batch(
        self,
        execution_id: UUID,
        batch_number: int
    ) -> Dict[str, Any]:
        """
        Process a single batch of records.
        
        Reads from source table (clientdata), transforms, writes to load table (clientdata).
        Tracking records are written to platform DB.
        
        Returns batch statistics including processed, transformed, failed counts.
        """
        execution = self._get_execution(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        # Get source/load table info from Client Data DB
        source_table = self._get_source_table(execution.source_table_id)
        load_table = self._get_load_table(execution.load_table_id)

        if not source_table or not load_table:
            raise ValueError("Source or load table not found")

        # Use transformation table if available, else raw source
        effective_source = self._get_effective_source_table_name(execution.source_table_id)

        # Calculate offset for this batch
        offset = batch_number * execution.batch_size

        # Get batch of source records from clientdata DB
        source_records = self._fetch_source_batch(
            effective_source,
            execution.batch_size,
            offset,
            execution.source_filter
        )

        batch_stats = {
            "batch_number": batch_number,
            "records_in_batch": len(source_records),
            "transformed": 0,
            "skipped": 0,
            "failed": 0,
            "errors": []
        }

        # Process each record
        for idx, source_record in enumerate(source_records):
            try:
                result = self._process_record(
                    execution=execution,
                    source_record=source_record,
                    source_table=source_table,
                    load_table=load_table,
                    batch_number=batch_number,
                    processing_order=offset + idx
                )
                
                if result["status"] == "transformed":
                    batch_stats["transformed"] += 1
                elif result["status"] == "skipped":
                    batch_stats["skipped"] += 1
                else:
                    batch_stats["failed"] += 1
                    batch_stats["errors"].append(result.get("error"))

            except Exception as e:
                batch_stats["failed"] += 1
                batch_stats["errors"].append(str(e))
                
                # Log the error to platform DB
                self._log_error(
                    execution_id=execution_id,
                    record_id=None,
                    error_category=ErrorCategory.SYSTEM_ERROR.value,
                    error_severity=ErrorSeverity.ERROR.value,
                    error_message=str(e),
                    stack_trace=traceback.format_exc(),
                    batch_number=batch_number
                )

        # Update execution progress in platform DB
        self._update_execution_progress(
            execution_id,
            batch_number,
            batch_stats
        )

        return batch_stats

    def _process_record(
        self,
        execution: MappingExecution,
        source_record: Dict[str, Any],
        source_table: SourceTableDefinition,
        load_table: LoadTableDefinition,
        batch_number: int,
        processing_order: int
    ) -> Dict[str, Any]:
        """Process a single source record through the transformation pipeline."""
        
        # Create execution record entry in platform DB
        record_id = uuid4()
        source_record_id = source_record.get("_src_id")
        
        exec_record = MappingExecutionRecord(
            id=record_id,
            execution_id=execution.id,
            source_table_name=source_table.table_name,
            source_record_id=source_record_id,
            source_row_number=processing_order,
            source_data=source_record,
            status=RecordExecutionStatus.TRANSFORMING.value,
            batch_number=batch_number,
            processing_order=processing_order,
            transform_started_at=datetime.utcnow()
        )
        
        self.platform_db.add(exec_record)
        self.platform_db.flush()

        try:
            # Step 1: Apply field transformations
            transform_start = datetime.utcnow()
            transformed_data, applied_transforms = self._apply_transformations(
                source_record,
                execution.field_mappings_snapshot,
                execution.transform_rules_snapshot
            )
            transform_duration = (datetime.utcnow() - transform_start).total_seconds() * 1000

            # Step 2: Perform reference lookups (from clientdata reference tables)
            lookup_start = datetime.utcnow()
            lookup_results, applied_lookups = self._perform_lookups(
                transformed_data,
                execution.reference_joins_snapshot
            )
            lookup_duration = (datetime.utcnow() - lookup_start).total_seconds() * 1000

            # Merge lookup results into transformed data
            transformed_data.update(lookup_results)

            # Step 3: Apply default values
            defaults_applied = self._apply_defaults(
                transformed_data,
                execution.default_values_snapshot
            )

            # Step 4: Validate the transformed record
            validation_start = datetime.utcnow()
            validation_result = self._validate_record(
                transformed_data,
                load_table
            )
            validation_duration = (datetime.utcnow() - validation_start).total_seconds() * 1000

            # Update execution record in platform DB
            exec_record.transformed_data = transformed_data
            exec_record.lookup_results = applied_lookups
            exec_record.applied_defaults = defaults_applied
            exec_record.applied_transforms = applied_transforms
            exec_record.validation_passed = validation_result["passed"]
            exec_record.validation_warnings = validation_result.get("warnings")
            exec_record.validation_errors = validation_result.get("errors")
            exec_record.transform_duration_ms = transform_duration
            exec_record.lookup_duration_ms = lookup_duration
            exec_record.validation_duration_ms = validation_duration
            exec_record.transform_completed_at = datetime.utcnow()

            if validation_result["passed"]:
                # Write to load table in clientdata DB
                load_record_id = self._write_to_load_table(
                    load_table.table_name,
                    transformed_data,
                    execution.id
                )
                exec_record.load_table_name = load_table.table_name
                exec_record.load_record_id = load_record_id
                exec_record.status = RecordExecutionStatus.TRANSFORMED.value
                
                self.platform_db.commit()
                return {"status": "transformed", "record_id": record_id}
            else:
                # Validation failed
                exec_record.status = RecordExecutionStatus.FAILED.value
                exec_record.has_errors = True
                exec_record.error_count = len(validation_result.get("errors", []))
                
                # Log validation errors to platform DB
                for error in validation_result.get("errors", []):
                    self._log_error(
                        execution_id=execution.id,
                        record_id=record_id,
                        error_category=ErrorCategory.VALIDATION_ERROR.value,
                        error_severity=ErrorSeverity.ERROR.value,
                        error_message=error.get("message", "Validation failed"),
                        source_field=error.get("field"),
                        target_field=error.get("target_field"),
                        source_value=str(error.get("value")),
                        batch_number=batch_number
                    )
                
                self.platform_db.commit()
                return {
                    "status": "failed",
                    "record_id": record_id,
                    "error": "Validation failed",
                    "errors": validation_result.get("errors")
                }

        except Exception as e:
            exec_record.status = RecordExecutionStatus.FAILED.value
            exec_record.status_message = str(e)
            exec_record.has_errors = True
            exec_record.error_count = 1
            exec_record.transform_completed_at = datetime.utcnow()
            
            self._log_error(
                execution_id=execution.id,
                record_id=record_id,
                error_category=ErrorCategory.TRANSFORM_ERROR.value,
                error_severity=ErrorSeverity.ERROR.value,
                error_message=str(e),
                stack_trace=traceback.format_exc(),
                batch_number=batch_number
            )
            
            self.platform_db.commit()
            return {
                "status": "failed",
                "record_id": record_id,
                "error": str(e)
            }

    # =========================================================================
    # DATA ACCESS HELPERS - PLATFORM DB
    # =========================================================================

    def _get_mapping(self, mapping_id: UUID) -> Optional[SourceToLoadMapping]:
        """Load mapping configuration from Client Data DB."""
        return self.clientdata_db.query(SourceToLoadMapping).filter(
            SourceToLoadMapping.id == mapping_id
        ).first()

    def _get_mapping_version(self, version_id: UUID) -> Optional[MappingVersion]:
        """Load specific mapping version from platform DB."""
        return self.platform_db.query(MappingVersion).filter(
            MappingVersion.id == version_id
        ).first()

    def _get_execution(self, execution_id: UUID) -> Optional[MappingExecution]:
        """Load execution by ID from platform DB."""
        return self.platform_db.query(MappingExecution).filter(
            MappingExecution.id == execution_id
        ).first()

    def _get_source_table(self, table_id: UUID) -> Optional[SourceTableDefinition]:
        """Load source table definition from Client Data DB."""
        return self.clientdata_db.query(SourceTableDefinition).filter(
            SourceTableDefinition.id == table_id
        ).first()

    def _get_load_table(self, table_id: UUID) -> Optional[LoadTableDefinition]:
        """Load load table definition from Client Data DB."""
        return self.clientdata_db.query(LoadTableDefinition).filter(
            LoadTableDefinition.id == table_id
        ).first()

    # =========================================================================
    # DATA ACCESS HELPERS - CLIENTDATA DB (Dynamic Tables)
    # =========================================================================

    def _get_effective_source_table_name(self, source_table_id: UUID) -> str:
        """
        If a completed transformation iteration exists for this source table,
        use its physical table name. Otherwise fall back to the raw source table.
        """
        trn = (
            self.clientdata_db.query(TransformationTableDefinition)
            .filter(
                TransformationTableDefinition.source_table_id == str(source_table_id),
                TransformationTableDefinition.status == 'completed',
                TransformationTableDefinition.is_latest == True,  # noqa: E712
            )
            .order_by(TransformationTableDefinition.iteration_number.desc())
            .first()
        )
        if trn and trn.table_name:
            logger.info(
                "Using transformation table as mapping source",
                trn_table=trn.table_name,
                iteration=trn.iteration_number,
            )
            return trn.table_name

        source_table = self._get_source_table(source_table_id)
        if source_table:
            return source_table.table_name
        raise ValueError(f"Source table {source_table_id} not found")

    def _count_source_records(
        self,
        source_table_id: UUID,
        source_filter: Optional[Dict[str, Any]] = None,
        record_ids: Optional[List[UUID]] = None
    ) -> int:
        """Count records in source table (clientdata DB). Uses parameterized queries."""
        import re as _re

        source_table = self._get_source_table(source_table_id)
        if not source_table or not source_table.table_name:
            return 0

        # Use effective source (transformation table if available)
        effective_table = self._get_effective_source_table_name(source_table_id)

        count_sql = f'SELECT COUNT(*) FROM "{effective_table}"'
        params: Dict[str, Any] = {}
        where_clauses: List[str] = []

        ident_re = _re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]{0,62}$')

        if source_filter:
            for idx, (key, value) in enumerate(source_filter.items()):
                if not ident_re.match(key):
                    continue  # skip unsafe column names
                param_name = f"sf_{idx}"
                where_clauses.append(f'"{key}" = :{param_name}')
                params[param_name] = value

        if record_ids:
            id_params = []
            for idx, rid in enumerate(record_ids):
                p = f"rid_{idx}"
                id_params.append(f":{p}")
                params[p] = str(rid)
            where_clauses.append(f'"_src_id" IN ({", ".join(id_params)})')

        if where_clauses:
            count_sql += " WHERE " + " AND ".join(where_clauses)

        try:
            result = self.clientdata_db.execute(text(count_sql), params)
            return result.scalar() or 0
        except Exception as e:
            logger.error("Failed to count source records", error=str(e))
            return 0

    def _fetch_source_batch(
        self,
        table_name: str,
        batch_size: int,
        offset: int,
        source_filter: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Fetch a batch of records from the source table (clientdata DB). Uses parameterized queries."""
        import re as _re

        query = f'SELECT * FROM "{table_name}"'
        params: Dict[str, Any] = {"lim": batch_size, "off": offset}
        where_clauses: List[str] = []

        ident_re = _re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]{0,62}$')

        if source_filter:
            for idx, (key, value) in enumerate(source_filter.items()):
                if not ident_re.match(key):
                    continue
                param_name = f"sf_{idx}"
                where_clauses.append(f'"{key}" = :{param_name}')
                params[param_name] = value

        if where_clauses:
            query += " WHERE " + " AND ".join(where_clauses)

        query += ' ORDER BY "_src_id" LIMIT :lim OFFSET :off'

        try:
            result = self.clientdata_db.execute(text(query), params)
            rows = result.fetchall()
            columns = result.keys()
            return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            logger.error("Failed to fetch source batch", error=str(e), table=table_name)
            raise

    def _write_to_load_table(
        self,
        table_name: str,
        data: Dict[str, Any],
        execution_id: UUID
    ) -> UUID:
        """Write a transformed record to the load table (clientdata DB)."""
        load_id = uuid4()
        
        # Add metadata columns
        data["_load_id"] = str(load_id)
        data["_execution_id"] = str(execution_id)
        data["_loaded_at"] = datetime.utcnow().isoformat()
        
        columns = ", ".join([f'"{k}"' for k in data.keys()])
        placeholders = ", ".join([f":{k}" for k in data.keys()])
        
        insert_sql = f'INSERT INTO "{table_name}" ({columns}) VALUES ({placeholders})'
        
        try:
            self.clientdata_db.execute(text(insert_sql), data)
            self.clientdata_db.commit()
            return load_id
        except Exception as e:
            logger.error("Failed to write to load table", error=str(e), table=table_name)
            self.clientdata_db.rollback()
            raise

    # =========================================================================
    # TRANSFORMATION HELPERS
    # =========================================================================

    def _apply_transformations(
        self,
        source_record: Dict[str, Any],
        field_mappings: Optional[Dict[str, Any]],
        transform_rules: Optional[Dict[str, Any]]
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """Apply field mappings and transformation rules."""
        transformed = {}
        applied_transforms = []

        # Apply field mappings
        if field_mappings:
            for target_field, source_field in field_mappings.items():
                # Handle multi-source (concatenate) mappings
                if isinstance(source_field, dict):
                    fields_list = source_field.get("fields", [])
                    separator = source_field.get("separator", " ")
                    prefix = source_field.get("prefix", "")
                    suffix = source_field.get("suffix", "")
                    values = []
                    for f in fields_list:
                        val = source_record.get(f)
                        if val is not None:
                            values.append(str(val))
                    concatenated = separator.join(values)
                    if prefix:
                        concatenated = prefix + concatenated
                    if suffix:
                        concatenated = concatenated + suffix
                    transformed[target_field] = concatenated
                    applied_transforms.append({
                        "type": "concatenate",
                        "sources": fields_list,
                        "separator": separator,
                        "target": target_field,
                        "result": concatenated,
                    })
                elif isinstance(source_field, str) and source_field in source_record:
                    transformed[target_field] = source_record[source_field]
                    applied_transforms.append({
                        "type": "field_mapping",
                        "source": source_field,
                        "target": target_field
                    })

        # Apply transformation rules using the transform service
        if transform_rules:
            for field, rules in transform_rules.items():
                if field in transformed:
                    original_value = transformed[field]
                    transformed_value = self.transform_service.apply_rules(
                        original_value, rules
                    )
                    transformed[field] = transformed_value
                    
                    if transformed_value != original_value:
                        applied_transforms.append({
                            "type": "transform_rule",
                            "field": field,
                            "rules": rules,
                            "original": original_value,
                            "result": transformed_value
                        })

        return transformed, applied_transforms

    def _perform_lookups(
        self,
        data: Dict[str, Any],
        reference_joins: Optional[Dict[str, Any]]
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Perform reference data lookups (from clientdata reference tables)."""
        lookup_results = {}
        applied_lookups = {}

        if not reference_joins:
            return lookup_results, applied_lookups

        for target_field, lookup_config in reference_joins.items():
            try:
                ref_table = lookup_config.get("reference_table")
                lookup_key = lookup_config.get("lookup_key")
                lookup_value_field = lookup_config.get("value_field", lookup_key)
                source_field = lookup_config.get("source_field")

                if source_field and source_field in data:
                    lookup_value = data[source_field]
                    result = self.lookup_service.lookup(
                        ref_table, lookup_key, lookup_value, lookup_value_field
                    )
                    
                    if result is not None:
                        lookup_results[target_field] = result
                        applied_lookups[target_field] = {
                            "table": ref_table,
                            "key": lookup_key,
                            "value": lookup_value,
                            "result": result
                        }

            except Exception as e:
                logger.warning(
                    "Lookup failed",
                    target_field=target_field,
                    error=str(e)
                )

        return lookup_results, applied_lookups

    def _apply_defaults(
        self,
        data: Dict[str, Any],
        defaults: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Apply default values for missing fields."""
        applied_defaults = {}

        if not defaults:
            return applied_defaults

        for field, default_value in defaults.items():
            if field not in data or data[field] is None:
                data[field] = default_value
                applied_defaults[field] = default_value

        return applied_defaults

    def _validate_record(
        self,
        data: Dict[str, Any],
        load_table: LoadTableDefinition
    ) -> Dict[str, Any]:
        """Validate transformed record against load table schema."""
        errors = []
        warnings = []

        # Get required fields from load table schema
        required_fields = []
        if load_table.column_definitions:
            for col in load_table.column_definitions:
                if col.get("nullable") is False and col.get("name") not in ["_load_id", "_execution_id", "_loaded_at"]:
                    required_fields.append(col.get("name"))

        # Check required fields
        for field in required_fields:
            if field not in data or data[field] is None:
                errors.append({
                    "field": field,
                    "message": f"Required field '{field}' is missing or null",
                    "type": "required_field_missing"
                })

        return {
            "passed": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }

    # =========================================================================
    # PROGRESS AND ERROR TRACKING (Platform DB)
    # =========================================================================

    def _update_execution_progress(
        self,
        execution_id: UUID,
        batch_number: int,
        batch_stats: Dict[str, Any]
    ):
        """Update execution progress after processing a batch."""
        execution = self._get_execution(execution_id)
        if not execution:
            return

        execution.current_batch = batch_number + 1
        execution.records_processed += batch_stats["records_in_batch"]
        execution.records_transformed += batch_stats["transformed"]
        execution.records_skipped += batch_stats["skipped"]
        execution.records_failed += batch_stats["failed"]

        if execution.total_source_records and execution.total_source_records > 0:
            execution.progress_percent = (
                execution.records_processed / execution.total_source_records
            ) * 100

        # Calculate ETA
        if execution.started_at and execution.records_processed > 0:
            elapsed = (datetime.utcnow() - execution.started_at).total_seconds()
            rate = execution.records_processed / elapsed
            remaining = execution.total_source_records - execution.records_processed
            if rate > 0:
                eta_seconds = remaining / rate
                execution.estimated_completion = datetime.utcnow() + timedelta(seconds=eta_seconds)
                execution.records_per_second = rate

        self.platform_db.commit()

    def _log_error(
        self,
        execution_id: UUID,
        record_id: Optional[UUID],
        error_category: str,
        error_severity: str,
        error_message: str,
        source_field: Optional[str] = None,
        target_field: Optional[str] = None,
        source_value: Optional[str] = None,
        stack_trace: Optional[str] = None,
        batch_number: Optional[int] = None,
        **kwargs
    ):
        """Log an execution error to platform DB."""
        error = MappingExecutionError(
            id=uuid4(),
            execution_id=execution_id,
            record_id=record_id,
            error_category=error_category,
            error_severity=error_severity,
            error_message=error_message,
            source_field=source_field,
            target_field=target_field,
            source_value=source_value,
            stack_trace=stack_trace,
            batch_number=batch_number,
            occurred_at=datetime.utcnow()
        )
        
        self.platform_db.add(error)
        self.platform_db.flush()

    def _build_error_summary(self, execution_id: UUID) -> Dict[str, Any]:
        """Build error summary for an execution."""
        result = self.platform_db.query(
            MappingExecutionError.error_category,
            sqla_func.count(MappingExecutionError.id).label("count")
        ).filter(
            MappingExecutionError.execution_id == execution_id
        ).group_by(MappingExecutionError.error_category).all()
        
        by_category = {row.error_category: row.count for row in result}
        
        result = self.platform_db.query(
            MappingExecutionError.error_severity,
            sqla_func.count(MappingExecutionError.id).label("count")
        ).filter(
            MappingExecutionError.execution_id == execution_id
        ).group_by(MappingExecutionError.error_severity).all()
        
        by_severity = {row.error_severity: row.count for row in result}

        total_errors = sum(by_category.values())

        return {
            "total_errors": total_errors,
            "by_category": by_category,
            "by_severity": by_severity
        }

    def _get_error_category_counts(self, execution_id: UUID) -> Dict[str, int]:
        """Get error counts by category."""
        result = self.platform_db.query(
            MappingExecutionError.error_category,
            sqla_func.count(MappingExecutionError.id).label("count")
        ).filter(
            MappingExecutionError.execution_id == execution_id
        ).group_by(MappingExecutionError.error_category).all()
        
        return {row.error_category: row.count for row in result}

    # =========================================================================
    # QUERY METHODS
    # =========================================================================

    def get_execution(self, execution_id: UUID) -> Optional[MappingExecutionResponse]:
        """Get execution details."""
        execution = self._get_execution(execution_id)
        if not execution:
            return None
        return MappingExecutionResponse.model_validate(execution)

    def get_execution_progress(self, execution_id: UUID) -> Optional[ExecutionProgressResponse]:
        """Get current execution progress."""
        execution = self._get_execution(execution_id)
        if not execution:
            return None

        # Calculate duration
        duration_seconds = None
        records_per_second = None
        if execution.started_at:
            from datetime import datetime
            now = datetime.utcnow()
            end = execution.completed_at or now
            duration_seconds = (end - execution.started_at).total_seconds()
            if duration_seconds > 0 and execution.records_processed:
                records_per_second = round(execution.records_processed / duration_seconds, 2)

        return ExecutionProgressResponse(
            execution_id=execution.id,
            status=MappingExecutionStatusEnum(execution.status),
            status_message=execution.status_message,
            total_source_records=execution.total_source_records,
            records_processed=execution.records_processed or 0,
            records_transformed=execution.records_transformed or 0,
            records_skipped=execution.records_skipped or 0,
            records_failed=execution.records_failed or 0,
            progress_percent=execution.progress_percent or 0.0,
            current_batch=execution.current_batch or 0,
            total_batches=execution.total_batches,
            started_at=execution.started_at,
            estimated_completion=None,
            duration_seconds=duration_seconds,
            records_per_second=records_per_second,
        )

    def list_executions(
        self,
        project_id: Optional[UUID] = None,
        mapping_id: Optional[UUID] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 20
    ) -> Tuple[List[MappingExecution], int]:
        """List executions with filters."""
        query = self.platform_db.query(MappingExecution)

        if project_id:
            query = query.filter(MappingExecution.project_id == project_id)
        
        if mapping_id:
            query = query.filter(MappingExecution.mapping_id == mapping_id)
        
        if status:
            query = query.filter(MappingExecution.status == status)

        total = query.count()
        
        executions = query.order_by(
            MappingExecution.created_at.desc()
        ).offset(skip).limit(limit).all()

        return executions, total

    def get_execution_records(
        self,
        execution_id: UUID,
        status: Optional[str] = None,
        has_errors: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100
    ) -> Tuple[List[MappingExecutionRecord], int]:
        """Get execution records with filters."""
        query = self.platform_db.query(MappingExecutionRecord).filter(
            MappingExecutionRecord.execution_id == execution_id
        )

        if status:
            query = query.filter(MappingExecutionRecord.status == status)

        if has_errors is not None:
            query = query.filter(MappingExecutionRecord.has_errors == has_errors)

        total = query.count()

        records = query.order_by(
            MappingExecutionRecord.processing_order
        ).offset(skip).limit(limit).all()

        return records, total

    def get_execution_errors(
        self,
        execution_id: UUID,
        category: Optional[str] = None,
        severity: Optional[str] = None,
        is_resolved: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100
    ) -> Tuple[List[MappingExecutionError], int]:
        """Get execution errors with filters."""
        query = self.platform_db.query(MappingExecutionError).filter(
            MappingExecutionError.execution_id == execution_id
        )

        if category:
            query = query.filter(MappingExecutionError.error_category == category)

        if severity:
            query = query.filter(MappingExecutionError.error_severity == severity)

        if is_resolved is not None:
            query = query.filter(MappingExecutionError.is_resolved == is_resolved)

        total = query.count()

        errors = query.order_by(
            MappingExecutionError.occurred_at.desc()
        ).offset(skip).limit(limit).all()

        return errors, total

    def resolve_error(
        self,
        error_id: UUID,
        resolved_by: str,
        resolution_action: str,
        resolution_notes: Optional[str] = None
    ) -> MappingExecutionError:
        """Mark an error as resolved."""
        error = self.platform_db.query(MappingExecutionError).filter(
            MappingExecutionError.id == error_id
        ).first()
        
        if not error:
            raise ValueError(f"Error {error_id} not found")

        error.is_resolved = True
        error.resolved_by = resolved_by
        error.resolved_at = datetime.utcnow()
        error.resolution_action = resolution_action
        error.resolution_notes = resolution_notes

        self.platform_db.commit()
        self.platform_db.refresh(error)

        return error

    # =========================================================================
    # PREVIEW AND VALIDATION
    # =========================================================================

    def preview_mapping(
        self,
        request: PreviewMappingRequest
    ) -> PreviewMappingResponse:
        """Preview transformation results without persisting."""
        mapping = self._get_mapping(request.mapping_id)
        if not mapping:
            raise ValueError(f"Mapping {request.mapping_id} not found")

        source_table = self._get_source_table(mapping.source_table_id)
        load_table = self._get_load_table(mapping.load_table_id)

        if not source_table or not load_table:
            raise ValueError("Source or load table not found")

        # Use transformation table if available
        effective_source = self._get_effective_source_table_name(mapping.source_table_id)

        # Fetch sample records from clientdata DB
        sample_records = self._fetch_source_batch(
            effective_source,
            request.sample_size,
            0,
            None
        )

        # Serialize ORM relationships to dicts for preview
        field_mappings_dict = self._serialize_field_mappings(mapping)
        transform_rules_dict = self._serialize_transform_rules(mapping)
        reference_joins_dict = self._serialize_reference_joins(mapping)
        default_values_dict = self._serialize_default_values(mapping)

        results = []
        successful = 0
        failed = 0
        field_values = {}

        for idx, source_record in enumerate(sample_records):
            try:
                transformed, applied_transforms = self._apply_transformations(
                    source_record,
                    field_mappings_dict,
                    transform_rules_dict
                )

                lookup_results = None
                if request.include_lookup_results:
                    lookup_results, _ = self._perform_lookups(
                        transformed,
                        reference_joins_dict
                    )
                    transformed.update(lookup_results)

                applied_defaults = self._apply_defaults(
                    transformed,
                    default_values_dict
                )

                validation = self._validate_record(transformed, load_table)

                for field, value in transformed.items():
                    if field not in field_values:
                        field_values[field] = 0
                    if value is not None:
                        field_values[field] += 1

                results.append(PreviewTransformResult(
                    source_row_number=idx,
                    source_record_id=source_record.get("_src_id"),
                    source_data=source_record,
                    transformed_data=transformed,
                    lookup_results=lookup_results,
                    applied_transforms=applied_transforms,
                    applied_defaults=applied_defaults,
                    validation_passed=validation["passed"],
                    validation_warnings=validation.get("warnings"),
                    validation_errors=[e["message"] for e in validation.get("errors", [])]
                ))

                if validation["passed"]:
                    successful += 1
                else:
                    failed += 1

            except Exception as e:
                failed += 1
                results.append(PreviewTransformResult(
                    source_row_number=idx,
                    source_record_id=source_record.get("_src_id"),
                    source_data=source_record,
                    transformed_data={},
                    validation_passed=False,
                    validation_errors=[str(e)]
                ))

        sample_count = len(sample_records)
        field_coverage = {
            field: (count / sample_count * 100) if sample_count > 0 else 0
            for field, count in field_values.items()
        }

        source_fields = set()
        for rec in sample_records:
            source_fields.update(rec.keys())
        
        mapped_source_fields = set()
        if field_mappings_dict:
            for v in field_mappings_dict.values():
                if isinstance(v, str):
                    mapped_source_fields.add(v)
                elif isinstance(v, dict) and 'source_field' in v:
                    mapped_source_fields.add(v['source_field'])
        
        unmapped_source = list(source_fields - mapped_source_fields - {"_src_id", "_created_at", "_updated_at"})

        required_targets = []
        if load_table.column_definitions:
            for col in load_table.column_definitions:
                if col.get("nullable") is False and col.get("name") not in field_values:
                    required_targets.append(col.get("name"))

        return PreviewMappingResponse(
            mapping_id=mapping.id,
            mapping_name=mapping.mapping_name,
            source_table_name=source_table.table_name,
            load_table_name=load_table.table_name,
            sample_count=sample_count,
            successful_transforms=successful,
            failed_transforms=failed,
            results=results,
            field_coverage=field_coverage,
            unmapped_source_fields=unmapped_source,
            unmapped_required_targets=required_targets
        )

    def validate_mapping(
        self,
        request: ValidateMappingRequest
    ) -> ValidateMappingResponse:
        """Validate a mapping configuration."""
        mapping = self._get_mapping(request.mapping_id)
        if not mapping:
            raise ValueError(f"Mapping {request.mapping_id} not found")

        source_table = self._get_source_table(mapping.source_table_id)
        load_table = self._get_load_table(mapping.load_table_id)

        results = []
        checks_passed = 0
        checks_failed = 0

        schema_results = self._validate_schema(mapping, source_table, load_table)
        for result in schema_results:
            results.append(result)
            if result.passed:
                checks_passed += 1
            else:
                checks_failed += 1

        if request.validation_level in ["standard", "full"]:
            data_results = self._validate_data_sample(
                mapping, source_table, load_table, request.sample_size
            )
            for result in data_results:
                results.append(result)
                if result.passed:
                    checks_passed += 1
                else:
                    checks_failed += 1

        if request.validation_level == "full":
            ref_results = self._validate_references(mapping)
            for result in ref_results:
                results.append(result)
                if result.passed:
                    checks_passed += 1
                else:
                    checks_failed += 1

        is_valid = checks_failed == 0

        return ValidateMappingResponse(
            mapping_id=mapping.id,
            mapping_name=mapping.mapping_name,
            is_valid=is_valid,
            validation_level=request.validation_level,
            checks_performed=len(results),
            checks_passed=checks_passed,
            checks_failed=checks_failed,
            results=results,
            schema_validation={"passed": all(r.passed for r in results if r.check_type == "schema")},
            data_validation={"passed": all(r.passed for r in results if r.check_type == "data")},
            reference_validation={"passed": all(r.passed for r in results if r.check_type == "reference")},
            recommendations=self._generate_recommendations(results)
        )

    def _validate_schema(
        self,
        mapping: SourceToLoadMapping,
        source_table: SourceTableDefinition,
        load_table: LoadTableDefinition
    ) -> List[ValidationResult]:
        """Validate mapping schema configuration."""
        results = []

        # Serialize ORM relationship for dict-based checks
        field_mappings_dict = self._serialize_field_mappings(mapping)

        has_mappings = bool(field_mappings_dict)
        results.append(ValidationResult(
            check_name="Field Mappings Defined",
            check_type="schema",
            passed=has_mappings,
            severity="error" if not has_mappings else "info",
            message="Field mappings are defined" if has_mappings else "No field mappings defined"
        ))

        if load_table.column_definitions:
            required_targets = [
                col["name"] for col in load_table.column_definitions
                if not col.get("nullable", True) and col["name"] not in ["_load_id", "_execution_id", "_loaded_at"]
            ]

            mapped_targets = set(field_mappings_dict.keys())
            missing_required = set(required_targets) - mapped_targets

            results.append(ValidationResult(
                check_name="Required Fields Mapped",
                check_type="schema",
                passed=len(missing_required) == 0,
                severity="error" if missing_required else "info",
                message=f"Missing required fields: {list(missing_required)}" if missing_required else "All required fields are mapped",
                details={"missing_fields": list(missing_required)} if missing_required else None
            ))

        return results

    def _validate_data_sample(
        self,
        mapping: SourceToLoadMapping,
        source_table: SourceTableDefinition,
        load_table: LoadTableDefinition,
        sample_size: int
    ) -> List[ValidationResult]:
        """Validate data by sampling source records from clientdata DB."""
        results = []

        try:
            effective_source = self._get_effective_source_table_name(mapping.source_table_id)
            sample = self._fetch_source_batch(
                effective_source,
                sample_size,
                0,
                None
            )

            if not sample:
                results.append(ValidationResult(
                    check_name="Source Data Available",
                    check_type="data",
                    passed=False,
                    severity="warning",
                    message="No source data found for validation"
                ))
                return results

            results.append(ValidationResult(
                check_name="Source Data Available",
                check_type="data",
                passed=True,
                severity="info",
                message=f"Found {len(sample)} source records for validation"
            ))

            field_mappings_dict = self._serialize_field_mappings(mapping)
            if field_mappings_dict:
                null_counts = {}
                for target, source in field_mappings_dict.items():
                    if isinstance(source, str):
                        null_count = sum(1 for r in sample if r.get(source) is None)
                        if null_count > 0:
                            null_counts[source] = null_count

                high_null_fields = {k: v for k, v in null_counts.items() if v > len(sample) * 0.5}
                
                results.append(ValidationResult(
                    check_name="Null Value Check",
                    check_type="data",
                    passed=len(high_null_fields) == 0,
                    severity="warning" if high_null_fields else "info",
                    message=f"Fields with >50% null values: {list(high_null_fields.keys())}" if high_null_fields else "No significant null value issues",
                    details={"null_counts": null_counts} if null_counts else None
                ))

        except Exception as e:
            results.append(ValidationResult(
                check_name="Data Validation",
                check_type="data",
                passed=False,
                severity="error",
                message=f"Data validation failed: {str(e)}"
            ))

        return results

    def _validate_references(
        self,
        mapping: SourceToLoadMapping
    ) -> List[ValidationResult]:
        """Validate reference data configurations (clientdata reference tables)."""
        results = []

        reference_joins_dict = self._serialize_reference_joins(mapping)
        if not reference_joins_dict:
            results.append(ValidationResult(
                check_name="Reference Joins",
                check_type="reference",
                passed=True,
                severity="info",
                message="No reference joins configured"
            ))
            return results

        for target_field, config in reference_joins_dict.items():
            ref_table = config.get("reference_table")
            
            try:
                count_sql = f'SELECT COUNT(*) FROM "{ref_table}"'
                result = self.clientdata_db.execute(text(count_sql))
                count = result.scalar()

                results.append(ValidationResult(
                    check_name=f"Reference Table: {ref_table}",
                    check_type="reference",
                    passed=count > 0,
                    severity="warning" if count == 0 else "info",
                    message=f"Reference table '{ref_table}' has {count} records"
                ))
            except Exception as e:
                results.append(ValidationResult(
                    check_name=f"Reference Table: {ref_table}",
                    check_type="reference",
                    passed=False,
                    severity="error",
                    message=f"Cannot access reference table '{ref_table}': {str(e)}"
                ))

        return results

    def _generate_recommendations(
        self,
        results: List[ValidationResult]
    ) -> List[str]:
        """Generate recommendations based on validation results."""
        recommendations = []

        for result in results:
            if not result.passed:
                if "missing" in result.message.lower():
                    recommendations.append(f"Map the missing required fields: {result.details}")
                elif "null" in result.message.lower():
                    recommendations.append("Consider adding default values for fields with high null rates")
                elif "reference" in result.check_type.lower():
                    recommendations.append("Verify reference table data is populated before execution")

        return recommendations
