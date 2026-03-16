# Notification System Discovery Report

> Generated: 2026-02-07

## 1. Files Inventory

### Backend

| File | Layer | Status |
|------|-------|--------|
| `src/models/sign_off_models.py` (line 155) | SQLAlchemy Model | **Partial** — `Notification` class exists but is missing `title` and `decision_id` columns that the migration added |
| `schemas/notification.py` | Pydantic Schemas | **Complete** — enums, response/create/update/filter schemas all present |
| `schemas/notification._py` | Old backup | **Stale** — earlier version missing `NotificationTypeEnum` and `NotificationCreate`; should be deleted |
| `services/notification_service.py` | Business Logic | **Complete** — CRUD + governance-specific helpers (`notify_project_cancelled`, `notify_delete_eligible`) |
| `api/v1/endpoints/notifications.py` | FastAPI Routes | **Broken** — uses sync `get_db` instead of async `get_platform_db` |
| `services/__init__.py` (line 225) | Re-export | Wired — `NotificationService` is exported |
| `schemas/__init__.py` (line 683) | Re-export | Wired — notification schemas are exported |
| `src/models/__init__.py` (line 134, 410) | Re-export | Wired — `Notification` model is exported |

### Frontend

| File | Layer | Status |
|------|-------|--------|
| `frontend/src/components/NotificationBell.tsx` | UI Component | **Complete** — bell icon, dropdown panel, mark-read, click-to-navigate |
| `frontend/src/hooks/useNotifications.ts` | React Hooks | **Complete** — `useUnreadCount`, `useNotifications`, `useMarkAsRead`, `useProjectCancel` |
| `frontend/src/components/Header.tsx` (line 8, 67) | Integration | **Wired** — `<NotificationBell />` imported and rendered in the header |

### Migrations

| File | What it does | Status |
|------|-------------|--------|
| `migrations/versions/20260102_0005_workflow_reporting_v1.py` | Creates `notifications` table with original columns | **Applied** |
| `migrations/versions/20260205_0023_add_notification_inapp_fields.py` | Adds `is_read`, `read_at`, `read_by`, `priority`, `action_url`, `icon`, `title`, `decision_id` | **Exists** (apply status unknown) |

### Configuration

| File | Vars | Status |
|------|------|--------|
| `.env` / `.env.example` | `SLACK_WEBHOOK_URL`, `SLACK_CHANNEL`, `SLACK_USERNAME` | **Placeholder only** — values are `YOUR/WEBHOOK/URL`, no code reads them |

---

## 2. Database Tables

### Exists: `notifications`

Created by migration `0005`. Core columns:

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `notification_type` | VARCHAR(50) | EMAIL, WEBHOOK, SLACK, TEAMS, in_app |
| `event_type` | VARCHAR(50) | LOAD_COMPLETE, PROJECT_CANCELLED, etc. |
| `project_id` | UUID FK -> projects | nullable |
| `wave_id` | UUID FK -> waves | nullable |
| `load_job_id` | UUID FK -> oracle_load_jobs | nullable |
| `reconciliation_id` | UUID FK -> reconciliations | nullable |
| `sign_off_id` | UUID FK -> workflow_sign_offs | nullable |
| `recipients` | JSONB | |
| `subject` | VARCHAR(500) | |
| `message` | TEXT | |
| `status` | VARCHAR(20) | PENDING, SENT, FAILED |
| `sent_at` | DATETIME | |
| `error_message` | TEXT | |
| `request_payload` | JSONB | |
| `response_payload` | JSONB | |
| `retry_count` | INTEGER | default 0 |
| `max_retries` | INTEGER | default 3 |
| `created_at` | DATETIME | |
| `created_by` | VARCHAR(100) | |

Columns added by migration `0023` (may not be applied yet):

| Column | Type | Notes |
|--------|------|-------|
| `is_read` | BOOLEAN | default false |
| `read_at` | DATETIME | nullable |
| `read_by` | VARCHAR(100) | nullable |
| `priority` | VARCHAR(20) | default 'normal' |
| `action_url` | VARCHAR(500) | nullable |
| `icon` | VARCHAR(50) | default 'info' |
| `title` | VARCHAR(200) | nullable |
| `decision_id` | UUID FK -> decisions | nullable |

### Missing tables

None — the notification system uses a single `notifications` table. No separate tables for preferences, templates, or delivery logs exist.

---

## 3. API Endpoints

### Exist (registered in router)

All under `/api/v1/notifications`, registered at `api/v1/router.py:439`.

| Method | Path | Purpose | Functional? |
|--------|------|---------|-------------|
| GET | `/` | List notifications (paginated, filtered) | No (see issues) |
| GET | `/unread-count` | Badge count for bell | No |
| GET | `/{notification_id}` | Get single notification | No |
| PUT | `/{notification_id}/read` | Mark one as read | No |
| PUT | `/mark-all-read` | Mark all as read for user | No |
| DELETE | `/{notification_id}` | Soft-delete (set status=DELETED) | No |

### Missing endpoints

| Endpoint | Why it's needed |
|----------|----------------|
| POST `/` | Create notification via API (schema `NotificationCreate` exists but no endpoint uses it) |
| GET `/preferences` | User notification preferences (schema `NotificationPreferences` exists but nothing uses it) |
| PUT `/preferences` | Update user notification preferences |

### Router wiring

The notification router **is** included in `api/v1/router.py`:

```python
# Line 96:  notifications is imported
# Line 439:  api_router.include_router(notifications.router, tags=["Notifications"])
```

---

## 4. Errors and Issues

### BUG 1: Endpoint uses wrong DB dependency

**File:** `api/v1/endpoints/notifications.py:15`

The endpoint imports `from src.core.database import get_db` and uses sync `Session`. The project standard is `get_platform_db` with `AsyncSession`. This is inconsistent with all other endpoints and will likely cause runtime errors or use a different session configuration.

```python
# Current (broken)
from src.core.database import get_db
db: Session = Depends(get_db)

# Should be
from src.core.database import get_platform_db
db: AsyncSession = Depends(get_platform_db)
```

### BUG 2: Model missing two columns that the migration adds

**File:** `src/models/sign_off_models.py:155-224`

Migration `0023` adds `title` (VARCHAR 200) and `decision_id` (UUID FK) to the database table, but the `Notification` model class **does not declare** these columns. SQLAlchemy will not map them.

The service works around this defensively:
```python
title=getattr(notification, 'title', None)        # always returns None
decision_id=getattr(notification, 'decision_id', None)  # always returns None
```

**Fix:** Add `title` and `decision_id` as `Column()` declarations on the model.

### BUG 3: `project_service.py` calls instance method as class method

**Files:** `services/project_service.py:295` and `services/project_service.py:521`

```python
# Current (broken) - calls instance method on the class
NotificationService.create_notification(db=db, ...)

# Should be - instantiate first, then call
NotificationService(db).create_notification(...)
```

`create_notification` takes `self` as its first parameter. Calling it on the class means `db` is passed as `self`, and all subsequent arguments are shifted. This raises a `TypeError` every time, caught silently by the `except` block. **No notifications are ever created from project cancel/delete.**

### BUG 4: Mismatched `recipients` format

**File:** `services/project_service.py:310, 533`

The project service passes:
```python
recipients={"to": ["super_user"]}    # a dict
recipients={"to": ["all"]}           # a dict
```

But `NotificationService.create_notification()` expects:
```python
recipients: List[dict]  # e.g. [{"username": "admin", "role": "super_user"}]
```

And the query layer filters by:
```python
Notification.recipients.contains([{"username": username}])
```

Even if Bug 3 were fixed, the wrong format means notifications would be created but **never found** by the query because the JSONB structure doesn't match the filter.

### BUG 5: No Slack, email, or webhook delivery code

The `.env` defines `SLACK_WEBHOOK_URL`, `SLACK_CHANNEL`, `SLACK_USERNAME` and the schema defines `NotificationTypeEnum` with `EMAIL` and `BOTH` delivery types, but:

- No code reads these env vars
- No HTTP client sends Slack webhooks
- No email sending code exists (no SMTP config, no email library)
- The `request_payload` / `response_payload` / `retry_count` columns on the model are never populated

The notification system is **in-app only**. All external delivery channels are stubs.

### BUG 6: No Celery task for scheduled notifications

`NotificationService.notify_delete_eligible()` exists and its docstring says it should be "triggered by a scheduled task / Celery beat", but no such Celery task or beat schedule exists in `src/workers/`.

The 24-hour cooling-off period for project deletion has no automated notification when it expires.

### BUG 7: `decision_service.py` has zero notification integration

The schema defines event types for decisions (`DECISION_CREATED`, `DECISION_APPROVED`, `DECISION_REJECTED`) but `services/decision_service.py` contains no notification calls at all.

---

## 5. Summary

| Area | Verdict |
|------|---------|
| Database table | Exists. Migration for in-app fields exists but model is out of sync. |
| Model | Partial — missing `title` and `decision_id` columns. |
| Schemas | Complete and well-structured. |
| Service | Complete API, but never successfully called due to bugs in callers. |
| Endpoints | Wired in router, but use wrong DB dependency pattern. |
| Frontend bell | Built and rendered in Header. Will show 0 forever because no notifications are created. |
| Project cancel/delete notifications | Broken — wrong call pattern + wrong recipients format. |
| Decision notifications | Not implemented. |
| Slack/email delivery | Not implemented — env config only. |
| Celery scheduled notifications | Not implemented. |

**Bottom line:** The full scaffolding exists across all layers (model, schema, service, endpoint, frontend), but the system is non-functional. Zero notifications are ever successfully created due to Bugs 3 and 4. Even if notifications were created, the endpoint would likely fail due to Bug 1. The frontend bell will always display an empty state.
