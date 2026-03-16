"""
Notifications API Endpoints
FastAPI router for in-app notification management.

Endpoints:
  GET    /notifications/              — List current user's notifications (with filters)
  GET    /notifications/unread-count  — Get unread count (for bell badge)
  POST   /notifications/              — Create notification (admin/system use)
  PUT    /notifications/{id}/read     — Mark one as read
  PUT    /notifications/read-all      — Mark all as read
  DELETE /notifications/{id}          — Delete one notification
  GET    /notifications/preferences   — Get user's notification preferences
  PUT    /notifications/preferences   — Update preferences
"""

from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from services.notification_service import NotificationService
from schemas.notification import (
    NotificationCreate,
    NotificationResponse,
    NotificationListResponse,
    UnreadCountResponse,
    MarkReadResponse,
    MarkReadRequest,
    MarkAllReadRequest,
    NotificationSeverityEnum,
    NotificationPriority,
    NotificationPreferencesResponse,
    NotificationPreferencesUpdate,
)

router = APIRouter(prefix="/notifications", tags=["Notifications"])


# ============================================================================
# POST /notifications/email/test — Test SMTP connection
# ============================================================================

@router.post(
    "/email/test",
    summary="Test SMTP email connection",
    description="Test SMTP connectivity and authentication without sending an email",
)
async def test_email_connection(
    db: Session = Depends(get_db),
):
    try:
        from services.email_notification_service import EmailNotificationService
        svc = EmailNotificationService(db)
        result = svc.test_connection()
        status_code = status.HTTP_200_OK if result.get("success") else status.HTTP_422_UNPROCESSABLE_ENTITY
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Email connection test failed: {str(e)}",
        )


# ============================================================================
# GET /notifications/ — List current user's notifications
# ============================================================================

@router.get(
    "",
    response_model=NotificationListResponse,
    summary="List notifications",
    description="Get paginated notifications for the current user with optional filters",
)
async def list_notifications(
    username: str = Query(..., description="Current user's username"),
    unread_only: bool = Query(False, description="Only return unread notifications"),
    severity: Optional[str] = Query(None, description="Filter by severity (info, success, warning, error)"),
    priority: Optional[str] = Query(None, description="Filter by priority (low, normal, high, urgent)"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    project_id: Optional[str] = Query(None, description="Filter by project UUID"),
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(20, ge=1, le=100, description="Page size"),
    db: Session = Depends(get_db),
):
    try:
        service = NotificationService(db)
        return service.get_user_notifications(
            username=username,
            unread_only=unread_only,
            severity=severity,
            priority=priority,
            event_type=event_type,
            project_id=project_id,
            skip=skip,
            limit=limit,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list notifications: {str(e)}",
        )


# ============================================================================
# GET /notifications/unread-count — Badge count
# ============================================================================

@router.get(
    "/unread-count",
    response_model=UnreadCountResponse,
    summary="Get unread count",
    description="Returns the number of unread notifications for the bell badge",
)
async def get_unread_count(
    username: str = Query(..., description="Current user's username"),
    db: Session = Depends(get_db),
):
    try:
        service = NotificationService(db)
        return service.get_unread_count(username=username)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get unread count: {str(e)}",
        )


# ============================================================================
# POST /notifications/ — Create notification (admin/system use)
# ============================================================================

@router.post(
    "",
    response_model=NotificationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create notification",
    description="Create a new notification (admin/system use)",
)
async def create_notification(
    data: NotificationCreate,
    db: Session = Depends(get_db),
):
    try:
        service = NotificationService(db)
        notification = service.create_notification(data)
        return NotificationResponse.model_validate(notification)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create notification: {str(e)}",
        )


# ============================================================================
# PUT /notifications/read-all — Mark all as read (BEFORE {id} routes)
# ============================================================================

@router.put(
    "/read-all",
    response_model=MarkReadResponse,
    summary="Mark all as read",
    description="Mark all unread notifications as read for the current user",
)
async def mark_all_read(
    body: MarkAllReadRequest,
    db: Session = Depends(get_db),
):
    try:
        service = NotificationService(db)
        return service.mark_all_as_read(username=body.username)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to mark all as read: {str(e)}",
        )


# ============================================================================
# GET /notifications/preferences — Get user's notification preferences
# ============================================================================

@router.get(
    "/preferences",
    response_model=NotificationPreferencesResponse,
    summary="Get notification preferences",
    description="Get the current user's notification preferences",
)
async def get_preferences(
    user_id: str = Query(..., description="User UUID"),
    db: Session = Depends(get_db),
):
    try:
        service = NotificationService(db)
        prefs = service.get_preferences(user_id=user_id)
        return NotificationPreferencesResponse.model_validate(prefs)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get preferences: {str(e)}",
        )


# ============================================================================
# PUT /notifications/preferences — Update preferences
# ============================================================================

@router.put(
    "/preferences",
    response_model=NotificationPreferencesResponse,
    summary="Update notification preferences",
    description="Update the current user's notification preferences",
)
async def update_preferences(
    data: NotificationPreferencesUpdate,
    db: Session = Depends(get_db),
):
    try:
        service = NotificationService(db)
        prefs = service.update_preferences(data)
        return NotificationPreferencesResponse.model_validate(prefs)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update preferences: {str(e)}",
        )


# ============================================================================
# PUT /notifications/{id}/read — Mark single as read
# ============================================================================

@router.put(
    "/{notification_id}/read",
    response_model=MarkReadResponse,
    summary="Mark as read",
    description="Mark a single notification as read",
)
async def mark_notification_read(
    notification_id: UUID,
    body: MarkReadRequest,
    db: Session = Depends(get_db),
):
    try:
        service = NotificationService(db)
        return service.mark_as_read(
            notification_id=str(notification_id),
            username=body.username,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to mark notification as read: {str(e)}",
        )


# ============================================================================
# DELETE /notifications/{id} — Soft delete
# ============================================================================

@router.delete(
    "/{notification_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete notification",
    description="Soft-delete a notification (sets status to DELETED)",
)
async def delete_notification(
    notification_id: UUID,
    username: str = Query(..., description="User performing the delete"),
    db: Session = Depends(get_db),
):
    try:
        service = NotificationService(db)
        service.delete_notification(
            notification_id=str(notification_id),
            username=username,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete notification: {str(e)}",
        )
