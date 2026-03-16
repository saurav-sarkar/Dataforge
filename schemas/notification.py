"""
Pydantic schemas for the in-app notification system.

Covers: notification CRUD, filtering, mark-as-read,
        unread count, and user notification preferences.
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from uuid import UUID
from datetime import datetime, time
from enum import Enum


# ============================================================================
# Enums
# ============================================================================

class NotificationTypeEnum(str, Enum):
    """Delivery channel for the notification."""
    IN_APP = "in_app"
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"


class NotificationSeverityEnum(str, Enum):
    """Event severity — drives frontend color/icon styling."""
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


class NotificationPriority(str, Enum):
    """Delivery urgency — controls ordering and quiet-hours bypass."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class NotificationEventType(str, Enum):
    """Event types that generate notifications."""
    # Project lifecycle
    PROJECT_CREATED = "PROJECT_CREATED"
    PROJECT_UPDATED = "PROJECT_UPDATED"
    PROJECT_CANCELLED = "PROJECT_CANCELLED"
    PROJECT_DELETED = "PROJECT_DELETED"
    # File operations
    FILE_UPLOADED = "FILE_UPLOADED"
    FILE_PROCESSING_COMPLETE = "FILE_PROCESSING_COMPLETE"
    FILE_PROCESSING_FAILED = "FILE_PROCESSING_FAILED"
    # Data cleaning
    DATA_CLEANING_QUEUED = "DATA_CLEANING_QUEUED"
    DATA_CLEANING_COMPLETED = "DATA_CLEANING_COMPLETED"
    DATA_CLEANING_FAILED = "DATA_CLEANING_FAILED"
    # OSM validation
    OSM_VALIDATION_COMPLETED = "OSM_VALIDATION_COMPLETED"
    OSM_VALIDATION_FAILED = "OSM_VALIDATION_FAILED"
    # Batch lifecycle
    BATCH_CREATED = "BATCH_CREATED"
    BATCH_STATUS_CHANGED = "BATCH_STATUS_CHANGED"
    # Wave assignments
    WAVE_ENTITY_ASSIGNED = "WAVE_ENTITY_ASSIGNED"
    WAVE_ENTITY_REMOVED = "WAVE_ENTITY_REMOVED"
    WAVE_OPCO_ASSIGNED = "WAVE_OPCO_ASSIGNED"
    WAVE_OPCO_REMOVED = "WAVE_OPCO_REMOVED"
    # Sign-off workflow
    SIGN_OFF_REQUESTED = "SIGN_OFF_REQUESTED"
    SIGN_OFF_APPROVED = "SIGN_OFF_APPROVED"
    SIGN_OFF_REJECTED = "SIGN_OFF_REJECTED"
    # Decision workflow
    DECISION_CREATED = "DECISION_CREATED"
    DECISION_SUBMITTED = "DECISION_SUBMITTED"
    DECISION_APPROVED = "DECISION_APPROVED"
    DECISION_REJECTED = "DECISION_REJECTED"
    DECISION_IMPLEMENTED = "DECISION_IMPLEMENTED"
    # Oracle Fusion load
    LOAD_COMPLETED = "LOAD_COMPLETED"
    LOAD_FAILED = "LOAD_FAILED"
    # System
    DELETE_ELIGIBLE = "DELETE_ELIGIBLE"
    SYSTEM_ALERT = "SYSTEM_ALERT"


# ============================================================================
# Create / Update Schemas
# ============================================================================

class NotificationCreate(BaseModel):
    """Create a new notification (used by services internally)."""
    notification_type: NotificationTypeEnum = Field(
        default=NotificationTypeEnum.IN_APP,
        description="Delivery channel"
    )
    severity: NotificationSeverityEnum = Field(
        default=NotificationSeverityEnum.INFO,
        description="Event severity: info, success, warning, error"
    )
    event_type: str = Field(..., description="Event that triggers this notification")
    recipients: List[dict] = Field(
        ...,
        description='Recipient list, e.g. [{"username": "admin", "role": "super_user"}]'
    )
    title: Optional[str] = Field(None, description="Short title for bell dropdown")
    subject: Optional[str] = Field(None, description="Email subject / notification summary")
    message: str = Field(..., description="Notification body text")
    priority: NotificationPriority = Field(
        default=NotificationPriority.NORMAL, description="Delivery urgency"
    )
    icon: str = Field(default="info", description="Lucide icon name")
    action_url: Optional[str] = Field(None, description="Frontend route on click")
    # Optional FK references
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None
    load_job_id: Optional[UUID] = None
    reconciliation_id: Optional[UUID] = None
    sign_off_id: Optional[UUID] = None
    decision_id: Optional[UUID] = None
    created_by: str = Field(default="system", description="User or system that created this")


class NotificationUpdate(BaseModel):
    """Update an existing notification."""
    is_read: Optional[bool] = None
    priority: Optional[NotificationPriority] = None
    status: Optional[str] = None


# ============================================================================
# Response Schemas
# ============================================================================

class NotificationResponse(BaseModel):
    """Single notification response."""
    id: UUID
    notification_type: str = Field(..., description="Delivery channel")
    severity: str = Field(..., description="Event severity")
    event_type: str = Field(..., description="Event that triggered this notification")
    title: Optional[str] = Field(None, description="Short title for bell dropdown")
    subject: Optional[str] = Field(None, description="Notification summary")
    message: str = Field(..., description="Notification body text")
    priority: str = Field(default="normal", description="Delivery urgency")
    icon: str = Field(default="info", description="Lucide icon name")
    action_url: Optional[str] = Field(None, description="Frontend route on click")
    is_read: bool = Field(default=False, description="Whether read by user")
    read_at: Optional[datetime] = Field(None, description="When marked read")
    read_by: Optional[str] = Field(None, description="Who marked read")
    status: str = Field(default="PENDING", description="Delivery status")
    # FK references
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None
    load_job_id: Optional[UUID] = None
    reconciliation_id: Optional[UUID] = None
    sign_off_id: Optional[UUID] = None
    decision_id: Optional[UUID] = None
    # Audit
    created_at: datetime
    created_by: str

    model_config = ConfigDict(from_attributes=True)


class NotificationListResponse(BaseModel):
    """Paginated list of notifications."""
    items: List[NotificationResponse]
    total: int
    unread_count: int
    skip: int
    limit: int


class UnreadCountResponse(BaseModel):
    """Simple unread count for the bell badge."""
    unread_count: int = Field(..., description="Number of unread notifications")


class MarkReadResponse(BaseModel):
    """Response after marking notification(s) as read."""
    success: bool = True
    marked_count: int = Field(..., description="Number of notifications marked as read")


# ============================================================================
# Request / Filter Schemas
# ============================================================================

class MarkReadRequest(BaseModel):
    """Request to mark a single notification as read."""
    username: str = Field(..., description="User marking notification as read")


class MarkAllReadRequest(BaseModel):
    """Request to mark all notifications as read for a user."""
    username: str = Field(..., description="User marking all notifications as read")


class NotificationFilter(BaseModel):
    """Filters for listing notifications."""
    is_read: Optional[bool] = None
    severity: Optional[NotificationSeverityEnum] = None
    priority: Optional[NotificationPriority] = None
    event_type: Optional[str] = None
    project_id: Optional[UUID] = None
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=20, ge=1, le=100)


# ============================================================================
# Notification Preferences Schemas
# ============================================================================

class NotificationPreferencesResponse(BaseModel):
    """User notification preferences response."""
    id: UUID
    user_id: UUID
    in_app_enabled: bool
    email_enabled: bool
    slack_enabled: bool
    quiet_hours_start: Optional[time] = None
    quiet_hours_end: Optional[time] = None
    event_overrides: dict = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NotificationPreferencesUpdate(BaseModel):
    """Update user notification preferences."""
    user_id: UUID = Field(..., description="User to update preferences for")
    in_app_enabled: Optional[bool] = None
    email_enabled: Optional[bool] = None
    slack_enabled: Optional[bool] = None
    quiet_hours_start: Optional[time] = None
    quiet_hours_end: Optional[time] = None
    event_overrides: Optional[dict] = None
