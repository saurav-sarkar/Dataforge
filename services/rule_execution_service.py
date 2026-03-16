"""
Rule Execution Service
Handles rule execution, tracking, and history
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
import time
import logging
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from src.models.rule_model import Rule
from src.models.rules_engine_models import RuleExecution, RuleExecutionDetail
from schemas.rules_engine_schemas import (
    ExecuteRuleRequest,
    ExecuteRulesRequest,
    RuleExecutionResponse
)
from services.rule_handlers import get_handler_for_rule_type, HANDLER_REGISTRY, RuleExecutionResult

logger = logging.getLogger(__name__)


class RuleExecutionService:
    """Service for executing rules and tracking results"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Execute Operations
    # ========================================================================
    
    def execute_rule(
        self,
        rule_id: UUID,
        data: Dict[str, Any],
        dataset_version_id: Optional[UUID] = None,
        batch_id: Optional[UUID] = None,
        execution_mode: str = 'VALIDATION',
        executed_by: Optional[str] = None
    ) -> RuleExecution:
        """
        Execute a single rule on data
        
        Args:
            rule_id: UUID of the rule to execute
            data: Data to process
            dataset_version_id: Optional dataset version ID
            batch_id: Optional batch ID
            execution_mode: BATCH, REALTIME, or VALIDATION
            executed_by: Username of executor
            
        Returns:
            RuleExecution object with results
        """
        # Get rule
        rule = self.db.query(Rule).filter(Rule.id == rule_id).first()
        if not rule:
            raise ValueError(f"Rule with ID {rule_id} not found")
        
        # Create execution record
        execution = RuleExecution(
            rule_id=rule_id,
            dataset_version_id=dataset_version_id,
            batch_id=batch_id,
            execution_timestamp=datetime.now(),
            execution_mode=execution_mode,
            executed_by=executed_by
        )
        
        # Execute rule
        start_time = time.time()
        
        try:
            # Execute based on rule type
            result = self._execute_rule_logic(rule, data)
            
            # Calculate duration
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Update execution record
            execution.execution_duration_ms = duration_ms
            execution.records_processed = result.get('records_processed', 1)
            execution.records_passed = result.get('records_passed', 0)
            execution.records_failed = result.get('records_failed', 0)
            execution.records_modified = result.get('records_modified', 0)
            execution.execution_status = 'SUCCESS'
            
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            execution.execution_duration_ms = duration_ms
            execution.execution_status = 'FAILED'
            execution.error_message = str(e)
            execution.error_details = {'exception': type(e).__name__}
        
        # Save execution
        self.db.add(execution)
        self.db.commit()
        self.db.refresh(execution)
        
        return execution
    
    def execute_rules_batch(
        self,
        dataset_version_id: UUID,
        data: Optional[Dict[str, Any]] = None,
        rule_codes: Optional[List[str]] = None,
        batch_id: Optional[UUID] = None,
        source_table_id: Optional[UUID] = None,
        execution_mode: str = 'BATCH',
        executed_by: Optional[str] = None
    ) -> List[RuleExecution]:
        """
        Execute multiple rules on data and track results.

        Args:
            dataset_version_id: Dataset version to process
            data: Data record to execute rules against
            rule_codes: Optional list of rule codes to execute (executes all if None)
            batch_id: Optional batch ID
            source_table_id: Optional source table ID
            execution_mode: Execution mode
            executed_by: Username of executor

        Returns:
            List of RuleExecution objects with results
        """
        # Get rules to execute
        if rule_codes:
            rules = self.db.query(Rule).filter(
                Rule.rule_code.in_(rule_codes),
                Rule.status == 'ACTIVE'
            ).order_by(Rule.priority, Rule.execution_order).all()
        else:
            rules = self.db.query(Rule).filter(
                Rule.status == 'ACTIVE'
            ).order_by(Rule.priority, Rule.execution_order).all()

        executions = []
        record_data = data or {}

        for rule in rules:
            # Create execution record with RUNNING status
            execution = RuleExecution(
                rule_id=rule.id,
                dataset_version_id=dataset_version_id,
                batch_id=batch_id,
                source_table_id=source_table_id,
                execution_timestamp=datetime.now(),
                execution_mode=execution_mode,
                executed_by=executed_by,
                execution_status='RUNNING'
            )
            self.db.add(execution)
            self.db.flush()

            # Execute the rule
            start_time = time.time()
            try:
                result = self._execute_rule_logic(rule, record_data)
                duration_ms = int((time.time() - start_time) * 1000)

                execution.execution_duration_ms = duration_ms
                execution.records_processed = result.get('records_processed', 1)
                execution.records_passed = result.get('records_passed', 0)
                execution.records_failed = result.get('records_failed', 0)
                execution.records_modified = result.get('records_modified', 0)
                execution.execution_status = 'SUCCESS'

            except Exception as e:
                duration_ms = int((time.time() - start_time) * 1000)
                execution.execution_duration_ms = duration_ms
                execution.execution_status = 'FAILED'
                execution.error_message = str(e)
                execution.error_details = {'exception': type(e).__name__}
                logger.error(f"Rule {rule.rule_code} batch execution failed: {e}")

            executions.append(execution)

        self.db.commit()
        for ex in executions:
            self.db.refresh(ex)

        return executions
    
    def _execute_rule_logic(
        self,
        rule: Rule,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute rule logic by dispatching to the handler registry.

        Uses rule_definition['type'] to look up the handler from HANDLER_REGISTRY.
        If no handler exists for the rule type, logs a warning and marks as passed
        (non-blocking no-op for unimplemented handbook rules).

        Args:
            rule: Rule object
            data: Data to process

        Returns:
            Dictionary with execution results including detail records
        """
        result = {
            'records_processed': 1,
            'records_passed': 0,
            'records_failed': 0,
            'records_modified': 0,
            'details': []
        }

        # Use merged definition if project override was applied, else original
        rule_def = getattr(rule, '_merged_definition', None) or rule.rule_definition or {}
        rule_type = rule_def.get('type')
        config = rule_def.get('config', {})

        if not rule_type:
            # No type field in definition — pass through as no-op
            logger.debug(f"Rule {rule.rule_code} has no 'type' in definition, passing through")
            result['records_passed'] = 1
            return result

        if rule_type not in HANDLER_REGISTRY:
            # Handler not yet implemented — non-blocking no-op
            logger.warning(
                f"No handler for rule type '{rule_type}' (rule {rule.rule_code}), "
                f"skipping as passed"
            )
            result['records_passed'] = 1
            return result

        try:
            handler = get_handler_for_rule_type(rule_type)
            exec_result: RuleExecutionResult = handler.execute(data, config)

            result['details'].append(exec_result.to_dict())

            if exec_result.value_before != exec_result.value_after and exec_result.value_after is not None:
                result['records_modified'] = 1

            if exec_result.success:
                result['records_passed'] = 1
            else:
                result['records_failed'] = 1

        except Exception as e:
            logger.error(f"Handler error for rule {rule.rule_code}: {e}", exc_info=True)
            result['records_failed'] = 1
            result['details'].append({
                'success': False,
                'field_name': 'error',
                'value_before': None,
                'value_after': None,
                'message': str(e),
                'confidence': 0,
            })

        return result
    
    # ========================================================================
    # History Operations
    # ========================================================================
    
    def get_execution_history(
        self,
        rule_id: Optional[UUID] = None,
        dataset_version_id: Optional[UUID] = None,
        batch_id: Optional[UUID] = None,
        execution_status: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[RuleExecution]:
        """
        Get execution history with filters
        
        Args:
            rule_id: Filter by rule
            dataset_version_id: Filter by dataset version
            batch_id: Filter by batch
            execution_status: Filter by status
            start_date: Filter by start date
            end_date: Filter by end date
            skip: Pagination offset
            limit: Pagination limit
            
        Returns:
            List of RuleExecution objects
        """
        query = self.db.query(RuleExecution)
        
        if rule_id:
            query = query.filter(RuleExecution.rule_id == rule_id)
        
        if dataset_version_id:
            query = query.filter(RuleExecution.dataset_version_id == dataset_version_id)
        
        if batch_id:
            query = query.filter(RuleExecution.batch_id == batch_id)
        
        if execution_status:
            query = query.filter(RuleExecution.execution_status == execution_status)
        
        if start_date:
            query = query.filter(RuleExecution.execution_timestamp >= start_date)
        
        if end_date:
            query = query.filter(RuleExecution.execution_timestamp <= end_date)
        
        query = query.order_by(RuleExecution.execution_timestamp.desc())
        query = query.offset(skip).limit(limit)
        
        return query.all()
    
    def get_execution_details(
        self,
        execution_id: UUID
    ) -> Optional[RuleExecution]:
        """
        Get execution with details
        
        Args:
            execution_id: UUID of execution
            
        Returns:
            RuleExecution object with details
        """
        return self.db.query(RuleExecution).filter(
            RuleExecution.id == execution_id
        ).first()
    
    def get_execution_summary(
        self,
        rule_id: Optional[UUID] = None,
        dataset_version_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """
        Get execution summary statistics
        
        Args:
            rule_id: Optional rule filter
            dataset_version_id: Optional dataset version filter
            
        Returns:
            Dictionary with summary stats
        """
        from sqlalchemy import case
        
        query = self.db.query(
            func.count(RuleExecution.id).label('total_executions'),
            func.count(case((RuleExecution.execution_status == 'SUCCESS', 1))).label('successful'),
            func.count(case((RuleExecution.execution_status == 'FAILED', 1))).label('failed'),
            func.sum(RuleExecution.records_processed).label('total_records'),
            func.sum(RuleExecution.records_passed).label('total_passed'),
            func.sum(RuleExecution.records_failed).label('total_failed'),
            func.avg(RuleExecution.execution_duration_ms).label('avg_duration_ms')
        )
        
        if rule_id:
            query = query.filter(RuleExecution.rule_id == rule_id)
        
        if dataset_version_id:
            query = query.filter(RuleExecution.dataset_version_id == dataset_version_id)
        
        result = query.first()
        
        return {
            'total_executions': result.total_executions or 0,
            'successful_executions': result.successful or 0,
            'failed_executions': result.failed or 0,
            'total_records_processed': result.total_records or 0,
            'total_records_passed': result.total_passed or 0,
            'total_records_failed': result.total_failed or 0,
            'average_duration_ms': int(result.avg_duration_ms) if result.avg_duration_ms else 0,
            'success_rate': (result.successful / result.total_executions * 100) if result.total_executions else 0
        }
    
    # ========================================================================
    # Validation Operations
    # ========================================================================
    
    def validate_data_against_rules(
        self,
        data: Dict[str, Any],
        rule_codes: List[str],
        executed_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Validate data against specified rules without persisting
        
        Args:
            data: Data to validate
            rule_codes: List of rule codes to apply
            executed_by: Username
            
        Returns:
            Dictionary with validation results
        """
        results = {
            'is_valid': True,
            'rules_checked': 0,
            'rules_passed': 0,
            'rules_failed': 0,
            'errors': [],
            'warnings': [],
            'modified_data': data.copy()
        }
        
        # Get rules
        rules = self.db.query(Rule).filter(
            Rule.rule_code.in_(rule_codes),
            Rule.status == 'ACTIVE'
        ).order_by(Rule.priority, Rule.execution_order).all()
        
        for rule in rules:
            results['rules_checked'] += 1
            
            try:
                # Execute rule logic
                execution_result = self._execute_rule_logic(rule, results['modified_data'])
                
                if execution_result.get('records_failed', 0) > 0:
                    results['is_valid'] = False
                    results['rules_failed'] += 1
                    results['errors'].append({
                        'rule_code': rule.rule_code,
                        'rule_name': rule.rule_name,
                        'message': f"Rule {rule.rule_code} validation failed"
                    })
                else:
                    results['rules_passed'] += 1
                
            except Exception as e:
                results['is_valid'] = False
                results['rules_failed'] += 1
                results['errors'].append({
                    'rule_code': rule.rule_code,
                    'rule_name': rule.rule_name,
                    'message': f"Error executing rule: {str(e)}"
                })
        
        return results
