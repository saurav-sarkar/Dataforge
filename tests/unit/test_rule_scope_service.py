"""
Tests for RuleScopeService
"""
import pytest
from uuid import uuid4
from sqlalchemy.exc import IntegrityError

from services.rule_scope_service import RuleScopeService
from schemas.rules_engine_schemas import RuleScopeCreate, RuleScopeUpdate


class TestRuleScopeService:
    """Test suite for RuleScopeService"""
    
    # ========================================================================
    # Read Operations Tests
    # ========================================================================
    
    def test_list_scopes(self, db_session, multiple_scopes):
        """Test listing all scopes"""
        service = RuleScopeService(db_session)
        scopes = service.list_scopes()
        
        assert len(scopes) == 4
        # Should be ordered: GLOBAL first, then countries
        assert scopes[0].scope_code == "GLOBAL"
    
    def test_list_scopes_filter_active(self, db_session, multiple_scopes):
        """Test listing only active scopes"""
        service = RuleScopeService(db_session)
        scopes = service.list_scopes(is_active=True)
        
        assert len(scopes) == 3  # GLOBAL, US, CA
        for scope in scopes:
            assert scope.is_active is True
    
    def test_list_scopes_filter_type(self, db_session, multiple_scopes):
        """Test listing scopes by type"""
        service = RuleScopeService(db_session)
        scopes = service.list_scopes(scope_type="COUNTRY")
        
        assert len(scopes) == 3  # US, CA, GB
        for scope in scopes:
            assert scope.scope_type == "COUNTRY"
    
    def test_list_scopes_filter_country(self, db_session, multiple_scopes):
        """Test listing scopes by country code"""
        service = RuleScopeService(db_session)
        scopes = service.list_scopes(country_code="US")
        
        assert len(scopes) == 1
        assert scopes[0].scope_code == "US"
    
    def test_get_scope(self, db_session, sample_scope):
        """Test getting a scope by ID"""
        service = RuleScopeService(db_session)
        scope = service.get_scope(sample_scope.id)
        
        assert scope is not None
        assert scope.scope_code == "GLOBAL"
    
    def test_get_scope_by_code(self, db_session, sample_scope):
        """Test getting scope by code"""
        service = RuleScopeService(db_session)
        scope = service.get_scope_by_code("GLOBAL")
        
        assert scope is not None
        assert scope.id == sample_scope.id
    
    def test_get_global_scope(self, db_session, multiple_scopes):
        """Test getting the GLOBAL scope"""
        service = RuleScopeService(db_session)
        scope = service.get_global_scope()
        
        assert scope is not None
        assert scope.scope_type == "GLOBAL"
        assert scope.scope_code == "GLOBAL"
    
    def test_get_country_scopes(self, db_session, multiple_scopes):
        """Test getting all country scopes"""
        service = RuleScopeService(db_session)
        scopes = service.get_country_scopes()
        
        assert len(scopes) == 2  # US and CA (GB is inactive)
        for scope in scopes:
            assert scope.scope_type == "COUNTRY"
            assert scope.is_active is True
    
    def test_get_scope_by_country(self, db_session, multiple_scopes):
        """Test getting scope for a specific country"""
        service = RuleScopeService(db_session)
        scope = service.get_scope_by_country("US")
        
        assert scope is not None
        assert scope.country_code == "US"
    
    def test_get_scope_with_rule_count(self, db_session, sample_scope, sample_rule):
        """Test getting scope with rule count"""
        service = RuleScopeService(db_session)
        result = service.get_scope_with_rule_count(sample_scope.id)
        
        assert result is not None
        assert result['scope_code'] == "GLOBAL"
        assert result['rule_count'] == 1
    
    # ========================================================================
    # Create Operations Tests
    # ========================================================================
    
    def test_create_global_scope(self, db_session):
        """Test creating a GLOBAL scope"""
        service = RuleScopeService(db_session)
        
        scope_data = RuleScopeCreate(
            scope_code="GLOBAL_TEST",
            scope_name="Global Test Scope",
            scope_type="GLOBAL",
            description="Test global scope",
            is_active=True
        )
        
        scope = service.create_scope(scope_data)
        
        assert scope.id is not None
        assert scope.scope_code == "GLOBAL_TEST"
        assert scope.scope_type == "GLOBAL"
        assert scope.country_code is None
    
    def test_create_country_scope(self, db_session):
        """Test creating a COUNTRY scope"""
        service = RuleScopeService(db_session)
        
        scope_data = RuleScopeCreate(
            scope_code="FR",
            scope_name="France",
            scope_type="COUNTRY",
            country_code="FR",
            description="France-specific rules",
            is_active=True
        )
        
        scope = service.create_scope(scope_data)
        
        assert scope.id is not None
        assert scope.scope_code == "FR"
        assert scope.country_code == "FR"
    
    def test_create_scope_duplicate_code(self, db_session, sample_scope):
        """Test creating scope with duplicate code"""
        service = RuleScopeService(db_session)
        
        scope_data = RuleScopeCreate(
            scope_code="GLOBAL",  # Duplicate
            scope_name="Another Global",
            scope_type="GLOBAL"
        )
        
        with pytest.raises(IntegrityError):
            service.create_scope(scope_data)
    
    def test_create_country_scope_without_country_code(self, db_session):
        """Test creating COUNTRY scope without country code should fail"""
        service = RuleScopeService(db_session)
        
        scope_data = RuleScopeCreate(
            scope_code="TEST",
            scope_name="Test",
            scope_type="COUNTRY"
            # Missing country_code
        )
        
        with pytest.raises(ValueError, match="Country code is required"):
            service.create_scope(scope_data)
    
    def test_create_global_scope_with_country_code(self, db_session):
        """Test creating GLOBAL scope with country code should fail"""
        service = RuleScopeService(db_session)
        
        scope_data = RuleScopeCreate(
            scope_code="TEST",
            scope_name="Test",
            scope_type="GLOBAL",
            country_code="US"  # Should not be set for GLOBAL
        )
        
        with pytest.raises(ValueError, match="Country code should not be set"):
            service.create_scope(scope_data)
    
    # ========================================================================
    # Update Operations Tests
    # ========================================================================
    
    def test_update_scope(self, db_session, sample_scope):
        """Test updating a scope"""
        service = RuleScopeService(db_session)
        
        update_data = RuleScopeUpdate(
            scope_name="Updated Global Scope",
            description="Updated description"
        )
        
        updated = service.update_scope(sample_scope.id, update_data)
        
        assert updated is not None
        assert updated.scope_name == "Updated Global Scope"
        assert updated.description == "Updated description"
    
    def test_activate_scope(self, db_session, sample_scope):
        """Test activating a scope"""
        service = RuleScopeService(db_session)
        
        # First deactivate
        sample_scope.is_active = False
        db_session.commit()
        
        # Then activate
        activated = service.activate_scope(sample_scope.id)
        
        assert activated is not None
        assert activated.is_active is True
    
    def test_deactivate_scope(self, db_session, sample_scope):
        """Test deactivating a scope"""
        service = RuleScopeService(db_session)
        
        deactivated = service.deactivate_scope(sample_scope.id)
        
        assert deactivated is not None
        assert deactivated.is_active is False
    
    # ========================================================================
    # Delete Operations Tests
    # ========================================================================
    
    def test_delete_scope_empty(self, db_session, sample_scope):
        """Test deleting a scope with no rules"""
        service = RuleScopeService(db_session)
        
        result = service.delete_scope(sample_scope.id)
        
        assert result is True
        
        # Verify it's deleted
        scope = service.get_scope(sample_scope.id)
        assert scope is None
    
    def test_delete_scope_with_rules(self, db_session, sample_scope, sample_rule):
        """Test deleting scope with rules should fail"""
        service = RuleScopeService(db_session)
        
        with pytest.raises(IntegrityError):
            service.delete_scope(sample_scope.id)
    
    # ========================================================================
    # Utility Operations Tests
    # ========================================================================
    
    def test_get_scope_rules(self, db_session, sample_scope, multiple_rules):
        """Test getting rules for a scope"""
        service = RuleScopeService(db_session)
        
        rules = service.get_scope_rules(sample_scope.id)
        
        assert len(rules) == 3
    
    def test_get_applicable_scopes_for_country(self, db_session, multiple_scopes):
        """Test getting applicable scopes for a country (GLOBAL + country)"""
        service = RuleScopeService(db_session)
        
        scopes = service.get_applicable_scopes_for_country("US")
        
        assert len(scopes) == 2  # GLOBAL + US
        assert scopes[0].scope_type == "GLOBAL"  # GLOBAL first
        assert scopes[1].country_code == "US"
    
        def test_get_scopes_by_type(self, db_session, multiple_scopes):
            """Test getting scopes by type"""
        pass
        service = RuleScopeService(db_session)
        
        country_scopes = service.get_scopes_by_type("COUNTRY")
        
        assert len(country_scopes) == 2  # US, CA (GB is inactive)
        for scope in country_scopes:
            assert scope.scope_type == "COUNTRY"


