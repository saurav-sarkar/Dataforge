# DFMiner BU Reference Tables — Design

> Extracting Business Unit data from Oracle Fusion via DFMiner BIP reports, storing as Reference Tables, and mapping to supplier site load table fields.

---

## Overview

Oracle Fusion supplier site creation requires `ProcurementBU` (the Procurement Business Unit name). DFMiner can extract BU data from Fusion via BIP SOAP SQL passthrough, store it as a Reference Table (`ref_dfm_business_units`), and make it available for mapping to load table fields.

---

## BIP SQL Query

DFMiner executes arbitrary SQL against Oracle Fusion via BIP SOAP using `DBMS_XMLGEN.GETXML(:p_sql)` bind parameter.

### BU Extraction Query

```sql
SELECT
  BU.BU_NAME,
  BU.SHORT_NAME AS BU_SHORT_NAME,
  BU_TYPE.CLASSIFICATION_CODE AS BU_TYPE,
  BU.MANAGER_NAME,
  BU.STATUS
FROM FUN_ALL_BUSINESS_UNITS_V BU
LEFT JOIN HR_ORG_UNIT_CLASSIFICATIONS_F BU_TYPE
  ON BU_TYPE.ORGANIZATION_ID = BU.BU_ID
  AND BU_TYPE.EFFECTIVE_START_DATE <= SYSDATE
  AND BU_TYPE.EFFECTIVE_END_DATE >= SYSDATE
```

This query retrieves all Business Units with their type classification (e.g., `PROCUREMENT`, `COST_ORGANIZATION`, `PROJECT_UNIT`).

### Seed Template

A seed template already exists in `migrations/seed_data/31-seed-fusion-extraction-templates.sql` (template ID 3, `BUSINESS_UNIT`):

```sql
SELECT BU_ID, BU_NAME, SHORT_NAME, STATUS, MANAGER_ID, MANAGER_NAME,
       CREATION_DATE, LAST_UPDATE_DATE
FROM FUN_ALL_BUSINESS_UNITS_V
WHERE STATUS = 'A'
```

The extended query above adds BU type classification via the `HR_ORG_UNIT_CLASSIFICATIONS_F` join.

---

## Execution Flow

```
DFMiner UI → Execute Query (Oracle Fusion connection)
    │
    ├─ QueryService routes through BIP (bip_adapter.py)
    ├─ DBMS_XMLGEN wraps SQL, SOAP call to ExternalReportWSSService
    ├─ Response: base64 XML → parsed by bip_parser.py
    │
    ▼
Query Results (tabular data)
    │
    ├─ User clicks "Save as Reference Table"
    ├─ RefTableService.create_reference_table()
    │   ├─ Table name: ref_dfm_business_units
    │   ├─ Standard columns: _ref_id, _extracted_at, _oracle_environment, _is_active
    │   ├─ Data columns inferred from query results
    │   └─ Registered in reference_table_definitions (reference_type='dfminer_query')
    │
    ▼
Reference Table in Client Data DB
    │
    └─ Available in Reference Table Manager + Mapping UI lookups
```

### Key Services

| Service | Location | Role |
|---------|----------|------|
| `QueryService` | `dfminer/src/services/query_service.py` | Routes Oracle Fusion queries through BIP |
| `bip_adapter.py` | `dfminer/src/services/bip_adapter.py` | SOAP call with DBMS_XMLGEN bind parameter |
| `bip_parser.py` | `dfminer/src/services/bip_parser.py` | Parses base64 XML response, unwraps ROWSET/ROW |
| `RefTableService` | `dfminer/src/services/ref_table_service.py` | Creates `ref_dfm_*` tables in Client Data DB |

---

## Reference Table Schema

**Table**: `ref_dfm_business_units`

| Column | Type | Source |
|--------|------|--------|
| `_ref_id` | UUID (PK) | Auto-generated |
| `bu_name` | TEXT | `BU.BU_NAME` |
| `bu_short_name` | TEXT | `BU.SHORT_NAME` |
| `bu_type` | TEXT | `BU_TYPE.CLASSIFICATION_CODE` |
| `manager_name` | TEXT | `BU.MANAGER_NAME` |
| `status` | TEXT | `BU.STATUS` |
| `_extracted_at` | TIMESTAMP | Auto-generated |
| `_oracle_environment` | TEXT | Connection environment |
| `_is_active` | BOOLEAN | Default true |

**Registration** in `reference_table_definitions`:
- `reference_type`: `'dfminer_query'`
- `source_connection_id`: DFMiner Oracle Fusion connection UUID
- `project_id`: Assigned project UUID

---

## Mapping BU to Supplier Load Table

### Target Field

The supplier site load table (`load_fin_supplier_rest_create_v1`) requires:

| Field | Required | Description |
|-------|----------|-------------|
| `ProcurementBU` | **YES** | Procurement Business Unit name (string, e.g., "EP") |
| `BuyingPartyName` | No | Auto-generated at site assignment level |

### Source Data Flow

```
Source Data (CSV/Excel)
    │
    ├─ BU column (e.g., "EP", "US1 Business Unit")
    │
    ▼
Mapping Execution
    │
    ├─ Direct mapping: source.BU → load.ProcurementBU
    │   OR
    ├─ Lookup mapping: source.BU_CODE → ref_dfm_business_units.bu_short_name
    │   → returns bu_name → load.ProcurementBU
    │
    ▼
Load Table (ProcurementBU populated)
    │
    ▼
Oracle Fusion REST API (supplier site creation)
```

### Mapping Options

| Option | When to Use | Implementation |
|--------|-------------|----------------|
| **Direct mapping** | Source data already has exact BU name | `source.BU` → `load.ProcurementBU` |
| **Lookup mapping** | Source has BU code/abbreviation, need full name | Reference table lookup against `ref_dfm_business_units` |
| **Thesaurus mapping** | Source uses legacy names (e.g., Operating Unit) | Thesaurus rule `OPERATING_UNIT → PROCUREMENT_BU` (already exists) |

### Existing Support

- **RefFusionBusinessUnit model** (`src/models/ref_fusion_objects.py`, lines 144-174): Platform DB model for BU reference data
- **Thesaurus mapping rule**: `OPERATING_UNIT → PROCUREMENT_BU` exists for EBS-to-Fusion name translation
- **Reference Table Manager** (`frontend/src/pages/ReferenceTablesPage.tsx`): Displays all reference tables including `ref_dfm_*` tables

---

## Integration with Load Orchestration Phases

This capability supports **Phase 2** (Load Record Selection) and **Phase 4** (Response Capture) of the Load Orchestration plan:

1. **Before mapping**: User extracts BU list from Fusion via DFMiner → saves as `ref_dfm_business_units`
2. **During mapping**: BU reference table available for lookup mappings in Mapping UI
3. **During load**: `ProcurementBU` field populated correctly → supplier site creation succeeds
4. **After load**: Response capture verifies BU assignment in Oracle response

---

## User Workflow (Step-by-Step)

1. Open **DFMiner** page
2. Select Oracle Fusion connection
3. Run BU extraction query (or use saved query from seed template)
4. Review results in query grid
5. Click **Save as Reference Table** → name: `business_units`
6. Table created as `ref_dfm_business_units` in Client Data DB
7. Switch to **Mapping** page
8. Create field mapping: `source.BU` → `load.ProcurementBU`
   - If lookup needed: configure reference table lookup against `ref_dfm_business_units`
9. Execute mapping → load table populated with correct BU values
10. Execute load → supplier sites created with correct Procurement BU
