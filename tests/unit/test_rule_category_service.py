"""
Tests for RuleCategoryService
"""
import pytest
from uuid import uuid4
from sqlalchemy.exc import IntegrityError

from services.rule_category_service import RuleCategoryService
from schemas.rules_engine_schemas import RuleCategoryCreate, RuleCategoryUpdate


class TestRuleCategoryService:
    """Test suite for RuleCategoryService"""
    
    # ========================================================================
    # Read Operations Tests
    # ========================================================================
    
    def test_list_categories_empty(self, db_session):
        """Test listing categories when database is empty"""
        service = RuleCategoryService(db_session)
        categories = service.list_categories()
        
        assert len(categories) == 0
    
    def test_list_categories(self, db_session, multiple_categories):
        """Test listing all categories"""
        service = RuleCategoryService(db_session)
        categories = service.list_categories()
        
        assert len(categories) == 3
        assert categories[0].category_code == "ADDR"
        assert categories[1].category_code == "CUST"
    
    def test_list_categories_with_filter_active(self, db_session, multiple_categories):
        """Test listing only active categories"""
        service = RuleCategoryService(db_session)
        categories = service.list_categories(is_active=True)
        
        assert len(categories) == 2
        for cat in categories:
            assert cat.is_active is True
    
    def test_list_categories_with_filter_module(self, db_session, multiple_categories):
        """Test listing categories by module"""
        service = RuleCategoryService(db_session)
        categories = service.list_categories(module="AddrAI")
        
        assert len(categories) == 1
        assert categories[0].category_code == "ADDR"
    
    def test_list_categories_pagination(self, db_session, multiple_categories):
        """Test category pagination"""
        service = RuleCategoryService(db_session)
        categories = service.list_categories(skip=1, limit=1)
        
        assert len(categories) == 1
        assert categories[0].category_code == "CUST"
    
    def test_get_category(self, db_session, sample_category):
        """Test getting a category by ID"""
        service = RuleCategoryService(db_session)
        category = service.get_category(sample_category.id)
        
        assert category is not None
        assert category.category_code == "ADDR"
        assert category.category_name == "Address Normalization"
    
    def test_get_category_not_found(self, db_session):
        """Test getting non-existent category"""
        service = RuleCategoryService(db_session)
        category = service.get_category(uuid4())
        
        assert category is None
    
    def test_get_category_by_code(self, db_session, sample_category):
        """Test getting category by code"""
        service = RuleCategoryService(db_session)
        category = service.get_category_by_code("ADDR")
        
        assert category is not None
        assert category.id == sample_category.id
    
    def test_get_categories_by_module(self, db_session, multiple_categories):
        """Test getting categories for a module"""
        service = RuleCategoryService(db_session)
        categories = service.get_categories_by_module("AddrAI")
        
        assert len(categories) == 1
        assert categories[0].category_code == "ADDR"
    
    def test_get_category_with_rule_count(self, db_session, sample_category, sample_rule):
        """Test getting category with rule count"""
        service = RuleCategoryService(db_session)
        result = service.get_category_with_rule_count(sample_category.id)
        
        assert result is not None
        assert result['category_code'] == "ADDR"
        assert result['rule_count'] == 1
    
    # ========================================================================
    # Create Operations Tests
    # ========================================================================
    
    def test_create_category(self, db_session):
        """Test creating a new category"""
        service = RuleCategoryService(db_session)
        
        category_data = RuleCategoryCreate(
            category_code="TEST",
            category_name="Test Category",
            module="TestAI",
            description="Test description",
            display_order=99,
            is_active=True
        )
        
        category = service.create_category(category_data, created_by="test_user")
        
        assert category.id is not None
        assert category.category_code == "TEST"
        assert category.category_name == "Test Category"
        assert category.created_by == "test_user"
    
    def test_create_category_duplicate_code(self, db_session, sample_category):
        """Test creating category with duplicate code"""
        service = RuleCategoryService(db_session)
        
        category_data = RuleCategoryCreate(
            category_code="ADDR",  # Duplicate
            category_name="Another Address Category",
            module="AddrAI"
        )
        
        with pytest.raises(IntegrityError):
            service.create_category(category_data)
    
    # ========================================================================
    # Update Operations Tests
    # ========================================================================
    
    def test_update_category(self, db_session, sample_category):
        """Test updating a category"""
        service = RuleCategoryService(db_session)
        
        update_data = RuleCategoryUpdate(
            category_name="Updated Name",
            description="Updated description"
        )
        
        updated = service.update_category(
            sample_category.id,
            update_data,
            updated_by="test_user"
        )
        
        assert updated is not None
        assert updated.category_name == "Updated Name"
        assert updated.description == "Updated description"
        assert updated.updated_by == "test_user"
    
    def test_update_category_not_found(self, db_session):
        """Test updating non-existent category"""
        service = RuleCategoryService(db_session)
        
        update_data = RuleCategoryUpdate(category_name="New Name")
        updated = service.update_category(uuid4(), update_data)
        
        assert updated is None
    
    def test_activate_category(self, db_session, sample_category):
        """Test activating a category"""
        service = RuleCategoryService(db_session)
        
        # First deactivate
        sample_category.is_active = False
        db_session.commit()
        
        # Then activate
        activated = service.activate_category(sample_category.id, updated_by="test_user")
        
        assert activated is not None
        assert activated.is_active is True
    
    def test_deactivate_category(self, db_session, sample_category):
        """Test deactivating a category"""
        service = RuleCategoryService(db_session)
        
        deactivated = service.deactivate_category(sample_category.id, updated_by="test_user")
        
        assert deactivated is not None
        assert deactivated.is_active is False
    
    # ========================================================================
    # Delete Operations Tests
    # ========================================================================
    
    def test_delete_category_empty(self, db_session, sample_category):
        """Test deleting a category with no rules"""
        service = RuleCategoryService(db_session)
        
        result = service.delete_category(sample_category.id)
        
        assert result is True
        
        # Verify it's deleted
        category = service.get_category(sample_category.id)
        assert category is None
    
    def test_delete_category_with_rules(self, db_session, sample_category, sample_rule):
        """Test deleting category with rules should fail"""
        service = RuleCategoryService(db_session)
        
        with pytest.raises(IntegrityError):
            service.delete_category(sample_category.id)
    
    def test_delete_category_not_found(self, db_session):
        """Test deleting non-existent category"""
        service = RuleCategoryService(db_session)
        
        result = service.delete_category(uuid4())
        
        assert result is False
    
    # ========================================================================
    # Utility Operations Tests
    # ========================================================================
    
    def test_get_category_rules(self, db_session, sample_category, multiple_rules):
        """Test getting rules for a category"""
        service = RuleCategoryService(db_session)
        
        rules = service.get_category_rules(sample_category.id)
        
        assert len(rules) == 3
        assert rules[0].priority <= rules[1].priority  # Ordered by priority
    
    def test_get_category_rules_with_status_filter(self, db_session, sample_category, multiple_rules):
        """Test getting active rules for a category"""
        service = RuleCategoryService(db_session)
        
        rules = service.get_category_rules(sample_category.id, status="ACTIVE")
        
        assert len(rules) == 2
        for rule in rules:
            assert rule.status == "ACTIVE"
    
    def test_reorder_categories(self, db_session, multiple_categories):
        """Test reordering categories"""
        service = RuleCategoryService(db_session)
        
        # Reorder: CUST=1, ADDR=2, SUPP=3
        orders = {
            multiple_categories[1].id: 1,  # CUST
            multiple_categories[0].id: 2,  # ADDR
            multiple_categories[2].id: 3   # SUPP
        }
        
        updated = service.reorder_categories(orders, updated_by="test_user")
        
        assert len(updated) == 3
        
        # Verify new order
        categories = service.list_categories()
        assert categories[0].category_code == "CUST"
        assert categories[1].category_code == "ADDR"
    
    

