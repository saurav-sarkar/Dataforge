# DataForge AI — Data Profiling & Qualification Scoring Implementation Plan

## Context

DataForge AI needs a Data Profiling & Qualification Scoring system that evaluates uploaded files for data quality readiness before Oracle Fusion load. The system must:
- Profile files (EDA: nulls, duplicates, special chars, multi-line data, comma-in-cell, patterns)
- Score files using entity-specific qualification dimensions (D1-D7) with configurable weights
- Store scoring rules as Global Settings per entity (knowledge base)
- Seed baseline rules for Employee, Supplier, Customer
- Auto-create Issue tickets when problems are found, set file status to "review"

Design specs: `docs/DatasetQualification/` (6 documents defining algorithm, entity-specific rules, dimension weights, hard blocks, decision matrix).

---

## File Inventory

| # | Phase | File | Action |
|---|-------|------|--------|
| 1 | 1-Models | `src/models/qualification_models.py` | **NEW** |
| 2 | 1-Models | `src/models/__init__.py` | MODIFY |
| 3 | 1-Models | `src/models/file_model.py` | MODIFY (add 4 cols) |
| 4 | 1-Models | `migrations/versions/20260210_0039_qualification_tables.py` | **NEW** |
| 5 | 1-Models | `migrations/seed_data/qualification_rules_seed.json` | **NEW** |
| 6 | 2-Services | `services/profiling_service.py` | **NEW** |
| 7 | 2-Services | `services/qualification_scoring_service.py` | **NEW** |
| 8 | 2-Services | `services/qualification_rule_service.py` | **NEW** |
| 9 | 2-Worker | `src/workers/tasks/profiling/__init__.py` | **NEW** |
| 10 | 2-Worker | `src/workers/tasks/profiling/qualification_tasks.py` | **NEW** |
| 11 | 2-Worker | `src/workers/celery_app.py` | MODIFY (add autodiscover) |
| 12 | 3-API | `schemas/qualification_schemas.py` | **NEW** |
| 13 | 3-API | `api/v1/endpoints/qualification.py` | **NEW** |
| 14 | 3-API | `api/v1/router.py` | MODIFY (add router) |
| 15 | 4-Frontend | `frontend/src/lib/qualification-types.ts` | **NEW** |
| 16 | 4-Frontend | `frontend/src/lib/qualification-api.ts` | **NEW** |
| 17 | 4-Frontend | `frontend/src/hooks/useQualification.ts` | **NEW** |
| 18 | 4-Frontend | `frontend/src/pages/ProfilingPage.tsx` | REWRITE |
| 19 | 4-Frontend | `frontend/src/components/QualificationScoreCard.tsx` | **NEW** |
| 20 | 4-Frontend | `frontend/src/components/QualificationBadge.tsx` | **NEW** |
| 21 | 4-Frontend | `frontend/src/pages/settings/QualificationRulesSection.tsx` | **NEW** |
| 22 | 4-Frontend | `frontend/src/pages/SettingsPage.tsx` | MODIFY |
| 23 | 4-Frontend | `frontend/src/pages/FilesPage.tsx` | MODIFY (add badge+action) |
| 24 | 5-Tests | `tests/unit/test_qualification_scoring.py` | **NEW** |
| 25 | 5-Tests | `tests/unit/test_profiling_service.py` | **NEW** |
| 26 | 5-Tests | `tests/unit/test_qualification_rules.py` | **NEW** |
| 27 | 5-Tests | `tests/integration/test_qualification_api.py` | **NEW** |
| 28 | 5-Tests | `tests/e2e/Test-QualificationGoldenPath.ps1` | **NEW** |

**Total: 28 files (20 new, 8 modified)**

---

## Phase 1: Models & Migration

### 1.1 `src/models/qualification_models.py` (NEW)

Three models in Platform DB:

**QualificationRule** — Global per-entity scoring rules (knowledge base)
```
Table: qualification_rules
- id                 UUID PK (UUIDMixin)
- entity_type_id     FK -> entity_types.id, NOT NULL, indexed
- dimension_code     String(10): D1..D7
- dimension_name     String(100)
- weight             Numeric(5,4): e.g. 0.15, 0.25
- is_active          Boolean, default True
- is_stub            Boolean, default False (True for D4, D6 which are future phases)
- config             JSONB -- dimension-specific params:
                       D1: {row_shift_block_pct: 5.0}
                       D2: {mandatory_columns: [...], min_completeness_pct: 95}
                       D3: {patterns: {col: regex}, max_lengths: {col: N}, valid_values: {col: [...]}}
                       D5: {natural_key_columns: [...], block_threshold_pct: 1.0}
                       D7: {date_columns: [...], format: "YYYY-MM-DD"} (HCM only)
- description        Text
- version            Integer, default 1
- created_at, updated_at (TimestampMixin)
- created_by, updated_by (AuditMixin)
UniqueConstraint(entity_type_id, dimension_code, version)
```

**QualificationProfile** — Per-file EDA profiling results
```
Table: qualification_profiles
- id                    UUID PK
- file_id               FK -> file_catalog.file_id (PostgreSQL_UUID as_uuid=True), UNIQUE
- entity_type_id        FK -> entity_types.id, nullable
- project_id            FK -> projects.id, NOT NULL
- profiling_status      String(30): pending/running/completed/failed
- profiling_started_at  TIMESTAMP(tz)
- profiling_completed_at TIMESTAMP(tz)
- profiling_duration_ms Integer
- profiling_error       Text
- celery_task_id        String(255)
- row_count             Integer
- column_count          Integer
- file_encoding         String(50)
- has_header            Boolean
- delimiter             String(10)
- column_profiles       JSONB: [{col_name, dtype_inferred, null_count, null_pct,
                          distinct_count, distinct_pct, min_length, max_length,
                          avg_length, special_char_count, special_char_pct,
                          multiline_count, multiline_pct, comma_in_cell_count,
                          comma_in_cell_pct, top_values: [{val, count}],
                          top_patterns: [{pattern, count, example}]}]
- total_null_pct        Numeric(7,4)
- total_duplicate_pct   Numeric(7,4)
- total_duplicate_rows  Integer
- special_char_pct      Numeric(7,4)
- multiline_pct         Numeric(7,4)
- comma_in_cell_pct     Numeric(7,4)
- empty_column_count    Integer
- malformed_row_count   Integer
- row_shift_count       Integer
- encoding_errors       Integer
- raw_profile           JSONB (full profile data for deep-dive)
- created_at, updated_at
```

**QualificationScore** — Per-file scoring result
```
Table: qualification_scores
- id                          UUID PK
- file_id                     FK -> file_catalog.file_id, UNIQUE
- profile_id                  FK -> qualification_profiles.id
- entity_type_id              FK -> entity_types.id, NOT NULL
- project_id                  FK -> projects.id, NOT NULL
- d1_structural_integrity     Numeric(7,4), nullable
- d2_mandatory_completeness   Numeric(7,4), nullable
- d3_domain_validity          Numeric(7,4), nullable
- d4_reference_validity       Numeric(7,4), nullable (stub -> 100.0)
- d5_uniqueness_duplicates    Numeric(7,4), nullable
- d6_mapping_coverage         Numeric(7,4), nullable (stub -> 100.0)
- d7_date_effectivity         Numeric(7,4), nullable (HCM only)
- dimension_details           JSONB: {D1: {sub_scores, violations, samples}, ...}
- readiness_score             Numeric(7,4): weighted avg 0-100
- confidence_score            Numeric(7,4): 0.0-1.0
- decision                    String(30): BLOCKED / READY_FOR_LOAD / READY_WITH_FIXES
- decision_reason             Text
- hard_blocks                 JSONB: [{dimension, rule, threshold, actual, message}]
- confidence_penalties        JSONB: [{type, impact, reason}]
- weights_snapshot            JSONB: {D1: 0.15, D2: 0.30, ...}
- recommended_actions         JSONB: [str, str, ...]
- issues_created_count        Integer, default 0
- issue_ids                   JSONB: [uuid, ...]
- scored_at                   TIMESTAMP(tz)
- created_at, updated_at
```

### 1.2 `src/models/file_model.py` (MODIFY)

Add 4 columns to FileCatalog class:
```python
qualification_status       = Column(String(30), index=True)      # pending/running/completed/failed
qualification_score        = Column(Numeric(7, 4))               # readiness score 0-100
qualification_decision     = Column(String(30), index=True)      # BLOCKED/READY_FOR_LOAD/READY_WITH_FIXES
qualification_completed_at = Column(TIMESTAMP(timezone=True))
```

### 1.3 `src/models/__init__.py` (MODIFY)

Add import block and `__all__` entries for QualificationRule, QualificationProfile, QualificationScore.

### 1.4 Migration: `migrations/versions/20260210_0039_qualification_tables.py`

- down_revision: `'20260210_0038_create_ai_gateway_governance_tables'`
- Creates 3 tables: qualification_rules, qualification_profiles, qualification_scores
- Adds 4 columns to file_catalog
- Uses `postgresql.ENUM(create_type=False)` pattern for any enums
- Calls `seed_qualification_rules()` at end of upgrade

### 1.5 Seed Data: `migrations/seed_data/qualification_rules_seed.json`

Baseline rules for 3 entities (SUPPLIER, CUSTOMER, EMPLOYEE) with dimensions and weights from the design docs.

---

## Phase 2: Services & Worker

### 2.1 `services/profiling_service.py` (NEW)

**ProfilingService** — EDA profiling engine:
1. Load FileCatalog record, verify exists
2. Create/update QualificationProfile with status=running
3. Download file from MinIO via minio_service
4. Parse into pandas DataFrame (xlsx/csv/tsv detection)
5. For each column: profile nulls, distinct values, special chars, multiline, comma-in-cell, patterns, top values
6. Compute file-level aggregates
7. Detect structural issues: malformed rows, row-shift (column count mismatch), encoding errors
8. Persist results in QualificationProfile
9. Update FileCatalog.qualification_status = 'profiled'

### 2.2 `services/qualification_scoring_service.py` (NEW)

**QualificationScoringService** — Dimension scoring engine:

**Dimensions:**
- **D1 Structural Integrity**: penalty = (malformed/total)*50 + (row_shift/total)*40 + (encoding_errors>0?10:0) + special_char/multiline/comma penalties. Hard block: row_shift_rate > config threshold
- **D2 Mandatory Completeness**: per-column completeness for mandatory columns. Hard block: any mandatory col below threshold
- **D3 Domain Validity**: pattern/regex checks, max_length violations, valid_value checks
- **D4 Reference Validity**: **stub** (returns 100.0) — future phase
- **D5 Uniqueness/Duplicates**: D5 = 100 - (duplicate_rate * 100). Hard block: duplicate_rate > threshold
- **D6 Mapping Coverage**: **stub** (returns 100.0) — future phase
- **D7 Date Effectivity**: (HCM only) date format compliance, null dates, future dates, overlapping dates

**Scoring Pipeline:**
1. Load profile and rules
2. Compute each dimension score
3. Normalize weights (exclude stubs, renormalize to sum=1.0)
4. Calculate readiness = weighted average
5. Check hard blocks -> if any: decision=BLOCKED, readiness capped at 49
6. Compute confidence via penalty model
7. Apply decision matrix: BLOCKED / READY_FOR_LOAD / READY_WITH_FIXES
8. Persist score
9. Update FileCatalog columns
10. Auto-create Issues for problems

**Decision Matrix:**
- Any hard_block -> BLOCKED
- readiness >= 85 AND confidence >= 0.85 -> READY_FOR_LOAD
- readiness >= 70 AND confidence >= 0.65 -> READY_WITH_FIXES
- else -> BLOCKED

**Confidence Penalty Model:**
- base = readiness / 100
- Penalties: each hard_block -0.25, D4<98% -0.15, dup>threshold/2 -0.10, structural>10 -0.10
- confidence = clamp(base - penalties, 0, 1)

### 2.3 `services/qualification_rule_service.py` (NEW)

CRUD service for QualificationRule:
- list_rules, get_rules_for_entity, get_rule
- create_rule, update_rule, delete_rule (soft-delete via is_active=False)
- clone_rules (between entities), validate_weights (sum check)

### 2.4 Worker: `src/workers/tasks/profiling/qualification_tasks.py` (NEW)

Celery task `profiling.qualify_file`:
1. Run ProfilingService.run_profiling()
2. Run QualificationScoringService.score_file()
3. Report progress via self.update_state()

### 2.5 `src/workers/celery_app.py` (MODIFY)

Add `'src.workers.tasks.profiling'` to autodiscover_tasks list. Route already configured.

---

## Phase 3: API & Schemas

### 3.1 `schemas/qualification_schemas.py` (NEW)

Pydantic v2 schemas:
- QualificationRuleCreate, QualificationRuleUpdate, QualificationRuleResponse
- QualificationProfileResponse (full EDA results)
- QualificationScoreResponse (dimension scores, readiness, confidence, decision)
- QualifyFileRequest, QualifyFileResponse, QualificationSummaryResponse

### 3.2 `api/v1/endpoints/qualification.py` (NEW)

**IMPORTANT**: Router has NO prefix (router.py adds `/qualification`). Avoids double-prefix bug.

```
POST   /qualify                         Trigger profiling+scoring -> returns Celery task_id
POST   /qualify-batch                   Trigger for multiple files
GET    /status/{task_id}                Poll Celery task status
GET    /profile/{file_id}               Get profiling EDA results
GET    /score/{file_id}                 Get qualification score
GET    /scores?project_id=&decision=    List scores with filters
GET    /rules?entity_type_id=           List qualification rules
GET    /rules/{rule_id}                 Get single rule
POST   /rules                           Create rule
PUT    /rules/{rule_id}                 Update rule
DELETE /rules/{rule_id}                 Soft-delete (deactivate)
POST   /rules/clone                     Clone rules between entities
GET    /rules/validate-weights          Validate weights sum
GET    /summary/{project_id}            Dashboard aggregates
```

### 3.3 `api/v1/router.py` (MODIFY)

Add qualification router with prefix `/qualification`.

---

## Phase 4: Frontend

### 4.1 Types, API, Hooks

- `qualification-types.ts` — TypeScript interfaces matching backend schemas
- `qualification-api.ts` — Axios API client for all qualification endpoints
- `useQualification.ts` — React Query hooks for profiles, scores, rules, mutations

### 4.2 `ProfilingPage.tsx` (REWRITE)

Replace mock-data placeholder with real implementation:
1. **Header bar**: Project selector, Entity Type filter, "Run Qualification" button
2. **Summary cards row**: Total Files | Avg Readiness | Blocked (red) | Ready for Load (green)
3. **Scores table**: File name, Entity, Readiness (progress bar), Confidence, Decision (badge), Date, Actions
4. **File detail panel** (expandable): Score card with D1-D7 bars, decision badge, hard blocks, recommended actions, column profiling table, issues created
5. **Task progress overlay**: Progress bar polling Celery

### 4.3 Components

- `QualificationScoreCard.tsx` — Dimension scores as horizontal bars, readiness number, confidence gauge, decision badge
- `QualificationBadge.tsx` — BLOCKED (red/shield), READY_FOR_LOAD (green/check), READY_WITH_FIXES (amber/wrench), PENDING (gray/clock)

### 4.4 Settings

- `QualificationRulesSection.tsx` — Entity selector, rules table with editable weights, is_active toggle, config editor, weight validation, clone button
- `SettingsPage.tsx` (MODIFY) — Add Qualification Rules to settings groups

### 4.5 `FilesPage.tsx` (MODIFY)

- Add QualificationBadge column to files table
- Add "Qualify" action button in file row actions dropdown

---

## Phase 5: Testing

### 5.1 Unit Tests

- `test_qualification_scoring.py` — D1-D7 computation, weight normalization, decision matrix, confidence penalties
- `test_profiling_service.py` — Column profiling, special chars, multiline, row shifts, aggregates
- `test_qualification_rules.py` — CRUD, cloning, weight validation

### 5.2 Integration Tests

- `test_qualification_api.py` — Full API lifecycle: qualify file, poll status, get profile/score, CRUD rules, verify issue auto-creation

### 5.3 E2E Test

- `Test-QualificationGoldenPath.ps1` — Upload file, qualify, verify score, verify issues, verify file status

---

## Key Design Decisions

1. **FileCatalog PK is `file_id`** (PostgreSQL_UUID as_uuid=True) — NOT `id` from UUIDMixin
2. **QualificationRule is GLOBAL** (like EntityType) — entity_type_id FK, no project_id
3. **D4 & D6 are stubs** — return 100.0, weight excluded from normalization via `is_stub=true`
4. **Weight normalization** — active non-stub weights renormalized to sum=1.0
5. **IssueSource.AUTO_PROFILING** already exists (governance_models.py) — reuse directly
6. **Celery route 'profiling.*'** already configured (celery_app.py) — just add autodiscover
7. **No double prefix** — qualification.py router has NO prefix, router.py adds `/qualification`
8. **Issue auto-creation** — parent issue + child issues per dimension failure. Self-assigned to file uploader
9. **File status** — qualification_status tracks profiling lifecycle; processing_status set to 'review' when issues found
10. **Concurrency guard** — skip if qualification_status == 'running' for same file

---

## Verification Plan

1. **Migration**: `docker exec -it df-dasm-api alembic upgrade head` — tables created
2. **Seed**: Query `qualification_rules` — 3 entities x 6-7 dimensions = ~19 rules seeded
3. **API smoke**: `curl http://localhost:8000/api/v1/qualification/rules` -> returns seeded rules
4. **Qualify file**: Upload test xlsx -> POST qualify -> poll status -> GET score
5. **Issue check**: GET issues with source=auto_profiling -> verify auto-created
6. **Frontend**: Navigate to Profiling page -> select file -> verify scores render
7. **Settings**: Navigate to Settings -> Qualification Rules -> verify CRUD works
8. **Unit tests**: `docker exec -it df-dasm-api python -m pytest tests/unit/test_qualification_*.py -v`
9. **Integration**: `docker exec -it df-dasm-api python -m pytest tests/integration/test_qualification_api.py -v`
10. **tsc check**: `cd frontend && npx tsc -b` — no unused imports or type errors
