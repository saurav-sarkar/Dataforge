"""
Tests for RuleService - Part 2
Tests for delete, validation, bulk import, and utility operations
"""
import pytest
from uuid import uuid4

from services.rule_service import RuleService
from schemas.rules_engine_schemas import BulkImportRule


class TestRuleServiceDelete:
    """Tests for RuleService delete operations"""
    
    def test_delete_rule(self, db_session, sample_rule):
        """Test deleting a rule"""
        service = RuleService(db_session)
        
        result = service.delete_rule(sample_rule.id)
        
        assert result is True
        
        # Verify it's deleted
        rule = service.get_rule(sample_rule.id)
        assert rule is None
    
    def test_delete_rule_not_found(self, db_session):
        """Test deleting non-existent rule"""
        service = RuleService(db_session)
        
        result = service.delete_rule(uuid4())
        
        assert result is False
    
    def test_duplicate_rule(self, db_session, sample_rule):
        """Test duplicating a rule"""
        service = RuleService(db_session)
        
        duplicate = service.duplicate_rule(
            sample_rule.id,
            "ADDR-G-001-COPY",
            created_by="test_user"
        )
        
        assert duplicate is not None
        assert duplicate.rule_code == "ADDR-G-001-COPY"
        assert duplicate.rule_name == "Remove extra spaces (Copy)"
        assert duplicate.status == "DRAFT"  # New rules start as draft
        assert duplicate.rule_definition == sample_rule.rule_definition
        assert duplicate.created_by == "test_user"
    
    def test_duplicate_rule_duplicate_code(self, db_session, sample_rule):
        """Test duplicating with an existing code"""
        service = RuleService(db_session)
        
        # Try to duplicate with existing code
        with pytest.raises(Exception):  # IntegrityError
            service.duplicate_rule(sample_rule.id, sample_rule.rule_code)
    
    def test_duplicate_rule_not_found(self, db_session):
        """Test duplicating non-existent rule"""
        service = RuleService(db_session)
        
        duplicate = service.duplicate_rule(uuid4(), "NEW-CODE")
        
        assert duplicate is None


class TestRuleServiceValidation:
    """Tests for rule definition validation"""
    
    def test_validate_regex_rule(self, db_session):
        """Test validating REGEX rule"""
        service = RuleService(db_session)
        
        # Valid REGEX rule
        result = service.validate_rule_definition(
            "REGEX",
            {"pattern": "\\s+", "replacement": " "}
        )
        
        assert result.is_valid is True
        assert len(result.errors) == 0
    
    def test_validate_regex_rule_missing_pattern(self, db_session):
        """Test validating REGEX rule without pattern"""
        service = RuleService(db_session)
        
        result = service.validate_rule_definition(
            "REGEX",
            {"replacement": " "}  # Missing pattern
        )
        
        assert result.is_valid is False
        assert len(result.errors) > 0
        assert "pattern" in result.errors[0].lower()
    
    def test_validate_function_rule(self, db_session):
        """Test validating FUNCTION rule"""
        service = RuleService(db_session)
        
        result = service.validate_rule_definition(
            "FUNCTION",
            {"function_name": "clean_address"}
        )
        
        assert result.is_valid is True
    
    def test_validate_function_rule_missing_function(self, db_session):
        """Test validating FUNCTION rule without function"""
        service = RuleService(db_session)
        
        result = service.validate_rule_definition(
            "FUNCTION",
            {}  # Missing function_name
        )
        
        assert result.is_valid is False
    
    def test_validate_validation_rule(self, db_session):
        """Test validating VALIDATION rule"""
        service = RuleService(db_session)
        
        result = service.validate_rule_definition(
            "VALIDATION",
            {"required_fields": ["city", "state"]}
        )
        
        assert result.is_valid is True
    
    def test_validate_lookup_rule(self, db_session):
        """Test validating LOOKUP rule"""
        service = RuleService(db_session)
        
        result = service.validate_rule_definition(
            "LOOKUP",
            {"lookup_table": "country_codes"}
        )
        
        assert result.is_valid is True
    
    def test_validate_api_rule(self, db_session):
        """Test validating API rule"""
        service = RuleService(db_session)
        
        result = service.validate_rule_definition(
            "API",
            {"endpoint": "/api/validate"}
        )
        
        assert result.is_valid is True
    
    def test_validate_sql_rule(self, db_session):
        """Test validating SQL rule"""
        service = RuleService(db_session)
        
        result = service.validate_rule_definition(
            "SQL",
            {"query": "SELECT * FROM table"}
        )
        
        assert result.is_valid is True
    
    def test_validate_python_rule(self, db_session):
        """Test validating PYTHON rule"""
        service = RuleService(db_session)
        
        result = service.validate_rule_definition(
            "PYTHON",
            {"module": "custom_rules"}
        )
        
        assert result.is_valid is True


class TestRuleServiceBulkImport:
    """Tests for bulk import operations"""
    
    def test_bulk_import_new_rules(self, db_session, sample_category, sample_scope):
        """Test bulk importing new rules"""
        service = RuleService(db_session)
        
        rules = [
            BulkImportRule(
                rule_code="BULK-001",
                rule_name="Bulk Rule 1",
                category_code=sample_category.category_code,
                scope_code=sample_scope.scope_code,
                description="Bulk imported rule 1",
                rule_type="REGEX",
                rule_definition={"pattern": "test"},
                priority=100,
                status="DRAFT"
            ),
            BulkImportRule(
                rule_code="BULK-002",
                rule_name="Bulk Rule 2",
                category_code=sample_category.category_code,
                scope_code=sample_scope.scope_code,
                description="Bulk imported rule 2",
                rule_type="VALIDATION",
                rule_definition={"required_fields": ["field1"]},
                priority=110,
                status="DRAFT"
            )
        ]
        
        result = service.bulk_import_rules(rules, created_by="test_user")
        
        assert result.total == 2
        assert result.created == 2
        assert result.updated == 0
        assert result.failed == 0
    
    def test_bulk_import_with_existing_rules(self, db_session, sample_rule, sample_category, sample_scope):
        """Test bulk importing with some existing rules"""
        service = RuleService(db_session)
        
        rules = [
            BulkImportRule(
                rule_code=sample_rule.rule_code,  # Existing
                rule_name="Updated Rule",
                category_code=sample_category.category_code,
                scope_code=sample_scope.scope_code,
                description="Updated",
                rule_type="REGEX",
                rule_definition={"pattern": "updated"},
                priority=50,
                status="ACTIVE"
            ),
            BulkImportRule(
                rule_code="BULK-NEW",
                rule_name="New Rule",
                category_code=sample_category.category_code,
                scope_code=sample_scope.scope_code,
                description="New rule",
                rule_type="REGEX",
                rule_definition={"pattern": "new"},
                priority=100,
                status="DRAFT"
            )
        ]
        
        # With overwrite_existing=True
        result = service.bulk_import_rules(rules, overwrite_existing=True, created_by="test_user")
        
        assert result.total == 2
        assert result.created == 1
        assert result.updated == 1
        assert result.failed == 0
    
    def test_bulk_import_without_overwrite(self, db_session, sample_rule, sample_category, sample_scope):
        """Test bulk importing without overwriting existing"""
        service = RuleService(db_session)
        
        rules = [
            BulkImportRule(
                rule_code=sample_rule.rule_code,  # Existing
                rule_name="Should Fail",
                category_code=sample_category.category_code,
                scope_code=sample_scope.scope_code,
                description="Should fail",
                rule_type="REGEX",
                rule_definition={"pattern": "test"},
                priority=100,
                status="DRAFT"
            )
        ]
        
        result = service.bulk_import_rules(rules, overwrite_existing=False)
        
        assert result.total == 1
        assert result.created == 0
        assert result.updated == 0
        assert result.failed == 1
        assert len(result.errors) == 1
    
    def test_bulk_import_invalid_category(self, db_session, sample_scope):
        """Test bulk importing with invalid category"""
        service = RuleService(db_session)
        
        rules = [
            BulkImportRule(
                rule_code="BULK-001",
                rule_name="Test",
                category_code="INVALID",  # Invalid
                scope_code=sample_scope.scope_code,
                description="Test",
                rule_type="REGEX",
                rule_definition={"pattern": "test"},
                priority=100,
                status="DRAFT"
            )
        ]
        
        result = service.bulk_import_rules(rules)
        
        assert result.total == 1
        assert result.failed == 1
        assert "not found" in result.errors[0]['error'].lower()


class TestRuleServiceUtilities:
    """Tests for utility operations"""
    
    def test_search_rules(self, db_session, multiple_rules):
        """Test searching rules by text"""
        service = RuleService(db_session)
        
        results = service.search_rules("extra spaces")
        
        assert len(results) >= 1
        assert any("spaces" in r.rule_name.lower() for r in results)
    
    def test_search_rules_in_description(self, db_session, multiple_rules):
        """Test searching in description field"""
        service = RuleService(db_session)
        
        results = service.search_rules("emojis")
        
        assert len(results) >= 1
    
    def test_search_rules_case_insensitive(self, db_session, multiple_rules):
        """Test that search is case-insensitive"""
        service = RuleService(db_session)
        
        results_lower = service.search_rules("remove")
        results_upper = service.search_rules("REMOVE")
        
        assert len(results_lower) == len(results_upper)
    
    def test_get_rule_statistics(self, db_session, multiple_rules):
        """Test getting overall rule statistics"""
        service = RuleService(db_session)
        
        stats = service.get_rule_statistics()
        
        assert stats['total_rules'] == 3
        assert stats['active_rules'] == 2
        assert stats['draft_rules'] == 1
        assert stats['inactive_rules'] == 0
        assert stats['deprecated_rules'] == 0
        assert stats['categories_used'] >= 1
        assert stats['scopes_used'] >= 1
    
    def test_get_rule_statistics_empty(self, db_session):
        """Test statistics with no rules"""
        service = RuleService(db_session)
        
        stats = service.get_rule_statistics()
        
        assert stats['total_rules'] == 0
        assert stats['active_rules'] == 0
