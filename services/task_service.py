"""
Task Service - Work item tracking with sub-tasks, dependencies, and completion tracking.
Handles tasks, comments, history, dependencies, and statistics.
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func

from src.models.governance_models import (
    Task, TaskComment, TaskHistory, TaskDependency,
    TaskStatus, TaskType, GovernanceItemType, DependencyType, CommentType
)


class TaskService:
    """Service for task management"""

    def __init__(self, db: Session):
        self.db = db

    # ========================================================================
    # Task CRUD Operations
    # ========================================================================

    def create_task(
        self,
        project_id: UUID,
        title: str,
        description: str,
        task_type: TaskType,
        created_by: str,
        wave_id: Optional[UUID] = None,
        operating_company_id: Optional[UUID] = None,
        erp_system_id: Optional[UUID] = None,
        erp_module_id: Optional[UUID] = None,
        entity_type_id: Optional[UUID] = None,
        sub_entity_type_id: Optional[UUID] = None,
        parent_task_id: Optional[UUID] = None,
        status: TaskStatus = TaskStatus.TODO,
        priority: int = 3,
        assigned_to: Optional[str] = None,
        due_date: Optional[datetime] = None,
        estimated_hours: Optional[int] = None,
        source_type: Optional[GovernanceItemType] = None,
        source_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        attachments: Optional[List[Dict[str, str]]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Task:
        """Create a new task"""

        # Generate task number
        task_number = self._generate_task_number(project_id)

        task = Task(
            task_number=task_number,
            project_id=project_id,
            wave_id=wave_id,
            operating_company_id=operating_company_id,
            erp_system_id=erp_system_id,
            erp_module_id=erp_module_id,
            entity_type_id=entity_type_id,
            sub_entity_type_id=sub_entity_type_id,
            parent_task_id=parent_task_id,
            title=title,
            description=description,
            task_type=task_type,
            status=status,
            priority=priority,
            source_type=source_type,
            source_id=source_id,
            assigned_to=assigned_to,
            assigned_at=datetime.utcnow() if assigned_to else None,
            due_date=due_date,
            estimated_hours=estimated_hours,
            tags=tags or [],
            attachments=attachments or [],
            created_by=created_by,
            updated_by=created_by,
        )

        self.db.add(task)
        self.db.flush()

        # Create initial history entry
        self._create_history_entry(
            task_id=task.id,
            field_name="status",
            new_value=status.value,
            change_type="created",
            change_description=f"Task created by {created_by}",
            changed_by=created_by
        )

        self.db.commit()
        self.db.refresh(task)

        return task

    def get_task(self, task_id: UUID) -> Optional[Task]:
        """Get task by ID"""
        return self.db.query(Task).filter(
            Task.id == task_id,
            Task.is_deleted == False
        ).first()

    def get_task_by_number(self, task_number: str) -> Optional[Task]:
        """Get task by task number"""
        return self.db.query(Task).filter(
            Task.task_number == task_number,
            Task.is_deleted == False
        ).first()

    def list_tasks(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Task]:
        """List tasks with filters"""
        query = self.db.query(Task).filter(Task.is_deleted == False)

        if filters:
            if 'project_id' in filters:
                query = query.filter(Task.project_id == filters['project_id'])
            if 'wave_id' in filters:
                query = query.filter(Task.wave_id == filters['wave_id'])
            if 'parent_task_id' in filters:
                query = query.filter(Task.parent_task_id == filters['parent_task_id'])
            if 'task_type' in filters:
                query = query.filter(Task.task_type == filters['task_type'])
            if 'status' in filters:
                query = query.filter(Task.status == filters['status'])
            if 'priority' in filters:
                query = query.filter(Task.priority == filters['priority'])
            if 'assigned_to' in filters:
                query = query.filter(Task.assigned_to == filters['assigned_to'])
            if 'source_type' in filters:
                query = query.filter(Task.source_type == filters['source_type'])
            if 'source_id' in filters:
                query = query.filter(Task.source_id == filters['source_id'])
            if 'operating_company_id' in filters:
                query = query.filter(Task.operating_company_id == filters['operating_company_id'])
            if 'erp_system_id' in filters:
                query = query.filter(Task.erp_system_id == filters['erp_system_id'])
            if 'erp_module_id' in filters:
                query = query.filter(Task.erp_module_id == filters['erp_module_id'])
            if 'entity_type_id' in filters:
                query = query.filter(Task.entity_type_id == filters['entity_type_id'])
            if 'sub_entity_type_id' in filters:
                query = query.filter(Task.sub_entity_type_id == filters['sub_entity_type_id'])
            if 'tags' in filters:
                query = query.filter(Task.tags.contains(filters['tags']))
            if 'overdue' in filters and filters['overdue']:
                query = query.filter(
                    Task.due_date < datetime.utcnow(),
                    Task.status.notin_([TaskStatus.DONE, TaskStatus.CANCELLED])
                )

        return query.order_by(Task.created_at.desc()).offset(skip).limit(limit).all()

    def count_tasks(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """Count tasks with filters"""
        query = self.db.query(func.count(Task.id)).filter(Task.is_deleted == False)

        if filters:
            if 'project_id' in filters:
                query = query.filter(Task.project_id == filters['project_id'])
            if 'wave_id' in filters:
                query = query.filter(Task.wave_id == filters['wave_id'])
            if 'parent_task_id' in filters:
                query = query.filter(Task.parent_task_id == filters['parent_task_id'])
            if 'task_type' in filters:
                query = query.filter(Task.task_type == filters['task_type'])
            if 'status' in filters:
                query = query.filter(Task.status == filters['status'])
            if 'priority' in filters:
                query = query.filter(Task.priority == filters['priority'])
            if 'assigned_to' in filters:
                query = query.filter(Task.assigned_to == filters['assigned_to'])
            if 'operating_company_id' in filters:
                query = query.filter(Task.operating_company_id == filters['operating_company_id'])
            if 'erp_system_id' in filters:
                query = query.filter(Task.erp_system_id == filters['erp_system_id'])
            if 'entity_type_id' in filters:
                query = query.filter(Task.entity_type_id == filters['entity_type_id'])
            if 'overdue' in filters and filters['overdue']:
                query = query.filter(
                    Task.due_date < datetime.utcnow(),
                    Task.status.notin_([TaskStatus.DONE, TaskStatus.CANCELLED])
                )

        return query.scalar()

    def update_task(
        self,
        task_id: UUID,
        updated_by: str,
        **kwargs
    ) -> Task:
        """Update task and track changes in history"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")

        for field, new_value in kwargs.items():
            if new_value is not None and hasattr(task, field):
                old_value = getattr(task, field)

                if old_value != new_value:
                    self._create_history_entry(
                        task_id=task_id,
                        field_name=field,
                        old_value=str(old_value) if old_value else None,
                        new_value=str(new_value),
                        change_type="updated",
                        change_description=f"{field} changed from '{old_value}' to '{new_value}'",
                        changed_by=updated_by
                    )

                    setattr(task, field, new_value)

        task.updated_at = datetime.utcnow()
        task.updated_by = updated_by

        self.db.commit()
        self.db.refresh(task)

        return task

    def delete_task(self, task_id: UUID, deleted_by: str) -> bool:
        """Soft delete task"""
        task = self.get_task(task_id)
        if not task:
            return False

        task.is_deleted = True
        task.deleted_at = datetime.utcnow()
        task.deleted_by = deleted_by

        self._create_history_entry(
            task_id=task_id,
            field_name="deleted",
            new_value="true",
            change_type="deleted",
            change_description=f"Task deleted by {deleted_by}",
            changed_by=deleted_by
        )

        self.db.commit()
        return True

    # ========================================================================
    # Status Management
    # ========================================================================

    def change_status(
        self,
        task_id: UUID,
        new_status: TaskStatus,
        changed_by: str,
        comment: Optional[str] = None
    ) -> Task:
        """Change task status with optional comment"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")

        old_status = task.status
        task.status = new_status
        task.updated_by = changed_by
        task.updated_at = datetime.utcnow()

        # Auto-set completion on done
        if new_status == TaskStatus.DONE:
            task.completion_pct = 100

        # Create history entry
        self._create_history_entry(
            task_id=task_id,
            field_name="status",
            old_value=old_status.value,
            new_value=new_status.value,
            change_type="status_changed",
            change_description=f"Status changed from {old_status.value} to {new_status.value}",
            changed_by=changed_by
        )

        # Create status change comment if provided
        if comment:
            self.create_comment(
                task_id=task_id,
                comment=comment,
                commented_by=changed_by,
                comment_type=CommentType.STATUS_CHANGE,
                old_status=old_status.value,
                new_status=new_status.value
            )

        self.db.commit()
        self.db.refresh(task)

        return task

    # ========================================================================
    # Assignment
    # ========================================================================

    def assign_task(
        self,
        task_id: UUID,
        assigned_to: str,
        assigned_by: str,
        comment: Optional[str] = None
    ) -> Task:
        """Assign task to user"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")

        old_assignee = task.assigned_to
        task.assigned_to = assigned_to
        task.assigned_at = datetime.utcnow()
        task.updated_by = assigned_by
        task.updated_at = datetime.utcnow()

        self._create_history_entry(
            task_id=task_id,
            field_name="assigned_to",
            old_value=old_assignee,
            new_value=assigned_to,
            change_type="assigned",
            change_description=f"Assigned to {assigned_to}",
            changed_by=assigned_by
        )

        comment_text = comment or f"Task assigned to {assigned_to}"
        self.create_comment(
            task_id=task_id,
            comment=comment_text,
            commented_by=assigned_by,
            comment_type=CommentType.ASSIGNMENT
        )

        self.db.commit()
        self.db.refresh(task)

        return task

    # ========================================================================
    # Completion
    # ========================================================================

    def update_completion(
        self,
        task_id: UUID,
        completion_pct: int,
        updated_by: str
    ) -> Task:
        """Update task completion percentage"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")

        old_pct = task.completion_pct
        task.completion_pct = completion_pct
        task.updated_by = updated_by
        task.updated_at = datetime.utcnow()

        # Auto-set status to done if 100%
        if completion_pct == 100 and task.status != TaskStatus.DONE:
            task.status = TaskStatus.DONE

        self._create_history_entry(
            task_id=task_id,
            field_name="completion_pct",
            old_value=str(old_pct),
            new_value=str(completion_pct),
            change_type="updated",
            change_description=f"Completion updated from {old_pct}% to {completion_pct}%",
            changed_by=updated_by
        )

        self.db.commit()
        self.db.refresh(task)

        return task

    # ========================================================================
    # Dependencies
    # ========================================================================

    def add_dependency(
        self,
        task_id: UUID,
        depends_on_task_id: UUID,
        dependency_type: DependencyType,
        created_by: str,
        notes: Optional[str] = None
    ) -> TaskDependency:
        """Add a dependency between tasks"""
        if task_id == depends_on_task_id:
            raise ValueError("A task cannot depend on itself")

        dep = TaskDependency(
            task_id=task_id,
            depends_on_task_id=depends_on_task_id,
            dependency_type=dependency_type,
            notes=notes,
            created_by=created_by,
        )

        self.db.add(dep)
        self.db.commit()
        self.db.refresh(dep)

        return dep

    def remove_dependency(self, dependency_id: UUID) -> bool:
        """Remove a task dependency"""
        dep = self.db.query(TaskDependency).filter(
            TaskDependency.id == dependency_id
        ).first()

        if not dep:
            return False

        self.db.delete(dep)
        self.db.commit()
        return True

    def list_dependencies(self, task_id: UUID) -> List[TaskDependency]:
        """List dependencies for a task (both directions)"""
        return self.db.query(TaskDependency).filter(
            (TaskDependency.task_id == task_id) |
            (TaskDependency.depends_on_task_id == task_id)
        ).all()

    # ========================================================================
    # Comments
    # ========================================================================

    def create_comment(
        self,
        task_id: UUID,
        comment: str,
        commented_by: str,
        comment_type: CommentType = CommentType.COMMENT,
        parent_comment_id: Optional[UUID] = None,
        mentions: Optional[List[str]] = None,
        attachments: Optional[List[Dict[str, str]]] = None,
        old_status: Optional[str] = None,
        new_status: Optional[str] = None,
    ) -> TaskComment:
        """Create a comment on a task"""
        task_comment = TaskComment(
            task_id=task_id,
            comment_type=comment_type,
            comment_text=comment,
            created_by=commented_by,
            parent_comment_id=parent_comment_id,
            mentions=mentions or [],
            attachments=attachments or [],
            old_status=old_status,
            new_status=new_status,
        )

        self.db.add(task_comment)
        self.db.commit()
        self.db.refresh(task_comment)

        return task_comment

    def update_comment(
        self,
        comment_id: UUID,
        comment: str,
        attachments: Optional[List[Dict[str, str]]] = None
    ) -> TaskComment:
        """Update a comment"""
        task_comment = self.db.query(TaskComment).filter(
            TaskComment.id == comment_id,
            TaskComment.is_deleted == False
        ).first()

        if not task_comment:
            raise ValueError(f"Comment {comment_id} not found")

        task_comment.comment_text = comment
        if attachments is not None:
            task_comment.attachments = attachments
        task_comment.updated_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(task_comment)

        return task_comment

    def delete_comment(self, comment_id: UUID) -> bool:
        """Soft delete a comment"""
        task_comment = self.db.query(TaskComment).filter(
            TaskComment.id == comment_id
        ).first()

        if not task_comment:
            return False

        task_comment.is_deleted = True
        self.db.commit()

        return True

    def list_comments(
        self,
        task_id: UUID,
        skip: int = 0,
        limit: int = 100,
        comment_type: Optional[CommentType] = None
    ) -> List[TaskComment]:
        """List comments for a task"""
        query = self.db.query(TaskComment).filter(
            TaskComment.task_id == task_id,
            TaskComment.is_deleted == False
        )

        if comment_type:
            query = query.filter(TaskComment.comment_type == comment_type)

        return query.order_by(TaskComment.created_at.asc()).offset(skip).limit(limit).all()

    def count_comments(self, task_id: UUID) -> int:
        """Count comments for a task"""
        return self.db.query(func.count(TaskComment.id)).filter(
            TaskComment.task_id == task_id,
            TaskComment.is_deleted == False
        ).scalar()

    # ========================================================================
    # History
    # ========================================================================

    def list_history(
        self,
        task_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[TaskHistory]:
        """List history for a task"""
        return self.db.query(TaskHistory).filter(
            TaskHistory.task_id == task_id
        ).order_by(TaskHistory.changed_at.desc()).offset(skip).limit(limit).all()

    def count_history(self, task_id: UUID) -> int:
        """Count history entries for a task"""
        return self.db.query(func.count(TaskHistory.id)).filter(
            TaskHistory.task_id == task_id
        ).scalar()

    def _create_history_entry(
        self,
        task_id: UUID,
        field_name: str,
        change_type: str,
        changed_by: str,
        old_value: Optional[str] = None,
        new_value: Optional[str] = None,
        old_value_json: Optional[Dict] = None,
        new_value_json: Optional[Dict] = None,
        change_description: Optional[str] = None
    ) -> TaskHistory:
        """Create a history entry"""
        history = TaskHistory(
            task_id=task_id,
            field_name=field_name,
            old_value=old_value,
            new_value=new_value,
            old_value_json=old_value_json,
            new_value_json=new_value_json,
            change_type=change_type,
            change_description=change_description,
            changed_by=changed_by
        )

        self.db.add(history)
        return history

    # ========================================================================
    # Statistics
    # ========================================================================

    def get_task_statistics(
        self,
        filters: Optional[Dict[str, Any]] = None,
        days: int = 30
    ) -> Dict[str, Any]:
        """Get task statistics"""
        base_query = self.db.query(Task).filter(Task.is_deleted == False)

        if filters:
            if 'project_id' in filters:
                base_query = base_query.filter(Task.project_id == filters['project_id'])
            if 'wave_id' in filters:
                base_query = base_query.filter(Task.wave_id == filters['wave_id'])

        total_tasks = base_query.count()

        by_status = {}
        for s in TaskStatus:
            count = base_query.filter(Task.status == s).count()
            by_status[s.value] = count

        by_type = {}
        for t in TaskType:
            count = base_query.filter(Task.task_type == t).count()
            by_type[t.value] = count

        by_priority = {}
        for p in range(1, 6):
            count = base_query.filter(Task.priority == p).count()
            by_priority[str(p)] = count

        open_tasks = base_query.filter(
            Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.IN_REVIEW])
        ).count()

        blocked_tasks = base_query.filter(Task.status == TaskStatus.BLOCKED).count()

        overdue_tasks = base_query.filter(
            Task.due_date < datetime.utcnow(),
            Task.status.notin_([TaskStatus.DONE, TaskStatus.CANCELLED])
        ).count()

        # Average completion time for done tasks
        done_tasks = base_query.filter(
            Task.status == TaskStatus.DONE,
            Task.updated_at.isnot(None)
        ).all()

        avg_completion_days = None
        if done_tasks:
            total_days = sum([
                (t.updated_at - t.created_at).total_seconds() / 86400
                for t in done_tasks
            ])
            avg_completion_days = total_days / len(done_tasks)

        return {
            'total_tasks': total_tasks,
            'by_status': by_status,
            'by_type': by_type,
            'by_priority': by_priority,
            'open_tasks': open_tasks,
            'blocked_tasks': blocked_tasks,
            'overdue_tasks': overdue_tasks,
            'average_completion_days': avg_completion_days,
        }

    # ========================================================================
    # Helpers
    # ========================================================================

    def _generate_task_number(self, project_id: UUID) -> str:
        """Generate next task number for project.

        Finds the highest existing number for the project prefix and increments.
        Uses MAX on the numeric suffix to avoid collisions from stale data.
        """
        from src.models.platform_models import Project
        project = self.db.query(Project).filter(Project.id == project_id).first()
        prefix = "TSK"
        if project and project.project_name:
            prefix = project.project_name[:3].upper()

        # Find the highest existing task number with this prefix across ALL tasks
        # (not just this project) to avoid unique constraint violations
        like_pattern = f"{prefix}-%"
        all_tasks = (
            self.db.query(Task.task_number)
            .filter(Task.task_number.like(like_pattern))
            .all()
        )

        max_num = 0
        for (tn,) in all_tasks:
            if tn and "-" in tn:
                try:
                    num = int(tn.split("-", 1)[1])
                    if num > max_num:
                        max_num = num
                except (ValueError, IndexError):
                    pass

        return f"{prefix}-{max_num + 1:04d}"
