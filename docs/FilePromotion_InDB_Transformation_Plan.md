# File Promotion & In-Database Transformation Engine

**Status**: Planning Phase
**Date**: 2026-02-18
**Module**: df-DASM

## Overview

When a file passes qualification scoring with readiness >= 60%, the system auto-promotes it into the Client Data DB by creating a pre-load table, loading the data, and enabling in-database transformations using rules from the Rules Catalogue. All cell-level changes are audited.

## Current State Analysis

### Already Implemented (Reuse)

| Component | File | Status |
|-----------|------|--------|
| Qualification scoring (7 dimensions, decision matrix) | `services/qualification_scoring_service.py` | Complete |
| Source table generation + data loading | `services/source_table_generation_service.py` | Complete (manual trigger) |
| DDL generator (Oracle/Python/JSON -> PG types) | `services/ddl_generator_service.py` | Complete |
| Source schema extractor | `services/source_schema_extractor.py` | Complete |
| Rules engine models (Rule, RuleExecution, RuleExecutionDetail) | `src/models/rule_model.py`, `src/models/rules_engine_models.py` | Complete |
| Rule CRUD + filtering by entity/ERP/status | `services/rule_service.py` | Complete |
| ProjectRule assignments with overrides | `src/models/rules_engine_models.py` | Complete |
| Celery task patterns (retry, progress, cleanup) | `src/workers/tasks/profiling/qualification_tasks.py` | Complete |
| Dual-DB session management | `src/core/database.py` | Complete |
| Transformation Celery task | `src/workers/tasks/transformation/transformation_tasks.py` | Placeholder only |

### Gaps

1. No auto-trigger after qualification — source table generation is manual
2. No file-to-table metadata linkage (FilePromotion tracking)
3. Transformation task is placeholder — doesn't execute real rules
4. No in-database (SQL-based) rule execution
5. No per-cell audit trail for transformations

---

## Implementation Phases

### Phase 1: File Promotion Pipeline

**Objective**: Auto-create source tables in Client Data DB when qualification score >= 60%.

#### New Files
- `src/models/file_promotion_model.py` — `FilePromotion` model (Platform DB)
- `services/file_promotion_service.py` — orchestrates promotion, calls existing `SourceTableGenerationService`
- `src/workers/tasks/promotion/promotion_tasks.py` — `promote_file_task` Celery task
- `schemas/file_promotion_schemas.py` — Pydantic schemas
- `migrations/versions/20260218_0046_file_promotions.py` — Platform DB migration

#### Key Changes to Existing Files
- `src/workers/tasks/profiling/qualification_tasks.py` — hook after scoring to queue promotion
- `src/models/file_model.py` — add `promotion_status`, `promoted_at`, etc.
- `services/source_table_generation_service.py` — add `_src_promotion_id`, `_src_transform_status` standard columns
- `src/workers/celery_app.py` — register promotion queue

#### FilePromotion Model Schema
```
file_promotions (Platform DB)
  id, file_id, project_id, entity_type_id
  qualification_score_id, readiness_score, qualification_decision
  source_table_id (cross-DB UUID), source_table_name
  original_filename, file_size_bytes, row_count, column_count
  promotion_status [pending/in_progress/completed/failed]
  promotion_trigger ['auto'/'manual'], promotion_threshold
  promoted_at, promotion_duration_seconds
  error_message, celery_task_id, promoted_by
```

#### Flow
```
Qualification Score >= 60%
  → Queue promote_file_task (Celery)
    → FilePromotionService.promote_file()
      → SourceTableGenerationService.generate_source_table_from_file() [EXISTING]
        → Extract schema from MinIO file
        → CREATE TABLE in Client Data DB
        → Load data row-by-row
        → Register in source_table_definitions
      → Update FilePromotion (completed + source_table_id)
      → Update FileCatalog (promotion_status, promoted_at)
```

---

### Phase 2: In-Database Transformation Engine

**Objective**: Apply rules from Rules Catalogue as SQL UPDATEs directly on pre-load tables.

#### New Files
- `src/models/transformation_run_model.py` — `TransformationRun` (Platform DB)
- `src/models/transformation_audit_model.py` — `TransformationAuditLog` (Client Data DB)
- `services/in_database_transformation_service.py` — core SQL execution engine
- `services/rule_to_sql_translator.py` — converts Rule JSON → PostgreSQL SQL
- `src/workers/tasks/transformation/in_db_transformation_tasks.py` — Celery task
- `migrations/versions/20260218_0047_transformation_runs.py`
- `migrations/clientdata/versions/20260218_0002_transformation_audit_log.py`

#### Rule-to-SQL Translation

| Rule Type | SQL Pattern |
|-----------|-------------|
| REGEX | `UPDATE "table" SET "col" = regexp_replace("col", 'pattern', 'replacement', 'g')` |
| FUNCTION | `UPDATE "table" SET "col" = UPPER/LOWER/TRIM/INITCAP("col")` |
| VALIDATION | `UPDATE "table" SET "_src_transform_status" = 'invalid' WHERE NOT (condition)` |
| SQL | Direct SQL from `rule_definition.sql` |
| LOOKUP | `UPDATE "table" t SET "target" = r."value" FROM "ref_table" r WHERE t."key" = r."key"` |

#### Audit Pattern
For each rule execution:
1. **Snapshot**: SELECT affected rows + column values BEFORE update
2. **Execute**: Run SQL UPDATE
3. **Diff**: Compare old vs new values
4. **Log**: INSERT changed cells into `transformation_audit_log`

---

### Phase 3: Audit Trail & Query Service

**Objective**: Rich querying over transformation history for compliance/debugging.

#### New Files
- `services/transformation_audit_service.py` — cross-DB query service
- `schemas/transformation_audit_schemas.py` — response schemas

#### Query Methods
- Audit by row, column, rule, or transformation run
- Change summary (aggregated stats)
- Cross-DB correlation (Client Data audit + Platform DB rule details)
- Audit export for compliance

---

### Phase 4: API Endpoints + Integration

**Objective**: REST API endpoints for promotion management and transformation control.

#### New Endpoints

File Promotions (`/api/v1/file-promotions/`):
- `POST /promote` — manual trigger
- `GET /` — list promotions
- `GET /{id}` — details
- `GET /by-file/{file_id}` — by file
- `GET/PUT /settings/threshold` — configurable threshold

In-Database Transformations (`/api/v1/transformations/in-db/`):
- `POST /run` — trigger transformation
- `GET /runs`, `GET /runs/{id}` — list/details
- `GET /runs/{id}/audit` — audit trail
- `GET /audit/row/{table}/{row_id}` — row audit
- `GET /audit/summary/{source_table_id}` — change summary
- `POST /preview` — preview applicable rules
- `POST /revert/{run_id}` — revert using audit log

---

## File Inventory

### New Files: 15
### Modified Files: 9
### Migrations: 3 (2 Platform, 1 Client Data)

See detailed file list in the implementation plan.
