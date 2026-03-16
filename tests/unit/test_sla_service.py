"""
Unit tests for SLAService — config CRUD, aging report, breach detection.
"""
import pytest
from uuid import uuid4
from datetime import datetime, timedelta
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
        project_code="SLA001",
        project_name="SLA Project",
        client_name="Test Client",
        created_by="test_user",
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)
    return project


# ============================================================================
# Tests
# ============================================================================

class TestSLAConfigCRUD:
    def test_create_sla_config(self, db_session, sample_project):
        from services.sla_service import SLAService
        from src.models.governance_models import GovernanceItemType

        svc = SLAService(db_session)
        config = svc.create_config(
            project_id=sample_project.id,
            item_type=GovernanceItemType.ISSUE,
            created_by="admin",
            severity="critical",
            response_time_hours=4,
            resolution_time_hours=24,
        )

        assert config.id is not None
        assert config.item_type == GovernanceItemType.ISSUE
        assert config.severity == "critical"
        assert config.response_time_hours == 4
        assert config.resolution_time_hours == 24

    def test_list_configs(self, db_session, sample_project):
        from services.sla_service import SLAService
        from src.models.governance_models import GovernanceItemType

        svc = SLAService(db_session)
        svc.create_config(
            project_id=sample_project.id,
            item_type=GovernanceItemType.ISSUE,
            created_by="admin",
        )
        svc.create_config(
            project_id=sample_project.id,
            item_type=GovernanceItemType.TASK,
            created_by="admin",
        )

        all_configs = svc.list_configs(sample_project.id)
        assert len(all_configs) == 2

        issue_only = svc.list_configs(sample_project.id, item_type=GovernanceItemType.ISSUE)
        assert len(issue_only) == 1

    def test_delete_config(self, db_session, sample_project):
        from services.sla_service import SLAService
        from src.models.governance_models import GovernanceItemType

        svc = SLAService(db_session)
        config = svc.create_config(
            project_id=sample_project.id,
            item_type=GovernanceItemType.ISSUE,
            created_by="admin",
        )

        assert svc.delete_config(config.id) is True
        assert svc.get_config(config.id) is None


class TestSLAAgingReport:
    def test_aging_report_healthy(self, db_session, sample_project):
        """Item created recently — no breach expected."""
        from services.sla_service import SLAService
        from src.models.governance_models import (
            GovernanceItemType, Issue,
            IssueType, IssueSeverity, IssueStatus, IssueSource,
        )

        svc = SLAService(db_session)

        # Create a generous SLA
        svc.create_config(
            project_id=sample_project.id,
            item_type=GovernanceItemType.ISSUE,
            created_by="admin",
            response_time_hours=100,
            resolution_time_hours=200,
        )

        # Create an open issue — just created, so age ≈ 0
        issue = Issue(
            issue_number="ISS-SLA-001",
            project_id=sample_project.id,
            title="Healthy issue",
            description="This issue is fresh",
            issue_type=IssueType.DATA_QUALITY,
            severity=IssueSeverity.MEDIUM,
            status=IssueStatus.OPEN,
            source=IssueSource.MANUAL,
            raised_by="tester",
            priority=3,
            created_by="tester",
            updated_by="tester",
        )
        db_session.add(issue)
        db_session.commit()

        report = svc.get_aging_report(sample_project.id)
        assert report['total'] >= 1
        assert report['total_breached'] == 0

    def test_aging_report_breached(self, db_session, sample_project):
        """Item created long ago — should breach SLA."""
        from services.sla_service import SLAService
        from src.models.governance_models import (
            GovernanceItemType, Issue,
            IssueType, IssueSeverity, IssueStatus, IssueSource,
        )

        svc = SLAService(db_session)

        # Create a strict SLA (1 hour response, 2 hour resolution)
        svc.create_config(
            project_id=sample_project.id,
            item_type=GovernanceItemType.ISSUE,
            created_by="admin",
            response_time_hours=1,
            resolution_time_hours=2,
        )

        # Create an issue that was created 48 hours ago
        old_issue = Issue(
            issue_number="ISS-SLA-002",
            project_id=sample_project.id,
            title="Old breached issue",
            description="This issue is stale",
            issue_type=IssueType.DATA_QUALITY,
            severity=IssueSeverity.HIGH,
            status=IssueStatus.OPEN,
            source=IssueSource.MANUAL,
            raised_by="tester",
            priority=2,
            created_by="tester",
            updated_by="tester",
        )
        old_issue.created_at = datetime.utcnow() - timedelta(hours=48)
        db_session.add(old_issue)
        db_session.commit()

        report = svc.get_aging_report(sample_project.id, item_type=GovernanceItemType.ISSUE)
        assert report['total'] >= 1
        assert report['total_breached'] >= 1

        breached_items = [
            i for i in report['items']
            if i['response_breached'] or i['resolution_breached']
        ]
        assert len(breached_items) >= 1

    def test_aging_report_at_risk(self, db_session, sample_project):
        """Item age between response and resolution thresholds."""
        from services.sla_service import SLAService
        from src.models.governance_models import (
            GovernanceItemType, Task, TaskType, TaskStatus,
        )

        svc = SLAService(db_session)

        # SLA: 4h response, 48h resolution
        svc.create_config(
            project_id=sample_project.id,
            item_type=GovernanceItemType.TASK,
            created_by="admin",
            response_time_hours=4,
            resolution_time_hours=48,
        )

        # Task created 6 hours ago → response breached, resolution NOT breached
        task = Task(
            task_number="TSK-SLA-001",
            project_id=sample_project.id,
            title="At-risk task",
            description="Between thresholds",
            task_type=TaskType.DATA_MAPPING,
            status=TaskStatus.IN_PROGRESS,
            priority=3,
            created_by="tester",
            updated_by="tester",
        )
        task.created_at = datetime.utcnow() - timedelta(hours=6)
        db_session.add(task)
        db_session.commit()

        report = svc.get_aging_report(sample_project.id, item_type=GovernanceItemType.TASK)
        assert report['total'] >= 1

        task_items = [i for i in report['items'] if i['item_number'] == "TSK-SLA-001"]
        assert len(task_items) == 1
        assert task_items[0]['response_breached'] is True
        assert task_items[0]['resolution_breached'] is False
