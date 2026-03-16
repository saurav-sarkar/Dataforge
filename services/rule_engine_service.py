"""
Rule Engine Service
==================

Service for interacting with the Rules Engine tables.
Retrieves rules, executes them, and tracks execution history.

Author: DataForge AI
Date: 2026-01-12
Updated: 2026-01-21 - Fixed JSONB containment query for applicable_entity_types
"""

from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, text, bindparam
from sqlalchemy.dialects.postgresql import JSONB
import logging

# Assuming these models exist in your models
from src.models.rule_model import Rule
from src.models.rule_category_model import RuleCategory
from src.models.rule_scope_model import RuleScope
from src.models.rules_engine_models import (
    RuleExecution,
    RuleExecutionDetail,
    ProjectRule
)

from .rule_handlers import get_handler_for_rule_type, RuleExecutionResult

logger = logging.getLogger(__name__)


class RuleEngineService:
    """
    Service for interacting with Rules Engine
    
    Handles:
    - Retrieving rules for data cleaning
    - Executing rules on records
    - Tracking execution history
    - Project-specific overrides
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_rules_for_cleaning(
        self,
        entity_type: str = "CUSTOMER",
        project_id: Optional[UUID] = None,
        include_inactive: bool = False,
        pipeline_stage: Optional[str] = None,
    ) -> List[Rule]:
        """
        Get all active data cleaning/transformation rules for an entity type.

        Args:
            entity_type: Type of entity (CUSTOMER, SUPPLIER, EMPLOYEE)
            project_id: Optional project ID for project-specific overrides
            include_inactive: Include inactive rules
            pipeline_stage: Filter by pipeline stage:
                - 'CLEANSING' (default): DC_* category rules for CleansingPage
                - 'TRANSFORMATION': TRN_* category rules for TransformationsPage
                - None: defaults to CLEANSING for backwards compatibility

        Returns:
            List of rules ordered by execution_order
        """
        stage = pipeline_stage or "CLEANSING"
        logger.info(f"Fetching rules for entity_type={entity_type}, pipeline_stage={stage}")

        # Build query
        query = (
            self.db.query(Rule)
            .join(RuleCategory, Rule.category_id == RuleCategory.id)
            .filter(RuleCategory.module == "DASM")
        )

        # Filter by pipeline_stage on the Rule itself
        query = query.filter(Rule.pipeline_stage == stage)

        # Category prefix filter: DC_* for cleansing, TRN_* for transformation
        if stage == "TRANSFORMATION":
            query = query.filter(RuleCategory.category_code.like("TRN_%"))
        else:
            query = query.filter(RuleCategory.category_code.like("DC_%"))
        
        # Filter by status
        if not include_inactive:
            query = query.filter(Rule.status == "ACTIVE")
        
        # Filter by entity type if specified
        # FIX: Use proper PostgreSQL JSONB containment operator (@>)
        # The applicable_entity_types column is JSONB array like ["CUSTOMER", "SUPPLIER"]
        # We need to check if the array contains the specified entity_type
        if entity_type:
            # Use CAST syntax instead of :: to avoid confusing SQLAlchemy's parameter parser
            # This generates: applicable_entity_types @> CAST(:entity_array AS jsonb)
            jsonb_contains = text(
                "rules.applicable_entity_types @> CAST(:entity_array AS jsonb)"
            ).bindparams(
                bindparam('entity_array', value=f'["{entity_type}"]')
            )
            
            query = query.filter(
                or_(
                    Rule.applicable_entity_types.is_(None),
                    jsonb_contains
                )
            )
        
        # Order by execution order
        query = query.order_by(Rule.execution_order)
        
        rules = query.all()
        
        logger.info(f"Found {len(rules)} rules for entity_type={entity_type}")
        
        # Apply project-specific overrides if project specified
        if project_id:
            rules = self._apply_project_overrides(rules, project_id)
        
        return rules
    
    def _apply_project_overrides(
        self,
        rules: List[Rule],
        project_id: UUID
    ) -> List[Rule]:
        """
        Apply project-specific rule overrides.

        - Removes rules disabled for this project
        - Deep-merges override_config over rule_definition and stores as _merged_definition
        - Applies override_priority and re-sorts rules

        Args:
            rules: List of rules
            project_id: Project ID

        Returns:
            List of rules with overrides applied, re-sorted by priority
        """
        # Get project overrides
        project_rules = (
            self.db.query(ProjectRule)
            .filter(ProjectRule.project_id == project_id)
            .all()
        )

        # Build override map
        override_map = {pr.rule_id: pr for pr in project_rules}

        # Apply overrides
        filtered_rules = []
        for rule in rules:
            if rule.id in override_map:
                project_rule = override_map[rule.id]

                # Skip if disabled for this project
                if not project_rule.is_enabled:
                    logger.info(f"Rule {rule.rule_code} disabled for project {project_id}")
                    continue

                # Deep-merge override_config over rule_definition
                if project_rule.override_config:
                    logger.info(f"Applying config override for rule {rule.rule_code}")
                    base_def = dict(rule.rule_definition or {})
                    merged = self._deep_merge(base_def, project_rule.override_config)
                    rule._merged_definition = merged
                else:
                    rule._merged_definition = rule.rule_definition

                # Apply override priority
                if project_rule.override_priority is not None:
                    rule._override_priority = project_rule.override_priority
                else:
                    rule._override_priority = rule.priority
            else:
                rule._merged_definition = rule.rule_definition
                rule._override_priority = rule.priority

            filtered_rules.append(rule)

        # Re-sort by override priority, then execution_order
        filtered_rules.sort(key=lambda r: (r._override_priority, r.execution_order))

        return filtered_rules

    @staticmethod
    def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """
        Deep-merge override dict into base dict.
        Override values take precedence. Nested dicts are merged recursively.
        """
        result = dict(base)
        for key, value in override.items():
            if (
                key in result
                and isinstance(result[key], dict)
                and isinstance(value, dict)
            ):
                result[key] = RuleEngineService._deep_merge(result[key], value)
            else:
                result[key] = value
        return result
    
    def execute_rule(
        self,
        rule: Rule,
        record: Dict[str, Any],
        execution_id: UUID,
        record_id: Optional[str] = None
    ) -> RuleExecutionDetail:
        """
        Execute a single rule on a record
        
        Args:
            rule: Rule to execute
            record: Record data
            execution_id: ID of parent execution
            record_id: Optional record identifier
            
        Returns:
            RuleExecutionDetail with execution results
        """
        try:
            # Get rule handler
            rule_def = rule.rule_definition
            rule_type = rule_def.get("type")
            config = rule_def.get("config", {})
            
            logger.debug(f"Executing rule {rule.rule_code} on record {record_id}")
            
            # Get handler for this rule type
            handler = get_handler_for_rule_type(rule_type)
            
            # Execute rule
            result: RuleExecutionResult = handler.execute(record, config)
            
            # Create execution detail
            detail = RuleExecutionDetail(
                execution_id=execution_id,
                record_id=record_id,
                field_name=result.field_name,
                value_before=result.value_before,
                value_after=result.value_after,
                passed=result.success,
                validation_message=result.message,
                confidence_score=int(result.confidence)
            )
            
            self.db.add(detail)
            
            logger.debug(
                f"Rule {rule.rule_code} {'applied' if result.success else 'skipped'} "
                f"on record {record_id}"
            )
            
            return detail
            
        except Exception as e:
            logger.error(f"Error executing rule {rule.rule_code}: {str(e)}", exc_info=True)
            
            # Create error detail
            detail = RuleExecutionDetail(
                execution_id=execution_id,
                record_id=record_id,
                field_name="error",
                value_before=None,
                value_after=None,
                passed=False,
                validation_message=f"Error: {str(e)}",
                confidence_score=0
            )
            
            self.db.add(detail)
            return detail
    
    def create_execution_record(
        self,
        rule_id: UUID,
        dataset_version_id: Optional[UUID] = None,
        batch_id: Optional[UUID] = None,
        executed_by: Optional[str] = None
    ) -> RuleExecution:
        """
        Create a new rule execution record
        
        Args:
            rule_id: ID of rule being executed
            dataset_version_id: Optional dataset version ID
            batch_id: Optional batch ID
            executed_by: Optional user ID
            
        Returns:
            RuleExecution record
        """
        execution = RuleExecution(
            rule_id=rule_id,
            dataset_version_id=dataset_version_id,
            batch_id=batch_id,
            execution_timestamp=datetime.utcnow(),
            execution_status="RUNNING",
            executed_by=executed_by,
            execution_mode="BATCH"
        )
        
        self.db.add(execution)
        self.db.flush()
        
        logger.info(f"Created execution record {execution.id} for rule {rule_id}")
        
        return execution
    
    def complete_execution(
        self,
        execution: RuleExecution,
        records_processed: int,
        records_passed: int,
        records_failed: int,
        records_modified: int,
        duration_ms: int,
        error_message: Optional[str] = None
    ):
        """
        Mark execution as complete and update stats
        
        Args:
            execution: Execution record
            records_processed: Total records processed
            records_passed: Records that passed validation
            records_failed: Records that failed validation
            records_modified: Records that were modified
            duration_ms: Execution duration in milliseconds
            error_message: Optional error message
        """
        execution.records_processed = records_processed
        execution.records_passed = records_passed
        execution.records_failed = records_failed
        execution.records_modified = records_modified
        execution.execution_duration_ms = duration_ms
        
        if error_message:
            execution.execution_status = "FAILED"
            execution.error_message = error_message
        else:
            execution.execution_status = "COMPLETED"
        
        self.db.commit()
        
        logger.info(
            f"Execution {execution.id} completed: "
            f"{records_processed} processed, {records_modified} modified"
        )
    
    def get_execution_details(
        self,
        execution_id: UUID,
        limit: int = 100,
        offset: int = 0
    ) -> List[RuleExecutionDetail]:
        """
        Get execution details for a specific execution
        
        Args:
            execution_id: Execution ID
            limit: Max records to return
            offset: Offset for pagination
            
        Returns:
            List of execution details
        """
        details = (
            self.db.query(RuleExecutionDetail)
            .filter(RuleExecutionDetail.execution_id == execution_id)
            .limit(limit)
            .offset(offset)
            .all()
        )
        
        return details
    
    def get_rule_by_code(self, rule_code: str) -> Optional[Rule]:
        """
        Get rule by rule code
        
        Args:
            rule_code: Rule code (e.g. DC_ENTITY_001)
            
        Returns:
            Rule or None
        """
        return (
            self.db.query(Rule)
            .filter(Rule.rule_code == rule_code)
            .first()
        )
