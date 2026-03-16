"""
Base Rule Handler for Data Cleaning Rules
==========================================

Abstract base class for all data cleaning rule handlers.
Each rule type implements the execute() method with specific transformation logic.

Author: DataForge AI
Date: 2026-01-12
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging
import re

logger = logging.getLogger(__name__)


class RuleExecutionResult:
    """Result of a single rule execution on a record"""
    
    def __init__(
        self,
        success: bool,
        field_name: str,
        value_before: Optional[str],
        value_after: Optional[str],
        message: str = "",
        confidence: float = 100.0,
        transformations: Optional[List[str]] = None,
        metadata: Optional[Dict] = None
    ):
        self.success = success
        self.field_name = field_name
        self.value_before = value_before
        self.value_after = value_after
        self.message = message
        self.confidence = confidence
        self.transformations = transformations or []
        self.metadata = metadata or {}
        self.executed_at = datetime.utcnow()
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for database storage"""
        return {
            "success": self.success,
            "field_name": self.field_name,
            "value_before": self.value_before,
            "value_after": self.value_after,
            "message": self.message,
            "confidence": self.confidence,
            "transformations": self.transformations,
            "metadata": self.metadata,
            "executed_at": self.executed_at.isoformat()
        }


class RuleHandler(ABC):
    """
    Abstract base class for all rule handlers

    Each rule handler implements specific transformation or validation logic
    and returns a RuleExecutionResult indicating what changed.

    Batch support:
    - Set `supports_batch = True` on subclass for dataset-level logic
    - Override `execute_batch()` for multi-record operations (dedup, hierarchy, primary designation)
    - Default `execute_batch()` calls `execute()` per record (safe fallback)
    """

    supports_batch: bool = False

    def __init__(self, rule_code: str, rule_name: str):
        self.rule_code = rule_code
        self.rule_name = rule_name
        self.logger = logging.getLogger(f"{__name__}.{rule_code}")

    @abstractmethod
    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """
        Execute rule on a single record
        
        Args:
            record: Dictionary containing the record data
            config: Rule configuration from rule_definition JSON
            
        Returns:
            RuleExecutionResult with transformation details
        """
        pass
    
    def execute_batch(
        self,
        records: List[Dict[str, Any]],
        config: Dict[str, Any]
    ) -> List[RuleExecutionResult]:
        """
        Execute rule on a batch of records.

        Override in subclass for dataset-level logic (dedup, hierarchy, primary designation).
        Default implementation calls execute() per record.

        Args:
            records: List of record dictionaries
            config: Rule configuration from rule_definition JSON

        Returns:
            List of RuleExecutionResult, one per record
        """
        return [self.execute(record, config) for record in records]

    def validate_config(self, config: Dict[str, Any]) -> bool:
        """
        Validate rule configuration
        
        Override in subclass to add specific validation logic
        """
        return True
    
    def _safe_get(
        self,
        record: Dict,
        field_name: str,
        default: Any = None
    ) -> Any:
        """Safely get field value from record"""
        return record.get(field_name, default)
    
    def _safe_str(self, value: Any) -> str:
        """Safely convert value to string"""
        if value is None:
            return ""
        return str(value).strip()
    
    def _normalize_spaces(self, text: str) -> str:
        """Remove extra spaces (multiple spaces → single space)"""
        if not text:
            return text
        return re.sub(r'\s+', ' ', text).strip()
    
    def _remove_extra_punctuation(self, text: str) -> str:
        """Remove repeated punctuation (... or ,,, or ---)"""
        if not text:
            return text
        # Remove repeated punctuation
        text = re.sub(r'([.,;:\-!?])\1+', r'\1', text)
        # Remove trailing punctuation
        text = re.sub(r'[.,;:\-]+$', '', text)
        return text
    
    def _normalize_apostrophes(self, text: str) -> str:
        """Remove apostrophes and smart quotes"""
        if not text:
            return text
        return text.replace("'", "").replace("'", "").replace("`", "")
    
    def log_execution(
        self,
        result: RuleExecutionResult,
        record_id: Optional[str] = None
    ):
        """Log rule execution for debugging"""
        if result.success:
            self.logger.debug(
                f"Rule {self.rule_code} applied to record {record_id}: "
                f"{result.field_name} changed from '{result.value_before}' to '{result.value_after}'"
            )
        else:
            self.logger.debug(
                f"Rule {self.rule_code} not applied to record {record_id}: {result.message}"
            )


class ValidationRuleHandler(RuleHandler):
    """
    Base class for validation rules (don't transform, just flag)
    """
    
    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """
        Validation rules check data quality but don't transform
        
        Override _validate() in subclass
        """
        is_valid, validation_message = self._validate(record, config)
        
        return RuleExecutionResult(
            success=not is_valid,  # Success = found issue
            field_name="validation_status",
            value_before=record.get("validation_status", "UNKNOWN"),
            value_after="INVALID" if not is_valid else "VALID",
            message=validation_message,
            confidence=100.0,
            transformations=["validation"],
            metadata={"is_valid": is_valid}
        )
    
    @abstractmethod
    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> tuple[bool, str]:
        """
        Perform validation
        
        Returns:
            (is_valid, validation_message)
        """
        pass


class TransformationRuleHandler(RuleHandler):
    """
    Base class for transformation rules (modify data)
    """
    
    @abstractmethod
    def _transform(
        self,
        value: str,
        config: Dict[str, Any],
        record: Dict[str, Any]
    ) -> tuple[str, List[str]]:
        """
        Perform transformation
        
        Args:
            value: Original value
            config: Rule configuration
            record: Full record (for context)
            
        Returns:
            (transformed_value, list_of_transformations_applied)
        """
        pass


class EnrichmentRuleHandler(RuleHandler):
    """
    Base class for enrichment rules (add data, don't modify existing)
    """
    
    @abstractmethod
    def _enrich(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> tuple[Dict[str, Any], List[str]]:
        """
        Perform enrichment
        
        Args:
            record: Original record
            config: Rule configuration
            
        Returns:
            (enriched_fields_dict, list_of_fields_added)
        """
        pass
