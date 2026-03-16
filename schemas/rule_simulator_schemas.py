"""
Rule Simulator Pydantic Schemas
Request and response models for rule simulation and validation
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID


# ============================================================================
# Single Rule Simulation
# ============================================================================

class SimulationRequest(BaseModel):
    """Request to simulate a single rule"""
    sample_data: Dict[str, Any] = Field(..., description="Sample data to test the rule against")
    field_name: Optional[str] = Field(None, description="Specific field to transform (if applicable)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "sample_data": {"address": "123  Main   Street"},
                "field_name": "address"
            }
        }


class TransformationStep(BaseModel):
    """Single transformation step result"""
    step_number: int
    before_value: Any
    after_value: Any
    rule_applied: str
    success: bool
    error_message: Optional[str] = None
    execution_time_ms: float


class SimulationResult(BaseModel):
    """Result of simulating a single rule"""
    rule_id: UUID
    rule_code: str
    rule_name: str
    rule_type: str
    
    original_data: Dict[str, Any]
    transformed_data: Dict[str, Any]
    
    success: bool
    error_message: Optional[str] = None
    
    transformation_steps: List[TransformationStep] = []
    execution_time_ms: float
    
    # Metadata
    simulated_at: datetime
    simulated_by: Optional[str] = None


# ============================================================================
# Ruleset (Multiple Rules) Simulation
# ============================================================================

class RulesetSimulationRequest(BaseModel):
    """Request to simulate multiple rules in sequence"""
    rule_ids: List[UUID] = Field(..., description="List of rule IDs to simulate in order")
    sample_data: Dict[str, Any] = Field(..., description="Sample data to test rules against")
    stop_on_error: bool = Field(default=False, description="Stop execution if a rule fails")
    
    class Config:
        json_schema_extra = {
            "example": {
                "rule_ids": ["uuid1", "uuid2", "uuid3"],
                "sample_data": {"address": "123  Main   Street", "city": "new york"},
                "stop_on_error": False
            }
        }


class RuleApplicationResult(BaseModel):
    """Result of applying one rule in a ruleset"""
    rule_id: UUID
    rule_code: str
    rule_name: str
    execution_order: int
    
    before_data: Dict[str, Any]
    after_data: Dict[str, Any]
    
    success: bool
    error_message: Optional[str] = None
    execution_time_ms: float
    skipped: bool = False
    skip_reason: Optional[str] = None


class RulesetSimulationResult(BaseModel):
    """Result of simulating multiple rules"""
    total_rules: int
    successful_rules: int
    failed_rules: int
    skipped_rules: int
    
    original_data: Dict[str, Any]
    final_data: Dict[str, Any]
    
    rule_applications: List[RuleApplicationResult]
    
    total_execution_time_ms: float
    simulated_at: datetime


# ============================================================================
# Rule Validation
# ============================================================================

class RuleValidationRequest(BaseModel):
    """Request to validate a rule definition"""
    rule_type: str = Field(..., pattern="^(REGEX|FUNCTION|VALIDATION|TRANSFORMATION|LOOKUP|API|SQL|PYTHON|COMPOSITE|ENRICHMENT)$")
    rule_definition: Dict[str, Any] = Field(..., description="Rule definition to validate")
    
    class Config:
        json_schema_extra = {
            "example": {
                "rule_type": "REGEX",
                "rule_definition": {"pattern": "\\s+", "replacement": " "}
            }
        }


class ValidationIssue(BaseModel):
    """Single validation issue"""
    severity: str = Field(..., pattern="^(ERROR|WARNING|INFO)$")
    field: Optional[str] = None
    message: str
    suggestion: Optional[str] = None


class RuleValidationResult(BaseModel):
    """Result of validating a rule definition"""
    is_valid: bool
    issues: List[ValidationIssue] = []
    validated_at: datetime


# ============================================================================
# Conflict Detection
# ============================================================================

class ConflictDetectionRequest(BaseModel):
    """Request to detect conflicts between rules"""
    rule_ids: List[UUID] = Field(..., description="List of rule IDs to check for conflicts")
    sample_data: Optional[Dict[str, Any]] = Field(None, description="Optional sample data for conflict testing")


class RuleConflict(BaseModel):
    """Detected conflict between rules"""
    rule1_id: UUID
    rule1_code: str
    rule1_name: str
    
    rule2_id: UUID
    rule2_code: str
    rule2_name: str
    
    conflict_type: str  # "CONTRADICTORY", "REDUNDANT", "ORDER_DEPENDENT"
    description: str
    severity: str = Field(..., pattern="^(HIGH|MEDIUM|LOW)$")
    
    example_data: Optional[Dict[str, Any]] = None
    recommendation: Optional[str] = None


class ConflictDetectionResult(BaseModel):
    """Result of conflict detection"""
    total_rules_checked: int
    conflicts_found: int
    conflicts: List[RuleConflict] = []
    checked_at: datetime


# ============================================================================
# Sample Scenarios
# ============================================================================

class SampleScenario(BaseModel):
    """Pre-built sample scenario for testing a rule"""
    scenario_name: str
    description: str
    input_data: Dict[str, Any]
    expected_output: Dict[str, Any]
    explanation: str


class SampleScenariosResponse(BaseModel):
    """Response containing sample scenarios for a rule"""
    rule_id: UUID
    rule_code: str
    rule_type: str
    scenarios: List[SampleScenario]
