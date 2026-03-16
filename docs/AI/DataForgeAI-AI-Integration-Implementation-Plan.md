# DataForge AI — Unified AI Integration Implementation Plan

**Version:** 1.3
**Date:** February 27, 2026 (Week 23 complete — Phase 5 COMPLETE)
**Scope:** AI Query Engine (DFMiner) + AI Mapping Engine (DASM)
**Duration:** 7 Weeks (Weeks 17–23)
**Prerequisites:** DFMiner v1.0.0 (Phase 4 complete), DASM Rules Engine operational

---

## 1. Executive Summary

This plan integrates AI capabilities into two areas of the DataForge AI platform:

1. **DFMiner AI Query Engine** — Upgrades the existing NL→SQL feature into a full AI-driven data mining engine with schema embeddings, training pipelines, feedback loops, and governed query learning.

2. **DASM AI Mapping Engine** — Adds AI-powered field mapping suggestions, transformation rule generation, and reference data resolution for the Source→Load data conversion pipeline. Mapping Business Rules become a new category in the existing Rules Engine.

### Key Architectural Decision: Embed, Don't Add

The v1.2 blueprint proposed a **separate microservice** (`df-ai-query` on port 8091 with its own PostgreSQL + PGVector). This plan **rejects that approach** in favor of:

- **DFMiner AI** → Extends existing DFMiner (port 8001), reuses Platform DB, AI Gateway, Redis
- **DASM AI Mapping** → Extends existing DASM API (port 8000), reuses Platform DB + Client Data DB
- **Shared PGVector** → `pgvector` extension added to existing Platform PostgreSQL (no new container)
- **Shared AI Gateway** → Already running, already integrated into DFMiner

**Why:** Fewer containers, no cross-service auth complexity, shared DB transactions, consistent audit trail, simpler deployment.

---

## 2. Current State (What Exists)

### DFMiner AI (Already Built)
| Component | File | Status |
|-----------|------|--------|
| AI SQL Service | `dfminer/src/services/ai_sql_service.py` | Working — generate + fix via AI Gateway |
| AI Endpoints | `dfminer/src/api/endpoints/ai.py` | 2 endpoints: generate-sql, fix-sql |
| AI Schemas | `dfminer/src/schemas/ai.py` | Request/response models |
| Schema Cache | `dfminer/src/services/schema_cache.py` | Redis DB 5, TTL-based |
| AI Gateway | `ai-gateway:8080` | Claude Sonnet 4, virtual key auth |
| Audit Logging | `dfminer_audit_log` | All AI operations logged |

### DASM Rules Engine (Already Built)
| Component | Table | Status |
|-----------|-------|--------|
| Rules | `rules` | 10 rule types, priority, dependencies |
| Categories | `rule_categories` | Module-based grouping |
| Scopes | `rule_scopes` | Global/Country/Region/OpCo |
| Execution | `rule_execution_runs` → `rule_executions` → `rule_execution_details` | Group checkpoints, Celery async |
| Templates | `rule_templates` | Reusable rule blueprints |
| Project Rules | `project_rules` | Per-project config overrides |

### DASM Mapping System (Already Built)
| Component | Table (DB) | Status |
|-----------|------------|--------|
| Source Tables | `source_table_definitions` (Client) | Schema + data from uploads |
| Load Tables | `load_table_definitions` (Client) | Oracle Fusion target definitions |
| Reference Tables | `reference_table_definitions` (Client) | Lookup data from DFMiner/Oracle |
| Mappings | `source_to_load_mappings` (Client) | Mapping header with AI fields |
| Field Mappings | `field_mapping_details` (Client) | Per-field rules, AI suggestion fields |
| Governance | `mapping_versions`, `mapping_approvals` (Platform) | Version control + approval workflow |
| Execution | `mapping_executions` (Platform) | Celery-based batch processing |

### What's Missing
| Gap | Impact |
|-----|--------|
| No PGVector / embeddings | Can't do semantic schema search |
| No training pipeline | AI has no domain knowledge beyond schema cache |
| No feedback loop | Can't learn from user corrections |
| No AI query history table | No tracking of NL→SQL generation quality |
| No Mapping Business Rules category | Can't manage mapping logic as governed rules |
| No AI mapping suggestions | Manual mapping only, no AI assistance |
| No AI mapping rule generation | No automatic transformation rule creation |
| No AI reference resolution | No intelligent lookup matching |

---

## 3. Architecture

### 3.1 High-Level Data Flow

```
                     ┌────────────────────────────────┐
                     │          AI GATEWAY             │
                     │    (Claude Sonnet 4, port 8080) │
                     └────────┬───────────┬────────────┘
                              │           │
              ┌───────────────┘           └──────────────────┐
              ▼                                              ▼
   ┌─────────────────────┐                    ┌──────────────────────┐
   │   DFMiner (8001)    │                    │     DASM (8000)      │
   │                     │                    │                      │
   │ AI Query Engine     │                    │ AI Mapping Engine    │
   │  • NL → SQL         │                    │  • Field suggestions │
   │  • Schema context   │                    │  • Rule generation   │
   │  • Training         │                    │  • Ref resolution    │
   │  • Feedback         │                    │  • Quality scoring   │
   │  • Explain          │                    │                      │
   └──────────┬──────────┘                    └──────────┬───────────┘
              │                                          │
              ▼                                          ▼
   ┌──────────────────────────────────────────────────────────────┐
   │                    Platform PostgreSQL                       │
   │                                                              │
   │  Existing:                    New (shared):                  │
   │  • dfminer_* tables           • dfminer_ai_queries           │
   │  • rules, rule_categories     • dfminer_ai_feedback          │
   │  • mapping_versions           • dfminer_ai_training_corpus   │
   │  • project_ai_configs         • dfminer_ai_embeddings (PGV)  │
   │                               • mapping_ai_suggestions       │
   │                                                              │
   └──────────────────────────────────────────────────────────────┘
              │
              ▼
   ┌──────────────────────────────────────────────────────────────┐
   │                  Client Data PostgreSQL                      │
   │                                                              │
   │  Existing:                                                   │
   │  • source_table_definitions                                  │
   │  • load_table_definitions                                    │
   │  • reference_table_definitions                               │
   │  • source_to_load_mappings                                   │
   │  • field_mapping_details                                     │
   └──────────────────────────────────────────────────────────────┘
```

### 3.2 Component Responsibilities

| Component | Location | Responsibility |
|-----------|----------|----------------|
| **AI Query Service** | DFMiner | NL→SQL generation, explain, context assembly |
| **AI Training Service** | DFMiner | Schema embedding, template training, query learning |
| **AI Feedback Service** | DFMiner | User ratings, corrected SQL, learning loop |
| **Schema Context Builder** | DFMiner | Hybrid retrieval (vector + keyword + RBAC filter) |
| **SQL Validator** | DFMiner | Safety gate (existing DML guard + new AI checks) |
| **AI Mapping Service** | DASM | Field mapping suggestions, rule generation |
| **Mapping Rule Service** | DASM | CRUD for Mapping Business Rules (extends Rules Engine) |
| **AI Reference Resolver** | DASM | Intelligent lookup matching across reference tables |

---

## 4. Database Changes

### 4.1 Platform DB — PGVector Extension

```sql
-- Enable pgvector on existing Platform PostgreSQL
CREATE EXTENSION IF NOT EXISTS vector;
```

No new container needed. PGVector is added via Alembic migration to Platform DB.

### 4.2 New DFMiner Tables (Platform DB, `dfminer_` prefix)

#### `dfminer_ai_queries` — AI Query History
| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID PK | |
| `user_id` | VARCHAR(255) | Who asked |
| `connection_id` | UUID FK | Oracle connection used |
| `question` | TEXT | Natural language input |
| `generated_sql` | TEXT | AI-generated SQL |
| `executed_sql` | TEXT NULL | Final SQL after validation |
| `explanation` | TEXT | AI explanation |
| `tables_used` | JSONB | Tables referenced |
| `confidence` | VARCHAR(20) | low/medium/high |
| `correctness_score` | INTEGER NULL | 0–100, post-execution |
| `status` | VARCHAR(50) | generated, executed, failed, approved |
| `rows_returned` | INTEGER NULL | |
| `execution_time_ms` | INTEGER NULL | |
| `context_docs` | JSONB NULL | Embedding docs used for generation |
| `created_at` | TIMESTAMPTZ | |

#### `dfminer_ai_feedback` — User Feedback
| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID PK | |
| `ai_query_id` | UUID FK | References dfminer_ai_queries |
| `user_id` | VARCHAR(255) | |
| `rating` | INTEGER | -1, 0, +1 |
| `comment` | TEXT NULL | |
| `corrected_sql` | TEXT NULL | User's corrected SQL |
| `created_at` | TIMESTAMPTZ | |

#### `dfminer_ai_training_corpus` — Approved Training Data
| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID PK | |
| `doc_type` | VARCHAR(50) | table_doc, column_doc, relationship_doc, template_doc, glossary_doc, query_pair |
| `doc_id` | VARCHAR(255) | External key (e.g., `table:HZ_PARTIES`) |
| `title` | VARCHAR(500) | Human-readable title |
| `text` | TEXT | Document content |
| `metadata` | JSONB | Module, system, sensitivity, tags |
| `source` | VARCHAR(100) | schema_extract, manual, approved_query, template |
| `is_approved` | BOOLEAN DEFAULT false | Steward approval required |
| `approved_by` | VARCHAR(255) NULL | |
| `approved_at` | TIMESTAMPTZ NULL | |
| `created_by` | VARCHAR(255) | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

#### `dfminer_ai_embeddings` — Vector Store (PGVector)
| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID PK | |
| `doc_type` | VARCHAR(50) | Same as training_corpus |
| `doc_id` | VARCHAR(255) | Reference to training_corpus |
| `text` | TEXT | Embedded text chunk |
| `embedding` | VECTOR(1536) | OpenAI text-embedding-3-large dimension |
| `metadata` | JSONB | table_name, module, sensitivity |
| `created_at` | TIMESTAMPTZ | |

**Indexes:** IVFFlat on `embedding` (lists=100), B-tree on `doc_type`, `doc_id`

### 4.3 New DASM Table (Platform DB)

#### `mapping_ai_suggestions` — AI Mapping Suggestions
| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID PK | |
| `mapping_id` | UUID | References source_to_load_mappings (cross-DB) |
| `target_field_name` | VARCHAR(200) | Load table field |
| `suggested_mapping_type` | VARCHAR(50) | direct, transformation, lookup, constant, etc. |
| `suggested_source_field` | VARCHAR(200) NULL | Source field name |
| `suggested_source_fields` | JSONB NULL | Multiple source fields |
| `suggested_transform_rule` | JSONB NULL | Transformation configuration |
| `suggested_lookup_config` | JSONB NULL | Reference table lookup config |
| `suggested_constant_value` | VARCHAR(500) NULL | |
| `confidence_score` | INTEGER | 0–100 |
| `reasoning` | TEXT | AI explanation of suggestion |
| `status` | VARCHAR(50) DEFAULT 'pending' | pending, accepted, rejected, modified |
| `accepted_by` | VARCHAR(255) NULL | |
| `accepted_at` | TIMESTAMPTZ NULL | |
| `created_at` | TIMESTAMPTZ | |

### 4.4 Mapping Business Rules — New Rule Category

**Seed data** (inserted into existing `rule_categories` table):

| category_code | category_name | module | description |
|---------------|---------------|--------|-------------|
| `MAP_DIRECT` | Direct Mapping | MAPPING | 1:1 source → target field mapping |
| `MAP_TRANSFORM` | Transformation Mapping | MAPPING | Apply transformation function (concat, split, format, calculate) |
| `MAP_LOOKUP` | Lookup Mapping | MAPPING | Reference table lookup to resolve values |
| `MAP_CONSTANT` | Constant Mapping | MAPPING | Fixed value assignment |
| `MAP_DEFAULT` | Default Value Mapping | MAPPING | Default when source is NULL |
| `MAP_ENRICH` | Enrichment Mapping | MAPPING | Enrich from external source/API |
| `MAP_COND` | Conditional Mapping | MAPPING | IF/THEN/ELSE logic |
| `MAP_CONCAT` | Concatenation Mapping | MAPPING | Combine multiple source fields |
| `MAP_DERIVE` | Derived Mapping | MAPPING | Calculated from expressions |
| `MAP_CROSSREF` | Cross-Reference Mapping | MAPPING | Map using cross-reference table |

**Rule numbering convention:** `MAP-{CATEGORY_SHORT}-{NNN}`
Examples: `MAP-DIR-001`, `MAP-TRF-001`, `MAP-LKP-001`

---

## 5. Implementation Phases

### Phase A: DFMiner AI Query Engine Enhancement (Weeks 17–19)

#### Week 17 — Schema Embeddings + Enhanced Context

| # | Task | Details |
|---|------|---------|
| 17.1 | **PGVector migration** | Alembic migration for Platform DB: `CREATE EXTENSION vector`, create `dfminer_ai_queries`, `dfminer_ai_feedback`, `dfminer_ai_training_corpus`, `dfminer_ai_embeddings` tables |
| 17.2 | **AI Query History model** | SQLAlchemy models for all 4 new tables in `dfminer/src/models/` |
| 17.3 | **Schema Context Builder** | New service: `schema_context_builder.py` — extracts schema from Redis cache, generates table/column/relationship docs, stores in training_corpus |
| 17.4 | **Embedding Service** | New service: `embedding_service.py` — calls AI Gateway for text-embedding-3-large, upserts into dfminer_ai_embeddings |
| 17.5 | **Hybrid Retrieval** | Extend `ai_sql_service.py` — vector similarity + keyword match + RBAC filter → build context bundle for SQL generation |
| 17.6 | **Enhanced generate-sql** | Upgrade endpoint: save to ai_queries table, use embedding-based context, return confidence score, track tables_used |
| 17.7 | **Tests** | 30+ tests: models, embedding service, context builder, hybrid retrieval |

**Dependencies:** PostgreSQL pgvector extension must be available in Docker image.

#### Week 18 — Training Pipeline + Feedback + Learning

| # | Task | Details |
|---|------|---------|
| 18.1 | **Training Pipeline Service** | `training_pipeline_service.py` — orchestrates schema extraction → normalize → embed → store |
| 18.2 | **Celery Training Tasks** | `training_tasks.py` — async: `train_schema`, `train_templates`, `train_from_history` |
| 18.3 | **Training API endpoints** | `POST /ai/train/schema` (extract + embed), `POST /ai/train/templates` (from saved queries), `POST /ai/train/approve` (approve corpus entry) |
| 18.4 | **Feedback Service** | `ai_feedback_service.py` — save feedback, auto-create training pair from corrected SQL |
| 18.5 | **Feedback Endpoints** | `POST /ai/feedback` (rate + correct), `GET /ai/feedback/{query_id}` |
| 18.6 | **Query Learning** | When feedback rating=+1 and corrected_sql provided → auto-create `query_pair` in training_corpus (pending approval) |
| 18.7 | **Celery Beat Schedule** | Weekly schema re-embedding job |
| 18.8 | **Tests** | 30+ tests: training pipeline, feedback, learning loop |

#### Week 19 — AI Query UI + Safety + Explain

| # | Task | Details |
|---|------|---------|
| 19.1 | **SQL Validator Enhancement** | `ai_sql_validator.py` — schema validation (tables/columns exist), join validity check, Cartesian product detection, correctness scoring (0–100) |
| 19.2 | **Explain Endpoint** | `POST /ai/explain` — parse SQL structure, return tables/columns/filters/joins/business_meaning |
| 19.3 | **Suggest Endpoint** | `POST /ai/suggest` — follow-up query suggestions based on current context |
| 19.4 | **AI Query History UI** | Frontend: AI query history panel, feedback buttons (thumbs up/down), correction modal |
| 19.5 | **AI Training Admin UI** | Frontend: Training status panel in Admin → AI tab, corpus browser, approve/reject |
| 19.6 | **Confidence Display** | Frontend: Show confidence badge + correctness score on generated SQL |
| 19.7 | **Tests** | 30+ tests: validator, explain, suggest, E2E |

---

### Phase B: DASM AI Mapping Engine (Weeks 20–22)

#### Week 20 — Mapping Business Rules + AI Mapping Service Foundation

| # | Task | Details |
|---|------|---------|
| 20.1 | **Mapping Rule Categories seed** | Alembic migration: insert 10 mapping rule categories into `rule_categories` (module=MAPPING) |
| 20.2 | **Mapping Rule Templates** | Seed `rule_templates` with 20+ mapping rule templates (direct, concat, lookup, conditional, etc.) |
| 20.3 | **AI Mapping Service** | `ai_mapping_service.py` — accepts source table schema + load table schema → generates field mapping suggestions via AI Gateway |
| 20.4 | **Mapping AI Suggestions model** | SQLAlchemy model for `mapping_ai_suggestions` table, Alembic migration |
| 20.5 | **Mapping Context Builder** | Build prompt context from: source columns + load columns + reference tables + existing mapping rules + Oracle Fusion domain knowledge |
| 20.6 | **AI Mapping Endpoints** | `POST /api/v1/mappings/{mapping_id}/ai-suggest` — generate AI suggestions for unmapped fields |
| 20.7 | **Tests** | 25+ tests: mapping service, context builder, suggestion model |

#### Week 21 — AI Accept/Reject + Transform Generator + Reference Resolver + Bulk Celery ✅

| # | Task | Details | Status |
|---|------|---------|--------|
| 21.1 | **Suggestion Lifecycle Schemas** | 15 Pydantic v2 schemas: accept/reject/modify request/response, bulk accept, bulk suggest, transform generate, reference resolve | ✅ Done |
| 21.2 | **AI Transformation Rule Generator** | `ai_transform_generator.py` — deterministic patterns (date format, case, trim, type conversion, padding) + AI Gateway fallback + validation against sample data | ✅ Done |
| 21.3 | **AI Reference Resolver** | `ai_reference_resolver.py` — dual-DB, fuzzy column/table name scoring (SequenceMatcher), AI Gateway fallback for ambiguous matches, builds lookup_config | ✅ Done |
| 21.4 | **Suggestion Lifecycle Service** | `suggestion_lifecycle_service.py` — reject (status guard), accept (creates FieldMappingDetail + DRAFT Rule), modify-and-accept, bulk accept (by IDs/batch/confidence), mapping completeness tracking | ✅ Done |
| 21.5 | **Rule Catalogue Integration** | `MAPPING_TYPE_TO_CATEGORY` map (10 types → 10 categories), auto rule_code generation (`MAP-DIR-001`), `MAP_GLOBAL` scope, DRAFT status for AI rules | ✅ Done |
| 21.6 | **8 New API Endpoints** | accept, reject, modify, bulk-accept, ai-suggest-all (Celery), ai-suggest-all/status (polling), ai-generate-transform, ai-resolve-reference | ✅ Done |
| 21.7 | **Bulk Suggest Celery Task** | `ai_mapping.bulk_suggest` — batched processing, progress tracking via `update_state()`, task route in `mapping_execution` queue | ✅ Done |
| 21.8 | **Seed + Migration** | `28-seed-mapping-rule-scope.sql` (MAP_GLOBAL scope), migration `_0056` (chain: `_0055 → _0056`) | ✅ Done |
| 21.9 | **Tests** | 42 tests across 11 classes: transform deterministic (7), reference scoring (5), reject (3), accept (5), modify (3), rule catalogue (4), bulk accept (2), endpoints (5), schemas (4), seed (2), migration (2) | ✅ 42/42 |

**Files created (7):** `schemas/suggestion_lifecycle_schemas.py`, `services/ai_transform_generator.py`, `services/ai_reference_resolver.py`, `services/suggestion_lifecycle_service.py`, `src/workers/tasks/ai_mapping_tasks.py`, `migrations/seed_data/28-seed-mapping-rule-scope.sql`, `migrations/versions/20260227_0056_mapping_rule_scope.py`
**Files modified (2):** `api/v1/endpoints/ai_mapping.py` (+8 endpoints), `src/workers/celery_app.py` (+task route, +autodiscover, +import)
**Test file (1):** `tests/unit/test_week21.py` (42 tests)

#### Week 22 — Mapping Quality Score + Governance Integration ✅ COMPLETE

**Scope change:** Frontend tasks (22.1–22.3, 22.5) deferred to dedicated UI sprint. Week 22 focused on backend quality scoring + governance bridge.

| # | Task | Details | Status |
|---|------|---------|--------|
| 22.1 | **Mapping AI UI — Suggestion Panel** | Frontend: Per-field AI suggestion badge on MappingPage | DEFERRED (UI sprint) |
| 22.2 | **Mapping AI UI — Bulk Suggest** | Frontend: "AI Auto-Map" button on mapping toolbar | DEFERRED (UI sprint) |
| 22.3 | **Mapping AI UI — Accept/Reject** | Frontend: Accept/Reject/Modify UI | DEFERRED (UI sprint) |
| 22.4 | **Mapping Quality Score** | Six-dimension quality scoring: MQ1 Field Completeness (25%), MQ2 Required Coverage (30%), MQ3 AI Confidence (10%), MQ4 Rule Coverage (15%), MQ5 Reference Coverage (10%), MQ6 Transform Coverage (10%). Grade A-F, approval readiness gate (overall >= 70, MQ2 >= 80). Read-only, dual-DB. | ✅ |
| 22.5 | **Mapping Rules in Rules Tab** | Frontend: Rules page mapping filter | DEFERRED (UI sprint) |
| 22.6 | **Governance Integration** | AI-generated mappings tagged `ai_generated=true` (MappingTag). Auto-trigger approval workflow when quality thresholds met. Non-fatal hooks on accept + bulk-accept endpoints. | ✅ |
| 22.7 | **Rule Tag Enhancement** | `Rule.tags` now includes `{"ai_generated": true, "suggestion_source": "..."}` on accept. No migration needed (existing JSON column). | ✅ |
| 22.8 | **Quality Score Endpoint** | `GET /mappings/{mapping_id}/quality-score` → `MappingQualityScoreResponse`. 12th endpoint in ai_mapping.py. | ✅ |
| 22.9 | **Tests** | 32 tests across 7 classes: dimensions (8), edge cases (5), scoring (4), schemas (4), governance (5), rule tagging (3), endpoints (3) | ✅ 32/32 |

**Files created (3):** `schemas/mapping_quality_schemas.py`, `services/mapping_quality_service.py`, `services/mapping_governance_integration_service.py`
**Files modified (2):** `api/v1/endpoints/ai_mapping.py` (+1 endpoint, +governance hooks), `services/suggestion_lifecycle_service.py` (+Rule.tags)
**Test file (1):** `tests/unit/test_week22.py` (32 tests)

---

### Phase C: Integration + Production (Week 23) — ✅ COMPLETE

| # | Task | Details | Status |
|---|------|---------|--------|
| 23.1 | **Cross-System Integration** | DFMiner ↔ DASM bridge: ref table listing, bridge status, priority boost for `ref_dfm_` tables | ✅ |
| 23.2 | **Unified AI Dashboard** | Combined DFMiner + DASM metrics, period selector (7/14/30/90 days), 3 endpoints, frontend page | ✅ |
| 23.3 | **Load Testing** | 8 DASM AI scenarios + 4 DFMiner AI scenarios, httpx async, percentile stats | ✅ |
| 23.4 | **Embedding Performance Tuning** | Redis cache (DB 5, 1hr TTL), batch upsert (chunks of 20), IVFFlat reindex (sqrt formula) | ✅ |
| 23.5 | **Documentation** | AI Mapping Guide, DFMiner AI Chapter, 40-endpoint API Reference | ✅ |
| 23.6 | **Final E2E Test Suite** | Test-DFMinerAI-E2E.ps1 (8 steps), Test-AIMapping-E2E.ps1 (6 steps) | ✅ |
| 23.7 | **Version Bump** | DASM + DFMiner + frontend: 1.0.0 → 1.1.0 | ✅ |
| Tests | **Unit Tests** | 32 tests across 8 classes, all passing | ✅ 32/32 |

**Files created (18):** `schemas/cross_system_schemas.py`, `schemas/unified_dashboard_schemas.py`, `services/cross_system_bridge_service.py`, `services/unified_dashboard_service.py`, `api/v1/endpoints/cross_system.py`, `api/v1/endpoints/unified_dashboard.py`, `frontend/src/lib/unified-dashboard-api.ts`, `frontend/src/hooks/useUnifiedDashboard.ts`, `frontend/src/pages/UnifiedAIDashboardPage.tsx`, `dfminer/src/services/embedding_cache_service.py`, `dfminer/src/schemas/embedding_tuning.py`, `tests/load/load_test_ai.py`, `tests/e2e/Test-DFMinerAI-E2E.ps1`, `tests/e2e/Test-AIMapping-E2E.ps1`, `docs/AI/AI_Mapping_Guide.md`, `docs/DFMiner/DFMiner_AI_Chapter.md`, `docs/AI/API_Reference_AI_Integration.md`, `tests/unit/test_week23.py`
**Files modified (11):** `api/v1/router.py`, `api/v1/endpoints/__init__.py`, `services/ai_reference_resolver.py`, `dfminer/src/services/embedding_service.py`, `dfminer/src/api/endpoints/ai.py`, `dfminer/tests/load_test.py`, `frontend/src/components/Sidebar.tsx`, `frontend/src/layouts/AppShell.tsx`, `pyproject.toml`, `dfminer/src/core/config.py`, `frontend/package.json`

---

## 6. Mapping Business Rules — Detailed Design

### 6.1 Rule Category Hierarchy

```
Rules Engine
  ├── DC_ADDR  (Data Cleaning — Address)      ← existing
  ├── DC_CUST  (Data Cleaning — Customer)      ← existing
  ├── DC_SUPP  (Data Cleaning — Supplier)      ← existing
  ├── ...
  │
  └── MAPPING (NEW)
       ├── MAP_DIRECT    — 1:1 field mapping
       ├── MAP_TRANSFORM — Format, convert, calculate
       ├── MAP_LOOKUP    — Reference table lookup
       ├── MAP_CONSTANT  — Fixed value
       ├── MAP_DEFAULT   — Default when NULL
       ├── MAP_ENRICH    — External enrichment
       ├── MAP_COND      — IF/THEN/ELSE
       ├── MAP_CONCAT    — Combine fields
       ├── MAP_DERIVE    — Expression-based
       └── MAP_CROSSREF  — Cross-reference table
```

### 6.2 Rule Definition Schema (JSONB in `rules.rule_definition`)

#### MAP_DIRECT
```json
{
  "source_field": "CUSTOMER_NAME",
  "target_field": "PartyName",
  "case_transform": "upper"
}
```

#### MAP_TRANSFORM
```json
{
  "source_field": "PHONE_NUMBER",
  "target_field": "PhoneNumber",
  "transform_type": "format",
  "format_pattern": "+{country_code}-{area_code}-{number}",
  "source_fields": ["COUNTRY_CODE", "AREA_CODE", "PHONE_NUMBER"]
}
```

#### MAP_LOOKUP
```json
{
  "source_field": "COUNTRY_NAME",
  "target_field": "CountryCode",
  "reference_table": "ref_dfm_fnd_territories",
  "lookup_key": "TERRITORY_SHORT_NAME",
  "return_field": "TERRITORY_CODE",
  "no_match_action": "error"
}
```

#### MAP_CONSTANT
```json
{
  "target_field": "SetId",
  "constant_value": "300000001234567"
}
```

#### MAP_COND
```json
{
  "target_field": "AddressType",
  "conditions": [
    {"when": "ADDRESS_TYPE = 'BILL'", "then": "BILL_TO"},
    {"when": "ADDRESS_TYPE = 'SHIP'", "then": "SHIP_TO"}
  ],
  "else": "OTHER"
}
```

### 6.3 Rule Numbering

| Category | Prefix | Example |
|----------|--------|---------|
| Direct Mapping | MAP-DIR | MAP-DIR-001, MAP-DIR-002 |
| Transformation | MAP-TRF | MAP-TRF-001 |
| Lookup | MAP-LKP | MAP-LKP-001 |
| Constant | MAP-CST | MAP-CST-001 |
| Default | MAP-DFT | MAP-DFT-001 |
| Enrichment | MAP-ENR | MAP-ENR-001 |
| Conditional | MAP-CND | MAP-CND-001 |
| Concatenation | MAP-CAT | MAP-CAT-001 |
| Derived | MAP-DRV | MAP-DRV-001 |
| Cross-Reference | MAP-XRF | MAP-XRF-001 |

### 6.4 Integration with Existing Rules Engine

- Mapping rules use the **same `rules` table** — `category_id` points to MAP_* categories
- `applicable_entity_types` filters rules by entity (CUSTOMER, SUPPLIER, GL, etc.)
- `applicable_erp_systems` filters by target ERP (Oracle Fusion)
- `project_rules` table allows per-project enable/disable and priority overrides
- `rule_dependencies` supports sequencing (e.g., lookup must run before conditional)
- Mapping rule execution creates `rule_execution_runs` → `rule_executions` → `rule_execution_details`

### 6.5 AI → Rule Creation Flow

```
1. User uploads Source data file
2. Source table created (source_table_definitions)
3. User selects Load table target
4. Source-to-Load mapping created (source_to_load_mappings)
5. User clicks "AI Auto-Map"
6. AI analyzes source columns, target columns, reference tables
7. AI generates mapping_ai_suggestions (per unmapped target field)
8. User reviews suggestions:
   a. ACCEPT → Creates field_mapping_detail + Mapping Business Rule
   b. REJECT → Logged as feedback for AI learning
   c. MODIFY → User edits, then creates rule with modifications
9. Mapping rules available in Rules Engine for governance + re-execution
```

---

## 7. AI Gateway Integration Pattern

### 7.1 LLM Calls

All AI calls go through the existing AI Gateway (no direct OpenAI/Anthropic calls):

```
DFMiner/DASM → POST {AI_GATEWAY_BASE_URL}/v1/chat/completions
  Headers:
    x-custom-api-key: {virtual_key}
    Content-Type: application/json
  Body:
    model: claude-sonnet-4-20250514
    messages: [{role: system, content: ...}, {role: user, content: ...}]
    max_tokens: 2000
```

### 7.2 Embedding Calls

```
DFMiner → POST {AI_GATEWAY_BASE_URL}/v1/embeddings
  Headers:
    x-custom-api-key: {virtual_key}
  Body:
    model: text-embedding-3-large
    input: ["document text chunk"]
```

### 7.3 Virtual Keys

| Service | Virtual Key | Purpose |
|---------|-------------|---------|
| DFMiner AI Query | `vk-dataforge-dfminer-001` | NL→SQL generation, explain, fix |
| DFMiner AI Training | `vk-dataforge-dfminer-train-001` | Embedding generation (high volume) |
| DASM AI Mapping | `vk-dataforge-dasm-mapping-001` | Field mapping suggestions |

---

## 8. Safety & Governance

### 8.1 SQL Safety (DFMiner — existing + enhanced)

| Check | Existing | Enhanced |
|-------|----------|----------|
| DML blocking | Yes (dml_guard.py) | No change |
| Row limit enforcement | Yes (ROWNUM wrap) | No change |
| Query timeout | Yes (300s default) | No change |
| Table access rules | Yes (table_access_service) | Extended to AI-generated SQL |
| Data masking | Yes (data_masking_service) | Applied to AI query results |
| **Schema validation** | No | **NEW: verify tables/columns exist** |
| **Join validation** | No | **NEW: check FK relationships** |
| **Correctness scoring** | No | **NEW: 0–100 score** |
| **Confidence threshold** | No | **NEW: block execution if confidence < 40** |

### 8.2 Mapping Safety (DASM)

| Check | Description |
|-------|-------------|
| Approval required | AI-generated mapping rules marked `ai_suggested=true`, require steward approval |
| Human review | AI suggestions are `pending` until accepted by user |
| Audit trail | All AI suggestions logged with reasoning and confidence |
| Rule governance | Mapping rules go through same approval workflow as other rules |
| Preview mode | AI suggestions can be previewed before execution |

### 8.3 Training Safety

| Control | Description |
|---------|-------------|
| Approval required | Training corpus entries require steward approval before use |
| No PII in embeddings | Schema extraction strips sensitive column values |
| Versioned training | Each training run creates a version record |
| Rollback | Can revert to previous embedding set |

---

## 9. File Plan

### DFMiner (New/Modified Files)

```
dfminer/
├── migrations/versions/
│   └── 20260226_0008_ai_query_engine_tables.py     # PGVector + 4 AI tables
│
├── src/models/
│   ├── ai_query.py                                  # DFMinerAIQuery
│   ├── ai_feedback.py                               # DFMinerAIFeedback
│   ├── ai_training_corpus.py                        # DFMinerAITrainingCorpus
│   └── ai_embedding.py                              # DFMinerAIEmbedding (PGVector)
│
├── src/schemas/
│   └── ai.py                                        # EXTENDED with new schemas
│
├── src/services/
│   ├── ai_sql_service.py                            # EXTENDED — embedding context
│   ├── schema_context_builder.py                    # NEW — doc generation + retrieval
│   ├── embedding_service.py                         # NEW — AI Gateway embeddings
│   ├── ai_feedback_service.py                       # NEW — feedback + learning
│   ├── training_pipeline_service.py                 # NEW — schema→embed pipeline
│   └── ai_sql_validator.py                          # NEW — schema+join validation
│
├── src/api/endpoints/
│   └── ai.py                                        # EXTENDED — train, feedback, explain
│
├── src/workers/
│   └── training_tasks.py                            # NEW — Celery training jobs
│
└── tests/
    ├── test_week17.py
    ├── test_week18.py
    └── test_week19.py
```

### DASM (New/Modified Files)

```
src/
├── models/
│   └── mapping_ai_suggestion.py                     # Week 20 — AI suggestion model
│
├── schemas/
│   ├── ai_mapping_schemas.py                        # Week 20 — suggest/list/detail schemas
│   └── suggestion_lifecycle_schemas.py              # Week 21 — accept/reject/modify/bulk schemas
│
├── services/
│   ├── ai_mapping_service.py                        # Week 20 — orchestrator (thesaurus + AI)
│   ├── mapping_context_builder.py                   # Week 20 — rich context for AI prompts
│   ├── thesaurus_mapping_service.py                 # Week 20 — zero-cost synonym matching
│   ├── ai_field_mapping_service.py                  # Week 20 — AI Gateway field mapping
│   ├── suggestion_lifecycle_service.py              # Week 21 — accept/reject/modify/bulk (+tags Week 22)
│   ├── ai_transform_generator.py                    # Week 21 — deterministic + AI transforms
│   ├── ai_reference_resolver.py                     # Week 21 — fuzzy scoring + AI lookup
│   ├── mapping_quality_service.py                   # Week 22 — 6-dimension quality scoring
│   └── mapping_governance_integration_service.py    # Week 22 — AI→governance bridge
│
├── schemas/
│   └── mapping_quality_schemas.py                   # Week 22 — QualityDimension + ScoreResponse
│
├── api/v1/endpoints/
│   └── ai_mapping.py                                # Week 20 (3) + Week 21 (+8) + Week 22 (+1 = 12 total)
│
├── src/workers/tasks/
│   └── ai_mapping_tasks.py                          # Week 21 — Celery bulk suggest task
│
├── migrations/
│   ├── seed_data/
│   │   ├── 26-seed-mapping-rule-categories.sql      # Week 20 — 10 MAP_* categories
│   │   ├── 27-seed-mapping-rule-templates.sql       # Week 20 — 22 rule templates
│   │   └── 28-seed-mapping-rule-scope.sql           # Week 21 — MAP_GLOBAL scope
│   └── versions/
│       ├── 20260226_0055_mapping_ai_and_rules.py    # Week 20 — AI suggestions table + seeds
│       └── 20260227_0056_mapping_rule_scope.py      # Week 21 — MAP_GLOBAL scope seed
│
└── tests/unit/
    ├── test_week20.py                               # 42 tests
    ├── test_week21.py                               # 42 tests
    └── test_week22.py                               # 32 tests

frontend/src/                                        # Week 22 (planned)
├── pages/
│   ├── MappingPage.tsx                               # PLANNED — AI suggestion panel
│   └── dfminer/                                      # PLANNED — AI feedback UI
│
├── api/
│   └── mapping-ai-api.ts                             # PLANNED
│
└── hooks/
    └── useMappingAI.ts                               # PLANNED
```

---

## 10. Test Strategy

| Phase | New Tests (planned) | New Tests (actual) | Cumulative |
|-------|---------------------|--------------------|-----------:|
| Week 17 | 30+ | 64 | 400 |
| Week 18 | 30+ | 40 | 419 |
| Week 19 | 30+ | 44 | 463 |
| Week 20 | 25+ | 42 | 505 |
| Week 21 | 30+ | 42 | 547 |
| Week 22 | 20+ | 32 | 579 |
| Week 23 | 15+ | 32 | 611 |

**Test categories:**
- Unit: Model CRUD, service logic, prompt construction
- Integration: AI Gateway mock, PGVector queries, cross-DB mapping
- E2E: Full NL→SQL→execute→feedback cycle, source→AI-map→rule→execute cycle

---

## 11. Dependencies & Prerequisites

| Dependency | Status | Action |
|------------|--------|--------|
| PostgreSQL pgvector extension | Not installed | Add to `docker/base/Dockerfile` or use `pgvector/pgvector:pg17` image |
| AI Gateway running | Exists | Ensure embedding endpoint available |
| text-embedding-3-large model | Config needed | Configure in AI Gateway |
| AI Gateway virtual keys | Partially exists | Create training + mapping keys |
| DFMiner v1.0.0 | Complete | No action |
| DASM Rules Engine | Complete | No action |
| DASM Mapping System | Complete | No action |

---

## 12. Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| PGVector not in Docker image | Blocks Week 17 | Use `pgvector/pgvector:pg17` or install extension at build time |
| AI Gateway embedding endpoint not ready | Blocks embedding | Mock mode (store text without vectors, use keyword search fallback) |
| LLM hallucination on mappings | Bad rule suggestions | Confidence threshold + human review + schema validation |
| Training data volume | Slow embedding | Batch processing, incremental updates |
| Cross-DB complexity | Mapping AI needs both DBs | Same pattern as existing mapping services |

---

## 13. Success Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| NL→SQL generation accuracy | > 85% logical correctness | Benchmark suite (100+ questions) |
| SQL safety | 100% (no DML, no restricted tables) | Automated validator + audit |
| Field mapping suggestion acceptance rate | > 60% | Track accept/reject ratio |
| Mapping rule AI confidence | > 70% average | Confidence score tracking |
| Query generation latency | < 3 seconds | Performance monitoring |
| Mapping suggestion latency | < 5 seconds per field | Performance monitoring |
| Training pipeline completion | < 5 minutes (schema refresh) | Celery task monitoring |
| User feedback coverage | > 30% of AI queries rated | Track feedback/query ratio |

---

## 14. Summary Timeline

```
Week 17 │ DFMiner AI: PGVector + Schema Embeddings + Enhanced Context        ✅ COMPLETE
Week 18 │ DFMiner AI: Training Pipeline + Feedback + Query Learning          ✅ COMPLETE
Week 19 │ DFMiner AI: Validator + Explain + AI Query UI                      ✅ COMPLETE
Week 20 │ DASM AI:    Mapping Rules + Thesaurus + AI Suggestion Model        ✅ COMPLETE
Week 21 │ DASM AI:    Accept/Reject + Transform + Reference + Bulk Celery    ✅ COMPLETE
Week 22 │ DASM AI:    Quality Score + Governance Integration               ✅ COMPLETE
Week 23 │ Integration: Cross-System + Load Test + Docs + Release    ✅ COMPLETE
```

**Total new code estimated:** ~8,000–10,000 lines (backend + frontend)
**Total new tests:** 296 tests (611 total with Week 23)
**New tables:** 5 (4 DFMiner AI + 1 DASM mapping suggestions)
**New rule categories:** 10 (Mapping Business Rules)
**New services:** 8
**Modified services:** 3

---

## Week 23 — Completion Details

**Completed:** February 27, 2026
**Version:** 1.1.0

### Deliverables

| Task | Description | Files |
|------|-------------|-------|
| 23.1 | Cross-System Integration (DFMiner ↔ DASM bridge) | 3 new, 3 modified |
| 23.2 | Unified AI Dashboard (combined analytics) | 6 new, 2 modified |
| 23.3 | Load Testing (DASM + DFMiner AI scenarios) | 1 new, 1 modified |
| 23.4 | Embedding Performance Tuning (cache, batch, index) | 2 new, 2 modified |
| 23.5 | Documentation (3 guides) | 3 new, 2 modified |
| 23.6 | E2E Tests (DFMiner AI + AI Mapping) | 2 new |
| 23.7 | Version Bumps (1.0.0 → 1.1.0) | 3 modified |
| Tests | Unit tests (31 across 8 classes) | 1 new |

### File Tree (18 new + 11 modified)

```
schemas/cross_system_schemas.py               NEW
schemas/unified_dashboard_schemas.py           NEW
services/cross_system_bridge_service.py        NEW
services/unified_dashboard_service.py          NEW
api/v1/endpoints/cross_system.py               NEW
api/v1/endpoints/unified_dashboard.py          NEW
frontend/src/lib/unified-dashboard-api.ts      NEW
frontend/src/hooks/useUnifiedDashboard.ts      NEW
frontend/src/pages/UnifiedAIDashboardPage.tsx   NEW
dfminer/src/services/embedding_cache_service.py NEW
dfminer/src/schemas/embedding_tuning.py        NEW
tests/load/load_test_ai.py                     NEW
tests/e2e/Test-DFMinerAI-E2E.ps1               NEW
tests/e2e/Test-AIMapping-E2E.ps1                NEW
tests/unit/test_week23.py                       NEW
docs/AI/AI_Mapping_Guide.md                     NEW
docs/DFMiner/DFMiner_AI_Chapter.md              NEW
docs/AI/API_Reference_AI_Integration.md         NEW
```

### Total AI Platform Endpoints: 40

| System | Count |
|--------|-------|
| DASM AI Mapping | 12 |
| DASM Cross-System | 2 |
| DASM Unified Dashboard | 3 |
| DFMiner AI | 23 |

---

*DataForge AI — Unified AI Integration Plan v1.3 — Phase 5 COMPLETE*
