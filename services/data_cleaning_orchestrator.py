"""
Data Cleaning Orchestrator
==========================

Main orchestrator for data cleaning pipeline.
Coordinates rule execution, tracks progress, and manages results.

🔧 REFACTORED (2026-01-20): Now handles all file I/O operations via FileCatalogService

Architecture Pattern:
- Orchestrator handles: file retrieval, storage, status updates, audit
- Cleaning logic: pure data transformation
- Celery tasks: just lifecycle management

This separation ensures:
1. Tasks are testable without MinIO
2. Single point for file I/O (governance, audit)
3. Retry resilience
4. Clean separation of concerns

Author: DataForge AI
Date: 2026-01-12
Updated: 2026-01-20
"""

from typing import List, Dict, Any, Optional, Callable
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session
import pandas as pd
import logging
import time

from .rule_engine_service import RuleEngineService
from src.models.rule_model import Rule
from src.models.rules_engine_models import RuleExecution

logger = logging.getLogger(__name__)


class CleaningProgress:
    """Track cleaning progress"""
    
    def __init__(self, total_records: int):
        self.total_records = total_records
        self.current_record = 0
        self.current_rule = None
        self.start_time = time.time()
        
    def update(self, record_num: int, rule_name: str):
        self.current_record = record_num
        self.current_rule = rule_name
        
    def get_percentage(self) -> float:
        if self.total_records == 0:
            return 0.0
        return (self.current_record / self.total_records) * 100
    
    def get_elapsed_seconds(self) -> float:
        return time.time() - self.start_time


class CleaningStatistics:
    """Collect cleaning statistics"""
    
    def __init__(self):
        self.records_processed = 0
        self.records_modified = 0
        self.transformations = {}
        self.errors = []
        self.quality_scores = []
        
    def add_transformation(self, transformation: str):
        self.transformations[transformation] = self.transformations.get(transformation, 0) + 1
    
    def add_error(self, error: str):
        self.errors.append(error)
    
    def add_quality_score(self, score: float):
        self.quality_scores.append(score)
    
    def get_average_quality_score(self) -> float:
        if not self.quality_scores:
            return 0.0
        return sum(self.quality_scores) / len(self.quality_scores)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "records_processed": self.records_processed,
            "records_modified": self.records_modified,
            "transformations": self.transformations,
            "errors": self.errors[:10],  # Top 10 errors
            "average_quality_score": self.get_average_quality_score()
        }


class DataCleaningOrchestrator:
    """
    Main orchestrator for data cleaning pipeline
    
    Coordinates:
    - File retrieval from MinIO (via FileCatalogService)
    - Rule retrieval from Rules Engine
    - Rule execution in order
    - Progress tracking
    - Result storage (via FileCatalogService)
    - Status updates and audit trail
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.rule_engine = RuleEngineService(db)
        self.progress = None
        self.statistics = None
        self._file_service = None
    
    @property
    def file_service(self):
        """Lazy load file service to avoid circular imports."""
        if self._file_service is None:
            from services.file_catalog_service import FileCatalogService
            self._file_service = FileCatalogService(self.db)
        return self._file_service
    
    # ========================================================================
    # 🔧 NEW (2026-01-20): Full Workflow with File I/O
    # ========================================================================
    
    async def execute_cleaning(
        self,
        file_id: UUID,
        entity_type: str = "CUSTOMER",
        project_id: Optional[UUID] = None,
        executed_by: str = "SYSTEM",
        progress_callback: Optional[Callable[[Dict], None]] = None,
        use_celery: bool = True
    ) -> Dict[str, Any]:
        """
        Execute complete data cleaning workflow with file I/O.
        
        This is the MAIN ENTRY POINT for data cleaning when called from Celery tasks.
        It handles the complete workflow:
        1. Update status to in_progress
        2. Retrieve file data from MinIO
        3. Execute cleaning rules
        4. Store cleaned results to MinIO
        5. Update file catalog status
        6. Create audit trail
        
        Args:
            file_id: File ID to clean
            entity_type: Entity type (CUSTOMER, SUPPLIER, EMPLOYEE, ADDRESS)
            project_id: Optional project ID for scoped rules
            executed_by: User/system that initiated cleaning
            progress_callback: Optional callback for progress updates
            use_celery: If True (unused now, for backward compat)
        
        Returns:
            Dict with:
            - status: 'SUCCESS' or 'FAILED'
            - file_id: str
            - records_processed: int
            - records_modified: int
            - execution_duration_ms: int
            - quality_score: float
            - cleaned_file_path: str (if successful)
            - error: str (if failed)
        """
        start_time = time.time()
        
        logger.info(
            f"Starting data cleaning orchestration for file {file_id}",
            extra={
                'file_id': str(file_id),
                'entity_type': entity_type,
                'executed_by': executed_by
            }
        )
        
        try:
            # Step 1: Update status to in_progress
            await self.file_service.update_processing_status(
                file_id=file_id,
                version_type="cleaning",
                status="in_progress"
            )
            
            # Step 2: Retrieve file data from MinIO
            if progress_callback:
                progress_callback({
                    'current': 0,
                    'total': 0,
                    'percentage': 0.0,
                    'status': 'Loading file data...'
                })
            
            records, metadata = await self.file_service.get_file_records_for_processing(
                file_id=file_id,
                version="raw"
            )
            
            total_records = len(records)
            logger.info(f"Loaded {total_records} records from file {file_id}")
            
            if progress_callback:
                progress_callback({
                    'current': 0,
                    'total': total_records,
                    'percentage': 0.0,
                    'status': f'Loaded {total_records} records, starting cleaning...'
                })
            
            # Step 3: Execute cleaning rules
            result = self.clean_dataset(
                records=records,
                entity_type=entity_type,
                project_id=project_id,
                executed_by=executed_by,
                progress_callback=progress_callback
            )
            
            cleaned_records = result['cleaned_records']
            statistics = result['statistics']
            
            logger.info(
                f"Cleaning completed: {statistics['records_processed']} processed, "
                f"{statistics['records_modified']} modified"
            )
            
            # Step 4: Store cleaned results to MinIO
            if progress_callback:
                progress_callback({
                    'current': total_records,
                    'total': total_records,
                    'percentage': 95.0,
                    'status': 'Saving cleaned data...'
                })
            
            cleaned_file_path = await self.file_service.save_processed_file(
                file_id=file_id,
                records=cleaned_records,
                version_type="cleaned",
                statistics=statistics
            )
            
            # Step 5: Calculate final metrics
            execution_duration_ms = int((time.time() - start_time) * 1000)
            statistics['execution_duration_ms'] = execution_duration_ms
            
            # Step 6: Create audit log
            await self._create_audit_log(
                file_id=file_id,
                entity_type=entity_type,
                executed_by=executed_by,
                statistics=statistics,
                status="SUCCESS"
            )
            
            if progress_callback:
                progress_callback({
                    'current': total_records,
                    'total': total_records,
                    'percentage': 100.0,
                    'status': 'Cleaning completed successfully'
                })
            
            logger.info(
                f"Data cleaning orchestration completed for file {file_id}",
                extra={
                    'file_id': str(file_id),
                    'records_processed': statistics['records_processed'],
                    'records_modified': statistics['records_modified'],
                    'duration_ms': execution_duration_ms
                }
            )

            from services.notification_helpers import notify_task_completed
            notify_task_completed(
                self.db,
                task_type="data_cleaning",
                task_id=str(file_id),
                result_summary=(
                    f"{statistics['records_modified']}/{statistics['records_processed']} records cleaned, "
                    f"quality score {statistics.get('average_quality_score', 0.0):.1f}%"
                ),
                user_id=executed_by,
                project_id=project_id,
                file_id=str(file_id),
            )

            return {
                'status': 'SUCCESS',
                'file_id': str(file_id),
                'records_processed': statistics['records_processed'],
                'records_modified': statistics['records_modified'],
                'execution_duration_ms': execution_duration_ms,
                'quality_score': statistics.get('average_quality_score', 0.0),
                'transformations': statistics.get('transformations', {}),
                'cleaned_file_path': cleaned_file_path
            }
            
        except Exception as e:
            logger.error(
                f"Data cleaning orchestration failed for file {file_id}: {str(e)}",
                exc_info=True
            )
            
            # Update status to failed
            try:
                await self.file_service.update_processing_status(
                    file_id=file_id,
                    version_type="cleaning",
                    status="failed",
                    error_message=str(e)
                )
            except Exception as update_err:
                logger.error(f"Failed to update status: {update_err}")
            
            # Create audit log for failure
            try:
                await self._create_audit_log(
                    file_id=file_id,
                    entity_type=entity_type,
                    executed_by=executed_by,
                    statistics={'error': str(e)},
                    status="FAILED"
                )
            except Exception as audit_err:
                logger.error(f"Failed to create audit log: {audit_err}")

            from services.notification_helpers import notify_task_failed
            notify_task_failed(
                self.db,
                task_type="data_cleaning",
                task_id=str(file_id),
                error_message=str(e),
                user_id=executed_by,
                project_id=project_id,
                file_id=str(file_id),
            )

            return {
                'status': 'FAILED',
                'file_id': str(file_id),
                'error': str(e)
            }
    
    async def _create_audit_log(
        self,
        file_id: UUID,
        entity_type: str,
        executed_by: str,
        statistics: Dict[str, Any],
        status: str
    ) -> None:
        """Create audit log entry for cleaning operation."""
        try:
            from src.models.platform_models import AuditLog
            
            audit_entry = AuditLog(
                event_type="DATA_CLEANING",
                entity_type="FILE",
                entity_id=file_id,
                user_name=executed_by,
                action=f"DATA_CLEANING_{status}",
                description=f"Data cleaning {status.lower()} for entity type {entity_type}",
                after_state=statistics
            )
            
            self.db.add(audit_entry)
            self.db.commit()
            
        except Exception as e:
            logger.warning(f"Failed to create audit log: {str(e)}")
    
    # ========================================================================
    # EXISTING clean_dataset METHOD (unchanged logic, still usable standalone)
    # ========================================================================
    
    def clean_dataset(
        self,
        records: List[Dict[str, Any]],
        entity_type: str = "CUSTOMER",
        project_id: Optional[UUID] = None,
        executed_by: Optional[str] = None,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        Clean entire dataset using Rules Engine
        
        This method contains the PURE CLEANING LOGIC - no file I/O.
        Can be used standalone with pre-loaded records or via execute_cleaning().
        
        Args:
            records: List of records to clean
            entity_type: Entity type (CUSTOMER, SUPPLIER, EMPLOYEE)
            project_id: Optional project ID
            executed_by: Optional user ID
            progress_callback: Optional callback for progress updates
            
        Returns:
            Dictionary with cleaned records and statistics
        """
        logger.info(
            f"Starting data cleaning: {len(records)} records, "
            f"entity_type={entity_type}, project_id={project_id}"
        )
        
        # Initialize progress and statistics
        self.progress = CleaningProgress(len(records))
        self.statistics = CleaningStatistics()
        
        start_time = time.time()
        
        # Step 1: Get rules from Rules Engine
        rules = self.rule_engine.get_rules_for_cleaning(
            entity_type=entity_type,
            project_id=project_id
        )
        
        if not rules:
            logger.warning(f"No rules found for entity_type={entity_type}")
            return {
                "cleaned_records": records,
                "statistics": {"records_processed": len(records), "records_modified": 0},
                "message": "No rules found"
            }
        
        logger.info(f"Retrieved {len(rules)} rules for execution")
        
        # Step 2: Clean each record
        cleaned_records = []
        
        for record_idx, record in enumerate(records, 1):
            try:
                # Create a working copy
                cleaned_record = record.copy()
                record_modified = False
                record_id = str(record.get("id", record_idx))
                
                # Execute each rule in order
                for rule in rules:
                    # Update progress
                    self.progress.update(record_idx, rule.rule_name)
                    
                    if progress_callback:
                        progress_callback({
                            "current": record_idx,
                            "total": len(records),
                            "percentage": self.progress.get_percentage() * 0.9,  # Reserve 10% for saving
                            "current_rule": rule.rule_name
                        })
                    
                    # Execute rule
                    try:
                        # Get handler and execute
                        from .rule_handlers import get_handler_for_rule_type
                        
                        rule_def = rule.rule_definition
                        rule_type = rule_def.get("type")
                        config = rule_def.get("config", {})
                        
                        handler = get_handler_for_rule_type(rule_type)
                        result = handler.execute(cleaned_record, config)
                        
                        # If rule applied successfully, mark as modified
                        if result.success:
                            record_modified = True
                            
                            # Track transformations
                            for transformation in result.transformations:
                                self.statistics.add_transformation(transformation)
                        
                        # Log every 50 records
                        if record_idx % 50 == 0:
                            logger.info(
                                f"Progress: {record_idx}/{len(records)} records, "
                                f"rule: {rule.rule_code}"
                            )
                    
                    except Exception as e:
                        logger.error(
                            f"Error executing rule {rule.rule_code} on record {record_id}: {e}",
                            exc_info=True
                        )
                        self.statistics.add_error(f"Rule {rule.rule_code}: {str(e)}")
                
                # Calculate quality score for this record
                quality_score = self._calculate_quality_score(cleaned_record)
                cleaned_record["data_quality_score"] = quality_score
                cleaned_record["cleaned_at"] = datetime.utcnow().isoformat()
                
                self.statistics.add_quality_score(quality_score)
                
                # Add to results
                cleaned_records.append(cleaned_record)
                
                # Update statistics
                self.statistics.records_processed += 1
                if record_modified:
                    self.statistics.records_modified += 1
            
            except Exception as e:
                logger.error(f"Error processing record {record_idx}: {e}", exc_info=True)
                self.statistics.add_error(f"Record {record_idx}: {str(e)}")
                # Add original record on error
                cleaned_records.append(record)
        
        # Calculate duration
        duration_ms = int((time.time() - start_time) * 1000)
        
        logger.info(
            f"Data cleaning completed: {self.statistics.records_processed} records processed, "
            f"{self.statistics.records_modified} modified in {duration_ms}ms"
        )
        
        return {
            "cleaned_records": cleaned_records,
            "statistics": {
                "records_processed": self.statistics.records_processed,
                "records_modified": self.statistics.records_modified,
                "execution_duration_ms": duration_ms,
                "average_quality_score": self.statistics.get_average_quality_score(),
                "transformations": self.statistics.transformations,
                "errors": self.statistics.errors[:10]  # Top 10 errors
            },
            "rules_executed": [
                {
                    "rule_code": rule.rule_code,
                    "rule_name": rule.rule_name,
                    "execution_order": rule.execution_order
                }
                for rule in rules
            ]
        }
    
    def _calculate_quality_score(self, record: Dict[str, Any]) -> float:
        """
        Calculate data quality score for a record
        
        Score based on:
        - Completeness (required fields filled)
        - Validity (fields pass validation)
        - Consistency (cross-field checks)
        
        Returns:
            Quality score (0-100)
        """
        score = 100.0
        
        # Check completeness
        required_fields = [
            "entity_name_clean",
            "address1_clean",
            "city_clean",
            "country_clean"
        ]
        
        for field in required_fields:
            if not record.get(field):
                score -= 10
        
        # Check validation status
        if record.get("validation_status") == "INVALID":
            score -= 20
        
        # Bonus for geocoding
        if record.get("latitude") and record.get("longitude"):
            score += 5
        
        # Ensure score is within bounds
        return max(0.0, min(100.0, score))
    
    def get_progress(self) -> Dict[str, Any]:
        """
        Get current cleaning progress
        
        Returns:
            Progress information
        """
        if not self.progress:
            return {"status": "not_started"}
        
        return {
            "status": "running",
            "current": self.progress.current_record,
            "total": self.progress.total_records,
            "percentage": self.progress.get_percentage(),
            "current_rule": self.progress.current_rule,
            "elapsed_seconds": self.progress.get_elapsed_seconds()
        }
