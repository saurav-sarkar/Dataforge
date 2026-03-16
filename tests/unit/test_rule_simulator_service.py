"""
Tests for RuleSimulatorService
Tests for simulation, validation, conflict detection, and scenario generation
"""
import pytest
from uuid import uuid4
from datetime import datetime
from services.rule_simulator_service import RuleSimulatorService
from schemas.rule_simulator_schemas import (
    SimulationRequest,
    RulesetSimulationRequest,
    RuleValidationRequest,
    ConflictDetectionRequest
)


class TestRuleSimulatorBasic:
    """Basic simulator functionality tests"""
    
    def test_simulator_service_creation(self, db_session):
        """Test creating simulator service"""
        service = RuleSimulatorService(db_session)
        assert service is not None
        assert service.db == db_session
        assert service.execution_service is not None
        assert service.rule_service is not None
    
    def test_simulate_single_rule_not_found(self, db_session):
        """Test simulating non-existent rule"""
        service = RuleSimulatorService(db_session)
        
        request = SimulationRequest(
            sample_data={"address": "123 Main St"}
        )
        
        with pytest.raises(ValueError, match="Rule .* not found"):
            service.simulate_single_rule(uuid4(), request)


class TestSingleRuleSimulation:
    """Tests for single rule simulation"""
    
    def test_simulate_regex_rule(self, db_session, sample_category, sample_scope):
        """Test simulating a REGEX rule"""
        from services.rule_service import RuleService
        from schemas.rules_engine_schemas import RuleCreate
        
        rule_service = RuleService(db_session)
        
        # Create a REGEX rule
        rule_data = RuleCreate(
            rule_code="TEST-REGEX-001",
            rule_name="Remove Extra Spaces",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Remove extra spaces from text",
            rule_type="REGEX",
            rule_definition={
                "pattern": r"\s+",
                "replacement": " ",
                "fields": ["address"]
            },
            priority=10,
            status="ACTIVE"
        )
        
        rule = rule_service.create_rule(rule_data, created_by="test_user")
        
        # Simulate the rule
        service = RuleSimulatorService(db_session)
        request = SimulationRequest(
            sample_data={"address": "123  Main   Street"}
        )
        
        result = service.simulate_single_rule(rule.id, request, simulated_by="test_user")
        
        # Assertions
        assert result.success is True
        assert result.rule_id == rule.id
        assert result.rule_code == "TEST-REGEX-001"
        assert result.rule_type == "REGEX"
        assert result.original_data == {"address": "123  Main   Street"}
        assert result.transformed_data == {"address": "123 Main Street"}
        assert len(result.transformation_steps) == 1
        assert result.execution_time_ms > 0
        assert result.simulated_by == "test_user"
        assert isinstance(result.simulated_at, datetime)
    
    def test_simulate_validation_rule_pass(self, db_session, sample_category, sample_scope):
        """Test simulating a VALIDATION rule that passes"""
        from services.rule_service import RuleService
        from schemas.rules_engine_schemas import RuleCreate
        
        rule_service = RuleService(db_session)
        
        # Create a VALIDATION rule
        rule_data = RuleCreate(
            rule_code="TEST-VAL-001",
            rule_name="Required Fields Check",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Check required fields",
            rule_type="VALIDATION",
            rule_definition={
                "required_fields": ["city", "state"]
            },
            priority=10,
            status="ACTIVE"
        )
        
        rule = rule_service.create_rule(rule_data, created_by="test_user")
        
        # Simulate with all fields present
        service = RuleSimulatorService(db_session)
        request = SimulationRequest(
            sample_data={"city": "Boston", "state": "MA", "zip": "02101"}
        )
        
        result = service.simulate_single_rule(rule.id, request)
        
        # Assertions
        assert result.success is True
        assert result.error_message is None
        assert len(result.transformation_steps) == 1
        assert result.transformation_steps[0].success is True
    
    def test_simulate_validation_rule_fail(self, db_session, sample_category, sample_scope):
        """Test simulating a VALIDATION rule that fails"""
        from services.rule_service import RuleService
        from schemas.rules_engine_schemas import RuleCreate
        
        rule_service = RuleService(db_session)
        
        # Create a VALIDATION rule
        rule_data = RuleCreate(
            rule_code="TEST-VAL-002",
            rule_name="Required Fields Check",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Check required fields",
            rule_type="VALIDATION",
            rule_definition={
                "required_fields": ["city", "state", "zip"]
            },
            priority=10,
            status="ACTIVE"
        )
        
        rule = rule_service.create_rule(rule_data, created_by="test_user")
        
        # Simulate with missing field
        service = RuleSimulatorService(db_session)
        request = SimulationRequest(
            sample_data={"city": "Boston", "state": "MA"}  # missing zip
        )
        
        result = service.simulate_single_rule(rule.id, request)
        
        # Assertions
        assert result.success is False
        assert result.error_message == "Rule validation failed"
        assert len(result.transformation_steps) == 1
        assert result.transformation_steps[0].success is False


class TestRulesetSimulation:
    """Tests for multiple rule simulation"""
    
    def test_simulate_multiple_rules_success(self, db_session, sample_category, sample_scope):
        """Test simulating multiple rules successfully"""
        from services.rule_service import RuleService
        from schemas.rules_engine_schemas import RuleCreate
        
        rule_service = RuleService(db_session)
        
        # Create multiple rules
        rule1_data = RuleCreate(
            rule_code="TEST-MULTI-001",
            rule_name="Remove Spaces",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Remove extra spaces",
            rule_type="REGEX",
            rule_definition={
                "pattern": r"\s+",
                "replacement": " ",
                "fields": ["address"]
            },
            priority=10,
            execution_order=1,
            status="ACTIVE"
        )
        
        rule2_data = RuleCreate(
            rule_code="TEST-MULTI-002",
            rule_name="Validate Fields",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Validate required fields",
            rule_type="VALIDATION",
            rule_definition={
                "required_fields": ["address"]
            },
            priority=20,
            execution_order=2,
            status="ACTIVE"
        )
        
        rule1 = rule_service.create_rule(rule1_data, created_by="test_user")
        rule2 = rule_service.create_rule(rule2_data, created_by="test_user")
        
        # Simulate ruleset
        service = RuleSimulatorService(db_session)
        request = RulesetSimulationRequest(
            rule_ids=[rule1.id, rule2.id],
            sample_data={"address": "123  Main   Street"},
            stop_on_error=False
        )
        
        result = service.simulate_ruleset(request)
        
        # Assertions
        assert result.total_rules == 2
        assert result.successful_rules == 2
        assert result.failed_rules == 0
        assert result.skipped_rules == 0
        assert result.original_data == {"address": "123  Main   Street"}
        assert result.final_data == {"address": "123 Main Street"}
        assert len(result.rule_applications) == 2
        assert result.total_execution_time_ms > 0
    
    def test_simulate_ruleset_stop_on_error(self, db_session, sample_category, sample_scope):
        """Test ruleset simulation with stop_on_error"""
        from services.rule_service import RuleService
        from schemas.rules_engine_schemas import RuleCreate
        
        rule_service = RuleService(db_session)
        
        # Create rules - first one will fail validation
        rule1_data = RuleCreate(
            rule_code="TEST-STOP-001",
            rule_name="Validate Fields",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Validate required fields",
            rule_type="VALIDATION",
            rule_definition={
                "required_fields": ["city", "state"]
            },
            priority=10,
            execution_order=1,
            status="ACTIVE"
        )
        
        rule2_data = RuleCreate(
            rule_code="TEST-STOP-002",
            rule_name="Remove Spaces",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Remove spaces",
            rule_type="REGEX",
            rule_definition={
                "pattern": r"\s+",
                "replacement": " ",
                "fields": ["address"]
            },
            priority=20,
            execution_order=2,
            status="ACTIVE"
        )
        
        rule1 = rule_service.create_rule(rule1_data, created_by="test_user")
        rule2 = rule_service.create_rule(rule2_data, created_by="test_user")
        
        # Simulate with stop_on_error=True
        service = RuleSimulatorService(db_session)
        request = RulesetSimulationRequest(
            rule_ids=[rule1.id, rule2.id],
            sample_data={"address": "123 Main Street"},  # missing city and state
            stop_on_error=True
        )
        
        result = service.simulate_ruleset(request)
        
        # Assertions
        assert result.total_rules == 2
        assert result.failed_rules == 1
        assert result.skipped_rules == 1
        assert result.rule_applications[0].success is False
        assert result.rule_applications[1].skipped is True
        assert "stop_on_error" in result.rule_applications[1].skip_reason.lower()


class TestRuleValidation:
    """Tests for rule definition validation"""
    
    def test_validate_regex_rule_valid(self, db_session):
        """Test validating a valid REGEX rule"""
        service = RuleSimulatorService(db_session)
        
        request = RuleValidationRequest(
            rule_type="REGEX",
            rule_definition={
                "pattern": r"\d+",
                "replacement": "X"
            }
        )
        
        result = service.validate_rule_definition(request)
        
        assert result.is_valid is True
        assert len(result.issues) == 0
        assert isinstance(result.validated_at, datetime)
    
    def test_validate_regex_rule_invalid_pattern(self, db_session):
        """Test validating REGEX rule with invalid pattern"""
        service = RuleSimulatorService(db_session)
        
        request = RuleValidationRequest(
            rule_type="REGEX",
            rule_definition={
                "pattern": "[invalid(",  # Invalid regex
                "replacement": "X"
            }
        )
        
        result = service.validate_rule_definition(request)
        
        assert result.is_valid is False
        assert len(result.issues) > 0
        assert any(issue.severity == "ERROR" for issue in result.issues)
        assert any("pattern" in issue.field for issue in result.issues if issue.field)
    
    def test_validate_regex_rule_missing_pattern(self, db_session):
        """Test validating REGEX rule without pattern"""
        service = RuleSimulatorService(db_session)
        
        request = RuleValidationRequest(
            rule_type="REGEX",
            rule_definition={
                "replacement": "X"
            }
        )
        
        result = service.validate_rule_definition(request)
        
        assert result.is_valid is False
        assert any(issue.severity == "ERROR" and issue.field == "pattern" for issue in result.issues)
    
    def test_validate_validation_rule_valid(self, db_session):
        """Test validating a valid VALIDATION rule"""
        service = RuleSimulatorService(db_session)
        
        request = RuleValidationRequest(
            rule_type="VALIDATION",
            rule_definition={
                "required_fields": ["field1", "field2"]
            }
        )
        
        result = service.validate_rule_definition(request)
        
        assert result.is_valid is True
        assert len(result.issues) == 0
    
    def test_validate_validation_rule_missing_fields(self, db_session):
        """Test validating VALIDATION rule without required_fields"""
        service = RuleSimulatorService(db_session)
        
        request = RuleValidationRequest(
            rule_type="VALIDATION",
            rule_definition={}
        )
        
        result = service.validate_rule_definition(request)
        
        assert result.is_valid is False
        assert any(issue.field == "required_fields" for issue in result.issues)
    
    def test_validate_function_rule_valid(self, db_session):
        """Test validating a valid FUNCTION rule"""
        service = RuleSimulatorService(db_session)
        
        request = RuleValidationRequest(
            rule_type="FUNCTION",
            rule_definition={
                "function_name": "upper"
            }
        )
        
        result = service.validate_rule_definition(request)
        
        assert result.is_valid is True
    
    def test_validate_sql_rule_valid(self, db_session):
        """Test validating a valid SQL rule"""
        service = RuleSimulatorService(db_session)
        
        request = RuleValidationRequest(
            rule_type="SQL",
            rule_definition={
                "query": "SELECT * FROM table"
            }
        )
        
        result = service.validate_rule_definition(request)
        
        assert result.is_valid is True


class TestConflictDetection:
    """Tests for rule conflict detection"""
    
    def test_detect_conflicts_none(self, db_session, sample_category, sample_scope):
        """Test conflict detection with no conflicts"""
        from services.rule_service import RuleService
        from schemas.rules_engine_schemas import RuleCreate
        
        rule_service = RuleService(db_session)
        
        # Create non-conflicting rules
        rule1_data = RuleCreate(
            rule_code="TEST-CONF-001",
            rule_name="Remove Spaces",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Remove spaces",
            rule_type="REGEX",
            rule_definition={
                "pattern": r"\s+",
                "replacement": " "
            },
            priority=10,
            status="ACTIVE"
        )
        
        rule2_data = RuleCreate(
            rule_code="TEST-CONF-002",
            rule_name="Validate Fields",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Validate",
            rule_type="VALIDATION",
            rule_definition={
                "required_fields": ["field1"]
            },
            priority=20,
            status="ACTIVE"
        )
        
        rule1 = rule_service.create_rule(rule1_data, created_by="test_user")
        rule2 = rule_service.create_rule(rule2_data, created_by="test_user")
        
        # Detect conflicts
        service = RuleSimulatorService(db_session)
        request = ConflictDetectionRequest(
            rule_ids=[rule1.id, rule2.id]
        )
        
        result = service.detect_conflicts(request)
        
        assert result.total_rules_checked == 2
        assert result.conflicts_found == 0
        assert len(result.conflicts) == 0
    
    def test_detect_conflicts_found(self, db_session, sample_category, sample_scope):
        """Test conflict detection with conflicts"""
        from services.rule_service import RuleService
        from schemas.rules_engine_schemas import RuleCreate
        
        rule_service = RuleService(db_session)
        
        # Create conflicting FUNCTION rules
        rule1_data = RuleCreate(
            rule_code="TEST-CONF-003",
            rule_name="Upper Case",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Convert to uppercase",
            rule_type="FUNCTION",
            rule_definition={
                "function_name": "upper"
            },
            priority=10,
            status="ACTIVE"
        )
        
        rule2_data = RuleCreate(
            rule_code="TEST-CONF-004",
            rule_name="Lower Case",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Convert to lowercase",
            rule_type="FUNCTION",
            rule_definition={
                "function_name": "lower"
            },
            priority=20,
            status="ACTIVE"
        )
        
        rule1 = rule_service.create_rule(rule1_data, created_by="test_user")
        rule2 = rule_service.create_rule(rule2_data, created_by="test_user")
        
        # Detect conflicts
        service = RuleSimulatorService(db_session)
        request = ConflictDetectionRequest(
            rule_ids=[rule1.id, rule2.id]
        )
        
        result = service.detect_conflicts(request)
        
        assert result.total_rules_checked == 2
        assert result.conflicts_found == 1
        assert len(result.conflicts) == 1
        assert result.conflicts[0].conflict_type == "CONTRADICTORY"
        assert result.conflicts[0].severity == "HIGH"


class TestSampleScenarios:
    """Tests for sample scenario generation"""
    
    def test_generate_scenarios_regex(self, db_session, sample_category, sample_scope):
        """Test generating scenarios for REGEX rule"""
        from services.rule_service import RuleService
        from schemas.rules_engine_schemas import RuleCreate
        
        rule_service = RuleService(db_session)
        
        rule_data = RuleCreate(
            rule_code="TEST-SCEN-001",
            rule_name="Remove Spaces",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Remove extra spaces",
            rule_type="REGEX",
            rule_definition={
                "pattern": r"\s+",
                "replacement": " "
            },
            priority=10,
            status="ACTIVE"
        )
        
        rule = rule_service.create_rule(rule_data, created_by="test_user")
        
        # Generate scenarios
        service = RuleSimulatorService(db_session)
        result = service.generate_sample_scenarios(rule.id)
        
        assert result.rule_id == rule.id
        assert result.rule_code == "TEST-SCEN-001"
        assert result.rule_type == "REGEX"
        assert len(result.scenarios) >= 1
        assert all(hasattr(s, 'scenario_name') for s in result.scenarios)
        assert all(hasattr(s, 'input_data') for s in result.scenarios)
        assert all(hasattr(s, 'expected_output') for s in result.scenarios)
    
    def test_generate_scenarios_validation(self, db_session, sample_category, sample_scope):
        """Test generating scenarios for VALIDATION rule"""
        from services.rule_service import RuleService
        from schemas.rules_engine_schemas import RuleCreate
        
        rule_service = RuleService(db_session)
        
        rule_data = RuleCreate(
            rule_code="TEST-SCEN-002",
            rule_name="Required Fields",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Check required fields",
            rule_type="VALIDATION",
            rule_definition={
                "required_fields": ["city", "state"]
            },
            priority=10,
            status="ACTIVE"
        )
        
        rule = rule_service.create_rule(rule_data, created_by="test_user")
        
        # Generate scenarios
        service = RuleSimulatorService(db_session)
        result = service.generate_sample_scenarios(rule.id)
        
        assert result.rule_type == "VALIDATION"
        assert len(result.scenarios) == 2  # Success and failure scenarios
        assert any("All Fields Present" in s.scenario_name for s in result.scenarios)
        assert any("Missing Field" in s.scenario_name for s in result.scenarios)
    
    def test_generate_scenarios_function(self, db_session, sample_category, sample_scope):
        """Test generating scenarios for FUNCTION rule"""
        from services.rule_service import RuleService
        from schemas.rules_engine_schemas import RuleCreate
        
        rule_service = RuleService(db_session)
        
        rule_data = RuleCreate(
            rule_code="TEST-SCEN-003",
            rule_name="Upper Case",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Convert to uppercase",
            rule_type="FUNCTION",
            rule_definition={
                "function_name": "upper"
            },
            priority=10,
            status="ACTIVE"
        )
        
        rule = rule_service.create_rule(rule_data, created_by="test_user")
        
        # Generate scenarios
        service = RuleSimulatorService(db_session)
        result = service.generate_sample_scenarios(rule.id)
        
        assert result.rule_type == "FUNCTION"
        assert len(result.scenarios) >= 1
        assert any("Uppercase" in s.scenario_name for s in result.scenarios)
    
    def test_generate_scenarios_not_found(self, db_session):
        """Test generating scenarios for non-existent rule"""
        service = RuleSimulatorService(db_session)
        
        with pytest.raises(ValueError, match="Rule .* not found"):
            service.generate_sample_scenarios(uuid4())
