# File Promotion & Source Table Management — Implementation Status

**Module**: df-DASM
**Started**: 2026-02-18
**Last Updated**: 2026-02-18

---

## Phase 1A: Backend — Promotion Pipeline

### Status: COMPLETE

| # | Deliverable | File | Status | Notes |
|---|------------|------|--------|-------|
| 1 | FilePromotion model (Platform DB) | `src/models/file_promotion_model.py` | Done | UUID PK, FK to file_catalog, tracks status/timing/errors |
| 2 | FileCatalog promotion columns | `src/models/file_model.py` | Done | Added `promotion_status`, `promotion_source_table_name`, `promoted_at` |
| 3 | FilePromotionService | `services/file_promotion_service.py` | Done | `get_promotion_recommendation()` (read-only) + `execute_promotion()` (user-approved) |
| 4 | SourceDataLoaderService (NEW) | `services/source_data_loader_service.py` | Done | Streaming bulk loader — chunked inserts (5K rows/batch), 100K row cap, progress callback |
| 5 | SourceSchemaExtractor fix | `services/source_schema_extractor.py` | Done | Fixed `get_file_content` -> `download_file()` (MinIO API) |
| 6 | SourceTableGenerationService refactor | `services/source_table_generation_service.py` | Done | `_load_data_into_table()` now delegates to `SourceDataLoaderService` |
| 7 | Celery promotion task | `src/workers/tasks/promotion/promotion_tasks.py` | Done | `promote_file_task` — async, max 2 retries, notifications on complete/fail |
| 8 | Pydantic schemas | `schemas/file_promotion_schemas.py` | Done | Request/response schemas for promotion endpoints |
| 9 | REST endpoints (promotions) | `api/v1/endpoints/file_promotions.py` | Done | GET recommend, POST promote, GET status, GET list, GET detail, DELETE, threshold CRUD |
| 10 | REST endpoints (source tables) | `api/v1/endpoints/source_table_management.py` | Done | GET list, GET detail, GET data (paginated), GET schema, schema mutations, DELETE |
| 11 | SourceTableManagementService | `services/source_table_management_service.py` | Done | CRUD for source tables, paginated data reads, schema DDL mutations |
| 12 | Router wiring | `api/v1/router.py` | Done | `/file-promotions` and `/source-tables` included |
| 13 | Celery registration | `src/workers/celery_app.py` | Done | `promotion.*` tasks auto-discovered and routed |
| 14 | Notification helpers | `services/notification_helpers.py` | Done | `file_promotion` added to `_TASK_META` |
| 15 | PROMOTION_THRESHOLD seed | `services/system_settings_service.py` | Done | Default 60.0, category `file_processing` |
| 16 | Standard columns enhancement | `services/source_table_generation_service.py` | Done | Added `_src_promotion_id` UUID, `_src_transform_status` VARCHAR(20) |
| 17 | Platform DB migration | `migrations/versions/20260218_0046_file_promotions.py` | Done | `file_promotions` table + `file_catalog` columns + `PROMOTION_THRESHOLD` seed |
| 18 | Model registration | `src/models/__init__.py` | Done | `FilePromotion` import added |

### Architecture Decisions (Phase 1A)

1. **Separation of concerns**: Three distinct services handle different responsibilities:
   - `SourceSchemaExtractor` — schema/column extraction only
   - `SourceDataLoaderService` — file content loading into tables (NEW)
   - `SourceTableGenerationService` — DDL orchestration, indexes, registration

2. **Data loading approach**: Chunked `executemany` via SQLAlchemy (5,000 rows per batch). File downloaded fully from MinIO (required for Excel), then DataFrame is chunked for inserts.

3. **100K row safety cap**: `SourceDataLoaderService.MAX_ROWS = 100,000`. Files exceeding this limit are rejected with a clear error message.

4. **Worker isolation**: All promotion work runs inside Celery worker processes. The API only creates the `FilePromotion` record (status=`pending`) and queues the task. No data loading ever happens in the API process.

5. **Promotion trigger**: Always `manual` per design mantra ("The tool recommends. The user decides. The tool executes."). No auto-promotion after qualification.

6. **Progress tracking**: `SourceDataLoaderService.load_file_into_table()` accepts `on_progress(loaded, total)` callback for future Celery progress state reporting.

---

## Phase 1B: Frontend — Profiling Page Promote Button

### Status: COMPLETE

| # | Deliverable | File | Status | Notes |
|---|------------|------|--------|-------|
| 1 | Promote button in scores table | `frontend/src/pages/ProfilingPage.tsx` | Done | Shows when readiness >= threshold & decision != BLOCKED & not already promoted |
| 2 | Promotion confirmation dialog | `frontend/src/pages/ProfilingPage.tsx` | Done | Shows file name, entity, readiness score, table name preview |
| 3 | "Promoted" badge | `frontend/src/pages/ProfilingPage.tsx` | Done | Green badge when promotion_status = 'completed' |
| 4 | QualificationReport promotion banner | `frontend/src/components/QualificationReport.tsx` | Done | Blue info card with "Ready for Source Table Promotion" when eligible |
| 5 | File promotion API client | `frontend/src/lib/file-promotion-api.ts` | Done | `getRecommendation`, `promote`, `getStatus`, `list` |
| 6 | File promotion hooks | `frontend/src/hooks/useFilePromotion.ts` | Done | React Query hooks wrapping API client |

---

## Phase 1C: Frontend — Source Tables Page

### Status: COMPLETE

| # | Deliverable | File | Status | Notes |
|---|------------|------|--------|-------|
| 1 | SourceTablesPage (3 modes) | `frontend/src/pages/SourceTablesPage.tsx` | Done | Table list, Data viewer (AG Grid), Schema editor |
| 2 | Source tables API client | `frontend/src/lib/source-tables-api.ts` | Done | CRUD for tables, data, schema, columns |
| 3 | Source tables hooks | `frontend/src/hooks/useSourceTables.ts` | Done | React Query hooks for all operations |
| 4 | AppShell registration | `frontend/src/layouts/AppShell.tsx` | Done | `'source-tables': SourceTablesPage` |
| 5 | Sidebar navigation | `frontend/src/components/Sidebar.tsx` | Done | "Source Tables" between Data Profiling and Cleansing & Rules |

---

## Phase 1D: E2E Testing

### Status: COMPLETE (All 8 Steps Pass)

| # | Deliverable | File | Status | Notes |
|---|------------|------|--------|-------|
| 1 | API client helpers | `frontend/e2e/helpers/api-client.ts` | Done | `getQualificationScore`, `listPromotions`, `getPromotionStatus`, `deletePromotion`, `dropSourceTable` |
| 2 | Cleanup logic (beforeAll) | `frontend/e2e/tests/project-setup/air-control-setup.spec.ts` | Done | Deletes promotions + drops source tables before file deletion |
| 3 | Step 8: Qualify + Promote | `frontend/e2e/tests/project-setup/air-control-setup.spec.ts` | Done | Qualifies file, clicks Promote, confirms dialog, polls status, verifies completion + UI badge |
| 4 | Test execution | — | Done | All 8 steps pass in ~2 minutes |

---

## File Inventory

### New Files Created (Phase 1)

| # | File | Type | Purpose |
|---|------|------|---------|
| 1 | `src/models/file_promotion_model.py` | Model | FilePromotion tracking record |
| 2 | `services/file_promotion_service.py` | Service | Promotion recommendation + execution |
| 3 | `services/source_data_loader_service.py` | Service | Streaming bulk data loader (up to 100K rows) |
| 4 | `services/source_table_management_service.py` | Service | Source table CRUD + schema editing |
| 5 | `src/workers/tasks/promotion/__init__.py` | Package | Celery task package |
| 6 | `src/workers/tasks/promotion/promotion_tasks.py` | Celery Task | Async promote_file_task |
| 7 | `schemas/file_promotion_schemas.py` | Schema | Pydantic schemas |
| 8 | `api/v1/endpoints/file_promotions.py` | Endpoint | Promotion REST API |
| 9 | `api/v1/endpoints/source_table_management.py` | Endpoint | Source tables REST API |
| 10 | `migrations/versions/20260218_0046_file_promotions.py` | Migration | Platform DB schema |
| 11 | `frontend/src/pages/SourceTablesPage.tsx` | Page | Source Tables UI (list + data + schema) |
| 12 | `frontend/src/lib/file-promotion-api.ts` | API Client | Promotion API wrapper |
| 13 | `frontend/src/lib/source-tables-api.ts` | API Client | Source tables API wrapper |
| 14 | `frontend/src/hooks/useFilePromotion.ts` | Hook | React Query promotion hooks |
| 15 | `frontend/src/hooks/useSourceTables.ts` | Hook | React Query source table hooks |

### Existing Files Modified (Phase 1)

| File | Change |
|------|--------|
| `src/models/file_model.py` | +3 promotion columns on FileCatalog |
| `src/models/__init__.py` | Registered FilePromotion import |
| `services/source_table_generation_service.py` | Delegated `_load_data_into_table` to SourceDataLoaderService, added `promotion_id`/`on_progress` params, added `_src_promotion_id`/`_src_transform_status` standard columns |
| `services/source_schema_extractor.py` | Fixed MinIO call: `get_file_content` -> `download_file()` |
| `services/system_settings_service.py` | Added PROMOTION_THRESHOLD seed |
| `services/notification_helpers.py` | Added `file_promotion` to task meta |
| `src/workers/celery_app.py` | Registered promotion task queue |
| `api/v1/router.py` | Included file_promotions + source_table_management routers |
| `frontend/src/pages/ProfilingPage.tsx` | Added Promote button + confirmation dialog + Promoted badge |
| `frontend/src/components/QualificationReport.tsx` | Added promotion recommendation banner |
| `frontend/src/layouts/AppShell.tsx` | Registered SourceTablesPage |
| `frontend/src/components/Sidebar.tsx` | Added "Source Tables" nav item |
| `frontend/e2e/helpers/api-client.ts` | Added promotion/qualification API methods |
| `frontend/e2e/tests/project-setup/air-control-setup.spec.ts` | Added cleanup + Step 8 test |

---

## Key Bug Fixes During Implementation

1. **MinIO `get_file_content` does not exist**: Both `source_schema_extractor.py` and `source_table_generation_service.py` called `self.minio_service.get_file_content()` which doesn't exist on `MinIOService`. The correct method is `download_file(object_name=...)` returning `BytesIO`.

2. **Single-row INSERT performance**: Original `_load_data_into_table` did individual `execute(text(sql), record)` calls in a loop (one INSERT per row). Replaced with `execute(text(sql), list_of_records)` which uses `executemany` — significantly faster for bulk loading.

3. **Data loader separation**: Instead of patching the broken MinIO call in-place, created a dedicated `SourceDataLoaderService` with proper chunking (5K rows/batch), 100K row safety cap, and progress callback support. This runs entirely in the Celery worker to avoid API resource contention.

4. **`file_type` None from DB**: `file_info.get('file_type', 'xlsx')` returned `None` because the key exists with a `None` value. Fixed with `file_info.get('file_type') or self._infer_file_type(filename, file_path)` + added `_infer_file_type()` helper that reads file extension.

5. **INTEGER type mismatch for postal codes**: Schema extractor inferred `postal_code` as INTEGER from mostly-numeric sample, but ZIP+4 format like `85050-4620` caused `invalid input syntax for type integer`. Fixed by making ALL source table data columns use `TEXT NULL` — raw data preserved as-is; type enforcement belongs to load tables.

6. **`numpy.bool_` not JSON serializable**: `json.dumps(columns)` in `_register_source_table` failed because column definitions from `SourceSchemaExtractor` contain `numpy.bool_` values in `is_nullable`. Fixed by adding `_sanitize_for_json()` helper that recursively converts numpy types to native Python types.

7. **React Query stale cache for promotions**: After promotion completed in Celery worker, the ProfilingPage still showed "Promoting..." because React Query cached the `in_progress` data. Fixed by: (a) adding `refetchInterval` to `usePromotionList` hook that polls every 3s when there are active promotions, and (b) using `page.reload()` in E2E test to bust the cache.

---

## Data Flow (Final Architecture)

```
User clicks "Promote" button
  |
  v
POST /api/v1/file-promotions/promote
  |-- Creates FilePromotion (status=pending)
  |-- Updates FileCatalog.promotion_status = 'in_progress'
  |-- Queues promote_file_task to Celery
  |-- Returns 202 Accepted
  |
  v
Celery Worker: promote_file_task
  |
  v
FilePromotionService.execute_promotion()
  |
  v
SourceTableGenerationService.generate_source_table_from_file()
  |-- Step 1: Get file info from file_catalog (Platform DB)
  |-- Step 2: Get project info (Platform DB)
  |-- Step 3: Generate table name: src_{project_code}_{entity}_{version}
  |-- Step 4: Check table doesn't already exist (Client Data DB)
  |-- Step 5: SourceSchemaExtractor.extract_schema_from_file()
  |     |-- Downloads file from MinIO
  |     |-- Reads into DataFrame (schema sample only)
  |     |-- Infers PG types, nullability, patterns
  |     |-- Returns column definitions
  |-- Step 6: Generate + execute CREATE TABLE DDL (Client Data DB)
  |-- Step 7: Create indexes (Client Data DB)
  |-- Step 8: SourceDataLoaderService.load_file_into_table()
  |     |-- Downloads file from MinIO
  |     |-- Parses into DataFrame
  |     |-- Enforces 100K row limit
  |     |-- Adds metadata columns (_src_row_num, _src_file_id, _src_hash, etc.)
  |     |-- Bulk inserts in 5K-row chunks (executemany)
  |     |-- Reports progress via callback
  |-- Step 9: Register in source_table_definitions (Client Data DB)
  |
  v
FilePromotionService updates:
  |-- FilePromotion.promotion_status = 'completed'
  |-- FilePromotion.source_table_id, row_count, column_count
  |-- FileCatalog.promotion_status = 'completed'
  |-- FileCatalog.promoted_at = now()
  |
  v
Notification sent (in-app + optional Teams)
```

---

## What's Deferred to Phase 2

- **In-database transformation engine** (SQL-based rule execution on source tables)
- **Rule-to-SQL translator** (converting Rules Catalogue rules to PostgreSQL SQL)
- **Transformation audit trail** (per-cell before/after tracking)
- **TransformationRun + TransformationAuditLog models**
- **Cleansing & Rules page integration** with source table data
- **Revert transformation** using audit log snapshots

See `docs/FilePromotion_InDB_Transformation_Plan.md` for the full multi-phase plan.
