"""
Tests for RuleExecutionService and ProjectRuleService
"""
import pytest
from uuid import uuid4
from datetime import datetime, timedelta

from services.rule_execution_service import RuleExecutionService
from services.project_rule_service import ProjectRuleService
from schemas.rules_engine_schemas import ProjectRuleCreate, ProjectRuleUpdate


# ============================================================================
# RuleExecutionService Tests
# ============================================================================

class TestRuleExecutionService:
    """Tests for RuleExecutionService"""
    
    def test_execute_rule_regex(self, db_session, sample_rule, sample_data):
        """Test executing a REGEX rule"""
        service = RuleExecutionService(db_session)
        
        execution = service.execute_rule(
            rule_id=sample_rule.id,
            data=sample_data,
            executed_by="test_user"
        )
        
        assert execution is not None
        assert execution.rule_id == sample_rule.id
        assert execution.execution_status in ["SUCCESS", "FAILED"]
        assert execution.execution_duration_ms is not None
        assert execution.executed_by == "test_user"
    
    def test_execute_rule_validation_pass(self, db_session, sample_category, sample_scope, sample_data):
        """Test executing a VALIDATION rule that passes"""
        from src.models.rule_model import Rule
        
        # Create validation rule
        validation_rule = Rule(
            rule_code="VAL-001",
            rule_name="Validate required fields",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Validation test",
            rule_type="VALIDATION",
            rule_definition={"required_fields": ["city", "state"]},
            priority=10,
            status="ACTIVE"
        )
        db_session.add(validation_rule)
        db_session.commit()
        
        service = RuleExecutionService(db_session)
        
        execution = service.execute_rule(
            rule_id=validation_rule.id,
            data=sample_data  # Has city and state
        )
        
        assert execution.execution_status == "SUCCESS"
        assert execution.records_passed == 1
        assert execution.records_failed == 0
    
    def test_execute_rule_validation_fail(self, db_session, sample_category, sample_scope, invalid_data):
        """Test executing a VALIDATION rule that fails"""
        from src.models.rule_model import Rule
        
        validation_rule = Rule(
            rule_code="VAL-002",
            rule_name="Validate required fields",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Validation test",
            rule_type="VALIDATION",
            rule_definition={"required_fields": ["city", "state", "postal_code"]},
            priority=10,
            status="ACTIVE"
        )
        db_session.add(validation_rule)
        db_session.commit()
        
        service = RuleExecutionService(db_session)
        
        execution = service.execute_rule(
            rule_id=validation_rule.id,
            data=invalid_data  # Missing required fields
        )
        
        assert execution.records_failed == 1
    
    def test_execute_rules_batch(self, db_session, multiple_rules):
        """Test executing multiple rules in batch"""
        service = RuleExecutionService(db_session)
        
        dataset_version_id = uuid4()
        rule_codes = ["ADDR-G-001", "ADDR-G-002"]
        
        executions = service.execute_rules_batch(
            dataset_version_id=dataset_version_id,
            rule_codes=rule_codes,
            executed_by="test_user"
        )
        
        assert len(executions) == 2
        for execution in executions:
            assert execution.dataset_version_id == dataset_version_id
    
    def test_get_execution_history(self, db_session, sample_execution):
        """Test getting execution history"""
        service = RuleExecutionService(db_session)
        
        history = service.get_execution_history(rule_id=sample_execution.rule_id)
        
        assert len(history) >= 1
        assert history[0].id == sample_execution.id
    
    def test_get_execution_history_with_filters(self, db_session, sample_execution):
        """Test getting execution history with filters"""
        service = RuleExecutionService(db_session)
        
        history = service.get_execution_history(
            rule_id=sample_execution.rule_id,
            execution_status="SUCCESS"
        )
        
        assert len(history) >= 1
        for execution in history:
            assert execution.execution_status == "SUCCESS"
    
    def test_get_execution_details(self, db_session, sample_execution):
        """Test getting execution details"""
        service = RuleExecutionService(db_session)
        
        details = service.get_execution_details(sample_execution.id)
        
        assert details is not None
        assert details.id == sample_execution.id
    
    def test_get_execution_summary(self, db_session, sample_execution):
        """Test getting execution summary statistics"""
        service = RuleExecutionService(db_session)
        
        summary = service.get_execution_summary(rule_id=sample_execution.rule_id)
        
        assert summary['total_executions'] >= 1
        assert summary['successful_executions'] >= 0
        assert summary['total_records_processed'] >= 0
        assert 'success_rate' in summary
    
    def test_validate_data_against_rules(self, db_session, multiple_rules, sample_data):
        """Test validating data against rules without persisting"""
        service = RuleExecutionService(db_session)
        
        result = service.validate_data_against_rules(
            data=sample_data,
            rule_codes=["ADDR-G-001", "ADDR-G-002"],
            executed_by="test_user"
        )
        
        assert 'is_valid' in result
        assert 'rules_checked' in result
        assert 'modified_data' in result
        assert result['rules_checked'] == 2


# ============================================================================
# ProjectRuleService Tests
# ============================================================================

class TestProjectRuleService:
    """Tests for ProjectRuleService"""
    
    def test_get_project_rules_empty(self, db_session, sample_project_id):
        """Test getting project rules when none exist"""
        service = ProjectRuleService(db_session)
        
        rules = service.get_project_rules(sample_project_id)
        
        assert len(rules) == 0
    
    def test_get_project_rules(self, db_session, sample_project_rule, sample_project_id):
        """Test getting all project rules"""
        service = ProjectRuleService(db_session)
        
        rules = service.get_project_rules(sample_project_id)
        
        assert len(rules) >= 1
        assert rules[0].project_id == sample_project_id
    
    def test_get_project_rule(self, db_session, sample_project_rule, sample_project_id, sample_rule):
        """Test getting a specific project rule"""
        service = ProjectRuleService(db_session)
        
        project_rule = service.get_project_rule(sample_project_id, sample_rule.id)
        
        assert project_rule is not None
        assert project_rule.rule_id == sample_rule.id
    
    def test_add_rule_to_project(self, db_session, sample_project_id, sample_rule):
        """Test adding a rule to a project"""
        # First remove any existing project rule
        from src.models.rules_engine_models import ProjectRule
        db_session.query(ProjectRule).filter(
            ProjectRule.project_id == sample_project_id,
            ProjectRule.rule_id == sample_rule.id
        ).delete()
        db_session.commit()
        
        service = ProjectRuleService(db_session)
        
        rule_data = ProjectRuleCreate(
            rule_id=sample_rule.id,
            is_enabled=True,
            override_priority=5
        )
        
        project_rule = service.add_rule_to_project(
            project_id=sample_project_id,
            rule_data=rule_data,
            created_by="test_user"
        )
        
        assert project_rule is not None
        assert project_rule.project_id == sample_project_id
        assert project_rule.rule_id == sample_rule.id
        assert project_rule.override_priority == 5
    
    def test_add_rule_to_project_duplicate(self, db_session, sample_project_rule, sample_project_id, sample_rule):
        """Test adding duplicate rule to project"""
        service = ProjectRuleService(db_session)
        
        rule_data = ProjectRuleCreate(rule_id=sample_rule.id)
        
        with pytest.raises(Exception):  # IntegrityError
            service.add_rule_to_project(sample_project_id, rule_data)
    
    def test_bulk_add_rules_to_project(self, db_session, sample_project_id, multiple_rules):
        """Test adding multiple rules to a project"""
        service = ProjectRuleService(db_session)
        
        rule_ids = [rule.id for rule in multiple_rules]
        
        project_rules = service.bulk_add_rules_to_project(
            project_id=sample_project_id,
            rule_ids=rule_ids,
            created_by="test_user"
        )
        
        assert len(project_rules) >= 1
    
    def test_add_category_rules_to_project(self, db_session, sample_project_id, sample_category, multiple_rules):
        """Test adding all rules from a category to a project"""
        service = ProjectRuleService(db_session)
        
        project_rules = service.add_category_rules_to_project(
            project_id=sample_project_id,
            category_code=sample_category.category_code,
            created_by="test_user"
        )
        
        # Should add only ACTIVE rules
        assert len(project_rules) >= 1
    
    def test_update_project_rule(self, db_session, sample_project_rule, sample_project_id, sample_rule):
        """Test updating project rule configuration"""
        service = ProjectRuleService(db_session)
        
        update_data = ProjectRuleUpdate(
            override_priority=10,
            override_config={"new_field": "value"}
        )
        
        updated = service.update_project_rule(
            project_id=sample_project_id,
            rule_id=sample_rule.id,
            rule_data=update_data,
            updated_by="test_user"
        )
        
        assert updated is not None
        assert updated.override_priority == 10
        assert updated.override_config == {"new_field": "value"}
    
    def test_enable_project_rule(self, db_session, sample_project_rule, sample_project_id, sample_rule):
        """Test enabling a project rule"""
        service = ProjectRuleService(db_session)
        
        # First disable
        sample_project_rule.is_enabled = False
        db_session.commit()
        
        # Then enable
        enabled = service.enable_project_rule(sample_project_id, sample_rule.id)
        
        assert enabled is not None
        assert enabled.is_enabled is True
    
    def test_disable_project_rule(self, db_session, sample_project_rule, sample_project_id, sample_rule):
        """Test disabling a project rule"""
        service = ProjectRuleService(db_session)
        
        disabled = service.disable_project_rule(sample_project_id, sample_rule.id)
        
        assert disabled is not None
        assert disabled.is_enabled is False
    
    def test_approve_project_rule(self, db_session, sample_project_rule, sample_project_id, sample_rule):
        """Test approving a project rule"""
        service = ProjectRuleService(db_session)
        
        approved = service.approve_project_rule(
            project_id=sample_project_id,
            rule_id=sample_rule.id,
            approved_by="approver_user",
            approval_notes="Approved for production"
        )
        
        assert approved is not None
        assert approved.approved_by == "approver_user"
        assert approved.approved_at is not None
        assert approved.approval_notes == "Approved for production"
    
    def test_remove_rule_from_project(self, db_session, sample_project_rule, sample_project_id, sample_rule):
        """Test removing a rule from a project"""
        service = ProjectRuleService(db_session)
        
        result = service.remove_rule_from_project(sample_project_id, sample_rule.id)
        
        assert result is True
        
        # Verify it's removed
        project_rule = service.get_project_rule(sample_project_id, sample_rule.id)
        assert project_rule is None
    
    def test_remove_all_project_rules(self, db_session, sample_project_id, multiple_rules):
        """Test removing all rules from a project"""
        service = ProjectRuleService(db_session)
        
        # First add some rules
        rule_ids = [rule.id for rule in multiple_rules]
        service.bulk_add_rules_to_project(sample_project_id, rule_ids)
        
        # Then remove all
        count = service.remove_all_project_rules(sample_project_id)
        
        assert count >= 1
        
        # Verify all removed
        rules = service.get_project_rules(sample_project_id)
        assert len(rules) == 0
    
    def test_get_project_rule_statistics(self, db_session):
        """Test getting project rule statistics"""
        pass
    def test_get_effective_rules(self, db_session, sample_project_id, sample_category, multiple_rules):
        """Test getting effective rules for a project"""
        pass
