"""
Task Management API Endpoints - Governance Tracker
Includes sub-tasks, dependencies, comments, history, bulk operations, statistics, and CSV export.
"""
import csv
import io
from datetime import datetime
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from api.dependencies import get_db
from services.task_service import TaskService
from services.project_service import ProjectService as ProjectServiceClass
from schemas import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskListResponse,
    TaskStatistics,
    TaskStatus,
    TaskType,
    GovernanceItemType,
    TaskDependencyCreate,
    TaskDependencyResponse,
    TaskBulkStatusUpdate,
    TaskBulkAssignment,
    CommentCreate,
    CommentUpdate,
    CommentResponse,
    CommentListResponse,
    HistoryResponse,
    HistoryListResponse,
)


router = APIRouter(prefix="/tasks", tags=["Tasks - Governance Tracker"])


# ============================================================================
# TASK CRUD ENDPOINTS
# ============================================================================

@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create task",
    description="Create a new task with sub-task and dependency support"
)
async def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db)
) -> TaskResponse:
    """Create a new task."""
    try:
        project = ProjectServiceClass.get_project(db, task_data.project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {task_data.project_id} not found"
            )

        task_service = TaskService(db)
        task = task_service.create_task(
            project_id=task_data.project_id,
            title=task_data.title,
            description=task_data.description,
            task_type=task_data.task_type,
            created_by=task_data.created_by,
            wave_id=task_data.wave_id,
            operating_company_id=task_data.operating_company_id,
            erp_system_id=task_data.erp_system_id,
            erp_module_id=task_data.erp_module_id,
            entity_type_id=task_data.entity_type_id,
            sub_entity_type_id=task_data.sub_entity_type_id,
            parent_task_id=task_data.parent_task_id,
            status=task_data.status,
            priority=task_data.priority,
            assigned_to=task_data.assigned_to,
            due_date=task_data.due_date,
            estimated_hours=task_data.estimated_hours,
            source_type=task_data.source_type,
            source_id=task_data.source_id,
            tags=task_data.tags,
            attachments=task_data.attachments,
            metadata=task_data.metadata
        )

        return TaskResponse.model_validate(task)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create task: {str(e)}"
        )


@router.get(
    "",
    response_model=TaskListResponse,
    summary="List tasks",
    description="Get paginated list of tasks with comprehensive filters"
)
async def list_tasks(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    project_id: Optional[UUID] = Query(None),
    wave_id: Optional[UUID] = Query(None),
    parent_task_id: Optional[UUID] = Query(None),
    task_type: Optional[TaskType] = Query(None),
    task_status: Optional[TaskStatus] = Query(None, alias="status"),
    priority: Optional[int] = Query(None, ge=1, le=5),
    assigned_to: Optional[str] = Query(None),
    source_type: Optional[GovernanceItemType] = Query(None),
    source_id: Optional[UUID] = Query(None),
    operating_company_id: Optional[UUID] = Query(None),
    erp_system_id: Optional[UUID] = Query(None),
    erp_module_id: Optional[UUID] = Query(None),
    entity_type_id: Optional[UUID] = Query(None),
    sub_entity_type_id: Optional[UUID] = Query(None),
    tags: Optional[List[str]] = Query(None),
    overdue: Optional[bool] = Query(None),
    db: Session = Depends(get_db)
) -> TaskListResponse:
    """List tasks with comprehensive filtering."""
    try:
        task_service = TaskService(db)

        filters = {}
        if project_id:
            filters['project_id'] = project_id
        if wave_id:
            filters['wave_id'] = wave_id
        if parent_task_id:
            filters['parent_task_id'] = parent_task_id
        if task_type:
            filters['task_type'] = task_type
        if task_status:
            filters['status'] = task_status
        if priority:
            filters['priority'] = priority
        if assigned_to:
            filters['assigned_to'] = assigned_to
        if source_type:
            filters['source_type'] = source_type
        if source_id:
            filters['source_id'] = source_id
        if operating_company_id:
            filters['operating_company_id'] = operating_company_id
        if erp_system_id:
            filters['erp_system_id'] = erp_system_id
        if erp_module_id:
            filters['erp_module_id'] = erp_module_id
        if entity_type_id:
            filters['entity_type_id'] = entity_type_id
        if sub_entity_type_id:
            filters['sub_entity_type_id'] = sub_entity_type_id
        if tags:
            filters['tags'] = tags
        if overdue:
            filters['overdue'] = overdue

        tasks = task_service.list_tasks(
            skip=skip,
            limit=limit,
            filters=filters
        )

        total = task_service.count_tasks(filters=filters)
        pages = (total + limit - 1) // limit
        page = (skip // limit) + 1

        return TaskListResponse(
            items=[TaskResponse.model_validate(t) for t in tasks],
            total=total,
            page=page,
            page_size=limit,
            pages=pages
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list tasks: {str(e)}"
        )


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Get task details",
    description="Get complete task information with counts"
)
async def get_task(
    task_id: UUID,
    db: Session = Depends(get_db)
) -> TaskResponse:
    """Get detailed task information."""
    try:
        task_service = TaskService(db)

        task = task_service.get_task(task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task {task_id} not found"
            )

        comment_count = task_service.count_comments(task_id)
        sub_task_count = task_service.count_tasks(filters={'parent_task_id': task_id})

        task_response = TaskResponse.model_validate(task)
        task_response.comment_count = comment_count
        task_response.sub_task_count = sub_task_count

        return task_response

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get task: {str(e)}"
        )


@router.get(
    "/number/{task_number}",
    response_model=TaskResponse,
    summary="Get task by number",
    description="Get task using human-readable task number (e.g., TSK-0001)"
)
async def get_task_by_number(
    task_number: str,
    db: Session = Depends(get_db)
) -> TaskResponse:
    """Get task by task number."""
    try:
        task_service = TaskService(db)

        task = task_service.get_task_by_number(task_number)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task {task_number} not found"
            )

        return TaskResponse.model_validate(task)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get task: {str(e)}"
        )


@router.put(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Update task",
    description="Update task with change tracking"
)
async def update_task(
    task_id: UUID,
    update_data: TaskUpdate,
    updated_by: str = Query(..., description="User making the update"),
    db: Session = Depends(get_db)
) -> TaskResponse:
    """Update task - all changes are tracked in history."""
    try:
        task_service = TaskService(db)

        updates = {}
        for field, value in update_data.model_dump(exclude_unset=True).items():
            if value is not None:
                updates[field] = value

        task = task_service.update_task(
            task_id=task_id,
            updated_by=updated_by,
            **updates
        )

        return TaskResponse.model_validate(task)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update task: {str(e)}"
        )


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete task",
    description="Soft delete task with audit trail"
)
async def delete_task(
    task_id: UUID,
    deleted_by: str = Query(..., description="User deleting the task"),
    db: Session = Depends(get_db)
) -> None:
    """Soft delete task."""
    try:
        task_service = TaskService(db)

        success = task_service.delete_task(task_id, deleted_by)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task {task_id} not found"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete task: {str(e)}"
        )


# ============================================================================
# STATUS MANAGEMENT ENDPOINTS
# ============================================================================

@router.post(
    "/{task_id}/status",
    response_model=TaskResponse,
    summary="Change task status",
    description="Change status with optional comment"
)
async def change_task_status(
    task_id: UUID,
    new_status: TaskStatus = Query(...),
    changed_by: str = Query(...),
    comment: Optional[str] = Query(None),
    db: Session = Depends(get_db)
) -> TaskResponse:
    """Change task status."""
    try:
        task_service = TaskService(db)

        task = task_service.change_status(
            task_id=task_id,
            new_status=new_status,
            changed_by=changed_by,
            comment=comment
        )

        return TaskResponse.model_validate(task)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to change status: {str(e)}"
        )


@router.post(
    "/{task_id}/assign",
    response_model=TaskResponse,
    summary="Assign task",
    description="Assign task to user with notification"
)
async def assign_task(
    task_id: UUID,
    assigned_to: str = Query(...),
    assigned_by: str = Query(...),
    comment: Optional[str] = Query(None),
    db: Session = Depends(get_db)
) -> TaskResponse:
    """Assign task to user."""
    try:
        task_service = TaskService(db)

        task = task_service.assign_task(
            task_id=task_id,
            assigned_to=assigned_to,
            assigned_by=assigned_by,
            comment=comment
        )

        return TaskResponse.model_validate(task)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to assign task: {str(e)}"
        )


@router.post(
    "/{task_id}/completion",
    response_model=TaskResponse,
    summary="Update completion",
    description="Update task completion percentage (auto-done at 100%)"
)
async def update_task_completion(
    task_id: UUID,
    completion_pct: int = Query(..., ge=0, le=100),
    updated_by: str = Query(...),
    db: Session = Depends(get_db)
) -> TaskResponse:
    """Update task completion percentage."""
    try:
        task_service = TaskService(db)

        task = task_service.update_completion(
            task_id=task_id,
            completion_pct=completion_pct,
            updated_by=updated_by
        )

        return TaskResponse.model_validate(task)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update completion: {str(e)}"
        )


# ============================================================================
# DEPENDENCY ENDPOINTS
# ============================================================================

@router.post(
    "/{task_id}/dependencies",
    response_model=TaskDependencyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add dependency",
    description="Add a dependency between tasks"
)
async def add_dependency(
    task_id: UUID,
    dep_data: TaskDependencyCreate,
    created_by: str = Query(...),
    db: Session = Depends(get_db)
) -> TaskDependencyResponse:
    """Add a dependency between tasks."""
    try:
        task_service = TaskService(db)

        dep = task_service.add_dependency(
            task_id=task_id,
            depends_on_task_id=dep_data.depends_on_task_id,
            dependency_type=dep_data.dependency_type,
            created_by=created_by,
            notes=dep_data.notes
        )

        return TaskDependencyResponse.model_validate(dep)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add dependency: {str(e)}"
        )


@router.get(
    "/{task_id}/dependencies",
    response_model=List[TaskDependencyResponse],
    summary="List dependencies",
    description="List all dependencies for a task"
)
async def list_dependencies(
    task_id: UUID,
    db: Session = Depends(get_db)
) -> List[TaskDependencyResponse]:
    """List task dependencies."""
    try:
        task_service = TaskService(db)

        deps = task_service.list_dependencies(task_id)
        return [TaskDependencyResponse.model_validate(d) for d in deps]

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list dependencies: {str(e)}"
        )


@router.delete(
    "/{task_id}/dependencies/{dependency_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove dependency",
    description="Remove a task dependency"
)
async def remove_dependency(
    task_id: UUID,
    dependency_id: UUID,
    db: Session = Depends(get_db)
) -> None:
    """Remove a task dependency."""
    try:
        task_service = TaskService(db)

        success = task_service.remove_dependency(dependency_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dependency {dependency_id} not found"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove dependency: {str(e)}"
        )


# ============================================================================
# SUB-TASK ENDPOINTS
# ============================================================================

@router.get(
    "/{task_id}/sub-tasks",
    response_model=TaskListResponse,
    summary="List sub-tasks",
    description="Get sub-tasks of a parent task"
)
async def list_sub_tasks(
    task_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
) -> TaskListResponse:
    """List sub-tasks of a parent task."""
    try:
        task_service = TaskService(db)

        filters = {'parent_task_id': task_id}
        tasks = task_service.list_tasks(skip=skip, limit=limit, filters=filters)
        total = task_service.count_tasks(filters=filters)
        pages = (total + limit - 1) // limit
        page = (skip // limit) + 1

        return TaskListResponse(
            items=[TaskResponse.model_validate(t) for t in tasks],
            total=total,
            page=page,
            page_size=limit,
            pages=pages
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list sub-tasks: {str(e)}"
        )


# ============================================================================
# COMMENTS ENDPOINTS
# ============================================================================

@router.post(
    "/{task_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add comment",
    description="Add a comment to a task"
)
async def create_comment(
    task_id: UUID,
    comment_data: CommentCreate,
    commented_by: str = Query(...),
    db: Session = Depends(get_db)
) -> CommentResponse:
    """Add comment to task."""
    try:
        task_service = TaskService(db)

        comment = task_service.create_comment(
            task_id=task_id,
            comment=comment_data.comment,
            commented_by=commented_by,
            comment_type=comment_data.comment_type,
            parent_comment_id=comment_data.parent_comment_id,
            mentions=comment_data.mentions,
            attachments=comment_data.attachments,
        )

        return CommentResponse.model_validate(comment)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create comment: {str(e)}"
        )


@router.get(
    "/{task_id}/comments",
    response_model=CommentListResponse,
    summary="List comments",
    description="Get comments for a task"
)
async def list_comments(
    task_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
) -> CommentListResponse:
    """List comments."""
    try:
        task_service = TaskService(db)

        comments = task_service.list_comments(
            task_id=task_id,
            skip=skip,
            limit=limit
        )

        total = task_service.count_comments(task_id)
        pages = (total + limit - 1) // limit
        page = (skip // limit) + 1

        return CommentListResponse(
            items=[CommentResponse.model_validate(c) for c in comments],
            total=total,
            page=page,
            page_size=limit,
            pages=pages
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list comments: {str(e)}"
        )


@router.put(
    "/{task_id}/comments/{comment_id}",
    response_model=CommentResponse,
    summary="Update comment",
    description="Edit a comment"
)
async def update_comment(
    task_id: UUID,
    comment_id: UUID,
    comment_data: CommentUpdate,
    db: Session = Depends(get_db)
) -> CommentResponse:
    """Update comment."""
    try:
        task_service = TaskService(db)

        comment = task_service.update_comment(
            comment_id=comment_id,
            comment=comment_data.comment,
            attachments=comment_data.attachments
        )

        return CommentResponse.model_validate(comment)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update comment: {str(e)}"
        )


@router.delete(
    "/{task_id}/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete comment",
    description="Remove a comment"
)
async def delete_comment(
    task_id: UUID,
    comment_id: UUID,
    db: Session = Depends(get_db)
) -> None:
    """Delete comment."""
    try:
        task_service = TaskService(db)

        success = task_service.delete_comment(comment_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Comment {comment_id} not found"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete comment: {str(e)}"
        )


# ============================================================================
# HISTORY ENDPOINTS
# ============================================================================

@router.get(
    "/{task_id}/history",
    response_model=HistoryListResponse,
    summary="Get task history",
    description="Get complete audit trail for a task"
)
async def get_task_history(
    task_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
) -> HistoryListResponse:
    """Get task change history."""
    try:
        task_service = TaskService(db)

        history = task_service.list_history(
            task_id=task_id,
            skip=skip,
            limit=limit
        )

        total = task_service.count_history(task_id)
        pages = (total + limit - 1) // limit
        page = (skip // limit) + 1

        return HistoryListResponse(
            items=[HistoryResponse.model_validate(h) for h in history],
            total=total,
            page=page,
            page_size=limit,
            pages=pages
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get history: {str(e)}"
        )


# ============================================================================
# BULK OPERATIONS ENDPOINTS
# ============================================================================

@router.post(
    "/bulk/status",
    summary="Bulk status update",
    description="Update status for multiple tasks"
)
async def bulk_status_update(
    bulk_data: TaskBulkStatusUpdate,
    db: Session = Depends(get_db)
):
    """Bulk update task status."""
    try:
        task_service = TaskService(db)

        results = []
        for task_id in bulk_data.task_ids:
            try:
                task = task_service.change_status(
                    task_id=task_id,
                    new_status=bulk_data.new_status,
                    changed_by=bulk_data.updated_by,
                    comment=bulk_data.comment
                )
                results.append({
                    'task_id': str(task_id),
                    'success': True
                })
            except Exception as e:
                results.append({
                    'task_id': str(task_id),
                    'success': False,
                    'error': str(e)
                })

        return {'results': results}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bulk update failed: {str(e)}"
        )


@router.post(
    "/bulk/assign",
    summary="Bulk assignment",
    description="Assign multiple tasks to a user"
)
async def bulk_assign(
    bulk_data: TaskBulkAssignment,
    db: Session = Depends(get_db)
):
    """Bulk assign tasks."""
    try:
        task_service = TaskService(db)

        results = []
        for task_id in bulk_data.task_ids:
            try:
                task = task_service.assign_task(
                    task_id=task_id,
                    assigned_to=bulk_data.assigned_to,
                    assigned_by=bulk_data.updated_by,
                    comment=bulk_data.comment
                )
                results.append({
                    'task_id': str(task_id),
                    'success': True
                })
            except Exception as e:
                results.append({
                    'task_id': str(task_id),
                    'success': False,
                    'error': str(e)
                })

        return {'results': results}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bulk assignment failed: {str(e)}"
        )


# ============================================================================
# STATISTICS ENDPOINT
# ============================================================================

@router.get(
    "/statistics/summary",
    response_model=TaskStatistics,
    summary="Get task statistics",
    description="Get comprehensive task metrics"
)
async def get_task_statistics(
    project_id: Optional[UUID] = Query(None),
    wave_id: Optional[UUID] = Query(None),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
) -> TaskStatistics:
    """Get task statistics."""
    try:
        task_service = TaskService(db)

        filters = {}
        if project_id:
            filters['project_id'] = project_id
        if wave_id:
            filters['wave_id'] = wave_id

        stats = task_service.get_task_statistics(
            filters=filters,
            days=days
        )

        return TaskStatistics(**stats)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get statistics: {str(e)}"
        )


# ============================================================================
# CSV EXPORT
# ============================================================================

@router.get(
    "/export/csv",
    summary="Export tasks as CSV",
    description="Export filtered tasks as a CSV file",
)
async def export_tasks_csv(
    project_id: Optional[UUID] = Query(None),
    wave_id: Optional[UUID] = Query(None),
    task_type: Optional[TaskType] = Query(None),
    task_status: Optional[TaskStatus] = Query(None, alias="status"),
    priority: Optional[int] = Query(None, ge=1, le=5),
    assigned_to: Optional[str] = Query(None),
    operating_company_id: Optional[UUID] = Query(None),
    erp_system_id: Optional[UUID] = Query(None),
    entity_type_id: Optional[UUID] = Query(None),
    db: Session = Depends(get_db),
):
    """Export tasks matching filters as a downloadable CSV."""
    try:
        task_service = TaskService(db)

        filters = {}
        if project_id:
            filters['project_id'] = project_id
        if wave_id:
            filters['wave_id'] = wave_id
        if task_type:
            filters['task_type'] = task_type
        if task_status:
            filters['status'] = task_status
        if priority:
            filters['priority'] = priority
        if assigned_to:
            filters['assigned_to'] = assigned_to
        if operating_company_id:
            filters['operating_company_id'] = operating_company_id
        if erp_system_id:
            filters['erp_system_id'] = erp_system_id
        if entity_type_id:
            filters['entity_type_id'] = entity_type_id

        tasks = task_service.list_tasks(skip=0, limit=10000, filters=filters)

        def generate_csv():
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                "Task Number", "Title", "Type", "Status", "Priority",
                "Assigned To", "Completion %", "Due Date",
                "Estimated Hours", "Actual Hours", "Created At", "Updated At",
            ])
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)

            for t in tasks:
                writer.writerow([
                    t.task_number,
                    t.title,
                    t.task_type.value if t.task_type else "",
                    t.status.value if t.status else "",
                    t.priority,
                    t.assigned_to or "",
                    t.completion_percentage,
                    str(t.due_date) if t.due_date else "",
                    t.estimated_hours or "",
                    t.actual_hours or "",
                    str(t.created_at) if t.created_at else "",
                    str(t.updated_at) if t.updated_at else "",
                ])
                yield output.getvalue()
                output.seek(0)
                output.truncate(0)

        filename = f"tasks_export_{datetime.utcnow().strftime('%Y%m%d')}.csv"
        return StreamingResponse(
            generate_csv(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export tasks: {str(e)}",
        )
