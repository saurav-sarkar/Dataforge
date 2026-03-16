"""
Tests for RuleService - Part 1
Tests for read, create, and update operations
"""
import pytest
from uuid import uuid4
from datetime import date
from sqlalchemy.exc import IntegrityError

from services.rule_service import RuleService
from schemas.rules_engine_schemas import RuleCreate, RuleUpdate, BulkImportRule


class TestRuleServiceRead:
    """Tests for RuleService read operations"""
    
    def test_list_rules(self, db_session, multiple_rules):
        """Test listing all rules"""
        service = RuleService(db_session)
        rules = service.list_rules()
        
        assert len(rules) == 3
        # Should be ordered by priority
        assert rules[0].priority <= rules[1].priority
    
    def test_list_rules_with_category_filter(self, db_session, sample_category, multiple_rules):
        """Test listing rules filtered by category"""
        service = RuleService(db_session)
        rules = service.list_rules(category_id=sample_category.id)
        
        assert len(rules) == 3
        for rule in rules:
            assert rule.category_id == sample_category.id
    
    def test_list_rules_with_status_filter(self, db_session, multiple_rules):
        """Test listing rules filtered by status"""
        service = RuleService(db_session)
        rules = service.list_rules(status="ACTIVE")
        
        assert len(rules) == 2
        for rule in rules:
            assert rule.status == "ACTIVE"
    
    def test_list_rules_with_rule_type_filter(self, db_session, multiple_rules):
        """Test listing rules filtered by rule type"""
        service = RuleService(db_session)
        rules = service.list_rules(rule_type="REGEX")
        
        assert len(rules) == 2
        for rule in rules:
            assert rule.rule_type == "REGEX"
    
    def test_list_rules_with_erp_filter(self, db_session, sample_rule):
        """Test listing rules filtered by ERP system"""
        service = RuleService(db_session)
        rules = service.list_rules(erp_system="ORACLE_FUSION")
        
        assert len(rules) >= 1
        # Should include rules with ORACLE_FUSION or no ERP restriction
    
    def test_list_rules_with_entity_type_filter(self, db_session, sample_rule):
        """Test listing rules filtered by entity type"""
        service = RuleService(db_session)
        rules = service.list_rules(entity_type="SUPPLIER")
        
        assert len(rules) >= 1
    
    def test_list_rules_with_tags_filter(self, db_session, sample_rule):
        """Test listing rules filtered by tags"""
        service = RuleService(db_session)
        rules = service.list_rules(tags=["address"])
        
        assert len(rules) >= 1
        for rule in rules:
            assert "address" in rule.tags
    
    def test_list_rules_pagination(self, db_session, multiple_rules):
        """Test rule pagination"""
        service = RuleService(db_session)
        rules = service.list_rules(skip=1, limit=1)
        
        assert len(rules) == 1
    
    def test_get_rule(self, db_session, sample_rule):
        """Test getting a rule by ID"""
        service = RuleService(db_session)
        rule = service.get_rule(sample_rule.id)
        
        assert rule is not None
        assert rule.rule_code == "ADDR-G-001"
        assert rule.category is not None  # Relationship loaded
    
    def test_get_rule_not_found(self, db_session):
        """Test getting non-existent rule"""
        service = RuleService(db_session)
        rule = service.get_rule(uuid4())
        
        assert rule is None
    
    def test_get_rule_by_code(self, db_session, sample_rule):
        """Test getting rule by code"""
        service = RuleService(db_session)
        rule = service.get_rule_by_code("ADDR-G-001")
        
        assert rule is not None
        assert rule.id == sample_rule.id
    
    def test_get_rules_by_category(self, db_session, multiple_rules):
        """Test getting all rules for a category"""
        service = RuleService(db_session)
        rules = service.get_rules_by_category("ADDR", status="ACTIVE")
        
        assert len(rules) == 2
        for rule in rules:
            assert rule.status == "ACTIVE"
    
    def test_get_rules_by_scope(self, db_session, multiple_rules):
        """Test getting all rules for a scope"""
        service = RuleService(db_session)
        rules = service.get_rules_by_scope("GLOBAL")
        
        assert len(rules) >= 2
    
    

class TestRuleServiceCreate:
    """Tests for RuleService create operations"""
    
    def test_create_rule(self, db_session, sample_category, sample_scope):
        """Test creating a new rule"""
        service = RuleService(db_session)
        
        rule_data = RuleCreate(
            rule_code="TEST-G-001",
            rule_name="Test Rule",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Test rule description",
            example_before="before",
            example_after="after",
            reason="Testing",
            rule_type="REGEX",
            rule_definition={"pattern": "test", "replacement": "TEST"},
            priority=100,
            status="DRAFT"
        )
        
        rule = service.create_rule(rule_data, created_by="test_user")
        
        assert rule.id is not None
        assert rule.rule_code == "TEST-G-001"
        assert rule.created_by == "test_user"
    
    def test_create_rule_duplicate_code(self, db_session, sample_rule, sample_category, sample_scope):
        """Test creating rule with duplicate code"""
        service = RuleService(db_session)
        
        rule_data = RuleCreate(
            rule_code="ADDR-G-001",  # Duplicate
            rule_name="Duplicate Rule",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Test",
            rule_type="REGEX",
            rule_definition={"pattern": "test"}
        )
        
        with pytest.raises(IntegrityError):
            service.create_rule(rule_data)
    
    def test_create_rule_invalid_category(self, db_session, sample_scope):
        """Test creating rule with invalid category"""
        service = RuleService(db_session)
        
        rule_data = RuleCreate(
            rule_code="TEST-G-001",
            rule_name="Test Rule",
            category_id=uuid4(),  # Invalid
            scope_id=sample_scope.id,
            description="Test",
            rule_type="REGEX",
            rule_definition={"pattern": "test"}
        )
        
        with pytest.raises(ValueError, match="Category.*not found"):
            service.create_rule(rule_data)
    
    def test_create_rule_invalid_scope(self, db_session, sample_category):
        """Test creating rule with invalid scope"""
        service = RuleService(db_session)
        
        rule_data = RuleCreate(
            rule_code="TEST-G-001",
            rule_name="Test Rule",
            category_id=sample_category.id,
            scope_id=uuid4(),  # Invalid
            description="Test",
            rule_type="REGEX",
            rule_definition={"pattern": "test"}
        )
        
        with pytest.raises(ValueError, match="Scope.*not found"):
            service.create_rule(rule_data)
    
    def test_create_rule_with_validation(self, db_session, sample_category, sample_scope):
        """Test creating rule with invalid definition"""
        service = RuleService(db_session)
        
        rule_data = RuleCreate(
            rule_code="TEST-G-001",
            rule_name="Test Rule",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Test",
            rule_type="REGEX",
            rule_definition={}  # Missing required 'pattern'
        )
        
        with pytest.raises(ValueError, match="validation failed"):
            service.create_rule(rule_data, validate=True)


class TestRuleServiceUpdate:
    """Tests for RuleService update operations"""
    
    def test_update_rule(self, db_session, sample_rule):
        """Test updating a rule"""
        service = RuleService(db_session)
        
        update_data = RuleUpdate(
            rule_name="Updated Rule Name",
            description="Updated description",
            priority=50
        )
        
        updated = service.update_rule(
            sample_rule.id,
            update_data,
            updated_by="test_user"
        )
        
        assert updated is not None
        assert updated.rule_name == "Updated Rule Name"
        assert updated.description == "Updated description"
        assert updated.priority == 50
        assert updated.updated_by == "test_user"
    
    def test_update_rule_not_found(self, db_session):
        """Test updating non-existent rule"""
        service = RuleService(db_session)
        
        update_data = RuleUpdate(rule_name="New Name")
        updated = service.update_rule(uuid4(), update_data)
        
        assert updated is None
    
    def test_update_rule_status(self, db_session, sample_rule):
        """Test updating rule status"""
        service = RuleService(db_session)
        
        updated = service.update_rule_status(
            sample_rule.id,
            "INACTIVE",
            updated_by="test_user"
        )
        
        assert updated is not None
        assert updated.status == "INACTIVE"
    
    def test_activate_rule(self, db_session, sample_rule):
        """Test activating a rule"""
        service = RuleService(db_session)
        
        # First set to inactive
        sample_rule.status = "INACTIVE"
        db_session.commit()
        
        # Then activate
        activated = service.activate_rule(sample_rule.id, updated_by="test_user")
        
        assert activated is not None
        assert activated.status == "ACTIVE"
    
    def test_deactivate_rule(self, db_session, sample_rule):
        """Test deactivating a rule"""
        service = RuleService(db_session)
        
        deactivated = service.deactivate_rule(sample_rule.id, updated_by="test_user")
        
        assert deactivated is not None
        assert deactivated.status == "INACTIVE"
    
    def test_draft_rule(self, db_session, sample_rule):
        """Test setting rule to draft"""
        service = RuleService(db_session)
        
        drafted = service.draft_rule(sample_rule.id, updated_by="test_user")
        
        assert drafted is not None
        assert drafted.status == "DRAFT"

# Continued in test_rule_service_part2.py...


