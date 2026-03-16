# DataForge AI — Load Table & Response Capture Pipeline Plan

> **Status:** COMPLETE (Phase 1–5 DONE, Phase 6 E2E pending)
> **Created:** 2026-02-25
> **Pilot Entity:** Suppliers (then Customers)
> **Test Environment:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com` (same credentials as DEV2)
> **Golden Path Test:** `frontend/e2e/tests/project-setup/air-control-setup.spec.ts`
> **Data Pipeline Test:** `frontend/e2e/tests/data-pipeline/data-pipeline-golden-path.spec.ts`

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Current State (What Exists)](#2-current-state-what-exists)
3. [Target Architecture](#3-target-architecture)
4. [Phase Breakdown](#4-phase-breakdown)
5. [Database Placement](#5-database-placement)
6. [Entity Dependency Chain](#6-entity-dependency-chain)
7. [Test Environment & Golden Path](#7-test-environment--golden-path)
8. [Key Design Decisions](#8-key-design-decisions)
9. [Phase Tracker](#9-phase-tracker)
10. [Runtime Data & Observations](#10-runtime-data--observations)

---

## 1. Executive Summary

Build the full **POST endpoint → Load Table → Data Load → Response Capture → Reference Data** pipeline for Oracle Fusion Cloud entities. The system is entirely **user-driven** (no automatic actions). All schema extraction is done via **REST API `/describe`** — no hardcoded field names.

**End-to-end flow:**
```
Oracle Environment (Project Settings) → Discover Endpoints → Extract GET+POST Schemas
    → Generate Load Table (from POST schema)
    → Map Source Columns → Load Columns (with Reference Table lookups)
    → Execute Load (POST each record)
    → Capture Response (real-time per record)
    → Populate Reference Data Table (GET enrichment for minimal responses)
    → Reference Data available as lookup for dependent entities
```

---

## 2. Current State (What Exists)

### 2.1 Working Infrastructure

| Component | Status | Location | Notes |
|-----------|--------|----------|-------|
| Oracle environment config | Done | `OracleAPIConfig` model | Stores connection/auth per project |
| Endpoint discovery (REST `/describe`) | Done | `services/oracle_rest_discoverer.py` | 3-pass: version probe → root → children |
| `OracleFusionEndpoint` model | Done | `src/models/oracle_fusion_models.py` | Full config: URL, method, field_mappings, dependencies |
| `OracleFusionSchema` model | Done | Same file | Stores raw + parsed schema, required/optional fields |
| Load table generation | Done | `services/load_table_generation_service.py` | Creates physical table from schema |
| DDL generator | Done | `services/ddl_generator_service.py` | Standard columns: `_load_id`, `_load_status`, `_oracle_id`, `_oracle_response`, etc. |
| Source table generation | Done | `services/source_table_generation_service.py` | File → schema → DDL → load data → register |
| Reference data extraction | Done | `services/reference_data_extraction_service.py` | Extracts from Oracle GET endpoints |
| Table registry models (Client Data DB) | Done | `src/models/table_registry_clientdata_models.py` | 5 models: Source, Load, Reference, Mapping, FieldMapping |
| Table registry API | Done | `api/v1/endpoints/table_registry.py` | CRUD for all 5 table types |
| Source tables UI | Done | `frontend/src/pages/SourceTablesPage.tsx` | Full CRUD + data view + rule execution |
| Mapping UI | Done | `frontend/src/pages/MappingPage.tsx` | Full CRUD + Auto Map + Lock/Unlock + AI confidence |
| Reference tables UI | Partial | `frontend/src/pages/ReferenceTablesPage.tsx` | Browse + extract |
| `OracleFusionLoadExecution` model | Done | `src/models/oracle_fusion_models.py` | Execution tracking |
| `OracleFusionLoadDetail` model | Done | Same file | Per-record load results |
| `OracleFusionReferenceData` model | Done | Same file | Captured Oracle IDs (hardcoded fields) |
| E2E golden path (project setup) | Done | `frontend/e2e/tests/project-setup/air-control-setup.spec.ts` | Steps 1-11 |
| E2E data pipeline (discovery → rules) | Done | `frontend/e2e/tests/data-pipeline/data-pipeline-golden-path.spec.ts` | Steps 1-8 |

### 2.2 Existing Standard Load Table Columns

From `ddl_generator_service.py` — already defined:

```
_load_id            UUID PK (auto-generated)
_src_id             UUID (link to source table row)
_src_table_name     VARCHAR(200)
_load_status        VARCHAR(50) default 'pending'
_validation_errors  JSONB
_oracle_id          VARCHAR(200) — Oracle-generated primary ID
_oracle_response    JSONB — full POST response body
_load_timestamp     TIMESTAMP
_error_message      TEXT
_retry_count        INTEGER default 0
_created_at         TIMESTAMP
_updated_at         TIMESTAMP
```

### 2.3 Existing `OracleFusionEndpoint` Fields Relevant to This Plan

```python
response_id_field       # VARCHAR(100) — which field in response is the primary ID
response_mapping        # JSONB — how to map response fields
depends_on_endpoint_id  # UUID FK — predecessor endpoint
dependency_type         # VARCHAR(50)
dependency_field_mapping # JSONB — which response field feeds which request field
load_sequence           # INTEGER — execution order
```

### 2.4 Gaps to Fill

| Gap | Description | Phase |
|-----|-------------|-------|
| **POST schema extraction** | Discovery only stores GET schemas; need POST (request payload) schemas | Phase 1 |
| **Response capture config** | `response_capture_config` doesn't exist on endpoint | Phase 2 |
| **Real-time response capture** | No service captures POST responses into reference tables | Phase 3 |
| **GET enrichment** | No mechanism to enrich minimal POST responses via follow-up GET | Phase 3 |
| **Mapping UI (real)** | `MappingPage.tsx` is mock — needs real API wiring | Phase 4 |
| **Load execution engine** | No service orchestrates POST-per-row with response capture | Phase 5 |
| **E2E load test** | No golden path test for the load pipeline | Phase 6 |

---

## 3. Target Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        PLATFORM DB                                      │
│                                                                         │
│  OracleAPIConfig ──────► auth/connection for Oracle environment         │
│  OracleFusionEndpoint ─► endpoint config (GET & POST per entity)        │
│    ├── response_id_field                                                │
│    ├── response_mapping                                                 │
│    ├── response_capture_config (NEW)                                    │
│    ├── depends_on_endpoint_id → dependency chain                        │
│    └── load_sequence                                                    │
│  OracleFusionSchema ───► extracted GET & POST schemas                   │
│  OracleFusionLoadExecution ► execution audit trail                      │
│  OracleFusionLoadDetail ──► per-record audit trail                      │
│                                                                         │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ cross-DB UUID references (no FK)
┌───────────────────────────────▼─────────────────────────────────────────┐
│                        CLIENT DATA DB                                   │
│                                                                         │
│  src_acc_supplier_v1 ──────► Source table (uploaded data, TEXT cols)     │
│  load_supplier_master_v1 ──► Load table (POST schema cols + _load_*)   │
│  ref_supplier_master_responses ► Response reference table               │
│                                                                         │
│  source_table_definitions ─► Registry of source tables                  │
│  load_table_definitions ───► Registry of load tables                    │
│  reference_table_definitions ► Registry of reference tables             │
│  source_to_load_mappings ──► Mapping headers                            │
│  field_mapping_details ────► Per-field mappings (direct/lookup/etc.)    │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Phase Breakdown

### Phase 1: POST Schema Extraction via `/describe`

**Goal:** Extract both GET and POST schemas from Oracle REST endpoints and store them distinctly.

**What exists:**
- `oracle_rest_discoverer.py` already calls `/describe` on each endpoint
- `/describe` response includes `attributes` with field metadata including `readOnly`, `required`, `insertable`, `updatable` flags
- `OracleFusionSchema` already stores `fields`, `required_fields`, `optional_fields`

**What needs to happen:**
1. **Parse `/describe` response to distinguish GET vs POST fields:**
   - GET-only fields: `readOnly=true` (e.g., `SupplierId`, `CreationDate`)
   - POST fields: `insertable=true` (writable fields for creating records)
   - Required POST fields: `insertable=true AND required=true`
   - The `/describe` response already has all this info — we just need to parse it differently
2. **Store POST schema separately (or as a view) in `OracleFusionSchema`:**
   - Option A: Two rows per endpoint — one for GET, one for POST (distinguished by a new `schema_type` column: `GET_RESPONSE` / `POST_REQUEST`)
   - Option B: Single row with `fields` (all), `writable_fields` (POST), `read_only_fields` (GET-only) — **PREFERRED** (less duplication)
3. **Extend `OracleFusionSchema` model:**
   - Add `writable_fields` (JSONB) — fields with `insertable=true` (POST payload)
   - Add `updatable_fields` (JSONB) — fields with `updatable=true` (PATCH payload)
   - Add `read_only_fields` (JSONB) — fields with `readOnly=true` (GET-only)
   - Keep `fields` as the complete set (all attributes)
4. **Update discovery service** to populate these new columns during Pass 2 & 3

**Existing `/describe` attribute structure** (from Oracle Fusion REST):
```json
{
  "attributes": [
    {
      "name": "SupplierId",
      "type": "integer",
      "updatable": false,
      "required": false,
      "queryable": true,
      "insertable": false,    // ← NOT writable = GET-only
      "readOnly": true
    },
    {
      "name": "Supplier",
      "type": "string",
      "maxLength": 360,
      "updatable": true,
      "required": true,       // ← Required for POST
      "queryable": true,
      "insertable": true      // ← Writable = POST field
    }
  ]
}
```

**Files to modify:**
- `src/models/oracle_fusion_models.py` → add columns to `OracleFusionSchema`
- `services/oracle_rest_discoverer.py` → classify fields during discovery
- Alembic migration (Platform DB)

**User Flow:**
- User triggers "Fetch Endpoints" (existing flow)
- Discovery now also classifies fields as GET-only, POST-writable, required
- No new UI needed — discovery already runs

---

### Phase 2: Response Capture Configuration

**Goal:** Define per-endpoint what to capture from POST responses and how to enrich via GET.

**What exists:**
- `OracleFusionEndpoint.response_id_field` — which field is the primary Oracle ID
- `OracleFusionEndpoint.response_mapping` — JSONB for response field mapping
- `OracleFusionReferenceData` model — but with **hardcoded** Oracle ID columns (party_id, supplier_id, etc.)

**What needs to happen:**
1. **Add `response_capture_config` to `OracleFusionEndpoint`** (JSONB):
   ```json
   {
     "capture_from_post": [
       {"response_path": "SupplierId", "column_name": "supplier_id", "data_type": "bigint", "is_key": true},
       {"response_path": "SupplierNumber", "column_name": "supplier_number", "data_type": "varchar"},
       {"response_path": "Status", "column_name": "status", "data_type": "varchar"}
     ],
     "enrich_via_get": {
       "enabled": true,
       "id_field": "SupplierId",
       "additional_fields": [
         {"response_path": "SupplierPartyId", "column_name": "party_id", "data_type": "bigint"},
         {"response_path": "TaxOrganizationType", "column_name": "tax_org_type", "data_type": "varchar"},
         {"response_path": "TaxRegistrationCountry", "column_name": "tax_country", "data_type": "varchar"}
       ]
     },
     "reference_table_name": "ref_{endpoint_code}_responses",
     "key_column": "supplier_id",
     "source_record_link_column": "_src_id"
   }
   ```
2. **Auto-suggest capture config from GET schema:**
   - GET schema has `read_only_fields` (Oracle-generated) — these are candidates for capture
   - `SupplierId` is always the response ID for Suppliers (from `response_id_field`)
   - UI shows all GET fields and lets user select which to capture
3. **UI: Response Capture Config panel** (on Endpoint detail page or Settings → Connections):
   - Shows POST response fields (from schema)
   - Shows GET-only fields (for enrichment)
   - User checks which to capture
   - User names the reference table

**Dependency:** Phase 1 (need POST vs GET field classification)

**Files to modify:**
- `src/models/oracle_fusion_models.py` → add `response_capture_config` column
- `schemas/oracle_fusion_schemas.py` → add Pydantic schema for config
- `api/v1/endpoints/oracle_fusion_endpoints.py` → update endpoint CRUD
- Frontend: Endpoint config dialog → add "Response Capture" tab
- Alembic migration (Platform DB)

**User Flow:**
1. User goes to Project Settings → Connections → selects an endpoint
2. Opens "Response Capture" configuration tab
3. System shows: "These fields are available from POST response" + "These additional fields can be fetched via GET"
4. User selects fields to capture and confirms
5. Config saved to `response_capture_config` JSONB

---

### Phase 3: Load Table Generation Enhancement

**Goal:** Generate load tables from POST schema (writable fields only), with proper standard columns.

**What exists:**
- `LoadTableGenerationService` fully functional
- `DDLGeneratorService.LOAD_TABLE_STANDARD_COLUMNS` already includes `_oracle_id`, `_oracle_response`, `_load_status`, etc.
- Registration in `load_table_definitions` (Client Data DB) working

**What needs to change:**
1. **Use `writable_fields` (from Phase 1) instead of all `fields`:**
   - Current: `_convert_schema_to_columns(schema)` uses `schema['fields']` (all fields)
   - New: Use `schema['writable_fields']` for load table (only POST-able fields)
   - Required fields → `NOT NULL` columns in load table
   - Optional fields → `NULL` columns
2. **Handle nested objects** in POST payloads:
   - Oracle POST `/suppliers` may include inline child objects (addresses, sites)
   - For **Phase 1 pilot (Suppliers)**: flat fields only (Supplier root)
   - Future: nested object support (flatten with `parent__child` naming or JSONB columns)
3. **Add `_load_batch_id` to standard columns** (for batch tracking):
   ```
   _load_batch_id  UUID (nullable) — batch grouping for load execution
   ```
4. **Load table naming:** `load_{endpoint_code}_v{version}` (already exists)

**Example: Suppliers POST Load Table DDL:**
```sql
CREATE TABLE "public"."load_supplier_master_v1" (
    -- Standard tracking columns
    _load_id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    _src_id             UUID,
    _src_table_name     VARCHAR(200),
    _load_status        VARCHAR(50) NOT NULL DEFAULT 'pending',
    _load_batch_id      UUID,
    _validation_errors  JSONB,
    _oracle_id          VARCHAR(200),
    _oracle_response    JSONB,
    _load_timestamp     TIMESTAMP,
    _error_message      TEXT,
    _retry_count        INTEGER NOT NULL DEFAULT 0,
    _created_at         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    _updated_at         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- POST writable fields (from /describe where insertable=true)
    supplier            VARCHAR(360) NOT NULL,  -- required
    supplier_number     VARCHAR(30),
    tax_organization_type VARCHAR(30),
    business_relationship VARCHAR(30),
    -- ... more fields from POST schema
);
```

**Files to modify:**
- `services/load_table_generation_service.py` → use `writable_fields` from schema
- `services/ddl_generator_service.py` → add `_load_batch_id` to standard columns
- Alembic migration (Client Data DB) — for any registry schema changes

**User Flow:**
1. User navigates to entity's Load Table setup
2. Sees POST schema fields (writable only) from Phase 1
3. Previews DDL
4. Clicks "Generate Load Table"
5. Physical table created in Client Data DB
6. Registered in `load_table_definitions`

---

### Phase 4: Source → Load Mapping (Real Implementation)

**Goal:** Replace mock MappingPage with real API-driven field mapping UI.

**What exists:**
- `SourceToLoadMapping` + `FieldMappingDetail` models (Client Data DB) — full schema
- API endpoints for CRUD on mappings and field mappings
- Mapping types: `direct`, `transform`, `constant`, `lookup`, `concatenate`, `conditional`, `expression`, `unmapped`
- `MappingPage.tsx` — mock UI with hardcoded data

**What needs to happen:**
1. **Wire MappingPage to real API:**
   - Project selector → Load source tables + load tables for project
   - User selects source table + load table → creates `SourceToLoadMapping`
   - Side-by-side view: source columns (left) ↔ load columns (right)
2. **Field mapping creation per load column:**
   - For each load table field, user specifies:
     - **Direct**: pick source column (auto-suggest by name similarity)
     - **Lookup**: pick reference table + key column + value column
     - **Constant**: enter fixed value
     - **Transform**: expression editor
     - **Unmapped**: leave empty (must be nullable or have default)
3. **Reference table integration:**
   - When mapping type = `lookup`, user selects from available `reference_table_definitions`
   - Configures: `lookup_config = { table_id, key_column, value_column, match_column }`
   - Example: `supplier_name` in source → lookup in `ref_suppliers` → get `SupplierId`
4. **AI auto-suggest** (optional, later):
   - Name matching between source and load columns
   - Type compatibility checking
   - Confidence scores displayed in UI
5. **Mapping completeness tracking:**
   - `mapped_fields_count` / `total_target_fields` → percentage
   - Required unmapped fields = validation error

**Files to modify/create:**
- `frontend/src/pages/MappingPage.tsx` → full rewrite
- `frontend/src/lib/mapping-api.ts` → API client for mappings
- `services/mapping_service.py` → business logic (may already exist partially)

**User Flow:**
1. User navigates to Mapping page
2. Selects project → source table → load table
3. System creates mapping header, shows field grid
4. User maps each load field to source field (or lookup/constant/transform)
5. Saves mapping → status = `draft`
6. Can submit for approval → `review` → `approved` → `active`

---

### Phase 5: Data Load Execution with Real-Time Response Capture

**Goal:** Execute POST for each row, capture responses immediately, populate reference tables.

**What exists:**
- `OracleFusionLoadExecution` + `OracleFusionLoadDetail` models
- Celery task infrastructure
- `oracle_http_client.py` for making HTTP requests
- Load table has `_oracle_response` JSONB column

**What needs to happen:**

#### 5A: Mapping Execution (Source → Load Table Population)

Before POSTing to Oracle, we need to populate the load table from source data using the mapping:

1. Read rows from source table
2. For each row, apply field mappings:
   - Direct: copy value
   - Lookup: query reference table
   - Transform: evaluate expression
   - Constant: insert fixed value
3. Insert mapped row into load table with `_load_status = 'pending'`
4. Link via `_src_id` → source table's `_src_id`

#### 5B: Load Execution (POST to Oracle)

For each `pending` row in load table:

1. Build POST payload from load table row (using `column_definitions.api_field_name` mapping)
2. POST to Oracle Fusion endpoint
3. **Immediately on response:**
   - Store full response body → `_oracle_response` JSONB
   - Extract primary Oracle ID (from `response_id_field`) → `_oracle_id`
   - Update `_load_status` = `success` or `failed`
   - Store error message if failed → `_error_message`
   - Update `_load_timestamp`
4. **Real-time reference data capture** (per successful record):
   - Extract `capture_from_post` fields from response → insert into reference table
   - If `enrich_via_get.enabled = true` AND POST response is minimal:
     - Queue a GET enrichment task (separate Celery task)
     - GET `/suppliers/{SupplierId}` → extract `enrich_via_get.additional_fields`
     - Update the reference table row with enriched data
5. Batched execution with configurable parallelism (`batch_size`, `max_parallel_threads`)
6. Full audit trail in `OracleFusionLoadDetail` (Platform DB)

#### 5C: Reference Table Auto-Creation

When first load executes for an endpoint:
1. Read `response_capture_config` from endpoint
2. If reference table doesn't exist yet:
   - Generate DDL from `capture_from_post` + `enrich_via_get.additional_fields`
   - Standard columns: `_ref_id`, `_extracted_at`, `_oracle_environment`, `_is_active`
   - Plus: `_src_id` (link to source), `_load_id` (link to load table row)
3. Create physical table in Client Data DB
4. Register in `reference_table_definitions`
5. Table now available as lookup source for downstream entity mappings

**Response capture timing decision (per user):**
> Capture immediately as each POST response arrives. If POST response is minimal (just an ID), store the ID immediately and launch a separate thread/task to GET the full details. Handle batch enrichment for bulk responses.

**Files to create/modify:**
- `services/mapping_execution_service.py` (NEW) → apply mappings to populate load table
- `services/load_execution_service.py` (NEW or enhance existing) → POST execution loop
- `services/response_capture_service.py` (NEW) → extract fields, create/populate reference tables
- `src/workers/tasks/load_execution_task.py` (NEW) → Celery task for async execution
- `src/workers/tasks/get_enrichment_task.py` (NEW) → Celery task for GET enrichment
- `api/v1/endpoints/load_execution.py` → API to trigger and monitor loads

**User Flow:**
1. User navigates to Load Execution page
2. Selects entity + load table (must have active mapping)
3. Clicks "Populate Load Table" → mapping execution runs
4. Reviews populated data, can do "Dry Run" (validate payloads)
5. Clicks "Execute Load" → Celery task starts
6. Monitors progress: submitted/success/failed counts
7. After completion, reference table is populated
8. Can retry failed records

---

### Phase 6: E2E Golden Path Extension

**Goal:** Add load pipeline steps to the existing golden path test, targeting **TEST environment**.

**Test Environment:**
- URL: `https://air-ibyqjb-test.fa.ocs.oraclecloud.com`
- Credentials: Same as DEV2
- **IMPORTANT:** Cannot POST to DEV2 — all load tests target TEST

**New E2E steps (after existing Step 8):**

| Step | Description | Depends On |
|------|-------------|------------|
| 9 | Generate Load Table for Supplier Master | Step 2 (endpoints discovered) |
| 10 | Create Source → Load Mapping | Step 9 (load table) + Step 7 (source table) |
| 11 | Populate Load Table from Mapping | Step 10 |
| 12 | Execute Load (POST to TEST env) | Step 11 |
| 13 | Verify Response Capture & Reference Data | Step 12 |
| 14 | Verify Reference Table available as lookup | Step 13 |

**Files to create:**
- `frontend/e2e/tests/data-pipeline/load-pipeline-golden-path.spec.ts` (NEW)

---

## 5. Database Placement

| Data | Database | Table/Model | Rationale |
|------|----------|-------------|-----------|
| Oracle environment config | Platform DB | `oracle_api_configs` | App configuration |
| Endpoint config | Platform DB | `oracle_fusion_endpoints` | App configuration |
| Extracted schemas (GET+POST) | Platform DB | `oracle_fusion_schemas` | App metadata |
| Response capture config | Platform DB | `oracle_fusion_endpoints.response_capture_config` | App configuration |
| Load table registry | Client Data DB | `load_table_definitions` | Client data metadata |
| Physical load tables | Client Data DB | `load_{code}_v{n}` | Client data |
| Reference table registry | Client Data DB | `reference_table_definitions` | Client data metadata |
| Physical reference tables | Client Data DB | `ref_{code}_responses` | Client data |
| Source → Load mappings | Client Data DB | `source_to_load_mappings` | Client data metadata |
| Field mapping details | Client Data DB | `field_mapping_details` | Client data metadata |
| Load execution audit | Platform DB | `oracle_fusion_load_executions` | App audit trail |
| Per-record load detail | Platform DB | `oracle_fusion_load_details` | App audit trail |

---

## 6. Entity Dependency Chain

Oracle Fusion entities have natural parent-child dependencies. The response capture mechanism closes the loop.

### Suppliers (Pilot Entity)

```
1. POST /suppliers  (independent — no parent dependency)
   └── Response: SupplierId, SupplierNumber, SupplierPartyId
       └── Captured → ref_supplier_master_responses

2. POST /suppliers/{SupplierId}/child/addresses  (needs SupplierId from step 1)
   └── Response: SupplierAddressId
       └── Captured → ref_supplier_addresses_responses

3. POST /suppliers/{SupplierId}/child/sites  (needs SupplierId from step 1)
   └── Response: SupplierSiteId
       └── Captured → ref_supplier_sites_responses

4. POST /suppliers/{SupplierId}/child/contacts  (needs SupplierId from step 1)
   └── Response: SupplierContactId
       └── Captured → ref_supplier_contacts_responses
```

### How Dependencies Are Resolved

```
Source Table (uploaded data):  has supplier_name
    ↓ (mapping: lookup)
Reference Table (ref_supplier_master_responses): supplier_name → SupplierId
    ↓ (provides parent ID)
Load Table (load_supplier_sites_v1): SupplierId is populated from lookup
    ↓ (POST to Oracle)
Oracle Fusion: creates Supplier Site with correct parent
```

**Already modeled in `OracleFusionEndpoint`:**
- `depends_on_endpoint_id` → predecessor endpoint
- `dependency_field_mapping` → `{"SupplierId": "ref_supplier_master_responses.supplier_id"}`
- `load_sequence` → 1=Suppliers, 2=Addresses/Sites/Contacts

---

## 7. Test Environment & Golden Path

### Environment Configuration

| Property | DEV2 (existing) | TEST (new — for loads) |
|----------|-----------------|------------------------|
| Base URL | `https://ibyqjb-dev2.fa.ocs.oraclecloud.com` | `https://air-ibyqjb-test.fa.ocs.oraclecloud.com` |
| REST Version | `11.13.18.05` | `11.13.18.05` (verify on first run) |
| Auth | Same credentials | Same credentials |
| Read (GET) | Allowed | Allowed |
| Write (POST) | **NOT ALLOWED** | Allowed |
| Use For | Discovery, schema extraction, reference data | **Load execution (POST)** |

### E2E Test Files

| File | Purpose | Status |
|------|---------|--------|
| `frontend/e2e/tests/project-setup/air-control-setup.spec.ts` | Project + Wave + BU + Credential + File Upload + Source Table + Rules | Done |
| `frontend/e2e/tests/data-pipeline/data-pipeline-golden-path.spec.ts` | Discovery + Qualification + Rule Execution | Done |
| `frontend/e2e/tests/data-pipeline/load-pipeline-golden-path.spec.ts` | Load Table + Mapping + Load Execution + Response Capture | **Planned** |

---

## 8. Key Design Decisions

| # | Decision | Rationale |
|---|----------|-----------|
| 1 | **REST only** — no SOAP for schema extraction | User directive: wiring REST endpoints only |
| 2 | **Real-time response capture** — capture per record as POST completes | Avoids data loss in transit; user directive |
| 3 | **GET enrichment in separate thread** — for minimal POST responses | If POST returns only an ID, background task fetches full details via GET |
| 4 | **Handle both nested and flat** payloads | Flat first for Suppliers pilot, nested support built in from start |
| 5 | **Single schema row with field classification** — not separate GET/POST rows | Less duplication; `writable_fields`, `updatable_fields`, `read_only_fields` on same row |
| 6 | **`response_capture_config` on endpoint** — JSONB, not separate table | Config is endpoint-specific; JSONB allows flexibility |
| 7 | **Reference table from responses** — physical table in Client Data DB | Enables SQL-based lookups in field mappings; no application-layer joins |
| 8 | **Mapping-first approach** — populate load table via mapping before POST | Clean separation: mapping = data transformation, load = API submission |
| 9 | **TEST env for POST, DEV2 for GET** | Cannot POST to DEV2; TEST env allows write operations |
| 10 | **User-driven at every step** — no automatic actions | DataForge AI core principle: user triggers each phase explicitly |

---

## 9. Phase Tracker

### Overall Progress

| Phase | Name | Status | Start | Complete | Notes |
|-------|------|--------|-------|----------|-------|
| 1 | POST Schema Extraction | **DONE** | 2026-02-25 | 2026-02-25 | Model + discoverer + migration + backfill |
| 2 | Response Capture Configuration | **DONE** | 2026-02-25 | 2026-02-25 | Pydantic + API + service + TS types + frontend Capture tab |
| 3 | Load Table Generation Enhancement | **DONE** | 2026-02-25 | 2026-02-25 | _load_batch_id + type-mapping fixes + nested JSONB; integration test pending discovery re-run |
| 4 | Source → Load Mapping (Real UI) | **DONE** | 2026-02-25 | 2026-02-26 | mapping-api.ts + MappingPage rewrite + Auto Mapper with thesaurus + Lock/Unlock |
| 5 | Load Execution + Response Capture | **DONE** | 2026-02-25 | 2026-02-26 | Mapping execution Celery dispatch + Load execution service/task/API + Response capture + Frontend page |
| 6 | E2E Golden Path Extension | PENDING | — | — | Depends on Phase 5 |

### Detailed Task Tracker

#### Phase 1: POST Schema Extraction

| # | Task | Status | Files | Notes |
|---|------|--------|-------|-------|
| 1.1 | Add `writable_fields`, `updatable_fields`, `read_only_fields` to `OracleFusionSchema` model | **DONE** | `src/models/oracle_fusion_models.py` | 3 JSONB columns added |
| 1.2 | Add `response_capture_config` to `OracleFusionEndpoint` model | **DONE** | `src/models/oracle_fusion_models.py` | JSONB column (Phase 2 will use) |
| 1.3 | Create Alembic migration (Platform DB) with backfill | **DONE** | `migrations/versions/20260225_0053_schema_field_classification.py` | Backfill classifies existing schemas from raw_schema; 5 seed schemas skipped (empty raw_schema) |
| 1.4 | Add `_classify_fields()` to discoverer | **DONE** | `services/oracle_rest_discoverer.py` | Classifies /describe attributes by insertable/updatable/readOnly |
| 1.5 | Update `_extract_fields()` to preserve insertable/updatable/readOnly flags | **DONE** | `services/oracle_rest_discoverer.py` | Enriches existing fields list with all flags |
| 1.6 | Add classified fields to `DiscoveredResource` dataclass | **DONE** | `services/oracle_rest_discoverer.py` | writable_fields, updatable_fields, read_only_fields |
| 1.7 | Update `_commit_new_result()` to store classified fields | **DONE** | `services/oracle_discovery_service.py` | Calls _classify_fields_from_schema() at commit time |
| 1.8 | Update `_commit_updated_result()` to store classified fields | **DONE** | `services/oracle_discovery_service.py` | Same pattern as new result |
| 1.9 | Update `LoadTableGenerationService` to prefer `writable_fields` | **DONE** | `services/load_table_generation_service.py` | `use_writable=True` with fallback to all fields |
| 1.10 | Run migration on dev environment | **DONE** | — | Migration 0053 applied; 4 columns added to DB |
| 1.11 | Verify with Supplier `/describe` on TEST env | PENDING | E2E / manual test | Needs discovery re-run on TEST env |

#### Phase 2: Response Capture Configuration

| # | Task | Status | Files | Notes |
|---|------|--------|-------|-------|
| 2.1 | Add `response_capture_config` column to `OracleFusionEndpoint` | **DONE** (Phase 1) | `src/models/oracle_fusion_models.py` | JSONB column added in migration 0053 |
| 2.2 | Create Alembic migration (Platform DB) | **DONE** (Phase 1) | `migrations/versions/20260225_0053_schema_field_classification.py` | Column included in Phase 1 migration |
| 2.3 | Add Pydantic schemas for capture config | **DONE** | `schemas/oracle_fusion_schemas.py` | `CaptureFieldConfig`, `GetEnrichmentConfig`, `ResponseCaptureConfigSchema`, `ResponseCaptureSuggestResponse` |
| 2.4 | Update Pydantic endpoint schemas | **DONE** | `schemas/oracle_fusion_schemas.py` | `response_capture_config` on Base/Update, classified fields on SchemaBase |
| 2.5 | Add auto-suggest capture config API endpoint | **DONE** | `api/v1/endpoints/oracle_fusion_endpoints.py` | `GET /endpoints/{id}/suggest-capture-config` — heuristic ID/Number/Code/Status/Date detection |
| 2.6 | Add suggest service method | **DONE** | `services/oracle_fusion_service.py` | `suggest_capture_config()` — reads read_only_fields, generates capture + enrichment config |
| 2.7 | Update TypeScript types | **DONE** | `frontend/src/lib/project-types.ts` | `ClassifiedField`, `CaptureFieldConfig`, `GetEnrichmentConfig`, `ResponseCaptureConfig`, `ResponseCaptureSuggestResponse` |
| 2.8 | Add frontend API function | **DONE** | `frontend/src/lib/project-api.ts` | `oracleFusionApi.suggestCaptureConfig()` |
| 2.9 | Frontend: Response Capture tab | **DONE** | `frontend/src/components/oracle-discovery/EndpointDetailSheet.tsx` | "Capture" tab in both Sheet + Page views; Auto-Suggest + Save + field table + GET enrichment |
| 2.10 | Build & deploy verification | **DONE** | — | API + frontend Docker images built clean; tsc -b passes; OpenAPI spec verified; services healthy |

#### Phase 3: Load Table Generation Enhancement

| # | Task | Status | Files | Notes |
|---|------|--------|-------|-------|
| 3.1 | Update `_convert_schema_to_columns()` to use `writable_fields` | **DONE** (Phase 1) | `services/load_table_generation_service.py` | `use_writable=True` with fallback; done in Phase 1 task 1.9 |
| 3.2 | Add `_load_batch_id` to standard load columns | **DONE** | `services/ddl_generator_service.py` | UUID nullable column + index; positioned after `_src_table_name` |
| 3.3 | Handle nested object flattening | **DONE** | `services/load_table_generation_service.py` | `type: object/array` → JSONB column; flat for Suppliers pilot |
| 3.4 | Fix `nullable`/`is_nullable` field name mismatch | **DONE** | `services/load_table_generation_service.py` | Was outputting `is_nullable` but DDL gen reads `nullable` — required fields now correctly get `NOT NULL` |
| 3.5 | Fix double type-mapping (PG type passthrough) | **DONE** | `services/ddl_generator_service.py` | Added PG type passthroughs (JSONB, TEXT, etc.) + regex passthrough for `VARCHAR(N)` — prevents JSONB→VARCHAR(255) corruption |
| 3.6 | Apply `maxLength` from schema to VARCHAR columns | **DONE** | `services/load_table_generation_service.py` | `maxLength: 360` → `VARCHAR(360)` instead of always `VARCHAR(255)` |
| 3.7 | Test load table generation for Supplier POST schema | PENDING | Manual/E2E test | Needs discovery re-run on TEST env to populate writable_fields |

#### Phase 4: Source → Load Mapping (Real UI)

| # | Task | Status | Files | Notes |
|---|------|--------|-------|-------|
| 4.1 | Create `mapping-api.ts` frontend API client | **DONE** | `frontend/src/lib/mapping-api.ts` | Full CRUD + field mappings + validate + autoMap + lock/unlock |
| 4.2 | Rewrite `MappingPage.tsx` with real API integration | **DONE** | `frontend/src/pages/MappingPage.tsx` | Project selector → mapping list → detail view |
| 4.3 | Source column ↔ Load column side-by-side view | **DONE** | `MappingPage.tsx` FieldMappingRow | Target field (load) ← source field dropdown per row |
| 4.4 | Lookup configuration (reference table picker) | PARTIAL | Schema ready, UI deferred | `reference_table_id` + `lookup_config` in FieldMappingBulkItem — picker UI future |
| 4.5 | Mapping completeness tracking & validation | **DONE** | Backend + frontend | Auto-compute mapped/total/pct on save; POST validate endpoint; progress bar + stats |
| 4.6 | Mapping CRUD backend endpoints | **DONE** | `api/v1/endpoints/table_registry.py` | POST/GET/PUT/DELETE mappings + GET/PUT field-mappings + POST validate |
| 4.7 | Auto Mapper Engine with thesaurus integration | **DONE** | `services/auto_mapper_service.py` | 6-level scoring: exact (98%), thesaurus alias group (95%), normalized (90%), similarity (75%), token overlap (60%); integrated with ColumnAliasService.build_alias_lookup() |
| 4.8 | Auto-map API endpoint | **DONE** | `api/v1/endpoints/table_registry.py` | POST /mappings/{id}/auto-map — builds thesaurus from Platform DB, runs mapper, bulk-saves suggestions |
| 4.9 | Lock/Unlock workflow | **DONE** | `api/v1/endpoints/table_registry.py` | POST lock (draft→locked), POST unlock (locked→draft); frontend buttons with status-aware visibility |
| 4.10 | AI confidence display per field | **DONE** | `frontend/src/pages/MappingPage.tsx` | Sparkles icon + color-coded percentage; hover tooltip with AI reasoning; fields disabled when locked |

#### Phase 5: Load Execution + Response Capture

| # | Task | Status | Files | Notes |
|---|------|--------|-------|-------|
| 5.1 | Wire Celery dispatch in mapping_execution.py | **DONE** | `api/v1/endpoints/mapping_execution.py` | execute_mapping_task.delay() + celery_task_id tracking |
| 5.2 | Create `load_execution_service.py` (POST per row) | **DONE** | `services/load_execution_service.py` | Per-row POST via OracleHTTPClient + OracleAuthHandler; builds payload from column_definitions api_field_name; updates _load_status/_oracle_id/_oracle_response per row |
| 5.3 | Create `response_capture_service.py` (extract → reference table) | **DONE** | `services/response_capture_service.py` | Extracts POST response fields per capture_from_post config; auto-creates reference table DDL; registers in reference_table_definitions |
| 5.4 | Celery task: `load_execution_task.py` | **DONE** | `src/workers/tasks/oracle_fusion/load_execution_task.py` | execute_oracle_load_task with soft_time_limit=7200, acks_late=True |
| 5.5 | Celery task: `get_enrichment_task.py` | PENDING | `src/workers/tasks/` | GET enrichment for minimal POST responses — future phase |
| 5.6 | Reference table auto-creation from capture config | **DONE** | `services/response_capture_service.py` | _ensure_reference_table() checks information_schema, generates DDL, registers in reference_table_definitions |
| 5.7 | Load execution API endpoints | **DONE** | `api/v1/endpoints/load_execution.py` | POST create + dispatch, GET progress, GET list, POST cancel, GET details, POST retry-failed |
| 5.8 | Load execution Pydantic schemas | **DONE** | `schemas/load_execution_schemas.py` | CreateLoadExecutionRequest, LoadExecutionResponse, LoadExecutionProgressResponse, LoadDetailResponse, enums |
| 5.9 | Frontend: Load Execution page | **DONE** | `frontend/src/pages/LoadExecutionPage.tsx` | Project/Endpoint/LoadTable/Mode selectors; Execute + Dry Run; history list with progress bars; detail view with per-record table |
| 5.10 | Frontend: load-execution-api.ts | **DONE** | `frontend/src/lib/load-execution-api.ts` | Full typed API client for all load execution endpoints |
| 5.11 | Frontend: Progress monitoring (polling) | **DONE** | `LoadExecutionPage.tsx` | 2s polling for active execution progress, 5s for execution list |
| 5.12 | Celery task routing + autodiscovery | **DONE** | `src/workers/celery_app.py` | mapping_execution.* → mapping_execution queue; oracle_fusion.* → data_load queue |
| 5.13 | Router wiring | **DONE** | `api/v1/router.py` | load_execution router included |

#### Phase 6: E2E Golden Path Extension

| # | Task | Status | Files | Notes |
|---|------|--------|-------|-------|
| 6.1 | Add TEST env Oracle credential in E2E setup | PENDING | `air-control-setup.spec.ts` (update) | |
| 6.2 | Create `load-pipeline-golden-path.spec.ts` | PENDING | `frontend/e2e/tests/data-pipeline/` | |
| 6.3 | Step: Generate Load Table for Supplier | PENDING | E2E test step | |
| 6.4 | Step: Create Source → Load Mapping | PENDING | E2E test step | |
| 6.5 | Step: Populate Load Table | PENDING | E2E test step | |
| 6.6 | Step: Execute Load (POST to TEST) | PENDING | E2E test step | |
| 6.7 | Step: Verify Response Capture & Reference Data | PENDING | E2E test step | |

---

## 10. Runtime Data & Observations

> This section is updated during implementation with actual data, discoveries, and adjustments.

### Existing Schema State (Post-Migration 0053)

```
5 seed schemas in oracle_fusion_schemas (FIN_INVOICE, FIN_SUPPLIER, HCM_WORKER,
PPM_PROJECT, PROC_PO). All have empty raw_schema={} — placeholder seed data.
Backfill correctly skipped all 5 (no attributes to classify).

Next discovery run will populate writable_fields/updatable_fields/read_only_fields
from the real /describe response.
```

### Phase 2 Implementation Notes

```
- response_capture_config model column was already added in Phase 1 migration 0053
- No separate migration needed for Phase 2 — leveraged existing JSONB column
- Suggest API uses heuristic pattern matching: fields ending in Id/Number/Code/Status/Date
  are auto-selected for POST capture; remaining read_only fields go to GET enrichment
- Service method lives in oracle_fusion_service.py (not separate response_capture_service.py)
  because the suggest logic is lightweight and tightly coupled to endpoint/schema queries
- Frontend "Capture" tab added to EndpointDetailSheet in both Sheet + Page views
  Features: Auto-Suggest from schema, Save to endpoint, field table with remove,
  GET enrichment toggle, reference table name display
- Endpoint CRUD already handles response_capture_config through generic model_dump/setattr
  pattern — no additional service changes needed for save/update
- Cannot test suggest with seed data (all have empty raw_schema={}).
  Real test requires discovery re-run on TEST env to populate classified fields.
```

### Phase 3 Implementation Notes

```
- Added _load_batch_id (UUID, nullable) to LOAD_TABLE_STANDARD_COLUMNS between
  _src_table_name and _load_status. Index: idx_{table}_batch.
- Fixed 2 pre-existing bugs:
  1. nullable/is_nullable mismatch: _convert_schema_to_columns output `is_nullable`
     but DDL generator reads `nullable`. Required fields never got NOT NULL. Fixed.
  2. Double type-mapping: _map_json_type → PG type → _map_oracle_type_to_postgres
     corrupted JSONB → VARCHAR(255). Added PG passthrough regex + map entries.
- Nested objects (type: object/array) now map to JSONB columns.
  For Suppliers pilot this is fine — child entities (Sites, Addresses) are separate endpoints.
  Future: flatten to parent__child naming if needed.
- maxLength from /describe (e.g. 360 for Supplier name) now applied to VARCHAR.
  Previously all VARCHARs were 255.
- Cannot integration-test until discovery runs on TEST env to populate writable_fields.
```

### Phase 4 Implementation Notes

```
- Mapping CRUD backend: 8 new endpoints added to table_registry.py
  POST /mappings — creates header + auto-scaffolds FieldMappingDetail rows from load table columns
  GET /mappings — list with project/source/load/status filters, JOINs table names
  GET /mappings/{id} — detail with source/load column_definitions for dropdown population
  PUT /mappings/{id} — update header (name, description, status)
  DELETE /mappings/{id} — soft delete (is_active=false)
  GET /mappings/{id}/field-mappings — all field-level mappings
  PUT /mappings/{id}/field-mappings — bulk save (delete + re-insert all, recompute completeness)
  POST /mappings/{id}/validate — checks unmapped required fields, returns coverage %
- Standard tracking columns (_load_*, _src_*, _oracle_*) excluded from field mapping scaffolding
- New Pydantic schemas: CreateMappingRequest, FieldMappingBulkItem, FieldMappingBulkSaveRequest
- Frontend mapping-api.ts: full typed client for all 8 endpoints + source/load table list helpers
- MappingPage.tsx fully rewritten from mock to real:
  - Project selector → mapping list view (name, source, load, status, progress bar)
  - Create dialog: source table + load table dropdowns, auto-generated mapping name
  - Detail view: per-field mapping grid (target field ← source dropdown, mapping type, default value)
  - Completeness stats bar (mapped/total, required count, unmapped required alerts)
  - Save + validate buttons with React Query mutations
  - Field mapping auto-scaffolded on creation from load table column_definitions
- Model↔Schema naming differences handled via SQL aliases and dict construction:
  mapping_status → status, table_mapping_id → table_mapping_id (kept as-is in response),
  source_field_name/target_field_name kept as model column names (simpler than translating)
- Lookup reference table picker deferred (schema support ready: reference_table_id + lookup_config)
```

### Phase 4B Implementation Notes (Auto Mapper + Lock/Unlock)

```
- Auto Mapper Engine (services/auto_mapper_service.py):
  6-level confidence scoring: exact match (98%), thesaurus alias group (95%),
  normalized match (90%), string similarity (75%), token overlap (60%), type compat
- Thesaurus integration: AutoMapperService constructor accepts alias_lookup dict
  from ColumnAliasService.build_alias_lookup() (Platform DB). Checks source↔target
  names in same alias group (exact, normalized, and against api_field_name).
  Example: vendor_name ↔ supplier_name → 95% confidence via "Supplier Name" group
- 17+ seeded alias groups cover Supplier, Customer, Employee, Address, Phone,
  Email, Tax, Payment Terms, Currency, Hire Date, Effective Date
- Auto-map endpoint (POST /mappings/{id}/auto-map): cross-DB — reads columns from
  Client Data DB, reads alias thesaurus from Platform DB, runs mapper, bulk-saves
  field_mapping_details with ai_suggested=true and ai_confidence scores
- Lock/Unlock endpoints: POST lock (draft→locked), POST unlock (locked→draft).
  Locked mappings reject auto-map and field edits. Status check in auto-map endpoint.
- Frontend MappingPage additions:
  - Auto Map button (Wand icon) in toolbar, hidden when locked
  - Lock/Unlock toggle button with violet styling
  - AI confidence column per field row: Sparkles icon + color-coded percentage
    (green >=90%, amber >=70%, orange >=40%) with hover tooltip for AI reasoning
  - All field selectors/inputs disabled when mapping is locked
  - Save/Validate/Auto Map hidden when locked; only Unlock visible
- Greedy assignment algorithm prevents double-mapping of source columns
- Standard columns (_load_*, _src_*, _oracle_*, etc.) skipped during auto-mapping
```

### Phase 5 Implementation Notes

```
- Phase 5A (Mapping Execution): Wired Celery dispatch in mapping_execution.py.
  execute_mapping_task.delay(str(execution.id)) replaces TODO. Task routing:
  mapping_execution.* → mapping_execution queue. Autodiscovery: src.workers.tasks.mapping_execution
- Phase 5B (Load Execution Service):
  - services/load_execution_service.py: create_execution() validates endpoint/load_table,
    counts pending records; execute_load() loops pending rows, builds POST payload via
    _build_column_api_map() (column_definitions.api_field_name → Oracle REST field names),
    POSTs via OracleHTTPClient, updates _load_status/_oracle_id/_oracle_response per row,
    saves OracleFusionLoadDetail audit record, delegates to ResponseCaptureService
  - Uses modern auth stack: OracleAPIConfig → OracleAuthHandler → OracleHTTPClient
    (NOT the old load_tasks.py pattern with direct requests + HTTPBasicAuth)
  - Celery task: oracle_fusion.load_execution.execute_oracle_load with soft_time_limit=7200,
    time_limit=7500, max_retries=1, acks_late=True
  - API endpoints: POST create+dispatch, GET progress (percentage+stats), GET list (filters),
    POST cancel, GET details (per-record), POST retry-failed (reset failed→pending, new execution)
  - Pydantic schemas: CreateLoadExecutionRequest, LoadExecutionResponse, LoadExecutionProgressResponse,
    LoadDetailResponse, LoadExecutionStatus/Mode enums
- Phase 5C (Response Capture Service):
  - services/response_capture_service.py: capture_post_response() extracts fields from
    POST response per endpoint.response_capture_config.capture_from_post
  - Auto-creates reference table: _ensure_reference_table() checks information_schema.tables,
    _generate_reference_ddl() builds CREATE TABLE from capture_from_post + enrich_via_get config,
    _register_reference_table() records in reference_table_definitions
  - Standard ref columns: _ref_id, _src_id, _load_id, _extracted_at, _oracle_environment, _is_active
  - GET enrichment task (5.5) deferred to future — POST capture is sufficient for pilot
- Frontend LoadExecutionPage:
  - Project/Endpoint/LoadTable/Mode selectors in header
  - Execute Load + Dry Run buttons
  - Execution history list with progress bars, status badges, timestamps
  - Detail view: progress card with stats (succeeded/failed/skipped/total)
  - Per-record details table: source ID, status, HTTP code, Oracle IDs, duration, error
  - Cancel + Retry Failed buttons
  - Auto-polling: 2s for active execution progress, 5s for execution list refresh
- Router wiring: api/v1/router.py includes load_execution.router
- Celery routing: oracle_fusion.* → data_load queue added to celery_app.py
- Build verification: tsc -b clean, Docker build all 5 images, 17 containers healthy,
  11/11 E2E golden path tests passed
```

### Architecture Decision: Celery Workers

```
ALL data pipeline interactions (load execution, response capture, GET enrichment,
mapping execution) MUST go through Celery workers. No synchronous API calls for
data operations. This ensures:
- Non-blocking UI during long-running loads
- Retry/resume capability
- Concurrency control via MAX_CONCURRENT settings
- Progress tracking via execution records

Load table DDL generation itself can remain synchronous (quick DDL operation).
```

### Supplier `/describe` Response (to be captured)

```
TODO: Re-run discovery on TEST env to get real /describe with attributes
      Document: which fields are insertable, which are readOnly
      Note any differences from DEV2
```

### TEST Environment Verification

```
TODO: Verify REST API version on TEST env
      Verify authentication works
      Verify POST is allowed
      Document any differences from DEV2
```

### Load Table Column Mapping (Suppliers POST)

```
TODO: Document actual columns in load_supplier_master_v1 after generation
      Required fields: [to be listed]
      Optional fields: [to be listed]
```

### Reference Table Schema (Supplier Responses)

```
TODO: Document ref_supplier_master_responses columns after first load
      Fields from POST response: [to be listed]
      Fields from GET enrichment: [to be listed]
```

### Mapping Decisions (Source → Load)

```
TODO: Document actual field mappings for SUPPLIER_Source_Data.xlsx → load table
      Direct mappings: [to be listed]
      Lookup mappings: [to be listed]
      Constants: [to be listed]
      Unmapped: [to be listed]
```

### Performance Observations

```
TODO: Record load execution times
      Records per second
      GET enrichment latency
      Reference table population time
```

---

## Appendix A: File Reference (Existing)

| File | Purpose |
|------|---------|
| `src/models/oracle_fusion_models.py` | OracleFusionEndpoint, Schema, LoadExecution, LoadDetail, ReferenceData |
| `src/models/oracle_models.py` | OracleAPIConfig (connection/auth) |
| `src/models/table_registry_clientdata_models.py` | Source/Load/Reference definitions, Mappings, FieldMappings |
| `services/oracle_rest_discoverer.py` | 3-pass `/describe` discovery |
| `services/load_table_generation_service.py` | Load table DDL + creation |
| `services/ddl_generator_service.py` | DDL generation with standard columns |
| `services/source_table_generation_service.py` | Source table from files |
| `services/reference_data_extraction_service.py` | Reference data from Oracle GET |
| `services/oracle_http_client.py` | HTTP wrapper for Oracle REST |
| `services/oracle_auth_handler.py` | OAuth/Basic/Token auth |
| `api/v1/endpoints/table_registry.py` | Table registry CRUD endpoints |
| `api/v1/endpoints/oracle_fusion_endpoints.py` | Endpoint management |
| `api/v1/endpoints/oracle_configs.py` | Oracle config CRUD |
| `api/v1/endpoints/oracle_discovery.py` | Discovery workflow |
| `frontend/src/pages/SourceTablesPage.tsx` | Source tables UI |
| `frontend/src/pages/MappingPage.tsx` | Mapping UI (mock) |
| `frontend/src/pages/ReferenceTablesPage.tsx` | Reference tables UI |
| `frontend/src/lib/oracle-discovery-api.ts` | Discovery API client |
| `frontend/e2e/tests/project-setup/air-control-setup.spec.ts` | Golden path test |
| `frontend/e2e/tests/data-pipeline/data-pipeline-golden-path.spec.ts` | Data pipeline test |

## Appendix B: Supplier REST API Reference

See: `docs/API_reference/Supplier_REST_API_Reference_DEV2.md`

**Endpoints:**
- `GET /suppliers` — list/query suppliers
- `GET /suppliers/{SupplierId}/child/addresses` — supplier addresses
- `GET /suppliers/{SupplierId}/child/sites` — supplier sites
- `GET /suppliers/{SupplierId}/child/contacts` — supplier contacts
- `POST /suppliers` — create supplier (schema from `/describe`)
- `POST /suppliers/{SupplierId}/child/addresses` — create address
- `POST /suppliers/{SupplierId}/child/sites` — create site
- `POST /suppliers/{SupplierId}/child/contacts` — create contact

**Key IDs in Responses:**
- `SupplierId` (root entity ID)
- `SupplierPartyId` (TCA party ID)
- `SupplierAddressId`, `SupplierSiteId`, `SupplierContactId` (child IDs)
