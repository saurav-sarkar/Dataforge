# Notification System Architecture — DataForge AI

> Version: 1.1
> Date: 2026-02-07
> Status: Design (not yet implemented)

---

## Table of Contents

1. [Overview](#1-overview)
2. [Current State & Bugs](#2-current-state--bugs)
3. [Database Schema](#3-database-schema)
4. [API Endpoints](#4-api-endpoints)
5. [Service Layer](#5-service-layer)
6. [Frontend Components](#6-frontend-components)
7. [Integration Points](#7-integration-points)
8. [Future Phases](#8-future-phases)
9. [Implementation Sequence](#9-implementation-sequence)

---

## 1. Overview

### Goals

**Phase 1 (build now):** In-app notifications — bell icon with unread badge, dropdown panel, mark-as-read, auto-generated on key platform events.

**Phase 2 (design for, don't build):** Slack webhooks, email delivery, real-time WebSocket push.

### Design Principles

- **Non-blocking** — Notification creation must never fail the parent operation. All calls are wrapped in try/except with logging.
- **Single table** — The existing `notifications` table already supports in-app + future delivery channels. No need for a second table for in-app vs external.
- **JSONB recipients** — Flexible recipient targeting using PostgreSQL JSONB `contains()` queries.
- **Polling first, WebSocket later** — Frontend polls `/unread-count` every 30 seconds (already built). WebSocket upgrade is Phase 2.

---

## 2. Current State & Bugs

The full scaffolding exists across all layers but is **non-functional**. See `docs/notifications-discovery.md` for the complete audit. Summary of bugs to fix before any new work:

| # | Bug | File | Fix |
|---|-----|------|-----|
| 1 | Endpoint uses sync `get_db` instead of `get_platform_db` | `api/v1/endpoints/notifications.py` | Switch to `get_platform_db` with correct session type |
| 2 | Model missing `title` and `decision_id` columns | `src/models/sign_off_models.py:155` | Add `Column()` declarations to match migration 0023 |
| 3 | Service called as class method instead of instance | `services/project_service.py:295,521` | Change `NotificationService.create_notification(db=db, ...)` → `NotificationService(db).create_notification(...)` |
| 4 | Wrong `recipients` format | `services/project_service.py:310,533` | Change `{"to": ["super_user"]}` → `[{"username": "system", "role": "super_user"}]` |
| 5 | Migration 0023 may not be applied | `migrations/versions/20260205_0023_...` | Run `alembic upgrade head` |
| 6 | `notification._py` stale backup file | `schemas/notification._py` | Delete it |

**These 6 fixes are Step 1 of implementation.** Everything else builds on a working foundation.

---

## 3. Database Schema

### 3.1 `notifications` table (EXISTS — patch model only)

The table already exists via migration 0005, with in-app columns added by migration 0023. **One new migration is needed** to add the `severity` column. The SQLAlchemy model must also be aligned with the columns from migration 0023 (`title`, `decision_id`) that were never added to the model class.

Columns after migration 0023 is applied:

| Column | Type | Default | Nullable | Index | Notes |
|--------|------|---------|----------|-------|-------|
| `id` | UUID | `uuid4` | NO | PK | |
| `notification_type` | VARCHAR(50) | `in_app` | NO | | **PostgreSQL ENUM enforced via CHECK constraint.** Values: `in_app`, `email`, `slack`, `webhook`. See §3.4 |
| `severity` | VARCHAR(20) | `info` | NO | YES | **NEW column (requires migration).** Enum: `info`, `success`, `warning`, `error`. See §3.4 |
| `event_type` | VARCHAR(50) | — | NO | YES | See §3.3 for enum values |
| `project_id` | UUID | — | YES | YES | FK → `projects.id` CASCADE |
| `wave_id` | UUID | — | YES | | FK → `waves.id` CASCADE |
| `load_job_id` | UUID | — | YES | | FK → `oracle_load_jobs.id` SET NULL |
| `reconciliation_id` | UUID | — | YES | | FK → `reconciliations.id` SET NULL |
| `sign_off_id` | UUID | — | YES | | FK → `workflow_sign_offs.id` SET NULL |
| `decision_id` | UUID | — | YES | | FK → `decisions.id` SET NULL |
| `recipients` | JSONB | — | NO | GIN | `[{"username":"admin","role":"super_user"}]` |
| `subject` | VARCHAR(500) | — | YES | | Email subject / notification summary |
| `title` | VARCHAR(200) | — | YES | | Short title for bell dropdown |
| `message` | TEXT | — | NO | | Full notification body |
| `status` | VARCHAR(20) | `PENDING` | NO | YES | `PENDING`, `SENT`, `FAILED`, `DELETED` |
| `is_read` | BOOLEAN | `false` | NO | YES | In-app read state |
| `read_at` | DATETIME | — | YES | | When marked read |
| `read_by` | VARCHAR(100) | — | YES | | Who marked read |
| `priority` | VARCHAR(20) | `normal` | NO | YES | `low`, `normal`, `high`, `urgent` |
| `action_url` | VARCHAR(500) | — | YES | | Frontend route for click-through |
| `icon` | VARCHAR(50) | `info` | NO | | Lucide icon name |
| `sent_at` | DATETIME | — | YES | | When delivered (external channels) |
| `error_message` | TEXT | — | YES | | Delivery error (external channels) |
| `request_payload` | JSONB | — | YES | | Outbound payload (external channels) |
| `response_payload` | JSONB | — | YES | | Delivery response (external channels) |
| `retry_count` | INTEGER | `0` | NO | | Current retry count |
| `max_retries` | INTEGER | `3` | NO | | Max delivery retries |
| `created_at` | DATETIME | `now()` | NO | YES | Ordered by this |
| `created_by` | VARCHAR(100) | `system` | NO | | Who triggered the notification |

### 3.2 `notification_preferences` table (NEW — requires migration)

User-level settings for notification delivery. Platform DB.

| Column | Type | Default | Nullable | Notes |
|--------|------|---------|----------|-------|
| `id` | UUID | `uuid4` | NO | PK |
| `user_id` | UUID | — | NO | FK → `users.id` CASCADE, UNIQUE |
| `in_app_enabled` | BOOLEAN | `true` | NO | Master toggle for in-app |
| `email_enabled` | BOOLEAN | `false` | NO | Phase 2 — master toggle for email |
| `slack_enabled` | BOOLEAN | `false` | NO | Phase 2 — master toggle for Slack |
| `quiet_hours_start` | TIME | — | YES | Phase 2 — suppress non-urgent during window |
| `quiet_hours_end` | TIME | — | YES | Phase 2 |
| `event_overrides` | JSONB | `{}` | NO | Per-event-type overrides: `{"FILE_UPLOADED": {"in_app": false}}` |
| `created_at` | DATETIME | `now()` | NO | |
| `updated_at` | DATETIME | `now()` | NO | |

**Index:** UNIQUE on `user_id`.

**Migration file:** `migrations/versions/20260207_0025_add_notification_preferences.py`

```python
def upgrade():
    op.create_table(
        'notification_preferences',
        sa.Column('id', sa.UUID(), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', sa.UUID(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('in_app_enabled', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('email_enabled', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('slack_enabled', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('quiet_hours_start', sa.Time(), nullable=True),
        sa.Column('quiet_hours_end', sa.Time(), nullable=True),
        sa.Column('event_overrides', JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )

def downgrade():
    op.drop_table('notification_preferences')
```

### 3.3 Enums

All enum fields use Python `str, Enum` classes in Pydantic schemas and SQLAlchemy models. The database stores them as VARCHAR with a CHECK constraint (not PostgreSQL native ENUM, to allow safe addition of new values via migration without `ALTER TYPE`).

#### `NotificationTypeEnum`

Delivery channel for the notification. Enforced in schema and model.

| Value | Description | Phase |
|-------|-------------|-------|
| `in_app` | In-app bell notification (default) | Phase 1 |
| `email` | Email via SMTP | Phase 2 (no SMTP configured yet) |
| `slack` | Slack webhook | Phase 2 |
| `webhook` | Generic outbound webhook | Phase 2 |

```python
class NotificationTypeEnum(str, Enum):
    IN_APP = "in_app"
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
```

#### `NotificationSeverityEnum`

Describes the nature/impact of the notification. Drives frontend styling (icon color, badge variant). Separate from `priority` which controls delivery urgency.

| Value | Color | Use Case |
|-------|-------|----------|
| `info` | Blue | Informational events — project created, file uploaded, entity assigned |
| `success` | Green | Successful completions — cleaning done, validation passed, load succeeded, sign-off approved |
| `warning` | Amber | Attention needed — project cancelled, sign-off rejected, decision rejected, batch status regressed |
| `error` | Red | Failures — processing failed, cleaning failed, validation failed, load failed |

```python
class NotificationSeverityEnum(str, Enum):
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
```

#### `NotificationPriorityEnum` (existing)

Controls delivery urgency and ordering. Already exists in `schemas/notification.py`.

| Value | Behavior |
|-------|----------|
| `low` | Batched, shown at bottom |
| `normal` | Standard delivery |
| `high` | Shown at top, may trigger push (Phase 2) |
| `urgent` | Always shown immediately, never suppressed by quiet hours |

### 3.4 Event Types (enum values for `event_type` column)

| Event Type | Trigger | Severity | Priority | Icon |
|------------|---------|----------|----------|------|
| `PROJECT_CREATED` | Project created | `info` | normal | `folder-plus` |
| `PROJECT_UPDATED` | Project fields changed | `info` | low | `folder-edit` |
| `PROJECT_CANCELLED` | Project cancelled | `warning` | high | `folder-x` |
| `PROJECT_DELETED` | Project deleted after cooling-off | `warning` | high | `trash-2` |
| `FILE_UPLOADED` | File upload completed | `info` | normal | `upload` |
| `FILE_PROCESSING_COMPLETE` | Profiling/processing finished | `success` | normal | `check-circle` |
| `FILE_PROCESSING_FAILED` | Processing error | `error` | high | `alert-circle` |
| `DATA_CLEANING_QUEUED` | Cleaning task queued | `info` | low | `loader` |
| `DATA_CLEANING_COMPLETED` | Cleaning finished successfully | `success` | normal | `sparkles` |
| `DATA_CLEANING_FAILED` | Cleaning error | `error` | high | `alert-triangle` |
| `OSM_VALIDATION_COMPLETED` | Address validation finished | `success` | normal | `map-pin` |
| `OSM_VALIDATION_FAILED` | Address validation error | `error` | high | `map-pin-off` |
| `BATCH_CREATED` | New batch created | `info` | low | `package-plus` |
| `BATCH_STATUS_CHANGED` | Batch status transition | `info` | normal | `package` |
| `WAVE_ENTITY_ASSIGNED` | Entity added to wave scope | `info` | normal | `link` |
| `WAVE_ENTITY_REMOVED` | Entity removed from wave scope | `warning` | normal | `unlink` |
| `WAVE_OPCO_ASSIGNED` | OpCo added to wave scope | `info` | normal | `building` |
| `WAVE_OPCO_REMOVED` | OpCo removed from wave scope | `warning` | normal | `building-2` |
| `SIGN_OFF_REQUESTED` | New sign-off request created | `info` | high | `clipboard-check` |
| `SIGN_OFF_APPROVED` | Sign-off approved | `success` | normal | `check-circle-2` |
| `SIGN_OFF_REJECTED` | Sign-off rejected | `warning` | high | `x-circle` |
| `DECISION_CREATED` | New governance decision | `info` | normal | `scale` |
| `DECISION_SUBMITTED` | Decision submitted for approval | `info` | high | `send` |
| `DECISION_APPROVED` | Decision approved | `success` | normal | `thumbs-up` |
| `DECISION_REJECTED` | Decision rejected | `warning` | high | `thumbs-down` |
| `DECISION_IMPLEMENTED` | Decision implemented | `success` | normal | `check-square` |
| `LOAD_COMPLETED` | Oracle Fusion load finished | `success` | high | `database` |
| `LOAD_FAILED` | Oracle Fusion load error | `error` | urgent | `database-off` |
| `DELETE_ELIGIBLE` | 24hr cooling-off expired | `warning` | high | `clock` |
| `SYSTEM_ALERT` | System-level alerts | `error` | urgent | `alert-octagon` |

---

## 4. API Endpoints

All under prefix `/api/v1/notifications`. All use `get_platform_db` for session injection.

### 4.1 Existing Endpoints (fix, don't recreate)

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| `GET` | `/` | List notifications for a user | Query: `username`, `is_read`, `severity`, `priority`, `event_type`, `project_id`, `skip`, `limit` | `NotificationListResponse` |
| `GET` | `/unread-count` | Badge count | Query: `username` | `UnreadCountResponse` `{"unread_count": 5}` |
| `GET` | `/{notification_id}` | Get single notification | Path: `notification_id` | `NotificationResponse` |
| `PUT` | `/{notification_id}/read` | Mark one as read | Query: `username` | `MarkReadResponse` |
| `PUT` | `/mark-all-read` | Mark all as read | Query: `username` | `MarkReadResponse` |
| `DELETE` | `/{notification_id}` | Soft-delete (status→DELETED) | Path: `notification_id` | 204 No Content |

### 4.2 New Endpoints

| Method | Path | Purpose | Request | Response |
|--------|------|---------|---------|----------|
| `GET` | `/preferences` | Get user notification preferences | Query: `user_id` | `NotificationPreferencesResponse` |
| `PUT` | `/preferences` | Update user notification preferences | Body: `NotificationPreferencesUpdate` | `NotificationPreferencesResponse` |

#### `GET /preferences`

```
GET /api/v1/notifications/preferences?user_id={uuid}

Response 200:
{
  "id": "uuid",
  "user_id": "uuid",
  "in_app_enabled": true,
  "email_enabled": false,
  "slack_enabled": false,
  "quiet_hours_start": null,
  "quiet_hours_end": null,
  "event_overrides": {},
  "created_at": "2026-02-07T10:00:00Z",
  "updated_at": "2026-02-07T10:00:00Z"
}

Response 404 → returns default preferences (auto-create on first access)
```

#### `PUT /preferences`

```
PUT /api/v1/notifications/preferences

Body:
{
  "user_id": "uuid",
  "in_app_enabled": true,
  "event_overrides": {
    "FILE_UPLOADED": { "in_app": false },
    "BATCH_CREATED": { "in_app": false }
  }
}

Response 200: NotificationPreferencesResponse
```

### 4.3 New / Updated Schemas

```python
# schemas/notification.py — additions and changes

# ─── Enums (NotificationTypeEnum already exists, add NotificationSeverityEnum) ───

class NotificationTypeEnum(str, Enum):
    """Delivery channel. Used in notification_type column."""
    IN_APP = "in_app"
    EMAIL = "email"          # Phase 2
    SLACK = "slack"          # Phase 2
    WEBHOOK = "webhook"      # Phase 2


class NotificationSeverityEnum(str, Enum):
    """Event severity. Drives frontend color/icon styling."""
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


# ─── Update existing NotificationCreate to use enums ───

class NotificationCreate(BaseModel):
    notification_type: NotificationTypeEnum = NotificationTypeEnum.IN_APP
    severity: NotificationSeverityEnum = NotificationSeverityEnum.INFO
    event_type: str
    title: Optional[str] = None
    message: str
    recipients: List[dict]
    priority: NotificationPriority = NotificationPriority.NORMAL
    # ... other fields unchanged


# ─── Update existing NotificationResponse to include severity ───

class NotificationResponse(BaseModel):
    id: UUID
    notification_type: str
    severity: str              # NEW
    event_type: str
    title: Optional[str]
    message: str
    # ... other existing fields
    model_config = ConfigDict(from_attributes=True)


# ─── Update existing NotificationFilter to include severity ───

class NotificationFilter(BaseModel):
    is_read: Optional[bool] = None
    severity: Optional[NotificationSeverityEnum] = None   # NEW
    priority: Optional[NotificationPriority] = None
    event_type: Optional[str] = None
    project_id: Optional[UUID] = None


# ─── Preferences schemas (new) ───

class NotificationPreferencesResponse(BaseModel):
    id: UUID
    user_id: UUID
    in_app_enabled: bool
    email_enabled: bool
    slack_enabled: bool
    quiet_hours_start: Optional[time] = None
    quiet_hours_end: Optional[time] = None
    event_overrides: dict = {}
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NotificationPreferencesUpdate(BaseModel):
    user_id: UUID
    in_app_enabled: Optional[bool] = None
    email_enabled: Optional[bool] = None
    slack_enabled: Optional[bool] = None
    quiet_hours_start: Optional[time] = None
    quiet_hours_end: Optional[time] = None
    event_overrides: Optional[dict] = None
```

---

## 5. Service Layer

### 5.1 `NotificationService` (EXISTS — fix + extend)

**File:** `services/notification_service.py`

The existing service has the right structure. Fixes needed:

1. Ensure `create_notification()` uses correct `recipients` format: `List[dict]` where each dict has `{"username": "...", "role": "..."}`.
2. Add `_check_preferences()` helper that queries `notification_preferences` before creating — skip if user has disabled the event type.
3. Add convenience methods for each domain.

#### Existing Methods (keep as-is after bug fixes)

```
get_notifications(username, filters) → NotificationListResponse
get_unread_count(username) → UnreadCountResponse
get_notification_by_id(notification_id) → Optional[Notification]
create_notification(notification_type: NotificationTypeEnum, severity: NotificationSeverityEnum, event_type, title, message, recipients, ...) → Notification
mark_as_read(notification_id, username) → MarkReadResponse
mark_all_as_read(username) → MarkReadResponse
delete_notification(notification_id) → bool
notify_project_cancelled(project_id, project_code, cancelled_by, reason)
notify_delete_eligible(project_id, project_code, cancelled_at)
```

#### New Convenience Methods to Add

Each method wraps `create_notification()` with domain-specific defaults. All follow the same pattern:

```python
def notify_<event>(self, *, project_id, <context_fields>, triggered_by) -> Optional[Notification]:
    """Create <event> notification. Non-blocking — logs warning on failure."""
    try:
        return self.create_notification(
            notification_type=NotificationTypeEnum.IN_APP,
            severity=NotificationSeverityEnum.<SEVERITY>,
            event_type="<EVENT_TYPE>",
            title="<Short title>",
            message="<Descriptive message>",
            recipients=[{"username": triggered_by, "role": "initiator"}],
            priority="<priority>",
            icon="<icon>",
            action_url="<frontend route>",
            project_id=project_id,
            created_by=triggered_by,
        )
    except Exception as e:
        logger.warning(f"Failed to create <event> notification: {e}")
        return None
```

| Method | Event Type | Severity | Recipients | Priority | Action URL |
|--------|------------|----------|------------|----------|------------|
| `notify_project_created` | `PROJECT_CREATED` | `info` | All project members | normal | `/projects/{id}` |
| `notify_project_updated` | `PROJECT_UPDATED` | `info` | All project members | low | `/projects/{id}` |
| `notify_file_uploaded` | `FILE_UPLOADED` | `info` | Uploader + project admins | normal | `/projects/{pid}/files/{fid}` |
| `notify_file_processing_complete` | `FILE_PROCESSING_COMPLETE` | `success` | Uploader | normal | `/projects/{pid}/files/{fid}` |
| `notify_file_processing_failed` | `FILE_PROCESSING_FAILED` | `error` | Uploader + project admins | high | `/projects/{pid}/files/{fid}` |
| `notify_cleaning_queued` | `DATA_CLEANING_QUEUED` | `info` | Requester | low | `/projects/{pid}/files/{fid}` |
| `notify_cleaning_completed` | `DATA_CLEANING_COMPLETED` | `success` | Requester + project admins | normal | `/projects/{pid}/files/{fid}` |
| `notify_cleaning_failed` | `DATA_CLEANING_FAILED` | `error` | Requester + project admins | high | `/projects/{pid}/files/{fid}` |
| `notify_osm_validation_completed` | `OSM_VALIDATION_COMPLETED` | `success` | Requester | normal | `/projects/{pid}/files/{fid}` |
| `notify_osm_validation_failed` | `OSM_VALIDATION_FAILED` | `error` | Requester + project admins | high | `/projects/{pid}/files/{fid}` |
| `notify_batch_created` | `BATCH_CREATED` | `info` | Project members | low | `/projects/{pid}/batches/{bid}` |
| `notify_batch_status_changed` | `BATCH_STATUS_CHANGED` | `info` | Batch owner + project admins | normal | `/projects/{pid}/batches/{bid}` |
| `notify_wave_entity_assigned` | `WAVE_ENTITY_ASSIGNED` | `info` | Project admins | normal | `/projects/{pid}/waves/{wid}` |
| `notify_wave_entity_removed` | `WAVE_ENTITY_REMOVED` | `warning` | Project admins | normal | `/projects/{pid}/waves/{wid}` |
| `notify_wave_opco_assigned` | `WAVE_OPCO_ASSIGNED` | `info` | Project admins | normal | `/projects/{pid}/waves/{wid}` |
| `notify_wave_opco_removed` | `WAVE_OPCO_REMOVED` | `warning` | Project admins | normal | `/projects/{pid}/waves/{wid}` |
| `notify_sign_off_requested` | `SIGN_OFF_REQUESTED` | `info` | Target signer | high | `/governance?tab=sign-offs` |
| `notify_sign_off_approved` | `SIGN_OFF_APPROVED` | `success` | Requester + project admins | normal | `/governance?tab=sign-offs` |
| `notify_sign_off_rejected` | `SIGN_OFF_REJECTED` | `warning` | Requester | high | `/governance?tab=sign-offs` |
| `notify_decision_created` | `DECISION_CREATED` | `info` | Project members | normal | `/governance?tab=decisions` |
| `notify_decision_submitted` | `DECISION_SUBMITTED` | `info` | Approvers | high | `/governance?tab=decisions` |
| `notify_decision_approved` | `DECISION_APPROVED` | `success` | Submitter | normal | `/governance?tab=decisions` |
| `notify_decision_rejected` | `DECISION_REJECTED` | `warning` | Submitter | high | `/governance?tab=decisions` |
| `notify_decision_implemented` | `DECISION_IMPLEMENTED` | `success` | Project admins | normal | `/governance?tab=decisions` |
| `notify_load_completed` | `LOAD_COMPLETED` | `success` | Project admins | high | `/projects/{pid}/loads/{lid}` |
| `notify_load_failed` | `LOAD_FAILED` | `error` | Project admins | urgent | `/projects/{pid}/loads/{lid}` |

### 5.2 `NotificationPreferencesService` (NEW)

**File:** `services/notification_preferences_service.py`

```python
class NotificationPreferencesService:
    def __init__(self, db: Session):
        self.db = db

    def get_preferences(self, user_id: UUID) -> NotificationPreferences:
        """Get or create default preferences for a user."""

    def update_preferences(self, user_id: UUID, updates: dict) -> NotificationPreferences:
        """Update user notification preferences."""

    def should_notify(self, user_id: UUID, event_type: str, channel: str = "in_app") -> bool:
        """Check if user should receive this notification type on this channel.
        Used by NotificationService before creating notifications."""
```

### 5.3 Notification Helper Pattern for Callers

Every service that triggers notifications follows this pattern:

```python
# At the END of the successful operation, after db.commit()
try:
    notification_svc = NotificationService(db)
    notification_svc.notify_<event>(
        project_id=project.id,
        # ... context fields
        triggered_by=user_id,
    )
except Exception as e:
    logger.warning(f"Notification failed (non-blocking): {e}")
```

Key rules:
- Notification call is AFTER the main `db.commit()` — never before.
- Wrapped in its own try/except — parent operation must succeed regardless.
- The `notify_*` method does its own internal commit for the notification record.

---

## 6. Frontend Components

### 6.1 Existing (fix, don't recreate)

| Component | File | Status | Fix Needed |
|-----------|------|--------|------------|
| `NotificationBell` | `frontend/src/components/NotificationBell.tsx` | Built | Minor — test with real data once backend bugs are fixed |
| `useNotifications` | `frontend/src/hooks/useNotifications.ts` | Built | Minor — verify hook error handling |
| `Header` integration | `frontend/src/components/Header.tsx` | Wired | None — `<NotificationBell />` already rendered |

### 6.2 New Components

#### `NotificationPreferencesPanel`

**File:** `frontend/src/pages/settings/NotificationPreferencesPanel.tsx`

Renders in the Settings page. Allows users to toggle notification types.

```
┌─────────────────────────────────────────────┐
│ Notification Preferences                     │
├─────────────────────────────────────────────┤
│ ☑ In-App Notifications (master toggle)       │
│                                              │
│ Event Settings:                              │
│ ┌───────────────────────────────┬──────────┐ │
│ │ Event                         │ In-App   │ │
│ ├───────────────────────────────┼──────────┤ │
│ │ Project created/updated       │ ☑        │ │
│ │ File uploaded                 │ ☑        │ │
│ │ File processing complete      │ ☑        │ │
│ │ File processing failed        │ ☑        │ │
│ │ Data cleaning complete/failed │ ☑        │ │
│ │ OSM validation complete/failed│ ☑        │ │
│ │ Batch status changes          │ ☐        │ │
│ │ Wave assignment changes       │ ☐        │ │
│ │ Sign-off requests/approvals   │ ☑        │ │
│ │ Decision workflow              │ ☑        │ │
│ │ Load complete/failed          │ ☑        │ │
│ └───────────────────────────────┴──────────┘ │
│                                              │
│ [Save Preferences]                           │
└─────────────────────────────────────────────┘
```

#### `NotificationList` (full page — optional, Phase 1b)

**File:** `frontend/src/pages/NotificationsPage.tsx`

Full-page view of all notifications with filtering, search, and bulk actions. The bell dropdown only shows the most recent ~10; this page shows the complete history.

- Route: `/notifications`
- Filters: severity, event type, priority, read/unread, date range, project
- Bulk actions: mark selected as read, delete selected

### 6.3 Hook Additions

Add to `frontend/src/hooks/useNotifications.ts`:

```typescript
// New hook for preferences
export function useNotificationPreferences(userId: string) {
  // GET /api/v1/notifications/preferences?user_id=...
  // Returns { preferences, loading, error, update, refetch }
}
```

---

## 7. Integration Points

This is the complete list of where to add `NotificationService` calls in existing code. Each entry shows the exact file, method, and placement.

### 7.1 Project Lifecycle

| File | Method | Line (approx) | Event | Placement |
|------|--------|---------------|-------|-----------|
| `services/project_service.py` | `create_project()` | After `db.commit()` at ~line 80 | `PROJECT_CREATED` | After project creation succeeds |
| `services/project_service.py` | `update_project()` | After `db.commit()` at ~line 190 | `PROJECT_UPDATED` | After update commits |
| `services/project_service.py` | `cancel_project()` | ~line 295 | `PROJECT_CANCELLED` | **Already exists — fix bugs 3 & 4** |
| `services/project_service.py` | `delete_project()` | ~line 521 | `PROJECT_DELETED` | **Already exists — fix bugs 3 & 4** |

### 7.2 File Operations

| File | Method | Line (approx) | Event | Placement |
|------|--------|---------------|-------|-----------|
| `services/file_catalog_service.py` | `upload_file()` | After MinIO upload + DB insert at ~line 300 | `FILE_UPLOADED` | After `db.commit()` |
| `services/file_catalog_service.py` | `update_processing_status()` | ~line 850 | `FILE_PROCESSING_COMPLETE` or `FILE_PROCESSING_FAILED` | Branch on `status` param after commit |

### 7.3 Data Cleaning

| File | Method | Line (approx) | Event | Placement |
|------|--------|---------------|-------|-----------|
| `services/data_cleaning_service.py` | `start_cleaning()` | After Celery task queued at ~line 80 | `DATA_CLEANING_QUEUED` | After task dispatch |
| `src/workers/tasks/data_cleaning/cleaning_tasks.py` | `clean_dataset_task()` | ~line 140 (success path) | `DATA_CLEANING_COMPLETED` | After orchestrator returns SUCCESS |
| `src/workers/tasks/data_cleaning/cleaning_tasks.py` | `clean_dataset_task()` | ~line 155 (failure path) | `DATA_CLEANING_FAILED` | In except block |

**Note:** Celery tasks run outside the request cycle. They need their own DB session:

```python
from src.core.database import get_platform_session_sync

with get_platform_session_sync() as db:
    NotificationService(db).notify_cleaning_completed(...)
```

### 7.4 OSM Validation

| File | Method | Line (approx) | Event | Placement |
|------|--------|---------------|-------|-----------|
| `src/workers/tasks/address_enrichment/osm_validation_tasks.py` | `osm_validate_task()` | ~line 970 (success) | `OSM_VALIDATION_COMPLETED` | After results saved to MinIO |
| `src/workers/tasks/address_enrichment/osm_validation_tasks.py` | `osm_validate_task()` | ~line 990 (failure) | `OSM_VALIDATION_FAILED` | In except block |

### 7.5 Batch Lifecycle

| File | Method | Line (approx) | Event | Placement |
|------|--------|---------------|-------|-----------|
| `services/batch_service.py` | `create_batch()` | After `db.commit()` at ~line 200 | `BATCH_CREATED` | After successful creation |
| `services/batch_service.py` | `update_batch()` | After `db.commit()` at ~line 380 | `BATCH_STATUS_CHANGED` | Only if `status` field changed |

### 7.6 Wave Assignments

| File | Method | Line (approx) | Event | Placement |
|------|--------|---------------|-------|-----------|
| `services/wave_entity_assignment_service.py` | `assign_entity()` | After `db.commit()` at ~line 160 | `WAVE_ENTITY_ASSIGNED` | After assignment created |
| `services/wave_entity_assignment_service.py` | `remove_entity()` | After `db.commit()` at ~line 290 | `WAVE_ENTITY_REMOVED` | After removal |
| `services/wave_entity_assignment_service.py` | `bulk_assign_entities()` | After `db.commit()` at ~line 220 | `WAVE_ENTITY_ASSIGNED` | Single notification for bulk (mention count in message) |
| `services/wave_opco_assignment_service.py` | `assign_opco()` | After `db.commit()` at ~line 130 | `WAVE_OPCO_ASSIGNED` | After assignment created |
| `services/wave_opco_assignment_service.py` | `remove_opco()` | After `db.commit()` at ~line 240 | `WAVE_OPCO_REMOVED` | After removal |
| `services/wave_opco_assignment_service.py` | `bulk_assign_opcos()` | After `db.commit()` at ~line 180 | `WAVE_OPCO_ASSIGNED` | Single notification for bulk |

### 7.7 Sign-Off Workflow

| File | Method | Line (approx) | Event | Placement |
|------|--------|---------------|-------|-----------|
| `services/sign_off_service.py` | `create_sign_off()` | After `db.commit()` at ~line 130 | `SIGN_OFF_REQUESTED` | After sign-off created |
| `services/sign_off_service.py` | `approve_sign_off()` | After `db.commit()` at ~line 210 | `SIGN_OFF_APPROVED` | After approval |
| `services/sign_off_service.py` | `reject_sign_off()` | After `db.commit()` at ~line 270 | `SIGN_OFF_REJECTED` | After rejection |

### 7.8 Decision Workflow

| File | Method | Line (approx) | Event | Placement |
|------|--------|---------------|-------|-----------|
| `services/decision_service.py` | `create_decision()` | After `db.commit()` at ~line 160 | `DECISION_CREATED` | After creation |
| `services/decision_service.py` | `submit_for_approval()` | After `db.commit()` at ~line 270 | `DECISION_SUBMITTED` | After status → PENDING_APPROVAL |
| `services/decision_service.py` | `approve_decision()` | After `db.commit()` at ~line 340 | `DECISION_APPROVED` or `DECISION_REJECTED` | Branch on `approved` param |
| `services/decision_service.py` | `implement_decision()` | After `db.commit()` at ~line 400 | `DECISION_IMPLEMENTED` | After status → IMPLEMENTED |

### 7.9 Oracle Fusion Load

| File | Method | Line (approx) | Event | Placement |
|------|--------|---------------|-------|-----------|
| `src/workers/tasks/oracle_fusion/load_tasks.py` | `execute_full_load()` | ~line 360 (success) | `LOAD_COMPLETED` | After execution status updated |
| `src/workers/tasks/oracle_fusion/load_tasks.py` | `execute_full_load()` | ~line 380 (failure) | `LOAD_FAILED` | In except block |

---

## 8. Future Phases (design only)

### 8.1 Phase 2: Slack Webhooks

**When:** After Phase 1 is stable and user preferences are in place.

**Architecture:**
- New column on `notification_preferences`: `slack_webhook_url` (per-user or per-project)
- New delivery method in `NotificationService`: `_deliver_slack(notification)`
- Uses `httpx` async client to POST to Slack webhook URL
- Payload follows Slack Block Kit format
- Retry logic uses existing `retry_count` / `max_retries` columns
- Failed deliveries logged to `error_message`, `response_payload` columns
- Celery task for async delivery: `tasks.notifications.deliver_slack`

### 8.2 Phase 2: Email Notifications via SMTP

**Current state:** No SMTP server is configured. The `.env` file has no SMTP variables. Email delivery is entirely a future feature — the schema and preferences table include `email_enabled` to prepare for it, but no sending code should be built until SMTP infrastructure is provisioned.

**Architecture (when SMTP is available):**
- New env vars to add to `.env` and `src/core/config.py`:
  ```
  SMTP_HOST=smtp.example.com
  SMTP_PORT=587
  SMTP_USE_TLS=true
  SMTP_USER=notifications@dataforge.ai
  SMTP_PASSWORD=<secret>
  SMTP_FROM_NAME=DataForge AI
  SMTP_FROM_EMAIL=notifications@dataforge.ai
  ```
- New config class: `SMTPConfig` in `src/core/config.py` that reads these env vars and exposes an `is_configured` property (returns `True` only if `SMTP_HOST` is set)
- New delivery method in `NotificationService`: `_deliver_email(notification)` — only called when `SMTPConfig.is_configured` is `True` and `notification_type` is `EMAIL`
- Library: `aiosmtplib` for async delivery within FastAPI request cycle, or `smtplib` inside a Celery task for background delivery (preferred for reliability)
- HTML email templates stored in `templates/email/` directory using Jinja2
- Template per event type with a shared base layout (header, footer, branding)
- Celery task: `tasks.notifications.deliver_email` — accepts `notification_id`, loads from DB, renders template, sends via SMTP, updates `status`/`sent_at`/`error_message`
- Retry: Uses existing `retry_count` / `max_retries` columns. On SMTP failure, increment `retry_count` and re-queue Celery task with exponential backoff
- Preference gating: Only send email if `notification_preferences.email_enabled` is `True` and the event type is not overridden with `{"email": false}`

**Implementation prerequisites:**
1. SMTP server provisioned and credentials available
2. `email_enabled` toggle working in preferences UI
3. At least one HTML email template created and tested

### 8.3 Phase 3: Real-time WebSocket Push

**Architecture:**
- FastAPI WebSocket endpoint: `ws://host/api/v1/ws/notifications`
- Connection authenticated via JWT token in query string
- Connection manager class maintains active connections per user
- On notification creation, push to connected WebSocket clients
- Frontend replaces 30-second polling with WebSocket listener
- Fallback: if WebSocket disconnects, revert to polling automatically
- Consider using Redis Pub/Sub for multi-worker broadcast

---

## 9. Implementation Sequence

### Step 1: Fix Existing Bugs + Add Severity Column (prerequisite)

**Files to modify:**
1. `src/models/sign_off_models.py` — Add `title`, `decision_id`, and `severity` columns to `Notification` model. Change `notification_type` to use `NotificationTypeEnum` enum validation.
2. `schemas/notification.py` — Add `NotificationSeverityEnum`. Update `NotificationTypeEnum` to include all four delivery channels. Add `severity` field to `NotificationCreate`, `NotificationResponse`, and `NotificationFilter`.
3. `api/v1/endpoints/notifications.py` — Switch from `get_db` to `get_platform_db`. Add `severity` query param to list endpoint.
4. `services/project_service.py` — Fix `NotificationService` instantiation (line 295, 521) and `recipients` format (line 310, 533)
5. Delete `schemas/notification._py` (stale backup)

**New migration:**
6. `migrations/versions/20260207_0026_add_notification_severity.py` — Add `severity` column (VARCHAR(20), default `'info'`, NOT NULL) with CHECK constraint on allowed values. Add index `idx_notifications_severity`.

**Run:**
7. `alembic upgrade head` to apply migrations 0023 + 0026

**Validation:** After this step, manually cancel a project and verify a notification row appears in the DB with `severity='warning'`, and the bell icon shows it.

### Step 2: Notification Preferences (new table + model + schema + service + endpoints)

**Files to create:**
1. `migrations/versions/20260207_0025_add_notification_preferences.py` — New migration
2. `src/models/notification_preferences.py` — SQLAlchemy model
3. Add model import to `src/models/__init__.py`

**Files to modify:**
1. `schemas/notification.py` — Add `NotificationPreferencesResponse`, `NotificationPreferencesUpdate`
2. `schemas/__init__.py` — Export new schemas
3. `services/notification_service.py` — Add `_check_preferences()` to `create_notification()`
4. Create `services/notification_preferences_service.py`
5. `services/__init__.py` — Export new service
6. `api/v1/endpoints/notifications.py` — Add `GET/PUT /preferences` endpoints

**Validation:** GET preferences returns defaults. PUT updates and persists. Disabling an event type prevents that notification from being created.

### Step 3: Add Notification Triggers — Core Workflows

Add `NotificationService` calls to the highest-value integration points first:

**Batch 3a — Project + File + Decisions (highest impact):**
1. `services/project_service.py` — `create_project`, `update_project`
2. `services/file_catalog_service.py` — `upload_file`, `update_processing_status`
3. `services/decision_service.py` — `create_decision`, `submit_for_approval`, `approve_decision`, `implement_decision`

**Batch 3b — Sign-off + Cleaning + Validation:**
4. `services/sign_off_service.py` — `create_sign_off`, `approve_sign_off`, `reject_sign_off`
5. `src/workers/tasks/data_cleaning/cleaning_tasks.py` — `clean_dataset_task` (success + failure)
6. `src/workers/tasks/address_enrichment/osm_validation_tasks.py` — `osm_validate_task` (success + failure)

**Batch 3c — Assignments + Batches (lower priority):**
7. `services/batch_service.py` — `create_batch`, `update_batch` (status changes only)
8. `services/wave_entity_assignment_service.py` — `assign_entity`, `remove_entity`, `bulk_assign_entities`
9. `services/wave_opco_assignment_service.py` — `assign_opco`, `remove_opco`, `bulk_assign_opcos`
10. `src/workers/tasks/oracle_fusion/load_tasks.py` — `execute_full_load` (success + failure)

**Validation per batch:** Trigger the operation, verify notification row in DB, verify bell shows it in frontend.

### Step 4: Frontend — Preferences Panel

**Files to create:**
1. `frontend/src/pages/settings/NotificationPreferencesPanel.tsx`
2. Add `useNotificationPreferences` hook to `frontend/src/hooks/useNotifications.ts`

**Files to modify:**
1. `frontend/src/pages/SettingsPage.tsx` — Add Notifications tab that renders `NotificationPreferencesPanel`

**Validation:** Settings page shows notification preferences. Toggling an event type and saving persists the change. Disabled events no longer generate bell notifications.

### Step 5: Frontend — Full Notifications Page (optional, Phase 1b)

**Files to create:**
1. `frontend/src/pages/NotificationsPage.tsx`

**Files to modify:**
1. `frontend/src/App.tsx` — Add route `/notifications`
2. `frontend/src/components/NotificationBell.tsx` — Add "View all" link at bottom of dropdown pointing to `/notifications`

---

## Appendix A: Recipients Format Convention

All recipients use a consistent JSONB array format:

```json
[
  {"username": "john.doe", "role": "project_admin"},
  {"username": "jane.smith", "role": "data_steward"}
]
```

**Special recipients:**

| Pattern | Meaning | Query |
|---------|---------|-------|
| `[{"username": "john.doe"}]` | Specific user | `recipients @> '[{"username":"john.doe"}]'` |
| `[{"role": "super_user"}]` | All users with role | `recipients @> '[{"role":"super_user"}]'` |
| `[{"role": "all"}]` | All users (broadcast) | `recipients @> '[{"role":"all"}]'` OR special-case in query |
| `[{"role": "project_admin", "project_id": "uuid"}]` | Project-scoped role | Requires app-level expansion |

The query layer in `NotificationService.get_notifications()` must handle all three patterns. Currently it filters by `Notification.recipients.contains([{"username": username}])`. For role-based and broadcast recipients, add an OR clause:

```python
or_(
    Notification.recipients.contains([{"username": username}]),
    Notification.recipients.contains([{"role": "all"}]),
    # Expand user's roles to match role-based recipients
)
```

## Appendix B: Notification Message Templates

Consistent message formatting for each event type. The `severity` column is set per event (see §3.4) and drives frontend styling.

| Event | Severity | Title | Message Template |
|-------|----------|-------|------------------|
| `PROJECT_CREATED` | `info` | New project created | `Project "{project_code}" has been created by {user}.` |
| `PROJECT_UPDATED` | `info` | Project updated | `Project "{project_code}" was updated by {user}.` |
| `PROJECT_CANCELLED` | `warning` | Project cancelled | `Project "{project_code}" has been cancelled by {user}. Reason: {reason}` |
| `FILE_UPLOADED` | `info` | File uploaded | `File "{filename}" uploaded to project "{project_code}", batch "{batch_name}".` |
| `FILE_PROCESSING_COMPLETE` | `success` | Processing complete | `File "{filename}" has been processed successfully. {record_count} records profiled.` |
| `FILE_PROCESSING_FAILED` | `error` | Processing failed | `File "{filename}" processing failed: {error_message}` |
| `DATA_CLEANING_COMPLETED` | `success` | Data cleaning complete | `Cleaning completed for "{filename}": {records_cleaned}/{total_records} records cleaned, {issues_found} issues found.` |
| `DATA_CLEANING_FAILED` | `error` | Data cleaning failed | `Cleaning failed for "{filename}": {error_message}` |
| `OSM_VALIDATION_COMPLETED` | `success` | Address validation complete | `Address validation completed for "{filename}": {matched}/{total} addresses matched.` |
| `OSM_VALIDATION_FAILED` | `error` | Address validation failed | `Address validation failed for "{filename}": {error_message}` |
| `BATCH_CREATED` | `info` | Batch created | `Batch "{batch_name}" created in project "{project_code}".` |
| `BATCH_STATUS_CHANGED` | `info` | Batch status changed | `Batch "{batch_name}" status changed from {old_status} to {new_status}.` |
| `WAVE_ENTITY_ASSIGNED` | `info` | Entity assigned to wave | `Entity type "{entity_name}" assigned to wave "{wave_name}".` |
| `WAVE_ENTITY_REMOVED` | `warning` | Entity removed from wave | `Entity type "{entity_name}" removed from wave "{wave_name}".` |
| `SIGN_OFF_REQUESTED` | `info` | Sign-off requested | `Sign-off requested for {stage} stage in project "{project_code}" by {user}.` |
| `SIGN_OFF_APPROVED` | `success` | Sign-off approved | `{stage} sign-off approved by {user} for project "{project_code}".` |
| `SIGN_OFF_REJECTED` | `warning` | Sign-off rejected | `{stage} sign-off rejected by {user}. Reason: {reason}` |
| `DECISION_CREATED` | `info` | New decision | `Decision "{title}" created in project "{project_code}" by {user}.` |
| `DECISION_SUBMITTED` | `info` | Decision pending approval | `Decision "{title}" submitted for approval by {user}.` |
| `DECISION_APPROVED` | `success` | Decision approved | `Decision "{title}" approved by {user}.` |
| `DECISION_REJECTED` | `warning` | Decision rejected | `Decision "{title}" rejected by {user}. Notes: {notes}` |
| `LOAD_COMPLETED` | `success` | Load completed | `Oracle Fusion load completed for project "{project_code}": {success_count}/{total_count} records loaded.` |
| `LOAD_FAILED` | `error` | Load failed | `Oracle Fusion load failed for project "{project_code}": {error_message}` |

## Appendix C: Severity vs Priority

These two fields serve distinct purposes and should not be confused:

| Aspect | `severity` | `priority` |
|--------|-----------|-----------|
| **Purpose** | Describes _what happened_ — the nature/impact of the event | Describes _how urgently_ to deliver it |
| **Values** | `info`, `success`, `warning`, `error` | `low`, `normal`, `high`, `urgent` |
| **Drives** | Frontend styling: icon color, badge variant, background tint | Delivery ordering, quiet-hours bypass, push behavior |
| **Example** | File upload completed → `success` (good outcome) | File upload completed → `normal` (no rush to deliver) |
| **Example** | Load failed → `error` (bad outcome) | Load failed → `urgent` (deliver immediately) |
| **Set by** | Event type (fixed mapping in §3.4) | Event type default, can be elevated per-notification |
| **Filterable** | Yes — `GET /notifications?severity=error` | Yes — `GET /notifications?priority=high` |
