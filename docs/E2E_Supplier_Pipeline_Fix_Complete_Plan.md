# DataForge AI — E2E Supplier Data Pipeline: Fix & Complete Plan

> **Status:** PLANNING
> **Created:** 2026-03-01
> **Supersedes:** None (new document — complements `LoadTable_ResponseCapture_Pipeline_Plan.md`)
> **Pilot Entity:** Suppliers → Sites → Addresses
> **Test Environment:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com`
> **Target flow:** Upload → Qualify → **Transform (iterations on dedicated tables)** → Map → Load to Oracle Fusion → Capture Response

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Code Audit Findings](#2-code-audit-findings)
3. [Architecture Principles](#3-architecture-principles)
4. [Phase 1: Transformation Tables & Rules Engine](#4-phase-1-transformation-tables--rules-engine)
5. [Phase 2: Mapping Execution — Fix 6 Crashes](#5-phase-2-mapping-execution--fix-6-crashes)
6. [Phase 3: Dynamic Nested JSON Payload Builder](#6-phase-3-dynamic-nested-json-payload-builder)
7. [Phase 4: Load Worker — Fix Celery Task + Deprecate Legacy](#7-phase-4-load-worker--fix-celery-task--deprecate-legacy)
8. [Phase 5: Dynamic Response Tables](#8-phase-5-dynamic-response-tables)
9. [Phase 6: Parent-Child Load Orchestration](#9-phase-6-parent-child-load-orchestration)
10. [Files Summary](#10-files-summary)
11. [Build Sequence](#11-build-sequence)
12. [Verification Plan](#12-verification-plan)
13. [All Bugs Cross-Reference](#13-all-bugs-cross-reference)

---

## 1. Executive Summary

Code review of the pipeline from Source File → Oracle Fusion POST → Response Capture revealed **7 crashes, 7 stubs, 10 integration gaps, and 4 security issues**. This plan systematically removes all stubs and builds a fully dynamic, no-hardcoding architecture where:

- Rules come from the Rules Catalog, executed by the existing `SourceTableRuleExecutor`
- All heavy operations run through Celery workers
- **Transformation creates its own physical tables** — source tables remain immutable
- **Multiple transformation iterations** supported with full history tracking
- JSON payloads are dynamically built from load table + endpoint schema (nested child resources supported)
- Response tables are created at runtime from actual Oracle response schema
- Frontend UI is included for each phase
- Real Oracle Fusion test environment available for E2E testing

---

## 2. Code Audit Findings

### 2.1 Crashes (Will fail on first call)

| ID | File | Line(s) | Issue |
|----|------|---------|-------|
| C1 | `mapping_execution_service.py` | 135-139 | `mapping.field_mappings` etc. — these are ORM relationships (list of `FieldMappingDetail` objects), not JSONB dicts. Snapshot assignment fails silently or stores wrong type |
| C2 | `execution_tasks.py` | ~283 | Calls `apply_transform()` which does not exist anywhere in the codebase. Also uses `await` on sync methods |
| C3 | `execution_tasks.py` | 258-267 | Catches `LookupError` and accesses `le.lookup_name`, `le.lookup_key` — but `LookupError` class (reference_lookup_service.py:20-22) has no attributes, just `pass` |
| C4 | `execution_tasks.py` | 130 | `ReferenceLookupService(platform_db)` — missing required `clientdata_db` arg. Constructor requires both (reference_lookup_service.py:96-103) |
| C5 | `execution_tasks.py` | 167 | `source_table.schema_name` — `SourceTableDefinition` model has no `schema_name` attribute |
| C6 | `execution_tasks.py` | 283 | `mapping.unmapped_required_targets` — not defined on `SourceToLoadMapping` model |
| C7-C9 | `load_tasks.py` | Throughout | Legacy file (731 lines) with 9+ `AttributeError` risks on non-existent `OracleFusionEndpoint` columns, SQL injection, SOAP XML injection, hardcoded Oracle ID field list |

### 2.2 Stubs & Placeholders

| ID | File | Line(s) | Issue |
|----|------|---------|-------|
| S1 | `transformation_tasks.py` | 132-137 | Hardcoded placeholder DataFrame (100 records, 3 columns) instead of actual source table data |
| S2 | `transformation_tasks.py` | 169-174 | Hardcoded placeholder rules list instead of Rules Catalog |
| S3 | `transformation_tasks.py` | 179-180 | `time.sleep(0.1)` simulating rule execution instead of calling `SourceTableRuleExecutor` |
| S4 | `transformation_tasks.py` | 240-243 | Hardcoded quality scores: before=72.5%, after=85.0% |
| S5 | `transformation_tasks.py` | 274-278 | MinIO file save placeholder with `time.sleep(0.2)` |
| S6 | `load_orchestration_service.py` | 76-77 | `pending_records` and `total_records` always return `0` |
| S7 | `load_orchestration_service.py` | 83-84 | `load_table_id` and `load_table_name` always return `None` |
| S8 | `load_orchestration.py` | 74-81 | Cancel endpoint returns hardcoded `{"status": "cancelled"}` without calling service |

### 2.3 Security Issues

| ID | File | Line(s) | Issue |
|----|------|---------|-------|
| X1 | `mapping_execution_service.py` | 606-618, 627-645 | SQL injection via `source_filter` f-string interpolation in WHERE clauses |
| X2 | `reference_lookup_service.py` | 245-250 | SQL injection in `bulk_lookup()` — values directly interpolated into IN clause |
| X3 | `load_tasks.py` | 595, 599 | SQL injection via f-string table/column names and unparameterized values |
| X4 | `load_tasks.py` | 558 | SOAP XML injection — field values not XML-escaped in envelope builder |

### 2.4 Integration Gaps

| ID | File | Issue |
|----|------|-------|
| G1 | `load_execution_service.py` | Requires BOTH `OracleAPIConfig` (old) AND `OracleFusionEndpoint` (new) auth — half-integrated |
| G2 | `load_execution_service.py` | `_build_payload()` is flat key-value only — no nested child support (Supplier→Sites→Addresses) |
| G3 | `load_execution_service.py` | `_extract_oracle_id()` assumes flat response structure — no nested/dotted path support |
| G4 | `load_execution_service.py` | Hardcoded `"public"` schema in all SQL instead of validated constant |
| G5 | `execution_tasks.py` | `offset: 0` hardcoded instead of loop variable → infinite loop fetching same batch |
| G6 | `oracle_auth_handler.py` | `get_auth_header()` checks `if not self.token` but not `_is_token_valid()` → expired OAuth tokens reused |
| G7 | `load_orchestration_service.py` | No dependency chain validation — `depends_on_endpoint_id` returned but never resolved for execution ordering |
| G8 | `response_capture_service.py` | Response capture silently skipped when `oracle_id` is None — entire response lost |
| G9 | `response_capture_service.py` | `oracle_environment` is never passed from execution context → always None in captured data |
| G10 | `load_execution_service.py` | Response capture gated behind `if capture_config and oracle_id:` — skips capture entirely when ID extraction fails |

### 2.5 Async/Sync Mismatches

| File | Issue |
|------|-------|
| `transformation_tasks.py` | Uses `asyncio.run()` to call `async` TransformationService methods inside sync Celery task |
| `transformation_service.py` | All methods are `async` but use sync SQLAlchemy session — fake async, causes overhead |
| `execution_tasks.py` | Uses `await` on methods that are sync (e.g., `apply_transform()`) |

---

## 3. Architecture Principles

### 3.1 No Hardcoding

Every value that could change between projects, entities, or environments MUST come from configuration:

| What | Source | NOT from |
|------|--------|----------|
| Rule definitions | `RulesEngineRule` table via Rules Catalog | Hardcoded rule list |
| Quality scores | Calculated from actual rule pass/fail ratios | Fixed 72.5/85.0 |
| Field mappings | `FieldMappingDetail` records | Hardcoded column maps |
| Oracle endpoint schema | `OracleFusionSchema.writable_fields` | Hardcoded field lists |
| Response field extraction | `OracleFusionEndpoint.response_id_field` + response_capture_config | Hardcoded ID field names |
| Table names | `*TableDefinition.table_name` with validation | f-string interpolation |
| Auth credentials | `OracleFusionEndpoint.request_headers` or `OracleAPIConfig` | Inline username/password |
| Schema name | Always `"public"` for Client Data DB (validated constant) | Raw string in SQL |
| Batch sizes | `OracleFusionEndpoint.batch_size` or execution config | Hardcoded `50` |
| Load sequence | `OracleFusionEndpoint.load_sequence` + `depends_on_endpoint_id` | Manual ordering |

### 3.2 Source Table Immutability

Source tables (`src_*`) are NEVER modified after creation. All data transformations happen on dedicated transformation tables (`trn_*`).

### 3.3 Iteration Model

```
Source Table (IMMUTABLE)
    ↓ copy
trn_{project}_{entity}_iter1   ← Rules execute in WRITE mode
    ↓ copy from iter1
trn_{project}_{entity}_iter2   ← Different rules/params
    ↓ ...
Latest iteration → feeds into Mapping (Phase 2)
```

### 3.4 All Data Ops Through Celery

Transformation, mapping execution, load execution, response capture — all async via Celery tasks. No synchronous data operations in API endpoints.

### 3.5 SQL Safety

All dynamic table/column names validated against a whitelist pattern (`^[a-zA-Z_][a-zA-Z0-9_]*$`). All user-supplied values use parameterized queries. Zero f-string interpolation in SQL.

---

## 4. Phase 1: Transformation Tables & Rules Engine

### 4.1 Goal

Build the transformation pipeline with dedicated transformation tables. Source table is copied to a transformation table. Rules execute on the transformation table in WRITE mode. Multiple iterations supported — each creates a new versioned table with full history tracking.

---

### Part A — Backend

#### 4.A.1 New Model: `TransformationTableDefinition`

**File:** `src/models/transformation_table_model.py`
**Database:** Client Data DB (`ClientDataBase`)

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID PK | Auto-generated |
| `project_id` | UUID | Cross-DB ref to Platform projects |
| `source_table_id` | UUID FK | FK to `source_table_definitions.id` |
| `table_name` | String(200) UNIQUE | e.g., `trn_dorse_suppliers_iter1` |
| `iteration_number` | Integer | 1, 2, 3... |
| `previous_iteration_id` | UUID FK (self) | Lineage to previous iteration |
| `column_definitions` | JSONB | Copied from source + `_trn_*` columns |
| `row_count` | Integer | Row count after copy |
| `status` | String(50) | `pending`, `copying`, `transforming`, `completed`, `failed` |
| `rule_execution_run_id` | UUID | Cross-DB ref to Platform `rule_execution_runs` |
| `transformation_result_id` | String(100) | Cross-DB ref to Platform `transformation_results.execution_id` |
| `quality_score_before` | Float | Score before rules execution |
| `quality_score_after` | Float | Score after rules execution |
| `records_modified` | Integer | Count of rows modified by rules |
| `rules_applied` | Integer | Count of rules executed |
| `is_active` | Boolean | Soft delete flag |
| `is_latest` | Boolean | Only one per source_table_id |
| `created_by` | UUID | Who triggered |
| `created_at` | DateTime(tz) | |
| `updated_at` | DateTime(tz) | |

**Transformation table standard columns** (added to every physical `trn_*` table):

| Column | Type | Description |
|--------|------|-------------|
| `_trn_id` | UUID PK | `DEFAULT gen_random_uuid()` |
| `_trn_src_id` | UUID | Links back to `_src_id` in source table |
| `_trn_iteration` | INTEGER | Which iteration (1, 2, 3...) |
| `_trn_modified` | BOOLEAN | `DEFAULT FALSE` — was this row modified? |
| `_trn_rules_applied` | INTEGER | `DEFAULT 0` — count of rules that modified row |
| `_trn_quality_flag` | VARCHAR(20) | `DEFAULT 'pending'` — pending/passed/failed/warning |
| `_trn_created_at` | TIMESTAMPTZ | `DEFAULT CURRENT_TIMESTAMP` |
| `_trn_updated_at` | TIMESTAMPTZ | `DEFAULT CURRENT_TIMESTAMP` |

#### 4.A.2 New Service: `TransformationTableService`

**File:** `services/transformation_table_service.py`
**Pattern:** `__init__(self, platform_db, clientdata_db)` — dual-DB service

| Method | Description |
|--------|-------------|
| `create_iteration(source_table_id, project_id, created_by)` | Creates next iteration. If iter1: copies from `src_*` table. If iterN: copies from previous `trn_*_iter(N-1)`. Uses `CREATE TABLE trn_* AS SELECT ...` + adds `_trn_*` metadata columns. Sets `is_latest=True` on new, `is_latest=False` on previous. Registers in `transformation_table_definitions`. Returns definition |
| `get_iterations(source_table_id)` | List all iterations ordered by `iteration_number` |
| `get_latest(source_table_id)` | Get the single iteration where `is_latest=True` |
| `get_iteration(iteration_id)` | Single iteration by ID |
| `get_iteration_data(iteration_id, skip, limit)` | Paginated SELECT from physical `trn_*` table |
| `_validate_table_name(name)` | Regex check `^[a-zA-Z_][a-zA-Z0-9_]{0,62}$` |
| `_copy_table_with_metadata(source_tbl, target_tbl, iteration)` | DDL generation + execution |

#### 4.A.3 Rewrite: `transformation_tasks.py`

**Current state:** 424 lines of stubs with hardcoded DataFrame, fake rules, `time.sleep()` simulation, and fixed quality scores.

**New flow:**

1. Receive `source_table_id`, `project_id`, optional `iteration_number`
2. Create transformation table via `TransformationTableService.create_iteration()`
3. Calculate pre-transform quality score from existing rule execution data (or run qualification first)
4. Execute rules via `SourceTableRuleExecutor` in **TRANSFORMATION** mode against the `trn_*` table
5. Calculate post-transform quality score from actual rule pass/fail ratios
6. Update `TransformationTableDefinition` with final status, scores, records_modified
7. Create/update `TransformationResults` record with real metrics
8. Return execution summary

**Key changes from current:**
- No MinIO I/O — operates on physical DB tables
- No hardcoded rules — reads from Rules Catalog
- No `asyncio.run()` — all sync (matches Celery pattern)
- No placeholder quality scores — calculated from rule execution results
- Uses `source_table_id` instead of `file_id` as primary input

#### 4.A.4 Extend: `SourceTableRuleExecutor`

**Current state:** 1122 lines, production-ready, read-only execution. Needs WRITE mode.

**Add `execution_mode` parameter:**

```
execute_rules_on_source_table(
    source_table_id, project_id, run_type,
    execution_mode='QUALIFICATION',  # NEW: 'QUALIFICATION' or 'TRANSFORMATION'
    target_table_name=None,          # NEW: for TRANSFORMATION, the trn_* table to write to
    ...
)
```

**TRANSFORMATION mode changes:**
- After evaluating each rule on each row, if `value_before != value_after`: execute `UPDATE trn_table SET col = new_value WHERE _trn_id = row_id`
- Also update `_trn_modified = TRUE`, `_trn_rules_applied = _trn_rules_applied + 1`, `_trn_updated_at = NOW()`
- In QUALIFICATION mode (existing): no changes, read-only analysis

**Implementation:** Add a `_apply_transformation_update()` method called from `_execute_group_on_table()` when mode is TRANSFORMATION. Batch UPDATEs for performance (collect updates per chunk, execute as batch).

#### 4.A.5 Fix: `transformation_service.py`

**Current state:** 347 lines, all methods are `async` but use sync SQLAlchemy.

**Changes:**
- Remove `async` from all methods (sync SQLAlchemy session, no actual async I/O)
- Remove `asyncio.run()` calls from task
- Add `create_from_rule_run(run_id, transformation_table_id)` to bridge `RuleExecutionRun` results → `TransformationResults` with real metrics
- Keep existing CRUD methods but make sync

#### 4.A.6 Extend: API Endpoints

**File:** `api/v1/endpoints/transformations.py` (421 lines)

**New endpoints:**

| Endpoint | Description |
|----------|-------------|
| `GET /transformations/iterations/{source_table_id}` | List all transformation iterations for a source table |
| `GET /transformations/iteration/{iteration_id}` | Get single iteration details |
| `GET /transformations/iteration/{iteration_id}/data?skip=0&limit=100` | Preview paginated rows from `trn_*` table |
| `POST /transformations/source-table/apply` | New trigger endpoint accepting `source_table_id` (not just `file_id`) + optional `iteration_number` |

**Update existing:**
- `POST /transformations/rules/apply` — keep for backward compatibility but internally route to source table if available

#### 4.A.7 Extend: Schemas

**File:** `schemas/transformation_schemas.py` (288 lines)

**New schemas:**

| Schema | Fields |
|--------|--------|
| `TransformationIterationResponse` | `id`, `source_table_id`, `table_name`, `iteration_number`, `status`, `quality_score_before`, `quality_score_after`, `records_modified`, `rules_applied`, `row_count`, `is_latest`, `created_by`, `created_at` |
| `TransformationIterationListResponse` | `source_table_id`, `total_iterations`, `iterations: List[TransformationIterationResponse]` |
| `TransformationDataPreviewResponse` | `iteration_id`, `table_name`, `columns: List[str]`, `rows: List[Dict]`, `total_rows`, `skip`, `limit` |
| `ApplySourceTableTransformationRequest` | `source_table_id: UUID`, `project_id: UUID`, `rule_category_ids: Optional[List[UUID]]`, `priority: Optional[int]` |

#### 4.A.8 Migration

**File:** `migrations/clientdata/versions/20260301_0004_transformation_table_definitions.py`
**Chain:** `20260228_0003` → `20260301_0004`

Creates `transformation_table_definitions` table in Client Data DB.

#### 4.A.9 Model Registration

- `src/models/table_registry_clientdata_models.py` — import `TransformationTableDefinition`
- `src/models/__init__.py` — export `TransformationTableDefinition`

#### 4.A.10 Bugs Fixed in Part A

- S1-S5: All stub/placeholder code replaced with real implementation
- Real rules from Rules Catalog executed via SourceTableRuleExecutor
- Real quality scoring from actual rule pass/fail ratios
- Source table remains immutable — transformations write to dedicated tables
- Async/sync mismatch removed

---

### Part B — Frontend / UI

#### 4.B.1 TransformationsPage Updates

**File:** `frontend/src/pages/TransformationsPage.tsx` (807 lines)

The page currently operates on files. Updates needed:

| Component | Description |
|-----------|-------------|
| **Source table selector** | Add dropdown to select source table (from `useSourceTables` hook) as transformation target, alongside existing file-based flow |
| **Iteration history panel** | New panel showing all iterations for selected source table: iteration number, status badge, quality scores (before/after), records modified, duration, timestamp |
| **Re-transform button** | "Run Another Iteration" button that triggers new iteration on the latest |
| **Data preview drawer** | Click an iteration → slide-out drawer with paginated rows from the `trn_*` table showing `_trn_modified` flags, `_trn_rules_applied` count |
| **Iteration comparison** | Quality score progression display: iter1: 72% → iter2: 85% → iter3: 91% with visual progress bars |

#### 4.B.2 New Hooks

**File:** `frontend/src/hooks/useTransformations.ts` (98 lines — extend)

| Hook | Description |
|------|-------------|
| `useTransformationIterations(sourceTableId)` | React Query — fetches iteration list with 5s stale time |
| `useIterationData(iterationId, skip, limit)` | React Query — paginated data preview |
| `useApplySourceTableTransformation()` | Mutation — queues source-table-based transformation, invalidates iteration cache |

#### 4.B.3 New API Functions

**File:** `frontend/src/lib/transformation-api.ts` (82 lines — extend)

| Function | Endpoint |
|----------|----------|
| `getTransformationIterations(sourceTableId)` | `GET /api/v1/transformations/iterations/{id}` |
| `getIterationData(iterationId, skip, limit)` | `GET /api/v1/transformations/iteration/{id}/data` |
| `applySourceTableTransformation(req)` | `POST /api/v1/transformations/source-table/apply` |

#### 4.B.4 New Types

**File:** `frontend/src/lib/transformation-types.ts` (75 lines — extend)

| Type | Fields |
|------|--------|
| `TransformationIteration` | `id`, `source_table_id`, `table_name`, `iteration_number`, `status`, `quality_score_before`, `quality_score_after`, `records_modified`, `rules_applied`, `row_count`, `is_latest`, `created_by`, `created_at` |
| `TransformationIterationList` | `source_table_id`, `total_iterations`, `iterations: TransformationIteration[]` |
| `TransformationDataPreview` | `iteration_id`, `table_name`, `columns: string[]`, `rows: Record<string, unknown>[]`, `total_rows`, `skip`, `limit` |
| `ApplySourceTableTransformationRequest` | `source_table_id: string`, `project_id: string`, `rule_category_ids?: string[]`, `priority?: number` |

#### 4.B.5 Testable After Phase 1

- [ ] Select a source table with active rules → trigger transformation → verify `trn_*_iter1` table created in Client Data DB
- [ ] Verify rules executed in WRITE mode → rows updated in transformation table
- [ ] Verify `transformation_results` has real metrics (not hardcoded 72.5/85.0)
- [ ] Verify `transformation_table_definitions` record created with correct scores + row counts
- [ ] Run second iteration → verify `trn_*_iter2` created from iter1 data, iter1 marked `is_latest=False`
- [ ] View iteration history in frontend → see quality progression across iterations
- [ ] Preview iteration data → see paginated rows with `_trn_modified` flags

---

## 5. Phase 2: Mapping Execution — Fix 6 Crashes

### 5.1 Goal

Fix all 6 catalogued crashes so mapping execution works end-to-end. **Mapping now sources from the latest transformation table** if one exists, otherwise falls back to source table.

---

### Part A — Backend

#### 5.A.1 Fix: `mapping_execution_service.py` (1411 lines)

| Bug | Fix |
|-----|-----|
| **C1: ORM→JSONB serialization** (L135-139) | Add `_serialize_field_mappings(mapping)` that converts `FieldMappingDetail` ORM objects to JSONB dicts for snapshot columns: `field_mappings`, `transform_rules`, `reference_joins`, `default_values` |
| **X1: SQL injection** (L606-618, 627-645) | Replace f-string WHERE clauses with parameterized queries. Table names validated via `_validate_identifier()` regex |
| **G5: offset bug** (referenced in execution_tasks) | Ensure `_fetch_source_batch()` uses the actual offset parameter, not hardcoded `0` |
| **Transformation table lookup** | In source data resolution: query `transformation_table_definitions` for latest active iteration → use `trn_*` table as source; fall back to `src_*` if no transformation exists |

**New method: `_serialize_field_mappings(mapping: SourceToLoadMapping) -> dict`**

Iterates `mapping.field_mappings` ORM relationship, builds four dicts (`field_mappings`, `transform_rules`, `reference_joins`, `default_values`) keyed by `target_field_name`, values from the appropriate `FieldMappingDetail` attributes per `mapping_type`.

**New method: `_get_effective_source_table(source_table_id) -> str`**

Checks for latest transformation iteration → returns `trn_*` table name if exists, else `src_*` table name.

#### 5.A.2 Fix: `execution_tasks.py` (578 lines)

| Bug | Fix |
|-----|-----|
| **C2:** `apply_transform()` | Replace with existing transform rule logic from FieldMappingDetail. Remove `await` (sync method) |
| **C4:** `ReferenceLookupService(platform_db)` | Change to `ReferenceLookupService(platform_db, clientdata_db)` |
| **C5:** `source_table.schema_name` | Replace with validated constant `CLIENT_DATA_SCHEMA = "public"` |
| **C6:** `mapping.unmapped_required_targets` | Remove — compute dynamically from `load_table.required_fields` minus set of already-mapped target field names |
| **G5:** `offset: 0` hardcoded | Use loop variable `offset` in SQL execute params |

#### 5.A.3 Fix: `reference_lookup_service.py` (397 lines)

| Bug | Fix |
|-----|-----|
| **C3:** `LookupError` has no attributes | Add `__init__(self, message, lookup_name=None, lookup_key=None)` storing attributes as instance vars |
| **X2:** SQL injection in `bulk_lookup()` | Replace f-string IN clause with parameterized placeholders using `text()` bind params |

#### 5.A.4 Bugs Fixed in Part A

- C1-C6: All 6 catalogued crashes
- X1, X2: SQL injection in source_filter and bulk_lookup
- G5: Infinite loop from hardcoded offset
- `await` on sync methods removed

---

### Part B — Frontend / UI

#### 5.B.1 Minor MappingPage Update

`MappingPage.tsx` already exists with field mapping UI, AI suggestions, validation, execution panel. **Minor update only:**

| Update | Description |
|--------|-------------|
| Source indicator | Show which data source is being mapped: "Transformation Table iter2 (trn_dorse_suppliers_iter2)" vs "Source Table (src_dorse_suppliers)" |
| Status badge | If transformation exists for source table, show "Transformed" badge; else show "Raw" |

No new hooks or API functions needed — mapping page already calls mapping execution endpoints.

#### 5.B.2 Testable After Phase 2

- [ ] Create a `SourceToLoadMapping` with `FieldMappingDetail` records → execute → no crashes
- [ ] Verify mapping reads from latest transformation table (not raw source)
- [ ] Verify load table populated with transformed + mapped data
- [ ] Verify reference lookups work with correct dual-DB initialization
- [ ] Verify no SQL injection — test with `'; DROP TABLE --` in source_filter values
- [ ] Frontend mapping page shows correct source indicator

---

## 6. Phase 3: Dynamic Nested JSON Payload Builder

### 6.1 Goal

Replace flat `_build_payload()` with a dynamic nested JSON builder driven by endpoint schema. Support Supplier → Sites → Addresses hierarchy.

---

### Part A — Backend

#### 6.A.1 New Service: `PayloadBuilderService`

**File:** `services/payload_builder_service.py`
**Pattern:** `__init__(self, platform_db, clientdata_db)`

| Method | Description |
|--------|-------------|
| `build_payload(endpoint, row_data, load_table)` | Build complete JSON payload for a single parent record. Reads `OracleFusionEndpoint.field_mappings` (v1/v2) to map load table columns → API field names. Reads `OracleFusionSchema.writable_fields` to include only insertable fields. Returns dict ready for `json.dumps()` |
| `build_nested_payload(parent_endpoint, parent_row, child_endpoints)` | Extends `build_payload` with child resources. For each child endpoint: queries its load table for matching rows (via `_src_id` linkage or parent key), builds child array, nests under parent using child endpoint's resource name from `rest_parent_id_field` |
| `preview_payload(endpoint_id, limit)` | Dry-run: builds payloads for first N records without POSTing. Returns list of payloads for UI preview |

**Dynamic field resolution (zero hardcoding):**

1. Get endpoint's `field_mapping_version` (v1 or v2)
2. For v1 (flat): `endpoint.field_mappings` is `{ "source_col": "OracleFieldName" }`
3. For v2 (complex): `endpoint.field_mappings` has transform rules + reference joins
4. Get `OracleFusionSchema.writable_fields` for the endpoint → only include fields marked as insertable
5. Child detection: query endpoints where `rest_parent_endpoint_id == parent.id`
6. Child resource name: derived from child endpoint's `endpoint_code` or `oracle_api_name`

#### 6.A.2 Fix: `load_execution_service.py` (481 lines)

| Fix | Description |
|-----|-------------|
| Replace `_build_payload()` | Delegate to `PayloadBuilderService.build_payload()` for single records, `build_nested_payload()` when children exist |
| Fix `_extract_oracle_id()` | Use `response_id_field` from endpoint config with dotted path support (e.g., `"result.SupplierId"`) via recursive dict traversal |
| Fix hardcoded `"public"` schema | Use validated constant `CLIENT_DATA_SCHEMA = "public"` |

#### 6.A.3 Fix: `oracle_auth_handler.py` (329 lines)

| Fix | Description |
|-----|-------------|
| Token expiry check | `get_auth_header()`: replace `if not self.token` with `if not self._is_token_valid()` to handle expired OAuth tokens. `_is_token_valid()` already exists (L272-279) but isn't called from `get_auth_header()` |

#### 6.A.4 Bugs Fixed in Part A

- G2: Flat payload builder replaced with dynamic nested builder
- G3: Oracle ID extraction supports nested/dotted paths
- G4: Hardcoded schema replaced with validated constant
- G6: OAuth token expiry now checked before each request

---

### Part B — Frontend / UI

#### 6.B.1 Payload Preview Section

Add to `LoadExecutionPage.tsx` (490 lines):

| Component | Description |
|-----------|-------------|
| **"Preview Payloads" button** | Calls `PayloadBuilderService.preview_payload()` via new API endpoint |
| **JSON code viewer** | Syntax-highlighted display of nested JSON payload (read-only) |
| **Record count** | Shows "Previewing payload for record 1 of N" with prev/next navigation |
| **Nested structure indicator** | Visual tree showing parent → child resource hierarchy |

#### 6.B.2 New API Function

**File:** `frontend/src/lib/load-execution-api.ts` (152 lines — extend)

| Function | Endpoint |
|----------|----------|
| `previewPayloads(endpointId, limit)` | `GET /api/v1/load-executions/preview/{endpoint_id}?limit=5` |

#### 6.B.3 Testable After Phase 3

- [ ] Given Supplier endpoint + child Site endpoint → `build_nested_payload()` → verify JSON has `"sites": [...]` nested array
- [ ] Verify only writable fields from `OracleFusionSchema` are included
- [ ] Verify payload preview shows correct structure in frontend
- [ ] Verify OAuth token refresh works when token expires mid-load

---

## 7. Phase 4: Load Worker — Fix Celery Task + Deprecate Legacy

### 7.1 Goal

Consolidate two competing Celery task systems into one working pipeline. Wire PayloadBuilder. Archive the broken legacy file.

---

### Part A — Backend

#### 7.A.1 Extend: `load_execution_task.py` (103 lines)

| Enhancement | Description |
|-------------|-------------|
| Celery progress states | Add `self.update_state(state='PROGRESS', meta={'records_processed': N, 'total_records': T, 'percent': P})` at each batch completion |
| Cancellation polling | Check `if self.is_aborted(): break` between batches |
| PayloadBuilder integration | Wire `PayloadBuilderService` into the load flow |
| Error recovery | On partial failure: mark execution as `completed_with_errors`, not `failed` |

#### 7.A.2 Archive: `load_tasks.py` (731 lines)

Move to `src/workers/tasks/oracle_fusion/_deprecated/load_tasks.py`. This file has:
- 9+ `AttributeError` risks on non-existent model columns
- SQL injection in `_fetch_clientdata_records()`
- SOAP XML injection in `_build_soap_envelope()`
- Hardcoded Oracle ID field list
- Cannot run without crashing

#### 7.A.3 Fix: Auth Unification

**Current problem:** `load_execution_service.py` requires BOTH `OracleAPIConfig` (old system) AND `OracleFusionEndpoint` (new system) for auth.

**Fix:** Unified credential lookup:
1. Check `OracleFusionEndpoint.request_headers` for auth config (new way)
2. Fall back to `OracleAPIConfig` lookup by `endpoint.project_id` (backward compat)
3. Use `OracleAuthHandler` for token management in both cases

#### 7.A.4 Update: `celery_app.py` (301 lines)

- Remove `load_tasks` from auto-discovery and conditional imports
- Keep `load_execution_task` import
- Remove hardcoded Redis password from fallback config → require env var

#### 7.A.5 Bugs Fixed in Part A

- C7-C9: Eliminated by archiving `load_tasks.py`
- X3, X4: SQL injection and SOAP injection eliminated by archiving
- G1: Auth gap unified — single credential lookup chain

---

### Part B — Frontend / UI

#### 7.B.1 LoadExecutionPage Enhancements

**File:** `frontend/src/pages/LoadExecutionPage.tsx` (490 lines)

| Component | Description |
|-----------|-------------|
| **Real-time progress bar** | Poll Celery task state via `/progress` endpoint for `records_processed / total_records` percentage. Auto-refresh every 2s while running |
| **Per-record audit table** | Expandable table showing `OracleFusionLoadDetail` records: request payload snippet, HTTP status, Oracle ID captured, processing time. Click to expand full payload/response |
| **Dry-run mode toggle** | Toggle switch next to Execute button. When on, sends `dry_run: true` — payloads generated but not POSTed |
| **Error drill-down** | Click a failed record row → modal showing full Oracle error response body, HTTP status, error code |

#### 7.B.2 New Hooks File

**File:** `frontend/src/hooks/useLoadExecution.ts` (new)

| Hook | Description |
|------|-------------|
| `useLoadProgress(executionId)` | React Query — polls `/progress` every 2s while status is running/queued |
| `useLoadDetails(executionId, filter)` | React Query — paginated record details with status filter |
| `useCreateLoadExecution()` | Mutation — creates execution, invalidates list cache |
| `useCancelExecution()` | Mutation — cancels active execution |
| `useRetryFailed()` | Mutation — retries failed records |

#### 7.B.3 Testable After Phase 4

- [ ] Trigger load execution via Celery → verify progress updates visible in frontend (% bar animates)
- [ ] POST real Supplier data to Oracle Fusion test environment → verify 201 response
- [ ] Verify `OracleFusionLoadDetail` audit records created with full request/response
- [ ] Cancel mid-execution → verify execution stops and status = `cancelled`
- [ ] Dry run → verify payloads generated but not POSTed, visible in audit table
- [ ] Click failed record → error modal shows Oracle error response

---

## 8. Phase 5: Dynamic Response Tables

### 8.1 Goal

Replace fixed-schema `OracleFusionReferenceData` (hardcoded `oracle_supplier_id`, `oracle_customer_id`, etc.) with dynamically created response tables in Client Data DB, schema inferred from actual Oracle responses.

---

### Part A — Backend

#### 8.A.1 New Service: `ResponseTableService`

**File:** `services/response_table_service.py`
**Pattern:** `__init__(self, platform_db, clientdata_db)`

| Method | Description |
|--------|-------------|
| `capture_response(endpoint, execution_id, response_data, src_id, load_id)` | On first response for an endpoint+execution: infers column schema from response JSON keys/types, generates DDL, creates physical table `resp_{endpoint_code}_{exec_short_id}` in Client Data DB, registers in `reference_table_definitions` with `reference_type='oracle_response'`. Subsequent responses: append rows. New fields in response → `ALTER TABLE ADD COLUMN` |
| `get_response_table(execution_id, endpoint_code)` | Look up existing response table |
| `get_response_data(table_name, skip, limit)` | Paginated SELECT from response table |
| `_infer_column_type(key, value)` | Map Python types to PostgreSQL: `int→BIGINT`, `str→TEXT`, `bool→BOOLEAN`, `float→NUMERIC`, `dict→JSONB`, `list→JSONB`, `None→TEXT` |

**Standard columns on every `resp_*` table:**

| Column | Type | Description |
|--------|------|-------------|
| `_resp_id` | UUID PK | `DEFAULT gen_random_uuid()` |
| `_src_id` | UUID | Links back to source record |
| `_load_id` | UUID | Links to `OracleFusionLoadDetail.id` |
| `_load_execution_id` | UUID | Which execution created this |
| `_response_received_at` | TIMESTAMPTZ | `DEFAULT CURRENT_TIMESTAMP` |
| `_http_status_code` | INTEGER | HTTP response code |
| `_oracle_environment` | VARCHAR(100) | From execution config |
| `_is_active` | BOOLEAN | `DEFAULT TRUE` |

#### 8.A.2 Refactor: `response_capture_service.py` (283 lines)

| Fix | Description |
|-----|-------------|
| Delegate to `ResponseTableService` | For dynamic table creation — replaces current static DDL generation |
| Fix `oracle_environment` | Pass from `execution.oracle_environment` instead of broken `endpoint.project.oracle_environment` chain |
| Fix silent skip | Always capture response even when `oracle_id` is None — mark `_oracle_id` as null but still store all response fields |
| Remove `capture_config` gate | Response capture always happens for POST responses. Config controls enrichment (GET), not base capture |

#### 8.A.3 Fix: `load_execution_service.py`

| Fix | Description |
|-----|-------------|
| Always call response capture | Remove `if capture_config and oracle_id:` gate — call `ResponseTableService.capture_response()` for every POST response |
| Pass execution context | Include `execution.oracle_environment`, `execution.id` in capture call |

#### 8.A.4 Bugs Fixed in Part A

- G8: Response capture no longer silently skipped
- G9: `oracle_environment` captured correctly from execution context
- G10: Response capture gate removed — always captures
- Fixed-schema limitation removed — any Oracle entity response is handled dynamically

---

### Part B — Frontend / UI

#### 8.B.1 ReferenceTablesPage Enhancement

**File:** `frontend/src/pages/ReferenceTablesPage.tsx` (229 lines)

| Component | Description |
|-----------|-------------|
| **Response tables filter** | New filter chip: "Response Tables" — filters `reference_table_definitions` where `reference_type='oracle_response'` |
| **Response data grid** | Click a response table → show all rows in data grid with auto-sized columns (reuse `OracleDataGrid` component) |
| **Schema viewer** | Expandable section showing inferred column definitions: column name, PostgreSQL type, sample value from first row |
| **Execution link** | Each response table card shows which load execution created it (link to LoadExecutionPage detail view) |
| **Export button** | Download response table data as XLSX (calls existing export endpoint pattern) |

#### 8.B.2 Testable After Phase 5

- [ ] POST Supplier to Oracle test env → verify `resp_suppliers_<id>` table auto-created in Client Data DB
- [ ] Verify columns match Oracle's actual response fields (SupplierId, SupplierNumber, PartyId, etc.)
- [ ] POST second Supplier → verify row appended (no table re-creation)
- [ ] Response with new fields → verify `ALTER TABLE ADD COLUMN` executed
- [ ] View response table in frontend → data grid shows all responses with correct columns
- [ ] Failed POST (4xx) → verify response still captured with `_http_status_code` and error body
- [ ] Schema viewer shows inferred types

---

## 9. Phase 6: Parent-Child Load Orchestration

### 9.1 Goal

Wire all phases for the full Supplier hierarchy: Supplier → Sites → Addresses. Parent loads feed Oracle IDs into child load tables.

---

### Part A — Backend

#### 9.A.1 Rewrite: `LoadOrchestrationService` (178 lines — mostly stubs)

| Method | Description |
|--------|-------------|
| `get_load_sequence(project_id, entity_type_id)` | Query all endpoints for entity type ordered by `load_sequence`. For each: look up `LoadTableDefinition` by `endpoint.id`, count pending rows in load table. Return real `load_table_id`, `load_table_name`, `pending_records`, `total_records` |
| `validate_prerequisites(project_id, entity_type_id)` | Check: (1) all mappings approved for this entity's endpoints, (2) sign-off status, (3) load tables populated, (4) parent endpoints have response data available |
| `build_dependency_graph(endpoints)` | From `depends_on_endpoint_id` + `dependency_type`, build DAG. Validate no cycles. Return topologically sorted execution order |
| `start_orchestration(project_id, entity_type_id, created_by)` | Create execution records for each endpoint in dependency order. Return orchestration run ID |
| `inject_parent_ids(parent_endpoint, child_endpoint, execution_id)` | After parent load completes: read Oracle IDs from parent's response table, UPDATE child load table rows with `_parent_oracle_id` |
| `get_orchestration_status(orchestration_id)` | Return real status from execution records — replace hardcoded placeholder |

#### 9.A.2 New: Orchestration Celery Task

**File:** `src/workers/tasks/oracle_fusion/orchestration_task.py`

**Task: `orchestrate_entity_load`**

1. Get dependency-sorted endpoint list via `build_dependency_graph()`
2. For each level in dependency order:
   - Execute load via `execute_oracle_load_task`
   - Wait for completion
   - Extract Oracle IDs from response table via `ResponseTableService`
   - Inject into child load tables via `inject_parent_ids()`
3. Track overall orchestration status with progress updates
4. Use Celery `chain()` for sequential execution within dependency levels

#### 9.A.3 Fix: API Endpoints

**File:** `api/v1/endpoints/load_orchestration.py` (82 lines)

| Endpoint | Status | Change |
|----------|--------|--------|
| `GET /.../sequence` | EXISTS | Fix to call `get_load_sequence()` with real data |
| `GET /.../validate` | EXISTS | Fix approval/sign-off lookup to be endpoint-specific |
| `POST /.../start` | EXISTS | Wire to orchestration Celery task |
| `POST /.../{id}/cancel` | EXISTS (STUB) | Implement actual cancellation — revoke Celery tasks |
| `GET /.../{id}/status` | EXISTS (STUB) | Return real status from `get_orchestration_status()` |

#### 9.A.4 Extend: Schemas

**File:** `schemas/load_orchestration_schemas.py` (83 lines)

**Existing schemas work.** Add:

| Schema | Fields |
|--------|--------|
| `OrchestrationStatusResponse` | `orchestration_id`, `status`, `endpoints: List[EndpointStatus]`, `started_at`, `completed_at`, `parent_ids_injected: int` |
| `EndpointStatus` | `endpoint_id`, `endpoint_name`, `load_sequence`, `status`, `records_processed`, `records_succeeded`, `records_failed` |

#### 9.A.5 Bugs Fixed in Part A

- S6, S7: `pending_records`, `total_records`, `load_table_id`, `load_table_name` now return real data
- S8: Cancel endpoint calls actual service
- G7: Dependency chain validated and enforced via topological sort

---

### Part B — Frontend / UI

#### 9.B.1 LoadExecutionPage Orchestration Tab

**File:** `frontend/src/pages/LoadExecutionPage.tsx` (490 lines)

The "Orchestrated Sequence" tab already exists as a placeholder. Enhance:

| Component | Description |
|-----------|-------------|
| **Dependency tree visualization** | Indented list showing endpoint hierarchy with status badges: Supplier (level 1) → Sites (level 2) → Addresses (level 3). Lines connecting parent→child |
| **One-click orchestrate** | "Load All" button triggers full hierarchy load via `POST /load-orchestration/start` |
| **Cascading progress** | Show parent progress first, then as it completes, child progress appears. Each level shows its own progress bar + record counts |
| **Response chain view** | After parent completes: show "Injected 42 SupplierId values into Sites load table" with count |
| **Prerequisites check** | Before orchestrate: call `/validate` and show any blockers (unapproved mappings, missing sign-offs) |

#### 9.B.2 Testable After Phase 6 (Full E2E)

1. [ ] Upload Supplier XLSX → source table created in Client Data DB
2. [ ] Run qualification → rules execute, scores calculated
3. [ ] Run transformation → `trn_*_iter1` created, rules modify in WRITE mode, quality tracked
4. [ ] Run mapping → load table populated from latest transformation table
5. [ ] Trigger orchestrated load:
   - [ ] Supplier POST to Oracle → 201 → response captured to `resp_suppliers_*` table
   - [ ] Supplier `SupplierId` extracted → injected into Site load table `_parent_oracle_id`
   - [ ] Site POST to Oracle → 201 → response captured to `resp_supplier_sites_*` table
   - [ ] Site `SupplierSiteId` extracted → injected into Address load table
   - [ ] Address POST → response captured
6. [ ] All response tables visible in frontend with correct data
7. [ ] Audit trail in `OracleFusionLoadDetail` for every record
8. [ ] Orchestration status shows cascading progress per level

---

## 10. Files Summary

### 10.1 New Files

| # | File | Phase | DB | Purpose |
|---|------|-------|----|---------|
| 1 | `src/models/transformation_table_model.py` | 1A | Client Data | `TransformationTableDefinition` model |
| 2 | `services/transformation_table_service.py` | 1A | Both | Copy source → transformation table, manage iterations |
| 3 | `migrations/clientdata/versions/20260301_0004_...py` | 1A | Client Data | Migration |
| 4 | `services/payload_builder_service.py` | 3A | Both | Dynamic nested JSON payload builder |
| 5 | `services/response_table_service.py` | 5A | Both | Dynamic response table creation |
| 6 | `src/workers/tasks/oracle_fusion/orchestration_task.py` | 6A | — | Celery orchestration task |
| 7 | `src/workers/tasks/oracle_fusion/_deprecated/load_tasks.py` | 4A | — | Archived legacy (moved) |
| 8 | `frontend/src/hooks/useLoadExecution.ts` | 4B | — | Load execution React Query hooks |

### 10.2 Modified Files (Backend — Part A across phases)

| # | File | Phase | Key Changes |
|---|------|-------|-------------|
| 1 | `src/workers/tasks/transformation/transformation_tasks.py` | 1A | Full rewrite — trn table, rules WRITE mode, real metrics |
| 2 | `services/source_table_rule_executor.py` | 1A | Add `execution_mode=TRANSFORMATION` for write-back |
| 3 | `services/transformation_service.py` | 1A | Remove async, add `create_from_rule_run()` |
| 4 | `api/v1/endpoints/transformations.py` | 1A | Add iteration listing, data preview endpoints |
| 5 | `schemas/transformation_schemas.py` | 1A | Add iteration/preview schemas |
| 6 | `src/models/table_registry_clientdata_models.py` | 1A | Register TransformationTableDefinition |
| 7 | `src/models/__init__.py` | 1A | Export TransformationTableDefinition |
| 8 | `services/mapping_execution_service.py` | 2A | Serialize FieldMappingDetail, fix SQL injection, use trn table |
| 9 | `src/workers/tasks/mapping_execution/execution_tasks.py` | 2A | Fix C2-C6 crashes |
| 10 | `services/reference_lookup_service.py` | 2A | Add LookupError attributes, fix SQL injection |
| 11 | `services/load_execution_service.py` | 3A-5A | PayloadBuilder, auth fix, response capture fix |
| 12 | `services/oracle_auth_handler.py` | 3A | Token expiry check |
| 13 | `services/response_capture_service.py` | 5A | Delegate to ResponseTableService, fix oracle_environment |
| 14 | `services/load_orchestration_service.py` | 6A | Rewrite stubs with real implementation |
| 15 | `api/v1/endpoints/load_execution.py` | 4A | Progress polling fixes |
| 16 | `api/v1/endpoints/load_orchestration.py` | 6A | Wire cancel endpoint, status endpoint |
| 17 | `schemas/load_execution_schemas.py` | 4A | Minor updates for progress response |
| 18 | `schemas/load_orchestration_schemas.py` | 6A | Add orchestration status schemas |
| 19 | `src/workers/celery_app.py` | 4A | Remove legacy imports |

### 10.3 Modified Files (Frontend — Part B across phases)

| # | File | Phase | Key Changes |
|---|------|-------|-------------|
| 1 | `frontend/src/pages/TransformationsPage.tsx` | 1B | Iteration history, re-transform, data preview |
| 2 | `frontend/src/hooks/useTransformations.ts` | 1B | Add iteration hooks |
| 3 | `frontend/src/lib/transformation-api.ts` | 1B | Add iteration API functions |
| 4 | `frontend/src/lib/transformation-types.ts` | 1B | Add iteration types |
| 5 | `frontend/src/pages/LoadExecutionPage.tsx` | 4B, 6B | Progress bar, audit table, dry-run, orchestration tab |
| 6 | `frontend/src/pages/ReferenceTablesPage.tsx` | 5B | Response tables filter + data grid + schema viewer |

---

## 11. Build Sequence

Each phase has two parts. **Part A (Backend) must be completed before Part B (UI)** within each phase. Phases are sequential.

| Step | Phase | Part | Scope | Depends On | Key Risk |
|------|-------|------|-------|------------|----------|
| 1 | **1** | **A** | Backend: model, service, task rewrite, migration, endpoints, schemas | None | Migration + DDL |
| 2 | **1** | **B** | UI: iteration history, data preview, re-transform | 1A | Component complexity |
| 3 | **2** | **A** | Backend: 6 crash fixes + SQL injection | 1A | Precise ORM serialization |
| 4 | **2** | **B** | UI: minor mapping page update | 2A | Minimal |
| 5 | **3** | **A** | Backend: payload builder, auth fix | 2A | Nested JSON correctness |
| 6 | **3** | **B** | UI: payload preview | 3A | JSON viewer component |
| 7 | **4** | **A** | Backend: Celery fixes, archive legacy | 3A | Task lifecycle |
| 8 | **4** | **B** | UI: progress bar, audit table, dry-run | 4A | Polling + expansion |
| 9 | **5** | **A** | Backend: response table service, capture fixes | 4A | Dynamic DDL |
| 10 | **5** | **B** | UI: response tables filter + grid | 5A | Data grid display |
| 11 | **6** | **A** | Backend: orchestration rewrite, Celery task | 5A | Dependency resolution |
| 12 | **6** | **B** | UI: orchestration tree, cascading progress | 6A | Tree visualization |

**After each Part A:** Verify backend changes work (run relevant endpoint tests, check DB).
**After each Part B:** Run `npx tsc -b` to verify TypeScript compiles cleanly.
**After each full phase:** `docker compose build api worker frontend && docker compose up -d`

---

## 12. Verification Plan

### 12.1 Per-Phase Verification

| Phase | Part A Verification | Part B Verification |
|-------|--------------------|--------------------|
| 1 | Query Client Data DB: `SELECT * FROM transformation_table_definitions`. Verify `trn_*` physical table exists. Check `transformation_results` for real scores | Iteration list renders. Data preview drawer shows rows. Quality bars display correctly |
| 2 | Execute mapping with FieldMappingDetails → no Python exceptions. Load table has rows. Parameterized SQL verified | Source indicator badge shows in mapping page |
| 3 | `PayloadBuilderService.preview_payload()` → nested JSON matches Oracle REST schema | Payload preview renders in code viewer |
| 4 | POST to Oracle test env → 201. `OracleFusionLoadDetail` audit records exist. Celery state progression works | Progress bar animates. Audit table expands. Dry-run toggle works |
| 5 | After POST → `reference_table_definitions` has `reference_type='oracle_response'`. Physical `resp_*` table has data | Response tables filter shows tables. Data grid renders. Schema viewer works |
| 6 | Orchestrate Supplier+Sites+Addresses → parent IDs cascade → all response tables populated | Dependency tree renders. Progress cascades. Response chain view shows injection counts |

### 12.2 Full E2E Golden Path

```
Upload DORSECustomers.xlsx
    → src_dorse_suppliers created (50 records)
    → Qualify (rules from catalog)
    → Transform iter1 → trn_dorse_suppliers_iter1 (rules in WRITE mode)
    → Transform iter2 → trn_dorse_suppliers_iter2 (quality improved)
    → Map (from latest trn table → load table)
    → Load Supplier to Oracle → resp_suppliers_* created
    → Load Sites (with parent SupplierId) → resp_supplier_sites_* created
    → Load Addresses (with parent SupplierSiteId) → resp_supplier_addresses_* created
    → All response data visible in UI
```

---

## 13. All Bugs Cross-Reference

| ID | Description | Phase | Part | Fix Location |
|----|-------------|-------|------|-------------|
| S1 | Hardcoded placeholder DataFrame | 1 | A | transformation_tasks.py |
| S2 | Hardcoded placeholder rules list | 1 | A | transformation_tasks.py |
| S3 | `time.sleep(0.1)` simulating rules | 1 | A | transformation_tasks.py |
| S4 | Quality scores hardcoded 72.5/85.0 | 1 | A | transformation_tasks.py |
| S5 | MinIO save placeholder | 1 | A | transformation_tasks.py |
| S6 | `pending_records` always 0 | 6 | A | load_orchestration_service.py |
| S7 | `load_table_id` always None | 6 | A | load_orchestration_service.py |
| S8 | Cancel returns hardcoded response | 6 | A | load_orchestration.py |
| C1 | ORM→JSONB field mapping serialization | 2 | A | mapping_execution_service.py |
| C2 | `apply_transform()` does not exist | 2 | A | execution_tasks.py |
| C3 | `LookupError` has no attributes | 2 | A | reference_lookup_service.py |
| C4 | `ReferenceLookupService` missing `clientdata_db` | 2 | A | execution_tasks.py |
| C5 | `schema_name` not on model | 2 | A | execution_tasks.py |
| C6 | `unmapped_required_targets` not on model | 2 | A | execution_tasks.py |
| C7-C9 | Legacy `load_tasks.py` all broken | 4 | A | Archived to `_deprecated/` |
| X1 | SQL injection in source_filter | 2 | A | mapping_execution_service.py |
| X2 | SQL injection in bulk_lookup | 2 | A | reference_lookup_service.py |
| X3 | SQL injection in load_tasks | 4 | A | Archived |
| X4 | SOAP XML injection | 4 | A | Archived |
| G1 | Two auth systems half-integrated | 4 | A | load_execution_service.py |
| G2 | Flat payload builder (no nesting) | 3 | A | payload_builder_service.py (new) |
| G3 | Oracle ID extraction assumes flat | 3 | A | load_execution_service.py |
| G4 | Hardcoded `"public"` schema | 3 | A | load_execution_service.py |
| G5 | `offset: 0` → infinite loop | 2 | A | execution_tasks.py |
| G6 | OAuth token expiry not checked | 3 | A | oracle_auth_handler.py |
| G7 | Child load ordering not enforced | 6 | A | load_orchestration_service.py |
| G8 | Response capture silently skipped | 5 | A | response_capture_service.py |
| G9 | `oracle_environment` always None | 5 | A | response_capture_service.py |
| G10 | Response capture gated behind oracle_id | 5 | A | load_execution_service.py |
