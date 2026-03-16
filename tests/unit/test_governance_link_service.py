"""
Unit tests for GovernanceLinkService — cross-linking, self-link prevention,
bidirectional queries, and link deletion.
"""
import pytest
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
        project_code="LNK001",
        project_name="Link Project",
        client_name="Test Client",
        created_by="test_user",
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)
    return project


@pytest.fixture
def sample_issue(db_session, sample_project):
    from src.models.governance_models import Issue, IssueType, IssueSeverity, IssueStatus, IssueSource
    issue = Issue(
        issue_number="ISS-0001",
        project_id=sample_project.id,
        title="Test issue",
        description="An issue for link tests",
        issue_type=IssueType.DATA_QUALITY,
        severity=IssueSeverity.MEDIUM,
        status=IssueStatus.OPEN,
        source=IssueSource.MANUAL,
        raised_by="test_user",
        priority=3,
        created_by="test_user",
        updated_by="test_user",
    )
    db_session.add(issue)
    db_session.commit()
    db_session.refresh(issue)
    return issue


@pytest.fixture
def sample_decision(db_session, sample_project):
    from src.models.governance_models import Decision, DecisionType, DecisionImpact, DecisionStatus
    decision = Decision(
        decision_number="DEC-0001",
        project_id=sample_project.id,
        title="Test decision",
        description="A decision for link tests",
        decision_type=DecisionType.DATA_MAPPING,
        impact=DecisionImpact.MEDIUM,
        status=DecisionStatus.DRAFT,
        proposed_by="test_user",
        created_by="test_user",
        updated_by="test_user",
    )
    db_session.add(decision)
    db_session.commit()
    db_session.refresh(decision)
    return decision


@pytest.fixture
def sample_task(db_session, sample_project):
    from services.task_service import TaskService
    from src.models.governance_models import TaskType
    svc = TaskService(db_session)
    return svc.create_task(
        project_id=sample_project.id,
        title="Test task",
        description="A task for link tests",
        task_type=TaskType.DATA_MAPPING,
        created_by="test_user",
    )


# ============================================================================
# Tests
# ============================================================================

class TestGovernanceLinkCreate:
    def test_create_link(self, db_session, sample_issue, sample_decision):
        from services.governance_link_service import GovernanceLinkService
        from src.models.governance_models import GovernanceItemType, LinkType

        svc = GovernanceLinkService(db_session)
        link = svc.create_link(
            source_type=GovernanceItemType.ISSUE,
            source_id=sample_issue.id,
            target_type=GovernanceItemType.DECISION,
            target_id=sample_decision.id,
            link_type=LinkType.RELATED,
            created_by="test_user",
        )

        assert link.id is not None
        assert link.source_id == sample_issue.id
        assert link.target_id == sample_decision.id
        assert link.link_type == LinkType.RELATED

    def test_prevent_self_link(self, db_session, sample_issue):
        from services.governance_link_service import GovernanceLinkService
        from src.models.governance_models import GovernanceItemType, LinkType

        svc = GovernanceLinkService(db_session)
        with pytest.raises(ValueError, match="Cannot link an item to itself"):
            svc.create_link(
                source_type=GovernanceItemType.ISSUE,
                source_id=sample_issue.id,
                target_type=GovernanceItemType.ISSUE,
                target_id=sample_issue.id,
                link_type=LinkType.RELATED,
                created_by="test_user",
            )

    def test_invalid_source_raises(self, db_session, sample_decision):
        from services.governance_link_service import GovernanceLinkService
        from src.models.governance_models import GovernanceItemType, LinkType

        svc = GovernanceLinkService(db_session)
        with pytest.raises(ValueError, match="not found"):
            svc.create_link(
                source_type=GovernanceItemType.ISSUE,
                source_id=uuid4(),  # non-existent
                target_type=GovernanceItemType.DECISION,
                target_id=sample_decision.id,
                link_type=LinkType.RELATED,
                created_by="test_user",
            )


class TestGovernanceLinkQuery:
    def test_list_links_bidirectional(
        self, db_session, sample_issue, sample_decision, sample_task
    ):
        from services.governance_link_service import GovernanceLinkService
        from src.models.governance_models import GovernanceItemType, LinkType

        svc = GovernanceLinkService(db_session)

        # issue → decision (related)
        svc.create_link(
            source_type=GovernanceItemType.ISSUE,
            source_id=sample_issue.id,
            target_type=GovernanceItemType.DECISION,
            target_id=sample_decision.id,
            link_type=LinkType.RELATED,
            created_by="u",
        )

        # task → issue (implements)
        svc.create_link(
            source_type=GovernanceItemType.TASK,
            source_id=sample_task.id,
            target_type=GovernanceItemType.ISSUE,
            target_id=sample_issue.id,
            link_type=LinkType.IMPLEMENTS,
            created_by="u",
        )

        # Issue is source in 1 link, target in 1 link → 2 total
        links = svc.list_links_for_item(GovernanceItemType.ISSUE, sample_issue.id)
        assert len(links) == 2


class TestGovernanceLinkDelete:
    def test_delete_link(self, db_session, sample_issue, sample_decision):
        from services.governance_link_service import GovernanceLinkService
        from src.models.governance_models import GovernanceItemType, LinkType

        svc = GovernanceLinkService(db_session)
        link = svc.create_link(
            source_type=GovernanceItemType.ISSUE,
            source_id=sample_issue.id,
            target_type=GovernanceItemType.DECISION,
            target_id=sample_decision.id,
            link_type=LinkType.RELATED,
            created_by="u",
        )

        assert svc.delete_link(link.id) is True
        assert svc.get_link(link.id) is None

    def test_delete_nonexistent_returns_false(self, db_session):
        from services.governance_link_service import GovernanceLinkService

        svc = GovernanceLinkService(db_session)
        assert svc.delete_link(uuid4()) is False
