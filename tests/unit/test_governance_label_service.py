"""
Unit tests for GovernanceLabelService — label CRUD, item-label assignment,
duplicate prevention, and listing.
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
        project_code="LBL001",
        project_name="Label Project",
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
        issue_number="ISS-L001",
        project_id=sample_project.id,
        title="Label test issue",
        description="Issue for label tests",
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
def sample_task(db_session, sample_project):
    from services.task_service import TaskService
    from src.models.governance_models import TaskType
    svc = TaskService(db_session)
    return svc.create_task(
        project_id=sample_project.id,
        title="Label test task",
        description="Task for label tests",
        task_type=TaskType.OTHER,
        created_by="test_user",
    )


@pytest.fixture
def sample_label(db_session, sample_project):
    from services.governance_label_service import GovernanceLabelService
    svc = GovernanceLabelService(db_session)
    return svc.create_label(
        project_id=sample_project.id,
        name="High Priority",
        created_by="admin",
        color_hex="#EF4444",
    )


# ============================================================================
# Tests
# ============================================================================

class TestLabelCRUD:
    def test_create_label(self, db_session, sample_project):
        from services.governance_label_service import GovernanceLabelService
        from src.models.governance_models import LabelCategory

        svc = GovernanceLabelService(db_session)
        label = svc.create_label(
            project_id=sample_project.id,
            name="Urgent",
            created_by="admin",
            color_hex="#DC2626",
            category=LabelCategory.PRIORITY,
        )

        assert label.id is not None
        assert label.name == "Urgent"
        assert label.color_hex == "#DC2626"
        assert label.category == LabelCategory.PRIORITY

    def test_list_labels_filtered(self, db_session, sample_project):
        from services.governance_label_service import GovernanceLabelService
        from src.models.governance_models import LabelCategory

        svc = GovernanceLabelService(db_session)
        svc.create_label(
            project_id=sample_project.id, name="Bug",
            created_by="u", category=LabelCategory.CUSTOM,
        )
        svc.create_label(
            project_id=sample_project.id, name="P1",
            created_by="u", category=LabelCategory.PRIORITY,
        )

        all_labels = svc.list_labels(sample_project.id)
        assert len(all_labels) == 2

        priority_only = svc.list_labels(sample_project.id, category=LabelCategory.PRIORITY)
        assert len(priority_only) == 1
        assert priority_only[0].name == "P1"

    def test_update_label(self, db_session, sample_label):
        from services.governance_label_service import GovernanceLabelService

        svc = GovernanceLabelService(db_session)
        updated = svc.update_label(sample_label.id, name="Critical Priority")
        assert updated.name == "Critical Priority"

    def test_delete_label(self, db_session, sample_label):
        from services.governance_label_service import GovernanceLabelService

        svc = GovernanceLabelService(db_session)
        assert svc.delete_label(sample_label.id) is True
        assert svc.get_label(sample_label.id) is None


class TestLabelAssignment:
    def test_assign_label_to_issue(self, db_session, sample_label, sample_issue):
        from services.governance_label_service import GovernanceLabelService
        from src.models.governance_models import GovernanceItemType

        svc = GovernanceLabelService(db_session)
        assignment = svc.assign_label(
            item_type=GovernanceItemType.ISSUE,
            item_id=sample_issue.id,
            label_id=sample_label.id,
            assigned_by="admin",
        )

        assert assignment.id is not None
        assert assignment.item_id == sample_issue.id

    def test_assign_label_to_task(self, db_session, sample_label, sample_task):
        from services.governance_label_service import GovernanceLabelService
        from src.models.governance_models import GovernanceItemType

        svc = GovernanceLabelService(db_session)
        assignment = svc.assign_label(
            item_type=GovernanceItemType.TASK,
            item_id=sample_task.id,
            label_id=sample_label.id,
            assigned_by="admin",
        )

        assert assignment.item_id == sample_task.id

    def test_remove_label(self, db_session, sample_label, sample_issue):
        from services.governance_label_service import GovernanceLabelService
        from src.models.governance_models import GovernanceItemType

        svc = GovernanceLabelService(db_session)
        svc.assign_label(
            item_type=GovernanceItemType.ISSUE,
            item_id=sample_issue.id,
            label_id=sample_label.id,
            assigned_by="admin",
        )

        assert svc.remove_label(
            GovernanceItemType.ISSUE, sample_issue.id, sample_label.id
        ) is True

        labels = svc.list_labels_for_item(GovernanceItemType.ISSUE, sample_issue.id)
        assert len(labels) == 0

    def test_list_labels_for_item(self, db_session, sample_project, sample_issue):
        from services.governance_label_service import GovernanceLabelService
        from src.models.governance_models import GovernanceItemType

        svc = GovernanceLabelService(db_session)
        l1 = svc.create_label(project_id=sample_project.id, name="Bug", created_by="u")
        l2 = svc.create_label(project_id=sample_project.id, name="P1", created_by="u")

        svc.assign_label(GovernanceItemType.ISSUE, sample_issue.id, l1.id, "u")
        svc.assign_label(GovernanceItemType.ISSUE, sample_issue.id, l2.id, "u")

        labels = svc.list_labels_for_item(GovernanceItemType.ISSUE, sample_issue.id)
        assert len(labels) == 2
        names = {l.name for l in labels}
        assert names == {"Bug", "P1"}
