"""
Notification Helper Functions

Standalone, fire-and-forget notification triggers designed to be called
from any service, endpoint, or Celery task in the codebase.

Design principles:
  - Every function is wrapped in try/except — notification failures NEVER
    propagate to the caller.  The primary operation always succeeds.
  - Each function accepts a SQLAlchemy Session (sync) as the first arg so
    callers don't need to import or instantiate NotificationService.
  - Logging on failure at WARNING level for observability without noise.

Usage:
    from services.notification_helpers import notify_project_created

    # Inside any service function, after db.commit():
    notify_project_created(db, project, user_id="admin")
"""

import logging
from typing import Optional, List, Dict, Any
from uuid import UUID

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


# ════════════════════════════════════════════════════════════════════════════
# Username resolution
# ════════════════════════════════════════════════════════════════════════════

def resolve_username(db: Session, user_id: str) -> str:
    """Resolve a user UUID to username. Returns user_id unchanged if not a UUID."""
    try:
        from src.models.user_models import User
        import uuid as _uuid
        _uuid.UUID(user_id)  # validate it's a UUID
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            return user.username
    except (ValueError, Exception):
        pass
    return user_id


# ════════════════════════════════════════════════════════════════════════════
# Internal plumbing
# ════════════════════════════════════════════════════════════════════════════

def _send(db: Session, **kwargs) -> None:
    """
    Create a single in-app notification via NotificationService._safe_create,
    then dispatch to external channels (email, Teams) asynchronously.

    All kwargs are forwarded to _safe_create (severity, event_type, title,
    message, recipients, priority, icon, action_url, project_id, etc.).

    Catches *all* exceptions so the caller is never disrupted.
    """
    try:
        from services.notification_service import NotificationService
        svc = NotificationService(db)
        notification = svc._safe_create(**kwargs)

        # Dispatch email notifications asynchronously
        if notification:
            _dispatch_email(db, notification, kwargs.get("event_type", ""))
    except Exception as exc:
        logger.warning(
            "notification_helpers._send failed for event=%s: %s",
            kwargs.get("event_type", "UNKNOWN"), exc,
        )


def _dispatch_email(db: Session, notification, event_type: str) -> None:
    """
    Enqueue email delivery for each eligible recipient.

    For each recipient username in the notification, checks:
      1. User exists and has an email address
      2. User's notification preferences have email_enabled=True
      3. Per-event override allows email for this event type

    Silently skips if SMTP is not configured.
    """
    try:
        from services.email_notification_service import EmailNotificationService
        email_svc = EmailNotificationService(db)
        if not email_svc.is_configured():
            return

        from services.notification_service import NotificationService
        from src.models.user_models import User
        from src.workers.tasks.email_tasks import deliver_email_notification

        notif_svc = NotificationService(db)
        recipients = notification.recipients or []

        for recipient in recipients:
            username = recipient.get("username")
            if not username:
                continue

            user = db.query(User).filter(User.username == username).first()
            if not user or not user.email:
                continue

            if notif_svc.should_notify(str(user.id), event_type, "email"):
                deliver_email_notification.delay(str(notification.id), str(user.id))

    except Exception as exc:
        logger.warning("_dispatch_email failed for notification %s: %s",
                        getattr(notification, "id", "?"), exc)


def _str_id(value) -> Optional[str]:
    """Safely coerce a UUID / str / None to str for FK fields."""
    if value is None:
        return None
    return str(value)


# ════════════════════════════════════════════════════════════════════════════
# Project lifecycle
# ════════════════════════════════════════════════════════════════════════════

def notify_project_created(
    db: Session,
    project,
    user_id: str,
) -> None:
    """Notify after a new project is created.

    Args:
        db: Platform DB session (already committed).
        project: The Project ORM instance.
        user_id: Username of the creator.
    """
    try:
        _send(
            db,
            severity="info",
            event_type="PROJECT_CREATED",
            title="New project created",
            message=(
                f'Project "{project.project_name}" ({project.project_code}) '
                f"has been created by {user_id}."
            ),
            recipients=[
                {"username": user_id, "role": "initiator"},
                {"role": "project_admin"},
            ],
            priority="normal",
            icon="folder-plus",
            action_url=f"/projects/{project.id}",
            project_id=UUID(str(project.id)),
            created_by=user_id,
        )
    except Exception as exc:
        logger.warning("notify_project_created failed: %s", exc)


def notify_project_updated(
    db: Session,
    project,
    user_id: str,
    changed_fields: Optional[List[str]] = None,
) -> None:
    """Notify after a project is updated.

    Args:
        db: Platform DB session (already committed).
        project: The Project ORM instance.
        user_id: Username of the updater.
        changed_fields: Optional list of field names that were changed.
    """
    try:
        detail = ""
        if changed_fields:
            detail = f" Fields changed: {', '.join(changed_fields)}."
        _send(
            db,
            severity="info",
            event_type="PROJECT_UPDATED",
            title="Project updated",
            message=(
                f'Project "{project.project_name}" ({project.project_code}) '
                f"has been updated by {user_id}.{detail}"
            ),
            recipients=[{"role": "project_admin"}],
            priority="normal",
            icon="folder-edit",
            action_url=f"/projects/{project.id}",
            project_id=UUID(str(project.id)),
            created_by=user_id,
        )
    except Exception as exc:
        logger.warning("notify_project_updated failed: %s", exc)


# ════════════════════════════════════════════════════════════════════════════
# Batch lifecycle
# ════════════════════════════════════════════════════════════════════════════

def notify_batch_created(
    db: Session,
    batch,
    user_id: str,
) -> None:
    """Notify after a new batch is created.

    Args:
        db: Platform DB session (already committed).
        batch: The Batch ORM instance.
        user_id: Username of the creator.
    """
    try:
        batch_name = getattr(batch, "batch_name", None) or getattr(batch, "name", "Unknown")
        _send(
            db,
            severity="info",
            event_type="BATCH_CREATED",
            title="Batch created",
            message=(
                f'Batch "{batch_name}" has been created by {user_id}.'
            ),
            recipients=[
                {"username": user_id, "role": "initiator"},
                {"role": "project_admin"},
            ],
            priority="normal",
            icon="package-plus",
            action_url=f"/projects/{batch.project_id}/batches/{batch.id}",
            project_id=UUID(str(batch.project_id)) if batch.project_id else None,
            created_by=user_id,
        )
    except Exception as exc:
        logger.warning("notify_batch_created failed: %s", exc)


def notify_batch_status_changed(
    db: Session,
    batch,
    old_status: str,
    new_status: str,
    user_id: str,
) -> None:
    """Notify when a batch status changes.

    Args:
        db: Platform DB session (already committed).
        batch: The Batch ORM instance.
        old_status: Previous status value.
        new_status: New status value.
        user_id: Username who triggered the change.
    """
    try:
        batch_name = getattr(batch, "batch_name", None) or getattr(batch, "name", "Unknown")
        _send(
            db,
            severity="info",
            event_type="BATCH_STATUS_CHANGED",
            title="Batch status changed",
            message=(
                f'Batch "{batch_name}" status changed '
                f"from {old_status} to {new_status} by {user_id}."
            ),
            recipients=[{"role": "project_admin"}],
            priority="normal",
            icon="package",
            action_url=f"/projects/{batch.project_id}/batches/{batch.id}",
            project_id=UUID(str(batch.project_id)) if batch.project_id else None,
            created_by=user_id,
        )
    except Exception as exc:
        logger.warning("notify_batch_status_changed failed: %s", exc)


def notify_batch_deleted(
    db: Session,
    batch_name: str,
    project_id,
    user_id: str,
) -> None:
    """Notify after a batch is deleted.

    Args:
        db: Platform DB session (already committed).
        batch_name: Name of the deleted batch.
        project_id: UUID of the parent project.
        user_id: Username who performed the deletion.
    """
    try:
        _send(
            db,
            severity="warning",
            event_type="BATCH_STATUS_CHANGED",
            title="Batch deleted",
            message=f'Batch "{batch_name}" has been deleted by {user_id}.',
            recipients=[{"role": "project_admin"}],
            priority="normal",
            icon="package-x",
            action_url=f"/projects/{project_id}",
            project_id=UUID(str(project_id)) if project_id else None,
            created_by=user_id,
        )
    except Exception as exc:
        logger.warning("notify_batch_deleted failed: %s", exc)


# ════════════════════════════════════════════════════════════════════════════
# File operations
# ════════════════════════════════════════════════════════════════════════════

def notify_file_uploaded(
    db: Session,
    file_record,
    uploaded_by_user_id: str,
) -> None:
    """Notify after a file is uploaded successfully.

    Args:
        db: Platform DB session (already committed).
        file_record: The FileCatalog or File ORM instance.
        uploaded_by_user_id: Username of the uploader.
    """
    try:
        filename = (
            getattr(file_record, "original_filename", None)
            or getattr(file_record, "filename", "Unknown file")
        )
        project_id = getattr(file_record, "project_id", None)
        file_id = str(getattr(file_record, "file_id", None) or file_record.id)
        batch_name = getattr(file_record, "batch_name", None) or ""
        size_mb = getattr(file_record, "file_size_mb", None)

        size_detail = f" ({size_mb:.1f} MB)" if size_mb else ""
        batch_detail = f' to batch "{batch_name}"' if batch_name else ""

        _send(
            db,
            severity="info",
            event_type="FILE_UPLOADED",
            title="File uploaded",
            message=(
                f'File "{filename}"{size_detail} uploaded{batch_detail} '
                f"by {uploaded_by_user_id}."
            ),
            recipients=[
                {"username": uploaded_by_user_id, "role": "initiator"},
                {"role": "project_admin"},
            ],
            priority="normal",
            icon="upload",
            action_url=f"/projects/{project_id}/files/{file_id}" if project_id else None,
            project_id=UUID(str(project_id)) if project_id else None,
            created_by=uploaded_by_user_id,
        )
    except Exception as exc:
        logger.warning("notify_file_uploaded failed: %s", exc)


def notify_file_processing_complete(
    db: Session,
    file_record,
    record_count: int,
    user_id: str,
) -> None:
    """Notify after file processing (profiling) completes.

    Args:
        db: Platform DB session (already committed).
        file_record: The FileCatalog or File ORM instance.
        record_count: Number of records processed.
        user_id: Username who initiated the processing.
    """
    try:
        filename = (
            getattr(file_record, "original_filename", None)
            or getattr(file_record, "filename", "Unknown file")
        )
        project_id = getattr(file_record, "project_id", None)
        file_id = str(getattr(file_record, "file_id", None) or file_record.id)

        _send(
            db,
            severity="success",
            event_type="FILE_PROCESSING_COMPLETE",
            title="Processing complete",
            message=(
                f'File "{filename}" processed successfully. '
                f"{record_count:,} records profiled."
            ),
            recipients=[
                {"username": user_id},
                {"role": "project_admin"},
            ],
            priority="normal",
            icon="check-circle",
            action_url=f"/projects/{project_id}/files/{file_id}" if project_id else None,
            project_id=UUID(str(project_id)) if project_id else None,
            created_by="system",
        )
    except Exception as exc:
        logger.warning("notify_file_processing_complete failed: %s", exc)


def notify_file_processing_failed(
    db: Session,
    file_record,
    error_message: str,
    user_id: str,
) -> None:
    """Notify when file processing fails.

    Args:
        db: Platform DB session (already committed).
        file_record: The FileCatalog or File ORM instance.
        error_message: Description of the failure.
        user_id: Username who initiated the processing.
    """
    try:
        filename = (
            getattr(file_record, "original_filename", None)
            or getattr(file_record, "filename", "Unknown file")
        )
        project_id = getattr(file_record, "project_id", None)
        file_id = str(getattr(file_record, "file_id", None) or file_record.id)

        _send(
            db,
            severity="error",
            event_type="FILE_PROCESSING_FAILED",
            title="Processing failed",
            message=f'File "{filename}" processing failed: {error_message}',
            recipients=[
                {"username": user_id},
                {"role": "project_admin"},
            ],
            priority="high",
            icon="alert-circle",
            action_url=f"/projects/{project_id}/files/{file_id}" if project_id else None,
            project_id=UUID(str(project_id)) if project_id else None,
            created_by="system",
        )
    except Exception as exc:
        logger.warning("notify_file_processing_failed failed: %s", exc)


# ════════════════════════════════════════════════════════════════════════════
# Async task completion (cleaning, transformation, OSM validation)
# ════════════════════════════════════════════════════════════════════════════

# Maps task_type keys to human labels, event types, and icons.
_TASK_META = {
    "data_cleaning": {
        "label": "Data cleaning",
        "success_event": "DATA_CLEANING_COMPLETED",
        "failure_event": "DATA_CLEANING_FAILED",
        "success_icon": "sparkles",
        "failure_icon": "alert-triangle",
    },
    "transformation": {
        "label": "Transformation",
        "success_event": "FILE_PROCESSING_COMPLETE",
        "failure_event": "FILE_PROCESSING_FAILED",
        "success_icon": "wand-2",
        "failure_icon": "alert-triangle",
    },
    "osm_validation": {
        "label": "OSM address validation",
        "success_event": "OSM_VALIDATION_COMPLETED",
        "failure_event": "OSM_VALIDATION_FAILED",
        "success_icon": "map-pin-check",
        "failure_icon": "map-pin-off",
    },
    "oracle_load": {
        "label": "Oracle Fusion load",
        "success_event": "LOAD_COMPLETED",
        "failure_event": "LOAD_FAILED",
        "success_icon": "database",
        "failure_icon": "database-off",
    },
    "file_promotion": {
        "label": "File promotion",
        "success_event": "FILE_PROMOTION_COMPLETED",
        "failure_event": "FILE_PROMOTION_FAILED",
        "success_icon": "database",
        "failure_icon": "database-off",
    },
}

_DEFAULT_TASK_META = {
    "label": "Task",
    "success_event": "FILE_PROCESSING_COMPLETE",
    "failure_event": "FILE_PROCESSING_FAILED",
    "success_icon": "check-circle",
    "failure_icon": "alert-circle",
}


def notify_task_completed(
    db: Session,
    task_type: str,
    task_id: str,
    result_summary: str,
    user_id: str,
    *,
    project_id=None,
    file_id: Optional[str] = None,
    filename: Optional[str] = None,
) -> None:
    """Notify when an async task (cleaning / transform / OSM / load) succeeds.

    Args:
        db: Platform DB session.
        task_type: One of "data_cleaning", "transformation",
                   "osm_validation", "oracle_load", or a custom string.
        task_id: Celery task ID or execution UUID.
        result_summary: Human-readable summary of the result
                        (e.g. "42 records cleaned, 3 issues found").
        user_id: Username who triggered the task.
        project_id: Optional project UUID for FK link.
        file_id: Optional file UUID for the action URL.
        filename: Optional filename for the message.
    """
    try:
        meta = _TASK_META.get(task_type, _DEFAULT_TASK_META)
        label = meta["label"]
        file_detail = f' for "{filename}"' if filename else ""

        action_url = None
        if project_id and file_id:
            action_url = f"/projects/{project_id}/files/{file_id}"
        elif project_id:
            action_url = f"/projects/{project_id}"

        _send(
            db,
            severity="success",
            event_type=meta["success_event"],
            title=f"{label} complete",
            message=f"{label}{file_detail} completed successfully. {result_summary}",
            recipients=[
                {"username": user_id},
                {"role": "project_admin"},
            ],
            priority="normal",
            icon=meta["success_icon"],
            action_url=action_url,
            project_id=UUID(str(project_id)) if project_id else None,
            created_by="system",
        )
    except Exception as exc:
        logger.warning("notify_task_completed failed for %s: %s", task_type, exc)


def notify_task_failed(
    db: Session,
    task_type: str,
    task_id: str,
    error_message: str,
    user_id: str,
    *,
    project_id=None,
    file_id: Optional[str] = None,
    filename: Optional[str] = None,
) -> None:
    """Notify when an async task (cleaning / transform / OSM / load) fails.

    Args:
        db: Platform DB session.
        task_type: One of "data_cleaning", "transformation",
                   "osm_validation", "oracle_load", or a custom string.
        task_id: Celery task ID or execution UUID.
        error_message: Description of the failure.
        user_id: Username who triggered the task.
        project_id: Optional project UUID for FK link.
        file_id: Optional file UUID for the action URL.
        filename: Optional filename for the message.
    """
    try:
        meta = _TASK_META.get(task_type, _DEFAULT_TASK_META)
        label = meta["label"]
        file_detail = f' for "{filename}"' if filename else ""

        # Truncate long error messages for the notification body.
        truncated = error_message[:300] + "…" if len(error_message) > 300 else error_message

        action_url = None
        if project_id and file_id:
            action_url = f"/projects/{project_id}/files/{file_id}"
        elif project_id:
            action_url = f"/projects/{project_id}"

        _send(
            db,
            severity="error",
            event_type=meta["failure_event"],
            title=f"{label} failed",
            message=f"{label}{file_detail} failed: {truncated}",
            recipients=[
                {"username": user_id},
                {"role": "project_admin"},
            ],
            priority="high",
            icon=meta["failure_icon"],
            action_url=action_url,
            project_id=UUID(str(project_id)) if project_id else None,
            created_by="system",
        )
    except Exception as exc:
        logger.warning("notify_task_failed failed for %s: %s", task_type, exc)


# ════════════════════════════════════════════════════════════════════════════
# Sign-off workflow
# ════════════════════════════════════════════════════════════════════════════

def notify_approval_requested(
    db: Session,
    approval_type: str,
    item_id,
    requester_id: str,
    approver_ids: Optional[List[str]] = None,
    *,
    project_id=None,
    title_detail: Optional[str] = None,
) -> None:
    """Notify when an approval / sign-off is requested.

    Works for both sign-off stages and decision approvals.

    Args:
        db: Platform DB session.
        approval_type: E.g. "SIGN_OFF", "DECISION", "MAPPING_APPROVAL".
        item_id: UUID of the sign-off or decision record.
        requester_id: Username of the person requesting approval.
        approver_ids: Optional list of usernames to notify directly.
                      If empty, falls back to role-based targeting.
        project_id: Optional project UUID for FK link.
        title_detail: Extra context for the title (e.g. stage name).
    """
    try:
        # Build recipient list
        recipients: List[Dict[str, Any]] = []
        if approver_ids:
            for uid in approver_ids:
                recipients.append({"username": uid})
        recipients.append({"role": "approver"})

        detail = f" — {title_detail}" if title_detail else ""

        # Determine entity-specific FK
        sign_off_id = None
        decision_id = None
        action_url = "/governance"
        if approval_type.upper() == "SIGN_OFF":
            sign_off_id = UUID(str(item_id))
            action_url = "/governance?tab=sign-offs"
        elif approval_type.upper() == "DECISION":
            decision_id = UUID(str(item_id))
            action_url = "/governance?tab=decisions"

        _send(
            db,
            severity="info",
            event_type=f"{approval_type.upper()}_REQUESTED"
                if not approval_type.upper().endswith("_REQUESTED")
                else approval_type.upper(),
            title=f"Approval requested{detail}",
            message=(
                f"{approval_type.replace('_', ' ').title()} approval requested "
                f"by {requester_id}.{detail}"
            ),
            recipients=recipients,
            priority="high",
            icon="clipboard-check",
            action_url=action_url,
            project_id=UUID(str(project_id)) if project_id else None,
            sign_off_id=sign_off_id,
            decision_id=decision_id,
            created_by=requester_id,
        )
    except Exception as exc:
        logger.warning("notify_approval_requested failed: %s", exc)


def notify_approval_completed(
    db: Session,
    approval_type: str,
    item_id,
    approved: bool,
    reviewer_id: str,
    *,
    project_id=None,
    title_detail: Optional[str] = None,
    rejection_reason: Optional[str] = None,
) -> None:
    """Notify when an approval / sign-off is resolved (approved or rejected).

    Args:
        db: Platform DB session.
        approval_type: E.g. "SIGN_OFF", "DECISION".
        item_id: UUID of the sign-off or decision record.
        approved: True if approved, False if rejected.
        reviewer_id: Username of the approver/rejector.
        project_id: Optional project UUID for FK link.
        title_detail: Extra context (e.g. stage name, decision title).
        rejection_reason: Required context when approved=False.
    """
    try:
        outcome = "approved" if approved else "rejected"
        severity = "success" if approved else "warning"
        icon = "check-circle-2" if approved else "x-circle"
        event_suffix = "APPROVED" if approved else "REJECTED"
        priority = "normal" if approved else "high"

        detail = f" — {title_detail}" if title_detail else ""
        reason = f" Reason: {rejection_reason}" if rejection_reason else ""

        sign_off_id = None
        decision_id = None
        action_url = "/governance"
        if approval_type.upper() == "SIGN_OFF":
            sign_off_id = UUID(str(item_id))
            action_url = "/governance?tab=sign-offs"
        elif approval_type.upper() == "DECISION":
            decision_id = UUID(str(item_id))
            action_url = "/governance?tab=decisions"

        _send(
            db,
            severity=severity,
            event_type=f"{approval_type.upper()}_{event_suffix}",
            title=f"{approval_type.replace('_', ' ').title()} {outcome}{detail}",
            message=(
                f"{approval_type.replace('_', ' ').title()} {outcome} "
                f"by {reviewer_id}.{detail}{reason}"
            ),
            recipients=[{"role": "project_admin"}],
            priority=priority,
            icon=icon,
            action_url=action_url,
            project_id=UUID(str(project_id)) if project_id else None,
            sign_off_id=sign_off_id,
            decision_id=decision_id,
            created_by=reviewer_id,
        )
    except Exception as exc:
        logger.warning("notify_approval_completed failed: %s", exc)


# ════════════════════════════════════════════════════════════════════════════
# Decision workflow
# ════════════════════════════════════════════════════════════════════════════

def notify_decision_submitted(
    db: Session,
    decision,
    user_id: str,
) -> None:
    """Notify when a decision is submitted for approval.

    Args:
        db: Platform DB session.
        decision: The Decision ORM instance.
        user_id: Username who submitted the decision.
    """
    try:
        _send(
            db,
            severity="info",
            event_type="DECISION_SUBMITTED",
            title="Decision pending approval",
            message=(
                f'Decision "{decision.title}" submitted for approval '
                f"by {user_id}."
            ),
            recipients=[
                {"role": "approver"},
                {"role": "project_admin"},
            ],
            priority="high",
            icon="scale",
            action_url="/governance?tab=decisions",
            project_id=UUID(str(decision.project_id)) if decision.project_id else None,
            decision_id=UUID(str(decision.id)),
            created_by=user_id,
        )
    except Exception as exc:
        logger.warning("notify_decision_submitted failed: %s", exc)


def notify_decision_implemented(
    db: Session,
    decision,
    user_id: str,
) -> None:
    """Notify when a decision is implemented.

    Args:
        db: Platform DB session.
        decision: The Decision ORM instance.
        user_id: Username who implemented the decision.
    """
    try:
        _send(
            db,
            severity="success",
            event_type="DECISION_IMPLEMENTED",
            title="Decision implemented",
            message=(
                f'Decision "{decision.title}" has been implemented '
                f"by {user_id}."
            ),
            recipients=[
                {"role": "project_admin"},
                {"role": "all"},
            ],
            priority="high",
            icon="gavel",
            action_url="/governance?tab=decisions",
            project_id=UUID(str(decision.project_id)) if decision.project_id else None,
            decision_id=UUID(str(decision.id)),
            created_by=user_id,
        )
    except Exception as exc:
        logger.warning("notify_decision_implemented failed: %s", exc)
