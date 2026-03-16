"""
Unit tests for TaskService — task CRUD, status, assignment, completion,
dependencies, soft-delete, and statistics.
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
    # Import models inside fixture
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
        project_code="TST001",
        project_name="Test Project",
        client_name="Test Client",
        created_by="test_user",
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)
    return project


@pytest.fixture
def sample_task(db_session, sample_project):
    from services.task_service import TaskService
    from src.models.governance_models import TaskType
    svc = TaskService(db_session)
    return svc.create_task(
        project_id=sample_project.id,
        title="Fix data mapping",
        description="Map supplier fields to Oracle Fusion",
        task_type=TaskType.DATA_MAPPING,
        created_by="test_user",
        priority=2,
    )


# ============================================================================
# Tests
# ============================================================================

class TestTaskServiceCreate:
    def test_create_task(self, db_session, sample_project):
        from services.task_service import TaskService
        from src.models.governance_models import TaskType, TaskStatus

        svc = TaskService(db_session)
        task = svc.create_task(
            project_id=sample_project.id,
            title="New validation task",
            description="Validate customer records",
            task_type=TaskType.DATA_VALIDATION,
            created_by="admin",
        )

        assert task.id is not None
        assert task.task_number is not None
        assert task.title == "New validation task"
        assert task.task_type == TaskType.DATA_VALIDATION
        assert task.status == TaskStatus.TODO
        assert task.priority == 3  # default
        assert task.completion_pct == 0
        assert task.created_by == "admin"

    def test_create_task_generates_sequential_numbers(self, db_session, sample_project):
        from services.task_service import TaskService
        from src.models.governance_models import TaskType

        svc = TaskService(db_session)
        t1 = svc.create_task(
            project_id=sample_project.id,
            title="Task 1", description="Desc", task_type=TaskType.OTHER,
            created_by="user",
        )
        t2 = svc.create_task(
            project_id=sample_project.id,
            title="Task 2", description="Desc", task_type=TaskType.OTHER,
            created_by="user",
        )

        num1 = int(t1.task_number.split('-')[1])
        num2 = int(t2.task_number.split('-')[1])
        assert num2 == num1 + 1


class TestTaskServiceFilter:
    def test_list_tasks_with_filters(self, db_session, sample_project):
        from services.task_service import TaskService
        from src.models.governance_models import TaskType, TaskStatus

        svc = TaskService(db_session)
        svc.create_task(
            project_id=sample_project.id,
            title="Mapping task", description="d",
            task_type=TaskType.DATA_MAPPING, created_by="u",
        )
        svc.create_task(
            project_id=sample_project.id,
            title="Validation task", description="d",
            task_type=TaskType.DATA_VALIDATION, created_by="u",
        )

        all_tasks = svc.list_tasks(filters={'project_id': sample_project.id})
        assert len(all_tasks) == 2

        mapping = svc.list_tasks(filters={
            'project_id': sample_project.id,
            'task_type': TaskType.DATA_MAPPING,
        })
        assert len(mapping) == 1
        assert mapping[0].title == "Mapping task"


class TestTaskServiceUpdate:
    def test_update_task_tracks_history(self, db_session, sample_task):
        from services.task_service import TaskService

        svc = TaskService(db_session)
        svc.update_task(
            task_id=sample_task.id,
            updated_by="editor",
            title="Updated title",
        )

        history = svc.list_history(sample_task.id)
        field_names = [h.field_name for h in history]
        assert "title" in field_names


class TestTaskServiceStatus:
    def test_change_status_creates_comment(self, db_session, sample_task):
        from services.task_service import TaskService
        from src.models.governance_models import TaskStatus

        svc = TaskService(db_session)
        svc.change_status(
            task_id=sample_task.id,
            new_status=TaskStatus.IN_PROGRESS,
            changed_by="lead",
            comment="Starting work",
        )

        updated = svc.get_task(sample_task.id)
        assert updated.status == TaskStatus.IN_PROGRESS

        comments = svc.list_comments(sample_task.id)
        assert any("Starting work" in c.comment_text for c in comments)


class TestTaskServiceAssign:
    def test_assign_task(self, db_session, sample_task):
        from services.task_service import TaskService

        svc = TaskService(db_session)
        updated = svc.assign_task(
            task_id=sample_task.id,
            assigned_to="john.doe",
            assigned_by="lead",
        )

        assert updated.assigned_to == "john.doe"
        assert updated.assigned_at is not None


class TestTaskServiceCompletion:
    def test_update_completion_auto_done(self, db_session, sample_task):
        from services.task_service import TaskService
        from src.models.governance_models import TaskStatus

        svc = TaskService(db_session)
        updated = svc.update_completion(
            task_id=sample_task.id,
            completion_pct=100,
            updated_by="dev",
        )

        assert updated.completion_pct == 100
        assert updated.status == TaskStatus.DONE


class TestTaskServiceDependencies:
    def test_add_dependency(self, db_session, sample_project):
        from services.task_service import TaskService
        from src.models.governance_models import TaskType, DependencyType

        svc = TaskService(db_session)
        t1 = svc.create_task(
            project_id=sample_project.id,
            title="Task A", description="d",
            task_type=TaskType.DATA_MAPPING, created_by="u",
        )
        t2 = svc.create_task(
            project_id=sample_project.id,
            title="Task B", description="d",
            task_type=TaskType.DATA_VALIDATION, created_by="u",
        )

        dep = svc.add_dependency(
            task_id=t2.id,
            depends_on_task_id=t1.id,
            dependency_type=DependencyType.FINISH_TO_START,
            created_by="pm",
        )

        assert dep.id is not None
        assert dep.task_id == t2.id
        assert dep.depends_on_task_id == t1.id

    def test_self_dependency_raises(self, db_session, sample_task):
        from services.task_service import TaskService
        from src.models.governance_models import DependencyType

        svc = TaskService(db_session)
        with pytest.raises(ValueError, match="cannot depend on itself"):
            svc.add_dependency(
                task_id=sample_task.id,
                depends_on_task_id=sample_task.id,
                dependency_type=DependencyType.FINISH_TO_START,
                created_by="pm",
            )

    def test_remove_dependency(self, db_session, sample_project):
        from services.task_service import TaskService
        from src.models.governance_models import TaskType, DependencyType

        svc = TaskService(db_session)
        t1 = svc.create_task(
            project_id=sample_project.id,
            title="Task A", description="d",
            task_type=TaskType.OTHER, created_by="u",
        )
        t2 = svc.create_task(
            project_id=sample_project.id,
            title="Task B", description="d",
            task_type=TaskType.OTHER, created_by="u",
        )

        dep = svc.add_dependency(
            task_id=t2.id,
            depends_on_task_id=t1.id,
            dependency_type=DependencyType.FINISH_TO_START,
            created_by="pm",
        )

        assert svc.remove_dependency(dep.id) is True
        assert len(svc.list_dependencies(t2.id)) == 0


class TestTaskServiceDelete:
    def test_delete_task_soft_delete(self, db_session, sample_task):
        from services.task_service import TaskService

        svc = TaskService(db_session)
        assert svc.delete_task(sample_task.id, "admin") is True
        assert svc.get_task(sample_task.id) is None  # filtered out


class TestTaskServiceStatistics:
    def test_get_task_statistics(self, db_session, sample_project):
        from services.task_service import TaskService
        from src.models.governance_models import TaskType

        svc = TaskService(db_session)
        svc.create_task(
            project_id=sample_project.id,
            title="Task 1", description="d",
            task_type=TaskType.DATA_MAPPING, created_by="u",
        )
        svc.create_task(
            project_id=sample_project.id,
            title="Task 2", description="d",
            task_type=TaskType.DATA_VALIDATION, created_by="u",
        )

        stats = svc.get_task_statistics(filters={'project_id': sample_project.id})
        assert stats['total_tasks'] == 2
        assert stats['by_status']['todo'] == 2
        assert stats['open_tasks'] == 2
