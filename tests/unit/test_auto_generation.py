"""
Unit tests for GovernanceAutoGenerator — auto-task from decision, critical issue,
and failure isolation.
"""
import pytest
import logging
from uuid import uuid4
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.models.base import Base


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture(scope="function")
def test_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    from src.models.platform_models import Project, Wave
    from src.models.governance_models import (
        Task, TaskComment, TaskHistory, TaskDependency,
        Issue, Decision, GovernanceItemLink,
        GovernanceLabel, GovernanceItemLabel,
        SLAConfiguration, GovernanceSavedFilter,
    )
    from src.models.organization_models import EntityType
    from src.models.rule_model import Rule
    from src.models.rule_category_model import RuleCategory
    from src.models.rule_scope_model import RuleScope
    from src.models.rules_engine_models import (
        RuleDependency, ProjectRule, RuleExecution,
        RuleExecutionDetail, RuleTemplate,
    )

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    yield TestingSessionLocal
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="function")
def db_session(test_db):
    session = test_db()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@pytest.fixture
def sample_project(db_session):
    from src.models.platform_models import Project
    project = Project(
        project_code="AGN001",
        project_name="AutoGen Project",
        client_name="Test Client",
        created_by="test_user",
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)
    return project


@pytest.fixture
def implemented_decision(db_session, sample_project):
    from src.models.governance_models import (
        Decision, DecisionType, DecisionImpact, DecisionStatus,
    )
    decision = Decision(
        decision_number="DEC-AG-001",
        project_id=sample_project.id,
        title="Map supplier name to VENDOR_NAME",
        description="Map legacy supplier_name → Oracle VENDOR_NAME",
        decision_type=DecisionType.DATA_MAPPING,
        impact=DecisionImpact.HIGH,
        status=DecisionStatus.IMPLEMENTED,
        rationale="Standard field mapping per Oracle spec",
        proposed_by="analyst",
        created_by="analyst",
        updated_by="analyst",
    )
    db_session.add(decision)
    db_session.commit()
    db_session.refresh(decision)
    return decision


@pytest.fixture
def critical_issue(db_session, sample_project):
    from src.models.governance_models import (
        Issue, IssueType, IssueSeverity, IssueStatus, IssueSource,
    )
    issue = Issue(
        issue_number="ISS-AG-001",
        project_id=sample_project.id,
        title="500+ null values in VENDOR_ID column",
        description="Critical data quality failure",
        issue_type=IssueType.DATA_QUALITY,
        severity=IssueSeverity.CRITICAL,
        status=IssueStatus.OPEN,
        source=IssueSource.AUTO_VALIDATION,
        is_auto_generated=True,
        raised_by="system",
        assigned_to="data_lead",
        priority=1,
        created_by="system",
        updated_by="system",
    )
    db_session.add(issue)
    db_session.commit()
    db_session.refresh(issue)
    return issue


# ============================================================================
# Tests
# ============================================================================

class TestAutoTaskFromDecision:
    def test_auto_task_from_implemented_decision(
        self, db_session, implemented_decision
    ):
        from services.governance_auto_generation import GovernanceAutoGenerator
        from src.models.governance_models import TaskType, GovernanceItemLink

        gen = GovernanceAutoGenerator(db_session)
        task = gen.auto_task_from_decision(
            decision_id=implemented_decision.id,
            created_by="system",
        )

        assert task is not None
        assert task.title.startswith("Implement:")
        assert task.task_type == TaskType.DATA_MAPPING
        assert task.priority == 2
        assert task.project_id == implemented_decision.project_id

        # Verify derived_from link was created
        links = db_session.query(GovernanceItemLink).filter(
            GovernanceItemLink.source_id == task.id
        ).all()
        assert len(links) == 1
        assert links[0].target_id == implemented_decision.id

    def test_nonexistent_decision_returns_none(self, db_session):
        from services.governance_auto_generation import GovernanceAutoGenerator

        gen = GovernanceAutoGenerator(db_session)
        result = gen.auto_task_from_decision(
            decision_id=uuid4(),
            created_by="system",
        )
        assert result is None


class TestAutoTaskFromCriticalIssue:
    def test_auto_task_from_critical_issue(self, db_session, critical_issue):
        from services.governance_auto_generation import GovernanceAutoGenerator
        from src.models.governance_models import TaskType, GovernanceItemLink

        gen = GovernanceAutoGenerator(db_session)
        task = gen.auto_task_from_critical_issue(
            issue_id=critical_issue.id,
            created_by="system",
        )

        assert task is not None
        assert task.title.startswith("Resolve:")
        assert task.priority == 1  # P1 for critical
        assert task.assigned_to == "data_lead"  # Inherited from issue

        # Verify implements link
        links = db_session.query(GovernanceItemLink).filter(
            GovernanceItemLink.source_id == task.id
        ).all()
        assert len(links) == 1
        assert links[0].link_type.value == "implements"


class TestAutoGenerationFailureIsolation:
    def test_auto_generation_failure_doesnt_break_parent(self, db_session, caplog):
        """Auto-gen with a bad ID should return None, not raise."""
        from services.governance_auto_generation import GovernanceAutoGenerator

        gen = GovernanceAutoGenerator(db_session)

        # Non-existent decision → should log warning, return None
        result = gen.auto_task_from_decision(
            decision_id=uuid4(),
            created_by="system",
        )
        assert result is None  # No exception raised

        # Non-existent issue → same behavior
        result2 = gen.auto_task_from_critical_issue(
            issue_id=uuid4(),
            created_by="system",
        )
        assert result2 is None
