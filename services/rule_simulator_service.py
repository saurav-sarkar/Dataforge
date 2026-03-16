"""
Rule Simulator Service
Simulates rule execution, validates rule definitions, and detects conflicts
"""
import re
import time
import copy
from typing import List, Dict, Any, Optional
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session

from src.models.rule_model import Rule
from services.rule_execution_service import RuleExecutionService
from services.rule_service import RuleService
from schemas.rule_simulator_schemas import (
    SimulationRequest,
    SimulationResult,
    TransformationStep,
    RulesetSimulationRequest,
    RulesetSimulationResult,
    RuleApplicationResult,
    RuleValidationRequest,
    RuleValidationResult,
    ValidationIssue,
    ConflictDetectionRequest,
    ConflictDetectionResult,
    RuleConflict,
    SampleScenario,
    SampleScenariosResponse
)


class RuleSimulatorService:
    """
    Service for simulating rule execution and validating rule definitions
    Leverages RuleExecutionService for actual rule execution logic
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.execution_service = RuleExecutionService(db)
        self.rule_service = RuleService(db)
    
    # ========================================================================
    # Single Rule Simulation
    # ========================================================================
    
    def simulate_single_rule(
        self,
        rule_id: UUID,
        request: SimulationRequest,
        simulated_by: Optional[str] = None
    ) -> SimulationResult:
        """
        Simulate execution of a single rule against sample data
        
        Args:
            rule_id: ID of the rule to simulate
            request: Simulation request with sample data
            simulated_by: User performing the simulation
            
        Returns:
            SimulationResult with transformation details
        """
        start_time = time.time()
        
        # Get the rule
        rule = self.rule_service.get_rule(rule_id)
        if not rule:
            raise ValueError(f"Rule {rule_id} not found")
        
        # Create a copy of the input data
        original_data = copy.deepcopy(request.sample_data)
        transformed_data = copy.deepcopy(request.sample_data)
        
        transformation_steps = []
        success = True
        error_message = None
        
        try:
            step_start = time.time()
            
            # Use existing execution service logic
            result = self.execution_service._execute_rule_logic(rule, transformed_data)
            
            step_time = (time.time() - step_start) * 1000
            
            # Determine success
            if result.get('records_failed', 0) > 0:
                success = False
                error_message = f"Rule validation failed"
            else:
                success = True
            
            transformation_steps.append(
                TransformationStep(
                    step_number=1,
                    before_value=original_data,
                    after_value=transformed_data,
                    rule_applied=f"{rule.rule_code} - {rule.rule_name}",
                    success=success,
                    error_message=error_message,
                    execution_time_ms=step_time
                )
            )
                
        except Exception as e:
            success = False
            error_message = str(e)
            transformation_steps.append(
                TransformationStep(
                    step_number=1,
                    before_value=original_data,
                    after_value=original_data,
                    rule_applied=f"{rule.rule_code} - {rule.rule_name}",
                    success=False,
                    error_message=str(e),
                    execution_time_ms=0
                )
            )
        
        execution_time = (time.time() - start_time) * 1000
        
        return SimulationResult(
            rule_id=rule.id,
            rule_code=rule.rule_code,
            rule_name=rule.rule_name,
            rule_type=rule.rule_type,
            original_data=original_data,
            transformed_data=transformed_data,
            success=success,
            error_message=error_message,
            transformation_steps=transformation_steps,
            execution_time_ms=execution_time,
            simulated_at=datetime.utcnow(),
            simulated_by=simulated_by
        )
    
    # ========================================================================
    # Ruleset Simulation
    # ========================================================================
    
    def simulate_ruleset(
        self,
        request: RulesetSimulationRequest
    ) -> RulesetSimulationResult:
        """
        Simulate execution of multiple rules in sequence
        
        Args:
            request: Ruleset simulation request
            
        Returns:
            RulesetSimulationResult with all transformation steps
        """
        start_time = time.time()
        
        # Get all rules
        rules = []
        for rule_id in request.rule_ids:
            rule = self.rule_service.get_rule(rule_id)
            if not rule:
                raise ValueError(f"Rule {rule_id} not found")
            rules.append(rule)
        
        # Sort by execution_order
        rules.sort(key=lambda r: r.execution_order)
        
        # Initialize tracking
        original_data = copy.deepcopy(request.sample_data)
        current_data = copy.deepcopy(request.sample_data)
        
        rule_applications = []
        successful_count = 0
        failed_count = 0
        skipped_count = 0
        
        # Execute each rule
        for idx, rule in enumerate(rules):
            before_data = copy.deepcopy(current_data)
            rule_start = time.time()
            
            success = True
            error_message = None
            skipped = False
            skip_reason = None
            
            try:
                # Check if rule should be skipped
                if request.stop_on_error and failed_count > 0:
                    skipped = True
                    skip_reason = "Previous rule failed and stop_on_error is enabled"
                    skipped_count += 1
                else:
                    # Use existing execution service logic
                    result = self.execution_service._execute_rule_logic(rule, current_data)
                    
                    if result.get('records_failed', 0) > 0:
                        success = False
                        error_message = "Rule validation failed"
                        failed_count += 1
                    else:
                        successful_count += 1
                    
            except Exception as e:
                success = False
                error_message = str(e)
                failed_count += 1
            
            rule_time = (time.time() - rule_start) * 1000
            
            rule_applications.append(
                RuleApplicationResult(
                    rule_id=rule.id,
                    rule_code=rule.rule_code,
                    rule_name=rule.rule_name,
                    execution_order=rule.execution_order,
                    before_data=before_data,
                    after_data=current_data if success else before_data,
                    success=success,
                    error_message=error_message,
                    execution_time_ms=rule_time,
                    skipped=skipped,
                    skip_reason=skip_reason
                )
            )
        
        total_time = (time.time() - start_time) * 1000
        
        return RulesetSimulationResult(
            total_rules=len(rules),
            successful_rules=successful_count,
            failed_rules=failed_count,
            skipped_rules=skipped_count,
            original_data=original_data,
            final_data=current_data,
            rule_applications=rule_applications,
            total_execution_time_ms=total_time,
            simulated_at=datetime.utcnow()
        )
    
    # ========================================================================
    # Rule Validation
    # ========================================================================
    
    def validate_rule_definition(
        self,
        request: RuleValidationRequest
    ) -> RuleValidationResult:
        """
        Validate a rule definition for syntax and logical correctness
        
        Args:
            request: Validation request with rule type and definition
            
        Returns:
            RuleValidationResult with validation issues
        """
        issues = []
        
        rule_type = request.rule_type
        rule_def = request.rule_definition
        
        # Validate based on rule type
        if rule_type == "REGEX":
            issues.extend(self._validate_regex_rule(rule_def))
        elif rule_type == "VALIDATION":
            issues.extend(self._validate_validation_rule(rule_def))
        elif rule_type == "FUNCTION":
            issues.extend(self._validate_function_rule(rule_def))
        elif rule_type == "SQL":
            issues.extend(self._validate_sql_rule(rule_def))
        elif rule_type == "PYTHON":
            issues.extend(self._validate_python_rule(rule_def))
        elif rule_type == "LOOKUP":
            issues.extend(self._validate_lookup_rule(rule_def))
        elif rule_type == "API":
            issues.extend(self._validate_api_rule(rule_def))
        else:
            issues.append(
                ValidationIssue(
                    severity="WARNING",
                    message=f"Validation for {rule_type} rules not yet implemented"
                )
            )
        
        is_valid = not any(issue.severity == "ERROR" for issue in issues)
        
        return RuleValidationResult(
            is_valid=is_valid,
            issues=issues,
            validated_at=datetime.utcnow()
        )
    
    # ========================================================================
    # Conflict Detection
    # ========================================================================
    
    def detect_conflicts(
        self,
        request: ConflictDetectionRequest
    ) -> ConflictDetectionResult:
        """
        Detect conflicts between multiple rules
        
        Args:
            request: Conflict detection request
            
        Returns:
            ConflictDetectionResult with detected conflicts
        """
        conflicts = []
        
        # Get all rules
        rules = []
        for rule_id in request.rule_ids:
            rule = self.rule_service.get_rule(rule_id)
            if rule:
                rules.append(rule)
        
        # Check for conflicts pairwise
        for i, rule1 in enumerate(rules):
            for rule2 in rules[i+1:]:
                conflict = self._check_rule_pair_for_conflict(
                    rule1, 
                    rule2, 
                    request.sample_data
                )
                if conflict:
                    conflicts.append(conflict)
        
        return ConflictDetectionResult(
            total_rules_checked=len(rules),
            conflicts_found=len(conflicts),
            conflicts=conflicts,
            checked_at=datetime.utcnow()
        )
    
    # ========================================================================
    # Sample Scenarios Generation
    # ========================================================================
    
    def generate_sample_scenarios(
        self,
        rule_id: UUID
    ) -> SampleScenariosResponse:
        """
        Generate sample test scenarios for a rule
        
        Args:
            rule_id: ID of the rule
            
        Returns:
            SampleScenariosResponse with test scenarios
        """
        rule = self.rule_service.get_rule(rule_id)
        if not rule:
            raise ValueError(f"Rule {rule_id} not found")
        
        scenarios = []
        
        # Generate scenarios based on rule type
        if rule.rule_type == "REGEX":
            scenarios = self._generate_regex_scenarios(rule)
        elif rule.rule_type == "VALIDATION":
            scenarios = self._generate_validation_scenarios(rule)
        elif rule.rule_type == "FUNCTION":
            scenarios = self._generate_function_scenarios(rule)
        else:
            # Generic scenarios
            scenarios = [
                SampleScenario(
                    scenario_name="Basic Test",
                    description="Basic test with sample data",
                    input_data={"field": "sample value"},
                    expected_output={"field": "transformed value"},
                    explanation="Apply the rule to see transformation"
                )
            ]
        
        return SampleScenariosResponse(
            rule_id=rule.id,
            rule_code=rule.rule_code,
            rule_type=rule.rule_type,
            scenarios=scenarios
        )
    
    # ========================================================================
    # Private Helper Methods - Validation
    # ========================================================================
    
    def _validate_regex_rule(self, rule_def: Dict[str, Any]) -> List[ValidationIssue]:
        """Validate REGEX rule definition"""
        issues = []
        
        if "pattern" not in rule_def:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    field="pattern",
                    message="Pattern is required for REGEX rules",
                    suggestion="Add a 'pattern' field with a valid regex"
                )
            )
        else:
            # Test if pattern is valid regex
            try:
                re.compile(rule_def["pattern"])
            except re.error as e:
                issues.append(
                    ValidationIssue(
                        severity="ERROR",
                        field="pattern",
                        message=f"Invalid regex pattern: {str(e)}",
                        suggestion="Fix the regex syntax"
                    )
                )
        
        if "replacement" not in rule_def:
            issues.append(
                ValidationIssue(
                    severity="WARNING",
                    field="replacement",
                    message="Replacement string not specified",
                    suggestion="Add a 'replacement' field (can be empty string)"
                )
            )
        
        return issues
    
    def _validate_validation_rule(self, rule_def: Dict[str, Any]) -> List[ValidationIssue]:
        """Validate VALIDATION rule definition"""
        issues = []
        
        if "required_fields" not in rule_def:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    field="required_fields",
                    message="required_fields is required for VALIDATION rules",
                    suggestion="Add a 'required_fields' array"
                )
            )
        
        return issues
    
    def _validate_function_rule(self, rule_def: Dict[str, Any]) -> List[ValidationIssue]:
        """Validate FUNCTION rule definition"""
        issues = []
        
        if "function_name" not in rule_def:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    field="function_name",
                    message="function_name is required for FUNCTION rules",
                    suggestion="Add a 'function_name' field"
                )
            )
        
        return issues
    
    def _validate_sql_rule(self, rule_def: Dict[str, Any]) -> List[ValidationIssue]:
        """Validate SQL rule definition"""
        issues = []
        
        if "query" not in rule_def:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    field="query",
                    message="query is required for SQL rules",
                    suggestion="Add a 'query' field with SQL statement"
                )
            )
        
        return issues
    
    def _validate_python_rule(self, rule_def: Dict[str, Any]) -> List[ValidationIssue]:
        """Validate PYTHON rule definition"""
        issues = []
        
        if "code" not in rule_def:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    field="code",
                    message="code is required for PYTHON rules",
                    suggestion="Add a 'code' field with Python code"
                )
            )
        
        return issues
    
    def _validate_lookup_rule(self, rule_def: Dict[str, Any]) -> List[ValidationIssue]:
        """Validate LOOKUP rule definition"""
        issues = []
        
        if "lookup_table" not in rule_def:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    field="lookup_table",
                    message="lookup_table is required for LOOKUP rules"
                )
            )
        
        return issues
    
    def _validate_api_rule(self, rule_def: Dict[str, Any]) -> List[ValidationIssue]:
        """Validate API rule definition"""
        issues = []
        
        if "endpoint" not in rule_def:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    field="endpoint",
                    message="endpoint is required for API rules"
                )
            )
        
        return issues
    
    # ========================================================================
    # Private Helper Methods - Conflict Detection
    # ========================================================================
    
    def _check_rule_pair_for_conflict(
        self,
        rule1: Rule,
        rule2: Rule,
        sample_data: Optional[Dict[str, Any]]
    ) -> Optional[RuleConflict]:
        """Check if two rules conflict"""
        
        # Example: Check if both rules modify the same field with opposite operations
        if rule1.rule_type == "FUNCTION" and rule2.rule_type == "FUNCTION":
            func1 = rule1.rule_definition.get("function_name", "")
            func2 = rule2.rule_definition.get("function_name", "")
            
            # Check for contradictory operations
            if (func1 == "upper" and func2 == "lower") or (func1 == "lower" and func2 == "upper"):
                return RuleConflict(
                    rule1_id=rule1.id,
                    rule1_code=rule1.rule_code,
                    rule1_name=rule1.rule_name,
                    rule2_id=rule2.id,
                    rule2_code=rule2.rule_code,
                    rule2_name=rule2.rule_name,
                    conflict_type="CONTRADICTORY",
                    description=f"Rule '{rule1.rule_code}' applies {func1}() while rule '{rule2.rule_code}' applies {func2}()",
                    severity="HIGH",
                    recommendation="Remove one of these rules or adjust execution order"
                )
        
        return None
    
    # ========================================================================
    # Private Helper Methods - Scenario Generation
    # ========================================================================
    
    def _generate_regex_scenarios(self, rule: Rule) -> List[SampleScenario]:
        """Generate test scenarios for REGEX rules"""
        pattern = rule.rule_definition.get("pattern", "")
        replacement = rule.rule_definition.get("replacement", "")
        
        scenarios = []
        
        # Scenario 1: Basic match
        if pattern == r"\s+":
            scenarios.append(
                SampleScenario(
                    scenario_name="Multiple Spaces",
                    description="Remove extra spaces from text",
                    input_data={"address": "123  Main   Street"},
                    expected_output={"address": "123 Main Street"},
                    explanation=f"Pattern '{pattern}' replaces multiple spaces with '{replacement}'"
                )
            )
        
        # Scenario 2: No match
        scenarios.append(
            SampleScenario(
                scenario_name="No Match",
                description="Text with no pattern matches",
                input_data={"address": "456 Elm Street"},
                expected_output={"address": "456 Elm Street"},
                explanation="No pattern match found, text remains unchanged"
            )
        )
        
        return scenarios
    
    def _generate_validation_scenarios(self, rule: Rule) -> List[SampleScenario]:
        """Generate test scenarios for VALIDATION rules"""
        required_fields = rule.rule_definition.get("required_fields", [])
        
        return [
            SampleScenario(
                scenario_name="All Fields Present",
                description="Record with all required fields",
                input_data={field: f"sample_{field}" for field in required_fields},
                expected_output={field: f"sample_{field}" for field in required_fields},
                explanation="Validation passes - all required fields present"
            ),
            SampleScenario(
                scenario_name="Missing Field",
                description="Record missing a required field",
                input_data={field: f"sample_{field}" for field in required_fields[:-1]} if len(required_fields) > 0 else {},
                expected_output={field: f"sample_{field}" for field in required_fields[:-1]} if len(required_fields) > 0 else {},
                explanation=f"Validation fails - missing required field '{required_fields[-1] if required_fields else 'N/A'}'"
            )
        ]
    
    def _generate_function_scenarios(self, rule: Rule) -> List[SampleScenario]:
        """Generate test scenarios for FUNCTION rules"""
        func_name = rule.rule_definition.get("function_name", "")
        
        scenarios_map = {
            "upper": [
                SampleScenario(
                    scenario_name="Lowercase to Uppercase",
                    description="Convert text to uppercase",
                    input_data={"name": "john doe"},
                    expected_output={"name": "JOHN DOE"},
                    explanation="Function upper() converts all characters to uppercase"
                )
            ],
            "lower": [
                SampleScenario(
                    scenario_name="Uppercase to Lowercase",
                    description="Convert text to lowercase",
                    input_data={"name": "JOHN DOE"},
                    expected_output={"name": "john doe"},
                    explanation="Function lower() converts all characters to lowercase"
                )
            ],
            "title": [
                SampleScenario(
                    scenario_name="Title Case",
                    description="Convert to title case",
                    input_data={"name": "john doe"},
                    expected_output={"name": "John Doe"},
                    explanation="Function title() capitalizes the first letter of each word"
                )
            ]
        }
        
        return scenarios_map.get(func_name, [])
