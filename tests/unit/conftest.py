"""
Test Fixtures and Configuration
Shared fixtures for Rules Engine service tests
"""
import pytest
from uuid import uuid4
from datetime import date, datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session, clear_mappers
from sqlalchemy.pool import StaticPool

# ONLY import Base at module level
from src.models.base import Base


# ============================================================================
# Database Fixtures
# ============================================================================

@pytest.fixture(scope="function")
def test_db():
    """
    Create an in-memory SQLite database for testing
    """
    # Create in-memory database with unique identifier to ensure isolation
    import time
    db_id = str(time.time()).replace('.', '')
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    # Import ALL models INSIDE the fixture
    from src.models.rule_category_model import RuleCategory
    from src.models.rule_scope_model import RuleScope
    from src.models.rule_model import Rule
    from src.models.rules_engine_models import (
        RuleDependency,
        ProjectRule,
        RuleExecution,
        RuleExecutionDetail,
        RuleTemplate
    )
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Create session factory
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    yield TestingSessionLocal
    
    # Cleanup
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="function")
def db_session(test_db):
    """
    Create a new database session for a test
    """
    session = test_db()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


# ============================================================================
# Category Fixtures
# ============================================================================

@pytest.fixture
def sample_category(db_session):
    """Create a sample rule category"""
    # Import here so it's available in this fixture
    from src.models.rule_category_model import RuleCategory
    
    category = RuleCategory(
        category_code="ADDR",
        category_name="Address Normalization",
        module="AddrAI",
        description="Rules for normalizing addresses",
        display_order=1,
        is_active=True,
        created_by="test_user"
    )
    db_session.add(category)
    db_session.commit()
    db_session.refresh(category)
    return category


@pytest.fixture
def multiple_categories(db_session):
    """Create multiple categories"""
    from src.models.rule_category_model import RuleCategory
    
    categories = [
        RuleCategory(
            category_code="ADDR",
            category_name="Address Normalization",
            module="AddrAI",
            display_order=1,
            is_active=True
        ),
        RuleCategory(
            category_code="CUST",
            category_name="Customer Master",
            module="CustomerAI",
            display_order=2,
            is_active=True
        ),
        RuleCategory(
            category_code="SUPP",
            category_name="Supplier Master",
            module="VendorAI",
            display_order=3,
            is_active=False
        )
    ]
    
    for cat in categories:
        db_session.add(cat)
    
    db_session.commit()
    
    for cat in categories:
        db_session.refresh(cat)
    
    return categories


# ============================================================================
# Scope Fixtures
# ============================================================================

@pytest.fixture
def sample_scope(db_session):
    """Create a sample rule scope"""
    from src.models.rule_scope_model import RuleScope
    
    scope = RuleScope(
        scope_code="GLOBAL",
        scope_name="Global (All Countries)",
        scope_type="GLOBAL",
        description="Rules that apply universally",
        is_active=True
    )
    db_session.add(scope)
    db_session.commit()
    db_session.refresh(scope)
    return scope


@pytest.fixture
def multiple_scopes(db_session):
    """Create multiple scopes"""
    from src.models.rule_scope_model import RuleScope
    
    scopes = [
        RuleScope(
            scope_code="GLOBAL",
            scope_name="Global (All Countries)",
            scope_type="GLOBAL",
            is_active=True
        ),
        RuleScope(
            scope_code="US",
            scope_name="United States",
            scope_type="COUNTRY",
            country_code="US",
            is_active=True
        ),
        RuleScope(
            scope_code="CA",
            scope_name="Canada",
            scope_type="COUNTRY",
            country_code="CA",
            is_active=True
        ),
        RuleScope(
            scope_code="GB",
            scope_name="United Kingdom",
            scope_type="COUNTRY",
            country_code="GB",
            is_active=False
        )
    ]
    
    for scope in scopes:
        db_session.add(scope)
    
    db_session.commit()
    
    for scope in scopes:
        db_session.refresh(scope)
    
    return scopes


# ============================================================================
# Rule Fixtures
# ============================================================================

@pytest.fixture
def sample_rule(db_session, sample_category, sample_scope):
    """Create a sample rule"""
    from src.models.rule_model import Rule
    
    rule = Rule(
        rule_code="ADDR-G-001",
        rule_name="Remove extra spaces",
        category_id=sample_category.id,
        scope_id=sample_scope.id,
        description="Remove extra spaces from address fields",
        example_before="  123  Main   St   ",
        example_after="123 Main St",
        reason="Extra spaces cause matching issues",
        rule_type="REGEX",
        rule_definition={
            "pattern": "\\s+",
            "replacement": " ",
            "trim": True,
            "fields": ["line1", "line2", "city"]
        },
        priority=10,
        execution_order=1,
        is_blocking=False,
        status="ACTIVE",
        version="1.0",
        applicable_erp_systems=["ORACLE_FUSION", "SAP_S4HANA"],
        applicable_entity_types=["SUPPLIER", "CUSTOMER"],
        tags=["address", "cleaning"],
        created_by="test_user"
    )
    db_session.add(rule)
    db_session.commit()
    db_session.refresh(rule)
    return rule


@pytest.fixture
def multiple_rules(db_session, sample_category, sample_scope):
    """Create multiple rules"""
    from src.models.rule_model import Rule
    
    rules = [
        Rule(
            rule_code="ADDR-G-001",
            rule_name="Remove extra spaces",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Remove extra spaces",
            rule_type="REGEX",
            rule_definition={"pattern": "\\s+", "replacement": " "},
            priority=10,
            status="ACTIVE"
        ),
        Rule(
            rule_code="ADDR-G-002",
            rule_name="Remove emojis",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Remove emojis and non-printable chars",
            rule_type="REGEX",
            rule_definition={"pattern": "[^\\x00-\\x7F]+", "replacement": ""},
            priority=15,
            status="ACTIVE"
        ),
        Rule(
            rule_code="ADDR-G-003",
            rule_name="Validate required fields",
            category_id=sample_category.id,
            scope_id=sample_scope.id,
            description="Ensure required fields are present",
            rule_type="VALIDATION",
            rule_definition={"required_fields": ["city", "state", "postal_code"]},
            priority=20,
            status="DRAFT"
        )
    ]
    
    for rule in rules:
        db_session.add(rule)
    
    db_session.commit()
    
    for rule in rules:
        db_session.refresh(rule)
    
    return rules


# ============================================================================
# Project Fixtures
# ============================================================================

@pytest.fixture
def sample_project_id():
    """Generate a sample project ID"""
    return uuid4()


@pytest.fixture
def sample_project_rule(db_session, sample_rule, sample_project_id):
    """Create a sample project rule"""
    from src.models.rules_engine_models import ProjectRule
    
    project_rule = ProjectRule(
        project_id=sample_project_id,
        rule_id=sample_rule.id,
        is_enabled=True,
        override_priority=5,
        override_config={"custom_field": "value"},
        created_by="test_user"
    )
    db_session.add(project_rule)
    db_session.commit()
    db_session.refresh(project_rule)
    return project_rule


# ============================================================================
# Execution Fixtures
# ============================================================================

@pytest.fixture
def sample_execution(db_session, sample_rule):
    """Create a sample rule execution"""
    from src.models.rules_engine_models import RuleExecution
    
    execution = RuleExecution(
        rule_id=sample_rule.id,
        execution_timestamp=datetime.now(),
        execution_duration_ms=150,
        records_processed=100,
        records_passed=98,
        records_failed=2,
        records_modified=50,
        execution_status="SUCCESS",
        executed_by="test_user",
        execution_mode="BATCH"
    )
    db_session.add(execution)
    db_session.commit()
    db_session.refresh(execution)
    return execution


# ============================================================================
# Utility Fixtures
# ============================================================================

@pytest.fixture
def sample_data():
    """Sample data for rule execution"""
    return {
        "line1": "  123  Main   St   ",
        "line2": "Suite 100",
        "city": "Seattle",
        "state": "WA",
        "postal_code": "98101"
    }


@pytest.fixture
def invalid_data():
    """Invalid data for validation tests"""
    return {
        "line1": "123 Main St",
        # Missing required fields: city, state, postal_code
    }



