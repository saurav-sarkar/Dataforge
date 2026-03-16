# DFMiner Multi-Source Support

## Overview

DFMiner Multi-Source Support transforms DFMiner from an Oracle Fusion Cloud-only extraction tool into a universal source data extraction platform. It adds a pluggable connector/adapter framework that extracts data from any supported source system and produces **source tables** (`src_dfm_*`) registered in DASM's `source_table_definitions`.

## Architecture

### Data Flow

```
DFMinerSourceConnector
  -> AdapterRegistry
    -> BaseSourceAdapter (concrete: DirectDB, OracleFusion, SAP, Salesforce, etc.)
      -> SourceExtractionService
        -> Client Data DB: src_dfm_{project}_{entity}_{version}
          -> source_table_definitions registration
```

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| `src_dfm_` prefix | Distinguishes DFMiner-extracted source tables from file-uploaded ones (`src_`) |
| All data columns TEXT NULL | Mirrors DASM's raw-data-preservation pattern exactly |
| `file_catalog_id = NULL` | Source is a connector, not a file upload |
| Adapters in-process | No microservice overhead for Wave 1; external adapter proxy available for Wave 2+ |
| Seed packs data-driven | Stored in DB, queryable via API, extensible without code changes |
| Existing Oracle Fusion flow untouched | `DFMinerConnection` + `QueryService` continue as-is for BIP queries |

### Parallel Paths

| Path | Purpose | Output |
|------|---------|--------|
| Existing | Oracle Fusion BIP SOAP/REST queries | `ref_dfm_*` reference tables |
| New | Multi-source extraction via adapters | `src_dfm_*` source tables |

## Supported Source Systems

### Wave 1 (Direct DB + ERP)

| System | Connector Type | Adapter | Auth |
|--------|---------------|---------|------|
| Oracle Fusion Cloud | ORACLE_FUSION | BIP_SOAP | BASIC, OAUTH, TOKEN |
| Oracle Database | ORACLE_DB | JDBC (SQLAlchemy) | BASIC, KERBEROS |
| Microsoft SQL Server | MSSQL | JDBC (SQLAlchemy) | BASIC, NTLM, AD |
| PostgreSQL | POSTGRESQL | JDBC (SQLAlchemy) | BASIC, CERTIFICATE |
| MySQL | MYSQL | JDBC (SQLAlchemy) | BASIC |
| IBM Db2 | DB2 | JDBC (SQLAlchemy) | BASIC, KERBEROS |
| Oracle E-Business Suite | ORACLE_EBS | JDBC (Oracle) | BASIC |
| SAP ECC | SAP_ECC | RFC_BAPI / JDBC | BASIC |

### Wave 2 (SaaS)

| System | Connector Type | Adapter | Auth |
|--------|---------------|---------|------|
| Salesforce | SALESFORCE | REST_API | OAUTH |
| Workday | WORKDAY | REST_API | BASIC, OAUTH |
| Dynamics 365 | DYNAMICS365 | ODATA | OAUTH |
| QuickBooks | QUICKBOOKS | REST_API | OAUTH |
| GoldMine | GOLDMINE | ODBC | BASIC |

## Database Schema

### Tables (Platform DB, `dfminer_` prefix)

- **`dfminer_source_connectors`** — Universal connection model (40+ columns: auth, proxy, adapter config, DASM linking)
- **`dfminer_extraction_jobs`** — Extraction run tracking (lifecycle: pending -> running -> extracting -> creating_table -> loading -> completed/failed)
- **`dfminer_seed_pack_mappings`** — Pre-defined entity-to-source-object mappings per source system

### Source Tables (Client Data DB)

Created with naming pattern: `src_dfm_{project_code}_{entity_code}_{version}`

Standard columns (matching DASM exactly):
- `_src_id` (UUID PK)
- `_src_row_num` (INTEGER)
- `_src_file_id` (UUID, NULL for DFMiner)
- `_src_batch_id` (UUID, NULL for DFMiner)
- `_src_hash` (TEXT)
- `_src_promotion_id` (UUID)
- `_src_transform_status` (TEXT, default 'raw')
- `_src_created_at` / `_src_updated_at` (TIMESTAMP)

DFMiner tracking columns:
- `_src_connector_id` (TEXT)
- `_src_extraction_job_id` (TEXT)

## Adapter Framework

### Base Class

`dfminer/src/adapters/base_adapter.py` — `BaseSourceAdapter` ABC:

```python
class BaseSourceAdapter(ABC):
    ADAPTER_TYPE: str
    CONNECTOR_TYPES: list[str]

    def test_connection(self) -> ConnectionTestResult
    def execute_query(self, query, max_rows) -> ExtractionResult
    def extract_table(self, table_name, columns, filters, max_rows) -> ExtractionResult
    def get_tables(self, search) -> SchemaInfo
    def get_columns(self, table_name) -> ColumnInfo
```

### Registry

`dfminer/src/adapters/registry.py` — Auto-registers all adapters on import. Lookup by connector_type.

### Adapter Implementations

| File | Class | Strategy |
|------|-------|----------|
| `direct_db_adapter.py` | DirectDBAdapter | SQLAlchemy `create_engine` with dialect mapping |
| `oracle_fusion_adapter.py` | OracleFusionAdapter | Wraps existing BIP SOAP adapter |
| `oracle_ebs_adapter.py` | OracleEBSAdapter | Oracle dialect + EBS schema awareness |
| `sap_ecc_adapter.py` | SAPECCAdapter | Direct DB or RFC via `pyrfc` |
| `salesforce_adapter.py` | SalesforceAdapter | `simple-salesforce` SOQL + Bulk API |
| `workday_adapter.py` | WorkdayAdapter | REST API (RaaS reports) |
| `dynamics365_adapter.py` | Dynamics365Adapter | OData v4 REST |
| `quickbooks_adapter.py` | QuickBooksAdapter | QBO REST API |
| `goldmine_adapter.py` | GoldMineAdapter | ODBC wrapper |
| `external_adapter.py` | ExternalAdapterProxy | HTTP proxy for microservice adapters |

## API Endpoints

### Source Connectors (`/api/dfminer/source-connectors`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/` | Create connector |
| GET | `/` | List connectors |
| GET | `/{id}` | Get connector |
| PATCH | `/{id}` | Update connector |
| DELETE | `/{id}` | Delete connector |
| POST | `/{id}/test` | Test connectivity |
| GET | `/{id}/schema/tables` | Browse tables |
| GET | `/{id}/schema/columns/{table}` | Browse columns |
| GET | `/types` | List connector types |

### Source Extraction (`/api/dfminer/extract`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/to-source-table` | Extract to source table (sync/async) |
| GET | `/{job_id}/status` | Job status |
| POST | `/{job_id}/cancel` | Cancel extraction |
| GET | `/jobs` | List jobs |
| POST | `/preview` | Preview (dry run) |

### Seed Packs (`/api/dfminer/seed-packs`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | List mappings (filterable) |
| GET | `/by-system/{connector_type}` | List for a system |
| POST | `/` | Create custom mapping |
| PATCH | `/{id}` | Update |
| DELETE | `/{id}` | Delete (custom only) |

### Export Extension (`/api/dfminer/export`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/to-source-table` | Save query results as source table |

## Frontend Components

| Component | Purpose |
|-----------|---------|
| `SourceConnectorDialog` | Create/edit/test/delete source connectors |
| `SourceExtractionDialog` | Extract data with progress tracking |
| `SeedPackBrowser` | Sidebar panel: browse seed packs by system/domain/entity |

### DFMinerPage Integration

- **Extract button** in toolbar (always visible)
- **Seed Packs tab** in sidebar
- **Source Connectors button** in toolbar (plug icon)
- Seed pack click auto-populates extraction dialog

## Seed Pack Data

Pre-seeded mappings for:
- **SAP ECC**: 10 entities (LFA1, KNA1, MARA, BSEG, EKKO, etc.)
- **Oracle Fusion**: 8 entities (POZ_SUPPLIERS, HZ_PARTIES, PER_ALL_PEOPLE_F, etc.)
- **Oracle EBS**: 6 entities (AP_SUPPLIERS, HZ_PARTIES, MTL_SYSTEM_ITEMS_B, etc.)
- **Salesforce**: 4 entities (Account, Contact, Opportunity, Product2)
- **Dynamics 365**: 4 entities (accounts, contacts, opportunities, products)

## Celery Integration

Task: `dfminer.extract_source_table`
- Queue: `dfminer`
- Rate limit: 10/min
- Time limit: 30min hard, 25min soft
- Progress updates via SSE events

## Migration Chain

```
_0010 (pgp_key_management)
  -> _0011 (source_connector_tables) — creates 3 tables + indexes
    -> _0012 (seed_pack_data) — seeds 32 entity mappings
```

## Verification Checklist

1. `docker compose build base dfminer` builds with new deps
2. `docker exec df-dasm-dfminer alembic upgrade head` runs migrations
3. Source connector CRUD works via API
4. Connection test via adapter framework
5. Schema browsing (tables/columns) via adapter
6. Extraction creates `src_dfm_*` table in Client Data DB
7. Source table registered in `source_table_definitions`
8. Seed packs queryable by system
9. Frontend: `npx tsc -b` compiles cleanly
10. Frontend dialogs render and function correctly
