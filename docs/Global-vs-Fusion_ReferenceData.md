# DataForge AI — Reference Data Framework

## Implementation & Tracking Plan

**Version:** 5.0
**Last Updated:** 2026-03-03
**Module:** df-DASM + DFMiner
**Phase 1:** COMPLETE | **Phase 2:** COMPLETE | **Phase 3:** COMPLETE | **Phase 4:** COMPLETE | **Phase 5:** COMPLETE | **Phase 6:** COMPLETE | **Phase 7:** COMPLETE
**All 7 phases PRODUCTION READY — backend + frontend**

---

## 0. Overview

DataForge AI manages two fundamentally different kinds of reference data for ERP data conversions:

| Aspect | Global Reference Data | Client / Fusion Reference Data |
|---|---|---|
| **Scope** | Universal — ISO standards, industry codes | Client-specific — extracted from a Fusion instance |
| **Database** | **Platform DB** (`Base`) | **Client Data DB** (`ClientDataBase`) |
| **Lifetime** | Permanent, versioned, updated infrequently | Per-project, per-snapshot, immutable snapshots |
| **Examples** | Countries, Currencies, Languages, UOM, Tax ID formats, Phone formats, Postal codes | Business Units, Legal Entities, Ledgers, COA, Lookups, Value Sets, Departments, Jobs, Grades |
| **Ownership** | DataForge AI platform (seeded + DFMiner updates) | Project team (extracted via DFMiner BIP queries) |
| **Access** | All projects, all users | Project-scoped (via `project_id`) |

### 0.1 Goals

1. **Global Reference Tables (Platform DB)** — ISO/industry-standard data available across all projects for validation, mapping, and transformation rules.
2. **Fusion Reference Snapshots (Client Data DB)** — Time-based snapshots of a client's Fusion configuration (BU, LE, Ledger, COA, etc.) for pipeline validation.
3. **Crosswalk Mapping** — Source-to-Fusion target mapping with approval workflow.
4. **Snapshot Diff** — Compare Fusion configuration between environments (DEV vs UAT vs PROD).
5. **Staging Layer** — Bulk extraction load with audit, normalization, and deterministic upserts.
6. **DFMiner Integration** — Use DFMiner file import to seed, update, and maintain reference tables.

### 0.2 Alignment with Existing Architecture

| Existing Pattern | How Reference Data Fits |
|---|---|
| `reference_table_definitions` (Client Data DB) | Already tracks `ref_dfm_*` tables. Fusion snapshots register here with `reference_type = 'fusion_snapshot'`. Global reference tables do NOT go here. |
| DFMiner `RefTableService` | Creates `ref_dfm_*` tables in Client Data DB. Extended for file import. Global tables need a **new** service writing to Platform DB. |
| DFMiner File Import (`FileImportService`) | Parses CSV/XLSX → preview → export. Needs "Update Existing Table" capability for maintaining global refs. |
| DASM `rule_handlers/ref_table_handlers.py` | Transformation rules reference lookup tables. Global reference tables become available as rule lookup sources. |
| Project hierarchy (Project → Wave → OpCo → Entity) | Fusion reference data scoped by `project_id`. Global data has NO `project_id`. |

---

## 1. Conventions

### 1.1 Database Placement

```
Platform DB (postgres:5432)          Client Data DB (postgres-clientdata:5432)
├── ref_global_*  (global masters)   ├── ref_fusion_*  (Fusion snapshots)
├── ref_crosswalk_*  (mappings)      ├── ref_dfm_*     (DFMiner query exports)
└── ref_validation_* (rules)         ├── stg_ref_*     (staging tables)
                                     └── reference_table_definitions (registry)
```

### 1.2 Naming

| Convention | Pattern | Example |
|---|---|---|
| Global reference table (Platform DB) | `ref_global_<domain>` | `ref_global_country`, `ref_global_currency` |
| Fusion reference table (Client Data DB) | `ref_fusion_<object>` | `ref_fusion_business_unit`, `ref_fusion_ledger` |
| DFMiner query export (Client Data DB) | `ref_dfm_<name>` | `ref_dfm_suppliers` |
| Staging table (Client Data DB) | `stg_ref_<object>` | `stg_ref_business_unit` |

### 1.3 Primary Keys & Audit

All tables follow DataForge AI conventions:

- **Platform DB models**: Inherit `UUIDMixin`, `TimestampMixin`, `AuditMixin`, `Base`
- **Client Data DB models**: Inherit `UUIDMixin`, `TimestampMixin`, `AuditMixin`, `ClientDataBase`
- UUID PKs named `id` (via `UUIDMixin`), auto-generated
- Audit: `created_at`, `updated_at`, `created_by`, `updated_by`

### 1.4 Snapshot Immutability

Fusion snapshots are **immutable**. Never update a snapshot's data — create a new snapshot and use diff queries to compare. Global reference tables are **mutable** (versioned updates via DFMiner file import).

---

## 2. Phase 1 — Global Reference Tables (Platform DB)

> **Database:** Platform DB (`Base`)
> **Status:** `[x] Complete` (10/12 tasks done — DFMiner upsert + deployment seed remaining)
> **Priority:** HIGH — Foundation for all validation and transformation rules

### 2.1 SQLAlchemy Models

**File:** `src/models/ref_global_models.py`

All global reference tables share a common pattern: no `project_id`, no `tenant_id`. They are platform-wide resources.

#### 2.1.1 ref_global_country

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | UUIDMixin |
| country_code_a2 | String(2) | ISO 3166-1 alpha-2 (unique key) |
| country_code_a3 | String(3) | ISO 3166-1 alpha-3 |
| numeric_code | String(3) | ISO 3166-1 numeric |
| country_name | String(200) | Short name (English) |
| official_name | String(500) | Full official name |
| region | String(100) | Continent / macro region |
| sub_region | String(100) | UN M49 sub-region |
| intermediate_region | String(100) | UN M49 intermediate region |
| capital | String(200) | Capital city |
| currency_code | String(3) | ISO 4217 (cross-ref) |
| dialing_code | String(20) | ITU-T E.164 prefix |
| tld | String(10) | ccTLD |
| oracle_territory_code | String(10) | Oracle Fusion territory = alpha-2 |
| address_style | String(20) | Oracle Fusion address format |
| is_eu_member | Boolean | EU membership |
| is_un_member | Boolean | UN membership |
| is_independent | Boolean | Sovereign state |
| developed_status | String(20) | IMF: Developed / Developing |
| primary_language_code | String(5) | ISO 639-1 (cross-ref) |
| is_active | Boolean | Default true |

**Unique constraint:** `country_code_a2`

#### 2.1.2 ref_global_currency

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | UUIDMixin |
| currency_code | String(3) | ISO 4217 alpha-3 (unique key) |
| numeric_code | String(3) | ISO 4217 numeric |
| currency_name | String(200) | Full name |
| minor_unit | Integer | Decimal places (0, 2, 3) |
| symbol | String(10) | Common symbol |
| used_by_countries | Text | Comma-separated alpha-2 codes |
| is_active | Boolean | Default true |

**Unique constraint:** `currency_code`

#### 2.1.3 ref_global_language

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | UUIDMixin |
| language_code | String(5) | ISO 639-1 (unique key) |
| language_code_3 | String(5) | ISO 639-2/T |
| language_name | String(200) | English name |
| native_name | String(200) | Endonym |
| script_direction | String(3) | LTR or RTL |
| used_by_countries | Text | Comma-separated alpha-2 codes |
| is_active | Boolean | Default true |

**Unique constraint:** `language_code`

#### 2.1.4 ref_global_subdivision

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | UUIDMixin |
| subdivision_code | String(10) | ISO 3166-2 code (unique key, e.g. US-CA) |
| country_code_a2 | String(2) | Parent country alpha-2 |
| subdivision_name | String(200) | Official name |
| subdivision_type | String(50) | State, Province, Territory, etc. |
| oracle_state_code | String(20) | Oracle Fusion state/province code |
| is_active | Boolean | Default true |

**Unique constraint:** `subdivision_code`

#### 2.1.5 ref_global_phone_format

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | UUIDMixin |
| country_code_a2 | String(2) | ISO 3166-1 alpha-2 (unique key) |
| country_name | String(200) | Country name |
| dialing_code | String(20) | ITU-T E.164 country code |
| phone_format | String(50) | Display format pattern |
| phone_regex | String(200) | Validation regex |
| mobile_format | String(50) | Mobile number format |
| mobile_regex | String(200) | Mobile validation regex |
| landline_format | String(50) | Landline format |
| total_digits | String(10) | Total digits (excl. country code) |
| trunk_prefix | String(5) | National trunk prefix |
| example_mobile | String(30) | Sample mobile number |
| example_landline | String(30) | Sample landline number |
| notes | Text | ERP migration notes |

**Unique constraint:** `country_code_a2`

#### 2.1.6 ref_global_postal_format

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | UUIDMixin |
| country_code_a2 | String(2) | ISO 3166-1 alpha-2 (unique key) |
| country_name | String(200) | Country name |
| postal_code_name | String(50) | Local name (ZIP, PIN, Postcode) |
| format | String(100) | Human-readable format |
| regex | String(200) | Validation regex |
| length | String(20) | Character length(s) |
| example | String(30) | Example postal code |
| has_subdivision_prefix | Boolean | First digits indicate state/region |
| oracle_address_field | String(50) | Oracle Fusion field name |
| notes | Text | Data conversion notes |

**Unique constraint:** `country_code_a2`

#### 2.1.7 ref_global_tax_id_format

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | UUIDMixin |
| country_code_a2 | String(2) | ISO 3166-1 alpha-2 |
| country_name | String(200) | Country name |
| tax_id_type | String(20) | Type code (TIN, VAT, PAN, SSN, etc.) |
| tax_id_name | String(200) | Full name |
| issued_to | String(20) | Individual / Business / Both |
| format | String(100) | Human-readable format |
| regex | String(200) | Validation regex |
| length | String(20) | Character length |
| has_check_digit | Boolean | Has check digit algorithm |
| example | String(50) | Example (masked) |
| oracle_field | String(50) | Oracle Fusion HCM/ERP field |
| notes | Text | Data conversion notes |

**Unique constraint:** `(country_code_a2, tax_id_type)`

#### 2.1.8 ref_global_uom

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | UUIDMixin |
| uom_code | String(10) | UNECE Rec 20 common code (unique key) |
| uom_symbol | String(10) | Standard symbol |
| uom_name | String(200) | Full name |
| uom_category | String(50) | Category / dimension |
| is_si_base | Boolean | SI base or derived unit |
| conversion_factor | String(50) | Conversion to base unit |
| base_uom | String(10) | Base unit code for conversion |
| oracle_uom_code | String(20) | Oracle Fusion UOM code |
| iso_standard | String(50) | ISO standard reference |
| notes | Text | Usage notes for ERP migration |
| is_active | Boolean | Default true |

**Unique constraint:** `uom_code`

#### 2.1.9 ref_global_industry_code

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | UUIDMixin |
| scheme | String(20) | UNSPSC / NAICS / HS / SIC |
| code | String(50) | Code value |
| description | Text | Description |
| parent_code | String(50) | Parent code (hierarchy) |
| is_active | Boolean | Default true |

**Unique constraint:** `(scheme, code)`

### 2.2 Alembic Migration

**File:** `migrations/versions/20260303_0059_global_reference_tables.py`
**Database:** Platform DB
**Down revision:** `20260303_0058_add_pipeline_stage_to_rules`

Creates all 9 `ref_global_*` tables with unique constraints, indexes on natural keys, `is_active` flags, and `created_at`/`updated_at` timestamps.

### 2.3 Seed Data

**Generator:** `migrations/seed_data/generate_global_ref_seed.py` — reads data arrays from `tests/test_data/generate_iso3166_countries.py` and produces idempotent SQL.

**Output:** `migrations/seed_data/30-seed-global-reference-data.sql` — 1,107 lines, 935 `INSERT ... ON CONFLICT DO UPDATE SET` statements.

| Table | Source Sheet | Records |
|---|---|---|
| ref_global_country | ISO_3166_1_Countries | 207 |
| ref_global_subdivision | ISO_3166_2_Subdivisions | 230 |
| ref_global_currency | ISO_4217_Currencies | 153 |
| ref_global_language | ISO_639_1_Languages | 76 |
| ref_global_phone_format | Phone_Formats | 46 |
| ref_global_postal_format | Postal_Code_Formats | 56 |
| ref_global_tax_id_format | Tax_ID_Formats | 75 |
| ref_global_uom | UOM_Standards | 92 |

**Data source:** `tests/test_data/df_reference_master_ISO_3166.xlsx` (9 sheets, generated by `generate_iso3166_countries.py`)

### 2.4 Pydantic Schemas

**File:** `schemas/global_reference_schemas.py`

- `GlobalRefTableInfo`, `GlobalRefTablesResponse` — table discovery
- `GlobalRefDataResponse`, `GlobalRefSearchResponse` — generic data/search
- `CountryResponse`, `CurrencyResponse`, `SubdivisionResponse`, `SubdivisionListResponse` — specific lookups
- `ValidatePostalCodeRequest`, `ValidateTaxIdRequest`, `ValidatePhoneRequest`, `ValidationResponse` — regex validation

### 2.5 Service Layer

**File:** `services/global_ref_service.py`

```
GlobalRefService(db: Session)  # Platform DB only
├── list_tables()                            # 9-table registry with row counts
├── get_table_data(table, skip, limit, filters)  # Generic paginated data
├── search_table(table, query, limit)        # OR-search across searchable columns
├── get_country(code)                        # Direct ISO 3166-1 lookup
├── get_currency(code)                       # Direct ISO 4217 lookup
├── get_subdivisions_by_country(code)        # ISO 3166-2 by country
├── validate_postal_code(country, value)     # Regex validation
├── validate_tax_id(country, type, value)    # Regex validation
└── validate_phone(country, value)           # Regex validation (strips formatting)
```

Uses `TABLE_REGISTRY` dict mapping table names → (model, natural_key, display_name, search_columns).

### 2.6 API Endpoints

**File:** `api/v1/endpoints/global_references.py`
**Router prefix:** `/global-references` (registered in `api/v1/router.py`)

| Method | Path | Description |
|---|---|---|
| GET | `/global-references/tables` | List available global reference tables with row counts |
| GET | `/global-references/{table_name}/data` | Paginated data from any ref_global_* table |
| GET | `/global-references/{table_name}/search` | Search (query param `q`) |
| GET | `/global-references/countries/{code}` | Get country by ISO alpha-2 |
| GET | `/global-references/currencies/{code}` | Get currency by ISO 4217 |
| GET | `/global-references/subdivisions/{country_code}` | Get all subdivisions for a country |
| POST | `/global-references/validate/postal-code` | Validate postal code against country regex |
| POST | `/global-references/validate/tax-id` | Validate tax ID against country/type regex |
| POST | `/global-references/validate/phone` | Validate phone against country regex |

### 2.7 Frontend

| File | Description |
|---|---|
| `frontend/src/lib/global-references-api.ts` | TypeScript types + API client (all 9 endpoints) |
| `frontend/src/hooks/useGlobalReferences.ts` | 7 React Query hooks + 3 validation mutations |
| `frontend/src/pages/GlobalReferencesPage.tsx` | Card grid (table list) → OracleDataGrid (drill-down) + Validation Panel |
| `frontend/src/layouts/AppShell.tsx` | Page registration (`'global-references': GlobalReferencesPage`) |
| `frontend/src/components/Sidebar.tsx` | Nav entry under Administration (Globe icon) |

### 2.8 DFMiner Integration — Update Existing Global Tables (Pending)

**Modify:** `dfminer/src/api/endpoints/file_import.py`

| Method | Path | Description |
|---|---|---|
| POST | `/file-imports/{id}/update-global-table` | Upsert data into an existing `ref_global_*` table |

Workflow: **Upload Excel → Preview → Update Global Reference Table** — user can maintain reference data without developer intervention.

### 2.7 Implementation Tracking

| # | Task | Status | Files |
|---|---|---|---|
| 2.1 | Create `ref_global_models.py` with all 9 model classes | `[x]` | `src/models/ref_global_models.py` |
| 2.2 | Register models in `src/models/__init__.py` | `[x]` | `src/models/__init__.py` |
| 2.3 | Create Alembic migration for Platform DB | `[x]` | `migrations/versions/20260303_0059_global_reference_tables.py` |
| 2.4 | Create seed SQL script | `[x]` | `migrations/seed_data/30-seed-global-reference-data.sql` (935 records) |
| 2.5 | Create `GlobalRefService` | `[x]` | `services/global_ref_service.py` |
| 2.6 | Create API endpoints | `[x]` | `api/v1/endpoints/global_references.py` |
| 2.7 | Register router in `api/v1/router.py` | `[x]` | `api/v1/router.py` |
| 2.8 | Create Pydantic schemas | `[x]` | `schemas/global_reference_schemas.py` |
| 2.9 | Frontend: types + API client + hooks | `[x]` | `frontend/src/lib/global-references-api.ts`, `frontend/src/hooks/useGlobalReferences.ts` |
| 2.10 | Frontend: Global References page + nav | `[x]` | `frontend/src/pages/GlobalReferencesPage.tsx`, `AppShell.tsx`, `Sidebar.tsx` |
| 2.11 | Add DFMiner "Update Global Table" endpoint | `[ ]` | `dfminer/src/api/endpoints/file_import.py` |
| 2.12 | Seed data on deployment | `[ ]` | Docker entrypoint / CI |

---

## 3. Phase 2 — Fusion Instance & Snapshot Infrastructure (Client Data DB)

> **Database:** Client Data DB (`ClientDataBase`)
> **Status:** `[x] Complete`
> **Priority:** HIGH — Required before Fusion reference extraction

This phase establishes the infrastructure to track **which Fusion environment** data was extracted from and **when** (snapshots). Critical for multi-environment projects (DEV/SIT/UAT/PROD).

### 3.1 SQLAlchemy Models

**File:** `src/models/ref_fusion_models.py`
**Base:** `ClientDataBase` (Client Data DB)

#### 3.1.1 FusionInstance

Represents a Fusion Cloud environment connected to a DASM project.

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | `PGUUID(as_uuid=True)`, `server_default=text("gen_random_uuid()")` |
| project_id | UUID | DASM project (cross-DB, no FK — plain UUID column) |
| instance_name | String(200) | e.g., "ACME Corp DEV", NOT NULL |
| instance_code | String(50) | Short code e.g. "ACME_DEV", NOT NULL |
| environment_type | String(20) | CHECK: DEV, SIT, UAT, PROD, SANDBOX |
| pod_url | String(500) | Fusion pod URL (e.g., `https://fa-xxxx.oraclecloud.com`) |
| fusion_release | String(50) | e.g., "24B", "25A" |
| bip_service | String(20) | BIP service pod: FSCM, HCM, CRM |
| dfminer_connection_id | UUID | DFMiner connection used for extraction (cross-DB, no FK) |
| description | Text | Notes |
| is_active | Boolean | Default true |
| created_at | DateTime(tz) | `server_default=text("NOW()")` |
| updated_at | DateTime(tz) | `server_default=text("NOW()")` |
| created_by | String(100) | User who created |

**Unique constraint:** `(project_id, instance_code)`
**Indexes:** `project_id`, `environment_type`, `is_active`

#### 3.1.2 RefSnapshot

A point-in-time extraction of Fusion configuration data. Snapshots are **immutable** — never update, always create new.

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | `PGUUID(as_uuid=True)`, `server_default=text("gen_random_uuid()")` |
| instance_id | UUID FK | → `fusion_instances.id`, NOT NULL, ON DELETE CASCADE |
| snapshot_label | String(200) | e.g., "2026-03-03 Full Extract", NOT NULL |
| snapshot_type | String(20) | FULL, INCREMENTAL, SELECTIVE |
| status | String(20) | PENDING, RUNNING, SUCCESS, PARTIAL, FAILED |
| extracted_at | DateTime(tz) | When extraction started |
| completed_at | DateTime(tz) | When extraction finished |
| extracted_by | String(100) | User who triggered |
| object_count | Integer | Number of objects extracted, default 0 |
| total_rows | Integer | Total rows across all objects, default 0 |
| checksum | String(100) | SHA-256 content hash for diff comparison |
| error_message | Text | Error details if FAILED |
| metadata_ | JSONB | Extra info (DFMiner query IDs, timing breakdown, etc.) |
| created_at | DateTime(tz) | `server_default=text("NOW()")` |
| updated_at | DateTime(tz) | `server_default=text("NOW()")` |

**Unique constraint:** `(instance_id, snapshot_label)`
**Indexes:** `instance_id`, `status`, `extracted_at`

#### 3.1.3 RefSnapshotObject

Tracks which Fusion objects were loaded in each snapshot (granular per-object status).

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | `PGUUID(as_uuid=True)`, `server_default=text("gen_random_uuid()")` |
| snapshot_id | UUID FK | → `ref_snapshots.id`, NOT NULL, ON DELETE CASCADE |
| object_name | String(100) | e.g., BUSINESS_UNIT, LEDGER, LOOKUP_TYPE |
| object_category | String(50) | ENTERPRISE_STRUCTURE, FINANCIALS, HCM, INVENTORY, LOOKUP, VALUE_SET, HIERARCHY |
| record_count | Integer | Rows loaded, default 0 |
| status | String(20) | PENDING, RUNNING, SUCCESS, FAILED, SKIPPED |
| started_at | DateTime(tz) | When object extraction started |
| completed_at | DateTime(tz) | When finished |
| error_message | Text | Error details if FAILED |
| dfminer_query_id | UUID | DFMiner saved query used (cross-DB, no FK) |
| bip_sql_hash | String(64) | SHA-256 of the BIP SQL executed |
| target_table | String(200) | `ref_fusion_*` table data was loaded into |
| created_at | DateTime(tz) | `server_default=text("NOW()")` |
| updated_at | DateTime(tz) | `server_default=text("NOW()")` |

**Unique constraint:** `(snapshot_id, object_name)`
**Indexes:** `snapshot_id`, `object_category`, `status`

### 3.2 Pydantic Schemas

**File:** `schemas/ref_fusion_schemas.py`

- `FusionInstanceCreate` — project_id, instance_name, instance_code, environment_type, pod_url, fusion_release, bip_service, dfminer_connection_id
- `FusionInstanceUpdate` — all fields optional
- `FusionInstanceResponse` — full model with id, timestamps
- `FusionInstanceListResponse` — `{ items: [...], total: int }`
- `RefSnapshotCreate` — instance_id, snapshot_label, snapshot_type, extracted_by
- `RefSnapshotResponse` — full snapshot with nested object list
- `RefSnapshotListResponse` — paginated list
- `RefSnapshotObjectResponse` — per-object extraction status
- `SnapshotTriggerRequest` — instance_id, objects (list of object names to extract), snapshot_label (optional)
- `SnapshotTriggerResponse` — snapshot_id, status

### 3.3 Service Layer

**File:** `services/fusion_snapshot_service.py`

```
FusionSnapshotService(db: Session, clientdata_db: Session)
├── Fusion Instance CRUD
│   ├── create_instance(data, created_by) → FusionInstance
│   ├── get_instance(id) → FusionInstance | None
│   ├── list_instances(project_id, environment_type?, active_only?) → list
│   ├── update_instance(id, data) → FusionInstance | None
│   └── deactivate_instance(id) → bool
├── Snapshot Operations
│   ├── create_snapshot(data) → RefSnapshot (status=PENDING)
│   ├── get_snapshot(id) → RefSnapshot with objects
│   ├── list_snapshots(instance_id, status?, skip, limit) → list
│   ├── update_snapshot_status(id, status, error?) → RefSnapshot
│   ├── complete_snapshot(id) → updates object_count, total_rows, checksum
│   └── delete_snapshot(id) → bool (only if FAILED or PENDING)
├── Object Registry
│   ├── register_object(snapshot_id, object_name, category, query_id?) → RefSnapshotObject
│   ├── update_object_status(id, status, record_count?, error?) → RefSnapshotObject
│   └── list_snapshot_objects(snapshot_id) → list
└── Summary
    ├── get_instance_summary(instance_id) → snapshot count, latest snapshot, objects
    └── get_project_instances(project_id) → all instances for a project with latest snapshots
```

### 3.4 API Endpoints

**File:** `api/v1/endpoints/fusion_references.py`
**Router prefix:** `/fusion-references` (registered in `api/v1/router.py`)

| Method | Path | Description |
|---|---|---|
| POST | `/fusion-references/instances` | Create a Fusion instance |
| GET | `/fusion-references/instances` | List instances (filter by project_id, env_type) |
| GET | `/fusion-references/instances/{id}` | Get instance detail |
| PATCH | `/fusion-references/instances/{id}` | Update instance |
| DELETE | `/fusion-references/instances/{id}` | Deactivate instance |
| POST | `/fusion-references/snapshots` | Create a new snapshot |
| GET | `/fusion-references/snapshots` | List snapshots (filter by instance_id, status) |
| GET | `/fusion-references/snapshots/{id}` | Get snapshot with object list |
| DELETE | `/fusion-references/snapshots/{id}` | Delete snapshot (only FAILED/PENDING) |
| GET | `/fusion-references/snapshots/{id}/objects` | List objects in snapshot |
| POST | `/fusion-references/snapshots/{id}/objects` | Register a new object in snapshot |
| PATCH | `/fusion-references/snapshots/{id}/objects/{object_id}` | Update object status |
| GET | `/fusion-references/project/{project_id}/summary` | All instances + latest snapshots |

### 3.5 Frontend Integration

| File | Description |
|---|---|
| `frontend/src/lib/fusion-references-api.ts` | TypeScript types + API client (instances, snapshots, extraction, diff) |
| `frontend/src/hooks/useFusionReferences.ts` | React Query hooks for instances + snapshots + extraction + diff |
| `frontend/src/pages/FusionReferencesPage.tsx` | Three-level navigation: instances → snapshots → objects + extraction progress |
| `frontend/src/lib/crosswalks-api.ts` | TypeScript types + API client for crosswalk sets + rules + approval |
| `frontend/src/hooks/useCrosswalks.ts` | React Query hooks for crosswalk CRUD + approval workflow |
| `frontend/src/pages/CrosswalkMappingPage.tsx` | Two-level: set cards → rule grid (OracleDataGrid) + bulk approve |
| `frontend/src/lib/extraction-templates-api.ts` | TypeScript types + API client for BIP extraction templates |
| `frontend/src/hooks/useExtractionTemplates.ts` | React Query hooks for template browsing + update |
| `frontend/src/pages/ExtractionTemplatesPage.tsx` | Category-grouped template list → detail view (SQL, column mapping, keys) |

### 3.6 Implementation Tracking

| # | Task | Status | Files |
|---|---|---|---|
| 3.1 | Create `ref_fusion_models.py` (Instance, Snapshot, SnapshotObject) | `[x]` | `src/models/ref_fusion_models.py` |
| 3.2 | Register models in `__init__.py` + `env.py` | `[x]` | `src/models/__init__.py`, `migrations/clientdata/env.py` |
| 3.3 | Client Data DB Alembic migration | `[x]` | `migrations/clientdata/versions/20260303_0005_fusion_instance_snapshot_tables.py` |
| 3.4 | Create Pydantic schemas | `[x]` | `schemas/ref_fusion_schemas.py` |
| 3.5 | Create `FusionSnapshotService` | `[x]` | `services/fusion_snapshot_service.py` |
| 3.6 | Create API endpoints + register router | `[x]` | `api/v1/endpoints/fusion_references.py`, `api/v1/router.py` |
| 3.7 | Frontend: types + API client + hooks | `[x]` | `frontend/src/lib/fusion-references-api.ts`, `frontend/src/hooks/useFusionReferences.ts` |

---

## 4. Phase 3 — Fusion Enterprise Structure (Client Data DB)

> **Database:** Client Data DB (`ClientDataBase`)
> **Status:** `[x] COMPLETE` — Models, migration, schemas implemented
> **Priority:** MEDIUM — Extracted from Fusion environments via DFMiner BIP
> **Prerequisite:** Phase 2 (Snapshot infrastructure) ✓

All tables in this phase are **snapshot-scoped** — each row belongs to a specific `snapshot_id`. This allows comparing configuration across environments.

### 4.1 Fusion Object Models

**File:** `src/models/ref_fusion_objects.py`

All models inherit from `ClientDataBase` and a file-local `_FusionRefBase` mixin providing PK, snapshot FK, and timestamps:

```python
class _FusionRefBase:
    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    snapshot_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("ref_snapshots.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=text("NOW()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=text("NOW()"))

class RefFusion<Object>(ClientDataBase, _FusionRefBase):
    __tablename__ = "ref_fusion_<object>"
    # ... domain-specific columns ...
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    # Unique constraint: (snapshot_id, <natural_key>)
```

**31 tables total** (28 core + 3 gap fills):
- 4.1 Enterprise Structure (5): ledger, legal_entity, business_unit, bu_le_map, ledger_le_map
- 4.2 Code Sets & Values (4): code_set, code_value, code_value_alias, code_value_attr
- 4.3 Hierarchies (3): hierarchy, hierarchy_node, hierarchy_edge
- 4.4 Chart of Accounts (3): coa, coa_segment, segment_value
- 4.5 Geography (1): location
- 4.6 Items & Inventory (5): item_org, uom, uom_conversion (Gap G1), category_set, category
- 4.7 HCM (4): department, job, grade, position
- 4.8 Financial (4): payment_term, tax_code (expanded — Gap G3), bank, bank_branch
- 4.9 Flexfields (2): flexfield, flexfield_segment (Gap G2)

#### 4.1.1 Ledger (`ref_fusion_ledger`)

| Column | Type | Natural Key |
|---|---|---|
| snapshot_id | UUID FK | Part of unique |
| ledger_name | String(200) | Part of unique |
| ledger_short_name | String(100) | |
| currency_code | String(3) | |
| calendar_name | String(200) | |
| coa_name | String(200) | |

#### 4.1.2 Legal Entity (`ref_fusion_legal_entity`)

| Column | Type | Natural Key |
|---|---|---|
| snapshot_id | UUID FK | Part of unique |
| legal_entity_name | String(200) | Part of unique |
| reg_number | String(100) | |
| country_code | String(2) | |

#### 4.1.3 Business Unit (`ref_fusion_business_unit`)

| Column | Type | Natural Key |
|---|---|---|
| snapshot_id | UUID FK | Part of unique |
| bu_name | String(200) | Part of unique |
| bu_code | String(50) | |
| default_legal_entity_id | UUID FK | → RefFusionLegalEntity (nullable) |

#### 4.1.4 BU-LE Map (`ref_fusion_bu_le_map`) — Effective-dated

| Column | Type | Natural Key |
|---|---|---|
| snapshot_id | UUID FK | Part of unique |
| bu_id | UUID FK | Part of unique |
| legal_entity_id | UUID FK | Part of unique |
| effective_start | Date | Part of unique |
| effective_end | Date | |

#### 4.1.5 Ledger-LE Map (`ref_fusion_ledger_le_map`) — Effective-dated

Same pattern as BU-LE map.

### 4.2 Code Sets & Values (Generic Lookups)

This is the most versatile part — powers Fusion Lookups, Value Sets, and any enumeration.

#### 4.2.1 Code Set (`ref_fusion_code_set`)

| Column | Type | Natural Key |
|---|---|---|
| snapshot_id | UUID FK | Part of unique |
| code_set_key | String(200) | Part of unique (= Lookup Type or Value Set Key) |
| code_set_name | String(200) | |
| code_set_kind | String(20) | CHECK: LOOKUP, VALUE_SET, ENUM |
| owner_module | String(100) | Fusion module name |

#### 4.2.2 Code Value (`ref_fusion_code_value`)

| Column | Type | Natural Key |
|---|---|---|
| code_set_id | UUID FK | Part of unique |
| code | String(200) | Part of unique |
| meaning | String(500) | |
| description | Text | |
| sort_order | Integer | |
| effective_start | Date | |
| effective_end | Date | |
| is_enabled | Boolean | |

#### 4.2.3 Code Value Alias (`ref_fusion_code_value_alias`)

Stores synonyms, source system codes, and abbreviations for crosswalk mapping.

| Column | Type | Notes |
|---|---|---|
| code_value_id | UUID FK | → RefFusionCodeValue |
| alias_text | String(500) | The alternative name/code |
| alias_type | String(20) | CHECK: SYNONYM, SOURCE_CODE, ABBREV |

**Unique constraint:** `(code_value_id, alias_text)`

#### 4.2.4 Code Value Attribute (`ref_fusion_code_value_attr`)

EAV extension for arbitrary metadata on code values.

| Column | Type | Notes |
|---|---|---|
| code_value_id | UUID FK | → RefFusionCodeValue |
| attr_key | String(100) | Attribute name |
| attr_value | Text | Attribute value |

**Unique constraint:** `(code_value_id, attr_key)`

### 4.3 Hierarchies (Trees)

Used for COA segment hierarchies, org trees, category trees.

#### 4.3.1 Hierarchy Definition (`ref_fusion_hierarchy`)

| Column | Type | Natural Key |
|---|---|---|
| snapshot_id | UUID FK | Part of unique |
| hierarchy_key | String(200) | Part of unique |
| hierarchy_name | String(200) | |
| hierarchy_kind | String(20) | CHECK: TREE, ORG_TREE, CATEGORY_TREE, COA_TREE |
| root_code | String(100) | |

#### 4.3.2 Hierarchy Node (`ref_fusion_hierarchy_node`)

| Column | Type | Notes |
|---|---|---|
| hierarchy_id | UUID FK | → RefFusionHierarchy |
| node_code | String(200) | Natural code from source |
| node_label | String(500) | Display label |
| node_type | String(50) | Node classification |

**Unique constraint:** `(hierarchy_id, node_code)`

#### 4.3.3 Hierarchy Edge (`ref_fusion_hierarchy_edge`)

| Column | Type | Notes |
|---|---|---|
| hierarchy_id | UUID FK | → RefFusionHierarchy |
| parent_node_id | UUID FK | → RefFusionHierarchyNode |
| child_node_id | UUID FK | → RefFusionHierarchyNode |
| depth | Integer | Tree depth |
| sort_order | Integer | Sibling ordering |

**Constraints:** `UNIQUE(hierarchy_id, parent_node_id, child_node_id)`, `CHECK(parent_node_id <> child_node_id)`

### 4.4 Chart of Accounts

#### 4.4.1 COA (`ref_fusion_coa`)

| Column | Type | Natural Key |
|---|---|---|
| snapshot_id | UUID FK | Part of unique |
| coa_name | String(200) | Part of unique |
| chart_id | String(100) | Fusion internal ID if available |

#### 4.4.2 COA Segment (`ref_fusion_coa_segment`)

| Column | Type | Notes |
|---|---|---|
| coa_id | UUID FK | → RefFusionCoa |
| segment_number | Integer | 1-30 |
| segment_name | String(200) | |
| value_set_key | String(200) | Link to code_set_key |
| is_required | Boolean | |

**Unique constraint:** `(coa_id, segment_number)`

#### 4.4.3 Segment Value (`ref_fusion_segment_value`)

| Column | Type | Notes |
|---|---|---|
| segment_id | UUID FK | → RefFusionCoaSegment |
| value | String(200) | Segment value code |
| description | Text | |
| is_enabled | Boolean | |
| effective_start | Date | |
| effective_end | Date | |

**Unique constraint:** `(segment_id, value)`

### 4.5 Geography & Locations (`ref_fusion_location`)

| Column | Type | Natural Key |
|---|---|---|
| snapshot_id | UUID FK | Part of unique |
| location_code | String(100) | Part of unique |
| address_line1 | Text | |
| city | String(200) | |
| state_code | String(20) | |
| postal_code | String(20) | |
| country_iso2 | String(2) | |

### 4.6 Items & Inventory

| Table | Key Columns | Notes |
|---|---|---|
| `ref_fusion_item_org` | `(snapshot_id, org_code)` | Inventory organizations |
| `ref_fusion_uom` | `(snapshot_id, uom_code)` | Fusion-configured UOMs |
| `ref_fusion_category_set` | `(snapshot_id, category_set_name)` | Item category sets |
| `ref_fusion_category` | `(category_set_id, category_code)` | Categories within sets |

### 4.7 HCM Reference Data

| Table | Key Columns | Notes |
|---|---|---|
| `ref_fusion_department` | `(snapshot_id, dept_code)` | Departments |
| `ref_fusion_job` | `(snapshot_id, job_code)` | Job definitions |
| `ref_fusion_grade` | `(snapshot_id, grade_code)` | Grade definitions |
| `ref_fusion_position` | `(snapshot_id, position_code)` | Position definitions |

### 4.8 Financial Reference Data

| Table | Key Columns | Notes |
|---|---|---|
| `ref_fusion_payment_term` | `(snapshot_id, term_name)` | Payment terms |
| `ref_fusion_tax_code` | `(snapshot_id, tax_code)` | Tax regimes and codes |
| `ref_fusion_bank` | `(snapshot_id, bank_name, bank_number)` | Bank definitions |
| `ref_fusion_bank_branch` | `(bank_id, branch_name, branch_number)` | Branch details incl. IFSC/SWIFT |

### 4.9 Implementation Tracking

| # | Task | Status | Files |
|---|---|---|---|
| 4.1 | Create `ref_fusion_objects.py` — 31 models + `_FusionRefBase` mixin | `[x]` | `src/models/ref_fusion_objects.py` |
| 4.2 | Code set + value + alias + attr models | `[x]` | `src/models/ref_fusion_objects.py` |
| 4.3 | Hierarchy models (definition + node + edge) | `[x]` | `src/models/ref_fusion_objects.py` |
| 4.4 | COA + segment + segment value models | `[x]` | `src/models/ref_fusion_objects.py` |
| 4.5 | HCM models (dept, job, grade, position) | `[x]` | `src/models/ref_fusion_objects.py` |
| 4.6 | Financial models (payment term, tax, bank, bank branch) | `[x]` | `src/models/ref_fusion_objects.py` |
| 4.7 | Flexfield + flexfield segment models (Gap G2) | `[x]` | `src/models/ref_fusion_objects.py` |
| 4.8 | UOM conversion model (Gap G1) | `[x]` | `src/models/ref_fusion_objects.py` |
| 4.9 | Tax code expanded with regime hierarchy (Gap G3) | `[x]` | `src/models/ref_fusion_objects.py` |
| 4.10 | `__init__.py` imports + `__all__` entries | `[x]` | `src/models/__init__.py` |
| 4.11 | Client Data DB Alembic migration (31 tables, 3-tier ordering) | `[x]` | `migrations/clientdata/versions/20260303_0006_fusion_enterprise_structure_tables.py` |
| 4.12 | Alembic env.py import registration | `[x]` | `migrations/clientdata/env.py` |
| 4.13 | Pydantic response schemas (31 models) | `[x]` | `schemas/ref_fusion_object_schemas.py` |
| 4.14 | DFMiner BIP extraction queries per object | `[x]` | 31 BIP SQL templates in Phase 6 seed data |
| 4.15 | SnapshotExtractionService (Gap G4) | `[x]` | `services/snapshot_extraction_service.py` (Phase 7) |
| 4.16 | Fusion Reference Data Browser UI (Gap G5) | `[x]` | `frontend/src/pages/FusionReferencesPage.tsx` (Phase 7) |

### 4.10 Gap Analysis

Gaps identified during Phase 3 implementation and their resolution:

| # | Gap | Resolution |
|---|---|---|
| G1 | **UOM Conversions** — Intra/inter-class conversion factors | Added `ref_fusion_uom_conversion` table |
| G2 | **Flexfields (DFF/KFF)** — Descriptive/Key Flexfield segments | Added `ref_fusion_flexfield` + `ref_fusion_flexfield_segment` |
| G3 | **Tax Regime Hierarchy** — Multi-level tax structure | Expanded `ref_fusion_tax_code` with `tax_regime_code`, `tax_status_code`, `tax_jurisdiction` |
| G4 | **Extraction Orchestrator** — Service to run BIP queries and populate snapshot tables | **RESOLVED** in Phase 7 — `snapshot_extraction_service.py` + Celery task |
| G5 | **Fusion Reference Data Browser** — UI for viewing/comparing snapshots | **RESOLVED** in Phase 7 — `FusionReferencesPage.tsx` (instances → snapshots → objects) |
| G6 | **`ref_dfm_*` integration** — Dual-source model for rule lookups | Both Fusion snapshots AND DFMiner file imports serve as lookup sources for transformation rules. Rules access them through `reference_table_definitions` registry |

---

## 5. Phase 4 — Crosswalk Mapping (Platform DB)

> **Database:** Platform DB (`Base`)
> **Status:** `[x] COMPLETE` — Models, migration, schemas, service, API endpoints
> **Priority:** MEDIUM — Source-to-Fusion target mapping with approval workflow
> **Prerequisite:** Phases 2 & 3 ✓

Crosswalk maps source system codes to Fusion target codes. This is a core function of data conversion.

### 5.1 Models

**File:** `src/models/ref_crosswalk_models.py`

#### 5.1.1 CrosswalkSet

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | UUIDMixin |
| project_id | UUID | DASM project |
| crosswalk_key | String(200) | e.g., "LEGACY_DEPT_TO_FUSION_BU" |
| source_system | String(100) | Legacy system name |
| target_system | String(100) | Default: "FUSION" |
| object_name | String(100) | What is being mapped |
| status | String(20) | ACTIVE / ARCHIVED |

**Unique constraint:** `(project_id, crosswalk_key)`

#### 5.1.2 CrosswalkRule

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | UUIDMixin |
| crosswalk_set_id | UUID FK | → CrosswalkSet |
| source_code | String(500) | Source system value |
| source_label | String(500) | Source description |
| target_code | String(500) | Fusion target value |
| target_label | String(500) | Target description |
| confidence_score | Numeric(5,4) | 0-1, default 1.0 |
| suggested_by | String(20) | CHECK: USER, AI, RULE |
| approval_status | String(20) | CHECK: PENDING, APPROVED, REJECTED |
| approved_by | UUID | User who approved |
| approved_at | DateTime(tz) | When approved |

**Unique constraint:** `(crosswalk_set_id, source_code)`

### 5.2 DataForge AI Value-Add: AI-Assisted Crosswalk

Crosswalk rules with `suggested_by = 'AI'` are generated by the AI engine based on:

- Fuzzy matching source codes against Fusion code values
- Pattern recognition from previously approved crosswalks
- Global reference data lookup (country/currency code normalization)

These appear with `approval_status = 'PENDING'` for human review.

### 5.3 Implementation Tracking

| # | Task | Status | Files |
|---|---|---|---|
| 5.1 | Create crosswalk models (CrosswalkSet + CrosswalkRule) | `[x]` | `src/models/ref_crosswalk_models.py` |
| 5.2 | Alembic migration (Platform DB) | `[x]` | `migrations/versions/20260303_0060_crosswalk_mapping_tables.py` |
| 5.3 | Pydantic schemas (CRUD + approval + stats) | `[x]` | `schemas/ref_crosswalk_schemas.py` |
| 5.4 | CrosswalkService (CRUD + approval + lookup) | `[x]` | `services/crosswalk_service.py` |
| 5.5 | API endpoints (sets, rules, approval, bulk, lookup) | `[x]` | `api/v1/endpoints/crosswalks.py` |
| 5.6 | Router registration | `[x]` | `api/v1/router.py` |
| 5.7 | Model registration in `__init__.py` | `[x]` | `src/models/__init__.py` |
| 5.8 | AI crosswalk suggestion engine | `[ ]` | `services/ai_crosswalk_service.py` (future) |
| 5.9 | Frontend: Crosswalk mapping UI | `[x]` | `frontend/src/pages/CrosswalkMappingPage.tsx` + hooks + API client |

---

## 6. Phase 5 — Validation Rules (Platform DB)

> **Database:** Platform DB (`Base`)
> **Status:** `[x] COMPLETE`
> **Priority:** MEDIUM — Ties into existing DASM transformation rule engine

### 6.1 Approach

Rather than adding columns to the existing `rules` model (which would require a migration and schema changes), Phase 5 validation is implemented as **new handler types** that plug into the existing rule engine. The existing `Rule.rule_definition` JSON column already supports all the config needed:

```json
{
  "type": "global_ref_exists",
  "source_field": "COUNTRY_CODE",
  "ref_table_name": "ref_global_country",
  "lookup_column": "country_code_a2",
  "severity": "ERROR",
  "case_insensitive": true
}
```

This approach:
- **No migration required** — uses existing `rule_definition` JSON for all config
- **Consistent with existing pattern** — same handler architecture as 196 existing handlers
- **Executor pre-loads ref data** — `_preloaded_ref_data` injected like existing ref handlers

### 6.2 Handler Types

| Handler | Rule Type Key | Use Case |
|---|---|---|
| `GlobalRefExistsHandler` | `global_ref_exists` | Value exists in global ref table (country, currency, language codes) |
| `GlobalRefFormatHandler` | `global_ref_format` | Value matches context-dependent regex (postal codes, tax IDs per country) |
| `GlobalRefCrosswalkHandler` | `global_ref_crosswalk` | Value has a crosswalk mapping (pre-flight validation for transformation) |

### 6.3 Integration with Existing Rule Engine

The existing `services/rule_handlers/ref_table_handlers.py` already performs reference table lookups. Global reference validation extends this:

```
Source Data Column: COUNTRY_CODE
  → Handler: global_ref_exists
  → Validate: EXISTS IN ref_global_country.country_code_a2
  → Severity: ERROR (reject if invalid)

Source Data Column: POSTAL_CODE + COUNTRY_CODE
  → Handler: global_ref_format
  → Validate: MATCHES ref_global_postal_format.regex WHERE country_code_a2 = COUNTRY_CODE
  → Severity: WARN (flag for review)

Source Data Column: TAX_ID + COUNTRY_CODE
  → Handler: global_ref_format
  → Validate: MATCHES ref_global_tax_id_format.regex WHERE country_code_a2 = COUNTRY_CODE
  → Severity: WARN

Source Data Column: PAYMENT_TERM_CODE
  → Handler: global_ref_crosswalk
  → Validate: Has target mapping in crosswalk set
  → Severity: WARN (flag unmapped values)
```

### 6.4 Handler Registry Aliases

| Alias | Maps To | Purpose |
|---|---|---|
| `exists_in_ref` | `GlobalRefExistsHandler` | Semantic alias |
| `format_validation` | `GlobalRefFormatHandler` | Semantic alias |
| `crosswalk_validation` | `GlobalRefCrosswalkHandler` | Semantic alias |
| `country_code_validation` | `GlobalRefExistsHandler` | Domain-specific |
| `currency_code_validation` | `GlobalRefExistsHandler` | Domain-specific |
| `language_code_validation` | `GlobalRefExistsHandler` | Domain-specific |
| `postal_code_format` | `GlobalRefFormatHandler` | Domain-specific |
| `tax_id_format` | `GlobalRefFormatHandler` | Domain-specific |
| `phone_format_validation` | `GlobalRefFormatHandler` | Domain-specific |

### 6.5 Implementation Tracking

| # | Task | Status | Files |
|---|---|---|---|
| 6.1 | Create global ref validation handlers (3 handlers) | `[x]` | `services/rule_handlers/global_ref_handlers.py` |
| 6.2 | Register handlers + 9 aliases in HANDLER_REGISTRY | `[x]` | `services/rule_handlers/__init__.py` |
| 6.3 | Add to `__all__` exports | `[x]` | `services/rule_handlers/__init__.py` |

---

## 7. Phase 6 — Fusion Extraction Templates (Platform DB)

> **Database:** Platform DB (`Base`)
> **Status:** `[x] COMPLETE`
> **Priority:** HIGH — BIP SQL templates for pulling data from Fusion into ref_fusion_* tables
> **Prerequisite:** Phases 2, 3

### 7.1 Purpose

Originally planned as a separate "staging layer" with `stg_*` tables — **that approach was scrapped**. DFMiner already has a full BIP extraction pipeline (SOAP execution → XML parsing → row insertion). Instead, Phase 6 creates **BIP SQL extraction templates** as seed data in Platform DB. Each template defines:

- The BIP SQL to execute against Oracle Fusion (via DFMiner's existing connection)
- The column mapping from BIP query result columns → `ref_fusion_*` table columns
- The target `ref_fusion_*` table (Phase 3, Client Data DB) where data lands directly
- Natural keys for dedup/upsert

**Architecture Flow:**

```
Template (Platform DB)
    → DFMiner Connection (test schema, validate SQL)
    → DFMiner BIP Execution (bip_adapter.py → bip_parser.py)
    → Column Mapping (template.column_mapping JSONB)
    → INSERT INTO ref_fusion_* (Client Data DB, Phase 3 tables)
    → Update ref_snapshot_objects status
```

### 7.2 Model: FusionExtractionTemplate

**File:** `src/models/fusion_extraction_template.py`
**Base:** `Base` + `UUIDMixin` + `TimestampMixin` (Platform DB)

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | UUIDMixin |
| object_name | String(100) | e.g. BUSINESS_UNIT, LEDGER (unique) |
| object_category | String(50) | ENTERPRISE_STRUCTURE, FINANCIALS, HCM, etc. |
| display_name | String(200) | Human-readable name |
| description | Text | What this template extracts |
| bip_sql_template | Text | The BIP SQL query (may contain `{snapshot_date}` placeholders) |
| source_tables | JSONB | Oracle source tables/views used, e.g. `["FUN_ALL_BUSINESS_UNITS_V"]` |
| column_mapping | JSONB | Maps BIP result columns → ref_fusion_* columns |
| natural_keys | JSONB | Columns forming the natural key for dedup |
| target_table | String(200) | Target ref_fusion_* table name |
| target_model | String(100) | SQLAlchemy model class name |
| conflict_columns | JSONB | UC columns for ON CONFLICT |
| display_order | Integer | Sort order within category |
| is_active | Boolean | Soft disable |
| bip_service | String(20) | BIP pod: FSCM, HCM, CRM |
| estimated_rows | String(20) | LOW(<100), MEDIUM(100-10K), HIGH(10K+) |
| created_at | DateTime | TimestampMixin |
| updated_at | DateTime | TimestampMixin |

**Unique constraint:** `object_name`
**Indexes:** `object_category`, `is_active`, `bip_service`

### 7.3 Seed Data: 31 Templates

**File:** `migrations/seed_data/31-seed-fusion-extraction-templates.sql`

Each template maps one of the 31 `ref_fusion_*` Phase 3 tables with real Oracle Fusion BIP SQL:

| # | Category | Templates | BIP Pod |
|---|---|---|---|
| 1-5 | Enterprise Structure | LEDGER, LEGAL_ENTITY, BUSINESS_UNIT, BU_LE_MAP, LEDGER_LE_MAP | FSCM |
| 6-9 | Code Sets & Values | CODE_SET, CODE_VALUE, CODE_VALUE_ALIAS, CODE_VALUE_ATTR | FSCM |
| 10-12 | Hierarchies | HIERARCHY, HIERARCHY_NODE, HIERARCHY_EDGE | FSCM |
| 13-15 | Chart of Accounts | COA, COA_SEGMENT, SEGMENT_VALUE | FSCM |
| 16 | Geography | LOCATION | HCM |
| 17-21 | Items & Inventory | ITEM_ORG, UOM, UOM_CONVERSION, CATEGORY_SET, CATEGORY | FSCM |
| 22-25 | HCM | DEPARTMENT, JOB, GRADE, POSITION | HCM |
| 26-29 | Financial | PAYMENT_TERM, TAX_CODE, BANK, BANK_BRANCH | FSCM |
| 30-31 | Flexfields | FLEXFIELD, FLEXFIELD_SEGMENT | FSCM |

### 7.4 API Endpoints

**File:** `api/v1/endpoints/fusion_extraction_templates.py`
**Router prefix:** `/fusion-extraction-templates`

Templates are seed-data managed (INSERT via SQL seed), not user-created via POST. PATCH allows admins to tweak SQL or column mappings.

| Method | Path | Description |
|---|---|---|
| GET | `/fusion-extraction-templates` | List all templates (filter by category, active, bip_service) |
| GET | `/fusion-extraction-templates/categories` | List categories with counts |
| GET | `/fusion-extraction-templates/{template_id}` | Get template detail (BIP SQL + column mapping) |
| PATCH | `/fusion-extraction-templates/{template_id}` | Update template (SQL, mapping, active) |
| POST | `/fusion-extraction-templates/{template_id}/validate` | Validate SQL against DFMiner connection schema |

### 7.5 Service Layer

**File:** `services/fusion_extraction_template_service.py`

```
FusionExtractionTemplateService(db: Session)  # Platform DB only
├── list_templates(category, active_only, bip_service)   # Filtered + ordered list
├── get_template(template_id)                            # Single template by ID
├── get_template_by_object_name(object_name)             # Lookup by object name
├── update_template(template_id, updates)                # PATCH semantics
└── get_categories()                                     # Distinct categories with counts
```

### 7.6 Implementation Tracking

| # | Task | Status | Files |
|---|---|---|---|
| 7.1 | Create `FusionExtractionTemplate` model | `[x]` | `src/models/fusion_extraction_template.py` |
| 7.2 | Register model in `src/models/__init__.py` | `[x]` | `src/models/__init__.py` |
| 7.3 | Alembic migration (Platform DB) | `[x]` | `migrations/versions/20260303_0061_fusion_extraction_templates.py` |
| 7.4 | Seed data: 31 templates with BIP SQL + column mappings | `[x]` | `migrations/seed_data/31-seed-fusion-extraction-templates.sql` |
| 7.5 | Pydantic schemas (Response, Update, Validate) | `[x]` | `schemas/fusion_extraction_template_schemas.py` |
| 7.6 | Service: CRUD + validate | `[x]` | `services/fusion_extraction_template_service.py` |
| 7.7 | API endpoints (5 endpoints) | `[x]` | `api/v1/endpoints/fusion_extraction_templates.py` |
| 7.8 | Router registration | `[x]` | `api/v1/router.py` |

---

## 8. Phase 7 — Extraction Orchestration & Snapshot Diff

> **Status:** `[x] COMPLETE — Backend + Frontend (all 4 pages)`
> **Priority:** HIGH — Connects templates to live DFMiner execution + environment comparison
> **Prerequisite:** Phases 2, 3, 6

This phase connects the dots: templates (Phase 6) + DFMiner BIP pipeline + snapshot infrastructure (Phase 2) + ref_fusion_* tables (Phase 3). It also includes snapshot diff for comparing Fusion configurations across environments.

### 8.1 Extraction Orchestrator

The orchestrator is a service that:
1. Takes a snapshot + list of templates (or "all active")
2. For each template, calls DFMiner BIP execution with the template's SQL
3. Applies column_mapping to transform BIP result columns → ref_fusion_* columns
4. Inserts into the target ref_fusion_* table with ON CONFLICT upsert
5. Updates ref_snapshot_objects status (PENDING → RUNNING → SUCCESS/FAILED)
6. Tracks row counts, timing, errors per object

**Connection:** Uses the Fusion instance's `dfminer_connection_id` (the DEV2 environment already configured in DFMiner).

| # | Task | Status | Files |
|---|---|---|---|
| 8.1 | SnapshotExtractionService (orchestrate BIP → ref_fusion_*) | `[x]` | `services/snapshot_extraction_service.py` |
| 8.2 | Celery task for async extraction | `[x]` | `src/workers/tasks/snapshot_extraction_task.py` |
| 8.3 | API endpoints: trigger extraction, poll status, cancel | `[x]` | `api/v1/endpoints/fusion_references.py` (extended) |
| 8.4 | Column mapping + bulk upsert (INSERT ON CONFLICT) | `[x]` | `services/snapshot_extraction_service.py` |
| 8.5 | DFMiner integration: call BIP via httpx | `[x]` | `services/snapshot_extraction_service.py` |

### 8.2 Snapshot Diff

Compare Fusion configuration between two snapshots (e.g., DEV vs UAT, Sprint 1 vs Sprint 2).

**Diff Types:**

| Diff Type | Description |
|---|---|
| `ADDED` | Exists in snapshot B but not A |
| `REMOVED` | Exists in snapshot A but not B |
| `CHANGED` | Exists in both but attributes differ |
| `UNCHANGED` | Identical in both snapshots |

| # | Task | Status | Files |
|---|---|---|---|
| 8.6 | Diff service (object-level + record-level) | `[x]` | `services/snapshot_diff_service.py` |
| 8.7 | API endpoints: diff summary + record diff | `[x]` | `api/v1/endpoints/fusion_references.py` (extended) |
| 8.8 | Frontend: Fusion References Page (instances + snapshots + extraction) | `[x]` | `frontend/src/pages/FusionReferencesPage.tsx` |

### 8.3 Deferred Items (Non-Blocking)

These items are deferred optimizations — NOT required for production deployment:

| # | Task | Origin | Status | Files |
|---|---|---|---|---|
| 8.9 | DFMiner "Update Global Table" endpoint | Phase 1 (task 2.11) | `[ ]` | `dfminer/src/api/endpoints/file_import.py` |
| 8.10 | Seed data deployment on startup | Phase 1 (task 2.12) | `[ ]` | Docker entrypoint / CI |
| 8.11 | AI crosswalk suggestion engine | Phase 4 (task 5.8) | `[ ]` | `services/ai_crosswalk_service.py` |
| 8.12 | Frontend: Crosswalk mapping UI | Phase 4 (task 5.9) | `[x]` | `frontend/src/pages/CrosswalkMappingPage.tsx` + hooks + API client |
| 8.13 | Frontend: Extraction Templates page | Phase 6 | `[x]` | `frontend/src/pages/ExtractionTemplatesPage.tsx` + hooks + API client |
| 8.14 | Live template validation via DFMiner schema | Phase 6 | `[ ]` | `services/fusion_extraction_template_service.py` (structural validation only) |

---

## 9. Natural Keys Reference

For deterministic dedup within a snapshot, always use natural keys, not surrogate UUIDs.

| Object | Natural Key | Dedupe Rule |
|---|---|---|
| Ledger | `(snapshot_id, ledger_name)` | Store ledger_id if available |
| Legal Entity | `(snapshot_id, legal_entity_name)` | Prefer identifier if available |
| Business Unit | `(snapshot_id, bu_name)` | Also store bu_code |
| BU-LE Map | `(snapshot_id, bu_id, legal_entity_id, effective_start)` | Keep effective_start granular |
| Ledger-LE Map | `(snapshot_id, ledger_id, legal_entity_id, effective_start)` | Same |
| Code Set | `(snapshot_id, code_set_key)` | code_set_key = LookupType or ValueSetKey |
| Code Value | `(code_set_id, code)` | Deduplicate on code |
| Alias | `(code_value_id, alias_text)` | `LOWER(alias_text)` in ETL |
| Hierarchy | `(snapshot_id, hierarchy_key)` | hierarchy_key = TreeCode |
| Node | `(hierarchy_id, node_code)` | Natural code from source |
| Edge | `(hierarchy_id, parent_node_id, child_node_id)` | No duplicates |
| COA | `(snapshot_id, coa_name)` | Store COA ID if available |
| Segment | `(coa_id, segment_number)` | Deterministic |
| Segment Value | `(segment_id, value)` | Deterministic |
| Location | `(snapshot_id, location_code)` | Derive from address hash if missing |
| Item Org | `(snapshot_id, org_code)` | Deterministic |
| UOM | `(snapshot_id, uom_code)` | Deterministic |
| Category Set | `(snapshot_id, category_set_name)` | Deterministic |
| Category | `(category_set_id, category_code)` | Deterministic |
| Department | `(snapshot_id, dept_code)` | Deterministic |
| Job | `(snapshot_id, job_code)` | Deterministic |
| Grade | `(snapshot_id, grade_code)` | Deterministic |
| Position | `(snapshot_id, position_code)` | Deterministic |
| Payment Term | `(snapshot_id, term_name)` | Store term_id if available |
| Tax Code | `(snapshot_id, tax_code)` | Deterministic |
| UOM Conversion | `(snapshot_id, from_uom, to_uom)` | Deterministic |
| Bank | `(snapshot_id, bank_name, bank_number)` | COALESCE bank_number to '' |
| Branch | `(bank_id, branch_name, branch_number)` | Normalize |
| Flexfield | `(snapshot_id, flexfield_code)` | DFF/KFF per entity |
| Flexfield Segment | `(flexfield_id, segment_code)` | Deterministic |

---

## 10. Full Implementation Roadmap

### Priority Order

```
Phase 1 ──► Global Reference Tables (Platform DB)        ████████████ COMPLETE — 9 tables + 935 seed records + API + frontend
Phase 2 ──► Fusion Instance/Snapshot Infra (Client DB)    ████████████ COMPLETE — 3 tables + snapshot lifecycle
Phase 3 ──► Fusion Enterprise Structure (Client DB)       ████████████ COMPLETE — 31 tables (models + migration + schemas)
Phase 4 ──► Crosswalk Mapping (Platform DB)               ████████████ COMPLETE — CRUD + approval workflow + bulk ops
Phase 5 ──► Validation Rules (Platform DB)                ████████████ COMPLETE — 3 handlers + 9 aliases
Phase 6 ──► Fusion Extraction Templates (Platform DB)     ████████████ COMPLETE — 31 BIP SQL templates + API + CRUD
Phase 7 ──► Extraction Orchestration + Snapshot Diff      ████████████ COMPLETE — Orchestrator + diff + Celery + 4 frontend pages
```

### Summary Counts

| Phase | New Tables | Database | New Models | Key Files | Status |
|---|---|---|---|---|---|
| 1 | 9 | Platform DB | 9 | `ref_global_models.py`, `global_ref_service.py` | COMPLETE |
| 2 | 3 | Client Data DB | 3 | `ref_fusion_models.py`, `fusion_snapshot_service.py` | COMPLETE |
| 3 | 31 | Client Data DB | 31 | `ref_fusion_objects.py` | COMPLETE |
| 4 | 2 | Platform DB | 2 | `ref_crosswalk_models.py`, `crosswalk_service.py` | COMPLETE |
| 5 | 0 (handlers) | Platform DB | 0 | `global_ref_handlers.py` (3 handlers + 9 aliases) | COMPLETE |
| 6 | 1 | Platform DB | 1 | `fusion_extraction_template.py`, 31 seed templates | COMPLETE |
| 7 | 0 (services) | Both DBs | 0 | `snapshot_extraction_service.py`, `snapshot_diff_service.py`, Celery task, frontend | COMPLETE |

### Total Artifact Count (Phases 1-7)

| Artifact | Count |
|---|---|
| Database tables | **46** (9 global + 3 snapshot + 31 fusion + 2 crosswalk + 1 template) |
| Alembic migrations | **5** (0059, 0060, 0061 Platform + 0005/0006 Client Data) |
| SQLAlchemy models | **46** |
| Pydantic schema files | **7** (global, fusion, fusion_objects, crosswalk, extraction_template, snapshot_extraction, snapshot_diff) |
| Service files | **6** (global_ref, fusion_snapshot, crosswalk, extraction_template, snapshot_extraction, snapshot_diff) |
| API endpoint files | **4** (global_references, fusion_references, crosswalks, fusion_extraction_templates) |
| Celery tasks | **1** (snapshot_extraction_task) |
| Rule handlers | **3** (exists, format, crosswalk) + 9 aliases |
| Seed data scripts | **2** (30-seed-global + 31-seed-templates) with 966 total records |
| Frontend pages | **4** (GlobalReferencesPage, FusionReferencesPage, CrosswalkMappingPage, ExtractionTemplatesPage) |
| Frontend hooks | **4** (useGlobalReferences, useFusionReferences, useCrosswalks, useExtractionTemplates) |
| Frontend API clients | **4** (global-references-api, fusion-references-api, crosswalks-api, extraction-templates-api) |

### Remaining Deferred Items (3 tasks — non-blocking optimizations)

| Priority | Task | Origin |
|---|---|---|
| **LOW** | Live template validation via DFMiner schema discovery | Phase 6 |
| **LOW** | AI crosswalk suggestion engine | Phase 4 |
| **LOW** | DFMiner "Update Global Table" endpoint | Phase 1 |
| **LOW** | Seed data deployment on startup | Phase 1 |

### Operational Notes

1. **Snapshot immutability** — Never update snapshot data. Create new snapshots and diff.
2. **Performance** — All `snapshot_id` queries must have covering indexes. Batch upserts with `COPY` for staging tables.
3. **DFMiner as the extraction engine** — All Fusion reference data extraction flows through DFMiner BIP queries using templates from Phase 6. No separate staging layer needed.
4. **Template-driven extraction** — BIP SQL, column mapping, natural keys, and conflict resolution are all defined in seed data. Admins can tweak via PATCH without code changes.
5. **DEV2 environment** — The existing DFMiner DEV2 connection is used for testing template queries before production extraction.
6. **Global refs are seeded, then user-maintained** — Initial data loaded from `df_reference_master_ISO_3166.xlsx` via seed script. Future updates via DFMiner file import with "Update Existing Table" capability.
7. **No cross-DB foreign keys** — Platform DB ↔ Client Data DB references use plain UUID columns. Referential integrity enforced in service layer.
