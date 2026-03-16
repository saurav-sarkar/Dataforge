# Notification Triggers — Backend Integration

> Generated: 2026-02-07
> Covers: all notification trigger points wired across services, Celery tasks, and the helper utility.

---

## Architecture

```
Caller (service / task)
  │
  ▼
services/notification_helpers.py   ← fire-and-forget standalone functions
  │
  ▼
services/notification_service.py   ← NotificationService._safe_create()
  │
  ▼
src/models/notification.py         ← Notification ORM → platform DB
```

**Key design principle:** Every notification call is wrapped in `try/except`. Notification failure **never** breaks the primary operation.

---

## Helper Utility — `services/notification_helpers.py`

14 standalone functions, all with the signature pattern:

```python
def notify_xxx(db: Session, ...) -> None
```

| Function | Event Type | Severity | Icon |
|----------|-----------|----------|------|
| `notify_project_created` | `PROJECT_CREATED` | info | folder-plus |
| `notify_project_updated` | `PROJECT_UPDATED` | info | folder-edit |
| `notify_batch_created` | `BATCH_CREATED` | info | package-plus |
| `notify_batch_status_changed` | `BATCH_STATUS_CHANGED` | info | package |
| `notify_batch_deleted` | `BATCH_STATUS_CHANGED` | warning | package-x |
| `notify_file_uploaded` | `FILE_UPLOADED` | info | upload |
| `notify_file_processing_complete` | `FILE_PROCESSING_COMPLETE` | success | check-circle |
| `notify_file_processing_failed` | `FILE_PROCESSING_FAILED` | error | alert-circle |
| `notify_task_completed` | per-type (see below) | success | per-type |
| `notify_task_failed` | per-type (see below) | error | per-type |
| `notify_approval_requested` | `{TYPE}_REQUESTED` | info | clipboard-check |
| `notify_approval_completed` | `{TYPE}_APPROVED` / `{TYPE}_REJECTED` | success/warning | check-circle-2 / x-circle |
| `notify_decision_submitted` | `DECISION_SUBMITTED` | info | scale |
| `notify_decision_implemented` | `DECISION_IMPLEMENTED` | success | gavel |

### Task type mapping (`notify_task_completed` / `notify_task_failed`)

| `task_type` arg | Success event | Failure event | Success icon | Failure icon |
|-----------------|--------------|---------------|-------------|-------------|
| `data_cleaning` | `DATA_CLEANING_COMPLETED` | `DATA_CLEANING_FAILED` | sparkles | alert-triangle |
| `transformation` | `FILE_PROCESSING_COMPLETE` | `FILE_PROCESSING_FAILED` | wand-2 | alert-triangle |
| `osm_validation` | `OSM_VALIDATION_COMPLETED` | `OSM_VALIDATION_FAILED` | map-pin-check | map-pin-off |
| `oracle_load` | `LOAD_COMPLETED` | `LOAD_FAILED` | database | database-off |

---

## Trigger Points by File

### `services/project_service.py`

| Function | Line | Event | Notes |
|----------|------|-------|-------|
| `create_project()` | after commit+refresh | `PROJECT_CREATED` | Added |
| `update_project()` | after commit+refresh | `PROJECT_UPDATED` | Passes `changed_fields` list |
| `cancel_project()` | lines 291-318 | `PROJECT_CANCELLED` | Pre-existing |
| `delete_project()` | lines 519-537 | `PROJECT_DELETED` | Pre-existing |

### `services/batch_service.py`

| Function | Line | Event | Notes |
|----------|------|-------|-------|
| `create_batch()` | after commit+refresh | `BATCH_CREATED` | |
| `update_batch()` | after commit+refresh | `BATCH_STATUS_CHANGED` | Only fires when status actually changed (captures `old_status` before update loop) |
| `delete_batch()` | after commit | batch deleted | Captures `batch_name` + `project_id` before ORM delete |

### `services/file_catalog_service.py`

| Function | Line | Event | Notes |
|----------|------|-------|-------|
| `upload_file()` | after commit+refresh+log | `FILE_UPLOADED` | |
| `save_processed_file()` | after commit | per-type completed | Maps `version_type` (cleaned/transformed/enriched) → task_type |
| `update_processing_status()` | after commit | per-type failed | Only fires when `status == "failed"` |

### `services/file_service.py` (legacy)

| Function | Line | Event | Notes |
|----------|------|-------|-------|
| `upload_file()` | after commit+refresh | `FILE_UPLOADED` | |

### `services/data_cleaning_orchestrator.py`

| Function | Path | Event | Notes |
|----------|------|-------|-------|
| `execute_cleaning()` | SUCCESS | `DATA_CLEANING_COMPLETED` | Includes records modified/processed and quality score |
| `execute_cleaning()` | FAILURE (except block) | `DATA_CLEANING_FAILED` | After audit log, before return |

### `src/workers/tasks/address_enrichment/osm_validation_tasks.py`

| Function | Path | Event | Notes |
|----------|------|-------|-------|
| `osm_validate_task()` | SUCCESS | `OSM_VALIDATION_COMPLETED` | Creates short-lived DB session via `db_config.get_platform_session()` |
| `osm_validate_task()` | FAILURE (except block) | `OSM_VALIDATION_FAILED` | Same session pattern; fires before `raise` |

### `services/osm_validation_service.py`

| Function | Condition | Event | Notes |
|----------|-----------|-------|-------|
| `create_result()` | `execution_status` in (completed, failed) | completed / failed | Skips for queued/processing |
| `update_result()` | `data.get('execution_status')` in (completed, failed) | completed / failed | Checks update payload, not model field |

### `src/workers/tasks/transformation/transformation_tasks.py`

| Function | Path | Event | Notes |
|----------|------|-------|-------|
| `apply_rules_engine_task()` | SUCCESS | `FILE_PROCESSING_COMPLETE` | Uses existing `db` session (line 78) |
| `apply_rules_engine_task()` | FAILURE (except block) | `FILE_PROCESSING_FAILED` | After error status update, before `raise` |

### `services/transformation_service.py`

| Function | Condition | Event | Notes |
|----------|-----------|-------|-------|
| `create_result()` | `result.status` in (completed, failed) | completed / failed | Skips for processing/queued |
| `update_result()` | `data.get('status')` in (completed, failed) | completed / failed | Checks update payload |

### `services/sign_off_service.py`

| Function | Line | Event | Notes |
|----------|------|-------|-------|
| `create_sign_off()` | after commit+refresh | `SIGN_OFF_REQUESTED` | |
| `approve_sign_off()` | after commit+refresh | `SIGN_OFF_APPROVED` | |
| `reject_sign_off()` | after commit+refresh | `SIGN_OFF_REJECTED` | Includes `rejection_reason` |

### `services/decision_service.py`

| Function | Line | Event | Notes |
|----------|------|-------|-------|
| `create_decision()` | after commit+refresh | `DECISION_REQUESTED` | |
| `submit_for_approval()` | after commit+refresh | `DECISION_SUBMITTED` | |
| `approve_decision()` | after commit+refresh | `DECISION_APPROVED` or `DECISION_REJECTED` | Uses `approved` bool |
| `implement_decision()` | after commit+refresh | `DECISION_IMPLEMENTED` | |
| `supersede_decision()` | after commit+refresh | `DECISION_REJECTED` | Title suffixed with "(superseded)" |

---

## Intentionally Not Wired

| File | Function | Reason |
|------|----------|--------|
| `batch_service.py` | `update_batch_statistics()` | Low value — would generate noise on every file count recalc |
| `cleaning_tasks.py` | `clean_dataset_task()` | Delegates to `DataCleaningOrchestrator.execute_cleaning()` which already fires notifications |

---

## DB Session Patterns in Celery Tasks

| Task | Session Source | Cleanup |
|------|--------------|---------|
| `clean_dataset_task` | `db = next(db_config.get_platform_session())` | `finally: db.close()` |
| `apply_rules_engine_task` | `db = next(db_config.get_platform_session())` (line 78) | `finally: db.close()` (line 397) |
| `osm_validate_task` | No pre-existing session — notification creates its own short-lived session | Inner `try/finally: db.close()` + outer `except: pass` |

---

## Adding a New Trigger

1. Import the helper at the call site (local import to avoid circular deps):
   ```python
   from services.notification_helpers import notify_task_completed
   ```

2. Call it **after** `db.commit()` + `db.refresh()`:
   ```python
   notify_task_completed(
       db,
       task_type="data_cleaning",
       task_id=str(file_id),
       result_summary="42 records cleaned",
       user_id="admin",
       project_id=project.id,
       file_id=str(file_id),
   )
   ```

3. If inside a Celery task with no DB session, create a short-lived one:
   ```python
   try:
       from src.core.database import db_config
       from services.notification_helpers import notify_task_completed
       db = next(db_config.get_platform_session())
       try:
           notify_task_completed(db, ...)
       finally:
           db.close()
   except Exception:
       pass  # Never break the task
   ```

4. To add a new task type to `notify_task_completed` / `notify_task_failed`, add an entry to the `_TASK_META` dict in `notification_helpers.py`.
