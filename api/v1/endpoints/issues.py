"""
Enhanced Issues API Endpoints - issue tracker
Includes comments, history, bulk operations, auto-generation, and CSV export
"""
import csv
import io
from datetime import datetime
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status, File, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from api.dependencies import get_db
from services.issue_service import IssueService
from services.project_service import ProjectService as ProjectServiceClass
from schemas import (
    IssueCreate,
    IssueUpdate,
    IssueResponse,
    IssueListResponse,
    IssueStatistics,
    IssueSeverity,
    IssueStatus,
    IssueType,
    IssueSource,
    CommentCreate,
    CommentUpdate,
    CommentResponse,
    CommentListResponse,
    HistoryResponse,
    HistoryListResponse,
    BulkStatusUpdate,
    BulkAssignment,
    AutoIssueGeneration,
)


router = APIRouter(prefix="/issues", tags=["Issues - Enhanced"])


# ============================================================================
# ISSUE CRUD ENDPOINTS
# ============================================================================

@router.post(
    "",
    response_model=IssueResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create issue",
    description="Create a new issue with fine-grained tracking"
)
async def create_issue(
    issue_data: IssueCreate,
    db: Session = Depends(get_db)
) -> IssueResponse:
    """
    Create a new issue.
    
    **Features:**
    - Manual or auto-generated issues
    - Fine-grained data tracking (row/column level)
    - Validation context for auto-generated issues
    - Evidence and attachment support
    - Tag-based categorization
    """
    try:
        # Validate project exists (ProjectService uses static methods)
        project = ProjectServiceClass.get_project(db, issue_data.project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {issue_data.project_id} not found"
            )
        
        issue_service = IssueService(db)
        issue = issue_service.create_issue(
            project_id=issue_data.project_id,
            wave_id=issue_data.wave_id,
            dataset_id=issue_data.dataset_id,
            rule_id=issue_data.rule_id,
            batch_id=issue_data.batch_id,
            parent_issue_id=issue_data.parent_issue_id,
            title=issue_data.title,
            description=issue_data.description,
            issue_type=issue_data.issue_type,
            category=issue_data.category,
            severity=issue_data.severity,
            priority=issue_data.priority,
            status=issue_data.status,
            source=issue_data.source,
            is_auto_generated=issue_data.is_auto_generated,
            raised_by=issue_data.raised_by,
            assigned_to=issue_data.assigned_to,
            affected_records=issue_data.affected_records,
            affected_fields=issue_data.affected_fields,
            affected_data=issue_data.affected_data.dict() if issue_data.affected_data else None,
            validation_context=issue_data.validation_context,
            evidence=issue_data.evidence,
            attachments=issue_data.attachments,
            tags=issue_data.tags,
            due_date=issue_data.due_date,
            estimated_hours=issue_data.estimated_hours,
            metadata=issue_data.metadata
        )
        
        return IssueResponse.model_validate(issue)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create issue: {str(e)}"
        )


@router.get(
    "",
    response_model=IssueListResponse,
    summary="List issues",
    description="Get paginated list of issues with comprehensive filters"
)
async def list_issues(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    project_id: Optional[UUID] = Query(None),
    wave_id: Optional[UUID] = Query(None),
    dataset_id: Optional[UUID] = Query(None),
    rule_id: Optional[UUID] = Query(None),
    batch_id: Optional[UUID] = Query(None),
    parent_issue_id: Optional[UUID] = Query(None),
    issue_type: Optional[IssueType] = Query(None),
    category: Optional[str] = Query(None),
    severity: Optional[IssueSeverity] = Query(None),
    status: Optional[IssueStatus] = Query(None),
    source: Optional[IssueSource] = Query(None),
    is_auto_generated: Optional[bool] = Query(None),
    raised_by: Optional[str] = Query(None),
    assigned_to: Optional[str] = Query(None),
    priority: Optional[int] = Query(None, ge=1, le=5),
    operating_company_id: Optional[UUID] = Query(None),
    erp_system_id: Optional[UUID] = Query(None),
    erp_module_id: Optional[UUID] = Query(None),
    entity_type_id: Optional[UUID] = Query(None),
    sub_entity_type_id: Optional[UUID] = Query(None),
    tags: Optional[List[str]] = Query(None),
    db: Session = Depends(get_db)
) -> IssueListResponse:
    """
    List issues with comprehensive filtering.
    
    **New Filters:**
    - **batch_id**: Filter by batch
    - **parent_issue_id**: Get sub-issues
    - **category**: Custom categories
    - **source**: How issue was created
    - **is_auto_generated**: Auto vs manual
    - **priority**: 1-5 priority level
    - **tags**: Filter by tags
    """
    try:
        issue_service = IssueService(db)
        
        filters = {}
        if project_id:
            filters['project_id'] = project_id
        if wave_id:
            filters['wave_id'] = wave_id
        if dataset_id:
            filters['dataset_id'] = dataset_id
        if rule_id:
            filters['rule_id'] = rule_id
        if batch_id:
            filters['batch_id'] = batch_id
        if parent_issue_id:
            filters['parent_issue_id'] = parent_issue_id
        if issue_type:
            filters['issue_type'] = issue_type
        if category:
            filters['category'] = category
        if severity:
            filters['severity'] = severity
        if status:
            filters['status'] = status
        if source:
            filters['source'] = source
        if is_auto_generated is not None:
            filters['is_auto_generated'] = is_auto_generated
        if raised_by:
            filters['raised_by'] = raised_by
        if assigned_to:
            filters['assigned_to'] = assigned_to
        if priority:
            filters['priority'] = priority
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

        issues = issue_service.list_issues(
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        total = issue_service.count_issues(filters=filters)
        pages = (total + limit - 1) // limit
        page = (skip // limit) + 1
        
        return IssueListResponse(
            items=[IssueResponse.model_validate(i) for i in issues],
            total=total,
            page=page,
            page_size=limit,
            pages=pages
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list issues: {str(e)}"
        )


@router.get(
    "/{issue_id}",
    response_model=IssueResponse,
    summary="Get issue details",
    description="Get complete issue information with relationships"
)
async def get_issue(
    issue_id: UUID,
    db: Session = Depends(get_db)
) -> IssueResponse:
    """Get detailed issue information with counts"""
    try:
        issue_service = IssueService(db)
        
        issue = issue_service.get_issue_detail(issue_id)
        if not issue:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Issue {issue_id} not found"
            )
        
        # Get counts
        comment_count = issue_service.count_comments(issue_id)
        
        issue_response = IssueResponse.model_validate(issue)
        issue_response.comment_count = comment_count
        
        return issue_response
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get issue: {str(e)}"
        )


@router.get(
    "/number/{issue_number}",
    response_model=IssueResponse,
    summary="Get issue by number",
    description="Get issue using human-readable issue number (e.g., ISS-0001)"
)
async def get_issue_by_number(
    issue_number: str,
    db: Session = Depends(get_db)
) -> IssueResponse:
    """Get issue by issue number"""
    try:
        issue_service = IssueService(db)
        
        issue = issue_service.get_issue_by_number(issue_number)
        if not issue:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Issue {issue_number} not found"
            )
        
        return IssueResponse.model_validate(issue)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get issue: {str(e)}"
        )


@router.put(
    "/{issue_id}",
    response_model=IssueResponse,
    summary="Update issue",
    description="Update issue with change tracking"
)
async def update_issue(
    issue_id: UUID,
    update_data: IssueUpdate,
    updated_by: str = Query(..., description="User making the update"),
    db: Session = Depends(get_db)
) -> IssueResponse:
    """Update issue - all changes are tracked in history"""
    try:
        issue_service = IssueService(db)
        
        # Build update dictionary
        updates = {}
        for field, value in update_data.dict(exclude_unset=True).items():
            if value is not None:
                updates[field] = value
        
        issue = issue_service.update_issue(
            issue_id=issue_id,
            updated_by=updated_by,
            **updates
        )
        
        return IssueResponse.model_validate(issue)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update issue: {str(e)}"
        )


@router.delete(
    "/{issue_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete issue",
    description="Soft delete issue with audit trail"
)
async def delete_issue(
    issue_id: UUID,
    deleted_by: str = Query(..., description="User deleting the issue"),
    db: Session = Depends(get_db)
) -> None:
    """Soft delete issue"""
    try:
        issue_service = IssueService(db)
        
        success = issue_service.delete_issue(issue_id, deleted_by)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Issue {issue_id} not found"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete issue: {str(e)}"
        )


# ============================================================================
# STATUS MANAGEMENT ENDPOINTS
# ============================================================================

@router.post(
    "/{issue_id}/status",
    response_model=IssueResponse,
    summary="Change issue status",
    description="Change status with optional comment"
)
async def change_issue_status(
    issue_id: UUID,
    new_status: IssueStatus = Query(...),
    changed_by: str = Query(...),
    comment: Optional[str] = Query(None),
    db: Session = Depends(get_db)
) -> IssueResponse:
    """Change issue status"""
    try:
        issue_service = IssueService(db)
        
        issue = issue_service.change_status(
            issue_id=issue_id,
            new_status=new_status,
            changed_by=changed_by,
            comment=comment
        )
        
        return IssueResponse.model_validate(issue)
        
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
    "/{issue_id}/assign",
    response_model=IssueResponse,
    summary="Assign issue",
    description="Assign issue to user with notification"
)
async def assign_issue(
    issue_id: UUID,
    assigned_to: str = Query(...),
    assigned_by: str = Query(...),
    comment: Optional[str] = Query(None),
    db: Session = Depends(get_db)
) -> IssueResponse:
    """Assign issue to user"""
    try:
        issue_service = IssueService(db)
        
        issue = issue_service.assign_issue(
            issue_id=issue_id,
            assigned_to=assigned_to,
            assigned_by=assigned_by,
            comment=comment
        )
        
        return IssueResponse.model_validate(issue)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to assign issue: {str(e)}"
        )


@router.post(
    "/{issue_id}/resolve",
    response_model=IssueResponse,
    summary="Resolve issue",
    description="Mark issue as resolved with resolution details"
)
async def resolve_issue(
    issue_id: UUID,
    resolution: str = Query(...),
    resolved_by: str = Query(...),
    db: Session = Depends(get_db)
) -> IssueResponse:
    """Resolve issue"""
    try:
        issue_service = IssueService(db)
        
        issue = issue_service.resolve_issue(
            issue_id=issue_id,
            resolution=resolution,
            resolved_by=resolved_by
        )
        
        return IssueResponse.model_validate(issue)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to resolve issue: {str(e)}"
        )


@router.post(
    "/{issue_id}/reopen",
    response_model=IssueResponse,
    summary="Reopen issue",
    description="Reopen a resolved or closed issue"
)
async def reopen_issue(
    issue_id: UUID,
    reason: str = Query(...),
    reopened_by: str = Query(...),
    db: Session = Depends(get_db)
) -> IssueResponse:
    """Reopen issue"""
    try:
        issue_service = IssueService(db)
        
        issue = issue_service.reopen_issue(
            issue_id=issue_id,
            reason=reason,
            reopened_by=reopened_by
        )
        
        return IssueResponse.model_validate(issue)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reopen issue: {str(e)}"
        )


# ============================================================================
# COMMENTS ENDPOINTS
# ============================================================================

@router.post(
    "/{issue_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add comment",
    description="Add a comment to an issue"
)
async def create_comment(
    issue_id: UUID,
    comment_data: CommentCreate,
    commented_by: str = Query(...),
    db: Session = Depends(get_db)
) -> CommentResponse:
    """Add comment to issue"""
    try:
        issue_service = IssueService(db)
        
        comment = issue_service.create_comment(
            issue_id=issue_id,
            comment=comment_data.comment,
            commented_by=commented_by,
            comment_type=comment_data.comment_type,
            parent_comment_id=comment_data.parent_comment_id,
            mentions=comment_data.mentions,
            attachments=comment_data.attachments,
            metadata=comment_data.metadata
        )
        
        return CommentResponse.model_validate(comment)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create comment: {str(e)}"
        )


@router.get(
    "/{issue_id}/comments",
    response_model=CommentListResponse,
    summary="List comments",
    description="Get comments for an issue"
)
async def list_comments(
    issue_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
) -> CommentListResponse:
    """List comments"""
    try:
        issue_service = IssueService(db)
        
        comments = issue_service.list_comments(
            issue_id=issue_id,
            skip=skip,
            limit=limit
        )
        
        total = issue_service.count_comments(issue_id)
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
    "/{issue_id}/comments/{comment_id}",
    response_model=CommentResponse,
    summary="Update comment",
    description="Edit a comment"
)
async def update_comment(
    issue_id: UUID,
    comment_id: UUID,
    comment_data: CommentUpdate,
    db: Session = Depends(get_db)
) -> CommentResponse:
    """Update comment"""
    try:
        issue_service = IssueService(db)
        
        comment = issue_service.update_comment(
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
    "/{issue_id}/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete comment",
    description="Remove a comment"
)
async def delete_comment(
    issue_id: UUID,
    comment_id: UUID,
    db: Session = Depends(get_db)
) -> None:
    """Delete comment"""
    try:
        issue_service = IssueService(db)
        
        success = issue_service.delete_comment(comment_id)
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
    "/{issue_id}/history",
    response_model=HistoryListResponse,
    summary="Get issue history",
    description="Get complete audit trail for an issue"
)
async def get_issue_history(
    issue_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
) -> HistoryListResponse:
    """Get issue change history"""
    try:
        issue_service = IssueService(db)
        
        history = issue_service.list_history(
            issue_id=issue_id,
            skip=skip,
            limit=limit
        )
        
        total = issue_service.count_history(issue_id)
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
    description="Update status for multiple issues"
)
async def bulk_status_update(
    bulk_data: BulkStatusUpdate,
    db: Session = Depends(get_db)
):
    """Bulk update issue status"""
    try:
        issue_service = IssueService(db)
        
        results = []
        for issue_id in bulk_data.issue_ids:
            try:
                issue = issue_service.change_status(
                    issue_id=issue_id,
                    new_status=bulk_data.new_status,
                    changed_by=bulk_data.updated_by,
                    comment=bulk_data.comment
                )
                results.append({
                    'issue_id': str(issue_id),
                    'success': True
                })
            except Exception as e:
                results.append({
                    'issue_id': str(issue_id),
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
    description="Assign multiple issues to a user"
)
async def bulk_assign(
    bulk_data: BulkAssignment,
    db: Session = Depends(get_db)
):
    """Bulk assign issues"""
    try:
        issue_service = IssueService(db)
        
        results = []
        for issue_id in bulk_data.issue_ids:
            try:
                issue = issue_service.assign_issue(
                    issue_id=issue_id,
                    assigned_to=bulk_data.assigned_to,
                    assigned_by=bulk_data.updated_by,
                    comment=bulk_data.comment
                )
                results.append({
                    'issue_id': str(issue_id),
                    'success': True
                })
            except Exception as e:
                results.append({
                    'issue_id': str(issue_id),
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
    response_model=IssueStatistics,
    summary="Get issue statistics",
    description="Get comprehensive issue metrics"
)
async def get_issue_statistics(
    project_id: Optional[UUID] = Query(None),
    wave_id: Optional[UUID] = Query(None),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
) -> IssueStatistics:
    """Get issue statistics with auto-generation breakdown"""
    try:
        issue_service = IssueService(db)
        
        filters = {}
        if project_id:
            filters['project_id'] = project_id
        if wave_id:
            filters['wave_id'] = wave_id
        
        stats = issue_service.get_issue_statistics(
            filters=filters,
            days=days
        )
        
        return IssueStatistics(**stats)
        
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
    summary="Export issues as CSV",
    description="Export filtered issues as a CSV file",
)
async def export_issues_csv(
    project_id: Optional[UUID] = Query(None),
    wave_id: Optional[UUID] = Query(None),
    issue_type: Optional[IssueType] = Query(None),
    severity: Optional[IssueSeverity] = Query(None),
    status_filter: Optional[IssueStatus] = Query(None, alias="status"),
    source: Optional[IssueSource] = Query(None),
    assigned_to: Optional[str] = Query(None),
    priority: Optional[int] = Query(None, ge=1, le=5),
    operating_company_id: Optional[UUID] = Query(None),
    erp_system_id: Optional[UUID] = Query(None),
    entity_type_id: Optional[UUID] = Query(None),
    db: Session = Depends(get_db),
):
    """Export issues matching filters as a downloadable CSV."""
    try:
        issue_service = IssueService(db)

        filters = {}
        if project_id:
            filters['project_id'] = project_id
        if wave_id:
            filters['wave_id'] = wave_id
        if issue_type:
            filters['issue_type'] = issue_type
        if severity:
            filters['severity'] = severity
        if status_filter:
            filters['status'] = status_filter
        if source:
            filters['source'] = source
        if assigned_to:
            filters['assigned_to'] = assigned_to
        if priority:
            filters['priority'] = priority
        if operating_company_id:
            filters['operating_company_id'] = operating_company_id
        if erp_system_id:
            filters['erp_system_id'] = erp_system_id
        if entity_type_id:
            filters['entity_type_id'] = entity_type_id

        issues = issue_service.list_issues(skip=0, limit=10000, filters=filters)

        def generate_csv():
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                "Issue Number", "Title", "Type", "Severity", "Priority",
                "Status", "Source", "Assigned To", "Raised By",
                "Due Date", "Created At", "Updated At",
            ])
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)

            for issue in issues:
                writer.writerow([
                    issue.issue_number,
                    issue.title,
                    issue.issue_type.value if issue.issue_type else "",
                    issue.severity.value if issue.severity else "",
                    issue.priority,
                    issue.status.value if issue.status else "",
                    issue.source.value if issue.source else "",
                    issue.assigned_to or "",
                    issue.raised_by or "",
                    str(issue.due_date) if issue.due_date else "",
                    str(issue.created_at) if issue.created_at else "",
                    str(issue.updated_at) if issue.updated_at else "",
                ])
                yield output.getvalue()
                output.seek(0)
                output.truncate(0)

        filename = f"issues_export_{datetime.utcnow().strftime('%Y%m%d')}.csv"
        return StreamingResponse(
            generate_csv(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export issues: {str(e)}",
        )
