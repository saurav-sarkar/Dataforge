# DFMiner — Fusion Reference Data BIP Extraction Templates

## Implementation & Tracking Plan

**Version:** 1.0
**Last Updated:** 2026-03-03
**Module:** DFMiner (BIP SQL Passthrough)
**Companion:** `docs/Global-vs-Fusion_ReferenceData.md` (Phase 3 — Fusion Enterprise Structure)

---

## 0. Context

### 0.1 How DFMiner Executes SQL Against Fusion

DFMiner uses the **DBMS_XMLGEN bind parameter** pattern to execute arbitrary SQL against Oracle Fusion Cloud via BI Publisher SOAP:

```
User SQL → ROWNUM wrap → DBMS_XMLGEN.GETXML(:p_sql) → BIP SOAP → XML response → Parse → Columns + Rows
```

- **BIP Report Path:** `/Custom/DFMiner/DFMiner_SQL.xdo` (configurable per connection)
- **SOAP Endpoint:** `{pod_url}/xmlpserver/services/ExternalReportWSSService`
- **Max Rows:** 100,000 default (configurable per connection)
- **Result Format:** JSONB `{columns: [...], rows: [[...]]}` stored in `DFMinerQueryHistory.result_data`

### 0.2 BIP Setup Status

| Cloud Service | BIP Passthrough | Status | Notes |
|---|---|---|---|
| **FSCM** (Financials, SCM, Procurement) | `/Custom/DFMiner/DFMiner_SQL.xdo` | **READY** | All queries in Categories 1-6, 8-9 can run today |
| **HCM** (Human Capital Management) | Requires separate BIP data model | **NOT SET UP** | Category 7 queries need HCM BIP passthrough |
| **CRM** (Customer Relationship Management) | Requires separate BIP data model | **NOT SET UP** | Future — not covered in this document |

### 0.3 Oracle Fusion SQL Conventions

| Convention | Rule | Example |
|---|---|---|
| Schema prefix | Always use `FUSION.` | `FUSION.GL_LEDGERS` |
| Date-tracked tables (`_F` suffix) | Add `SYSDATE BETWEEN effective_start AND effective_end` | `PER_JOBS_F_VL` |
| Translation tables (`_TL` suffix) | Add `LANGUAGE = USERENV('LANG')` or `'US'` | `INV_UNITS_OF_MEASURE_TL` |
| Use `_VL` views when available | Pre-joins `_B` + `_TL` with language context | `FND_LOOKUP_VALUES_VL` |
| Outer joins | Use Oracle `(+)` syntax (BIP-compatible) | `WHERE a.id = b.id(+)` |
| Enabled filters | Include `ENABLED_FLAG = 'Y'` | Always for clean ref data |
| No DML | DFMiner blocks INSERT/UPDATE/DELETE/DROP | Read-only passthrough |

### 0.4 DFMiner Saved Query Organization

All reference data queries should be saved in DFMiner with:
- **Folder:** `Reference Data`
- **Naming:** `REF_<CATEGORY>_<OBJECT>` (e.g., `REF_ENT_BUSINESS_UNITS`)
- **Shared:** `is_shared = true` (visible to all users)
- **Connection:** The project's FSCM BIP connection

---

## 1. Enterprise Structure — Ledgers

> **BIP Service:** FSCM | **Status:** READY
> **Target Table:** `ref_fusion_ledger` (Client Data DB)

### 1.1 All Ledgers (Primary, Secondary, ALC)

**Saved Query Name:** `REF_ENT_LEDGERS`

```sql
SELECT GL.LEDGER_ID,
       GL.NAME                    AS LEDGER_NAME,
       GL.SHORT_NAME              AS LEDGER_SHORT_NAME,
       GL.CURRENCY_CODE,
       GL.LEDGER_CATEGORY_CODE,
       GL.CHART_OF_ACCOUNTS_ID,
       GL.PERIOD_SET_NAME         AS CALENDAR_NAME,
       GL.ACCOUNTED_PERIOD_TYPE   AS PERIOD_TYPE,
       GL.DESCRIPTION,
       GL.COMPLETION_STATUS_CODE  AS STATUS,
       GL.ALLOW_INTERCOMPANY_POST_FLAG
  FROM FUSION.GL_LEDGERS GL
 ORDER BY GL.NAME
```

**Columns → Model Mapping:**

| BIP Column | `ref_fusion_ledger` Column | Notes |
|---|---|---|
| LEDGER_NAME | `ledger_name` | Natural key (with snapshot_id) |
| LEDGER_SHORT_NAME | `ledger_short_name` | |
| CURRENCY_CODE | `currency_code` | ISO 4217 |
| CALENDAR_NAME | `calendar_name` | |
| LEDGER_CATEGORY_CODE | Stored in `column_definitions` JSONB | PRIMARY / SECONDARY / ALC |

---

## 2. Enterprise Structure — Legal Entities

> **BIP Service:** FSCM | **Status:** READY
> **Target Table:** `ref_fusion_legal_entity` (Client Data DB)

### 2.1 Legal Entities with Registration

**Saved Query Name:** `REF_ENT_LEGAL_ENTITIES`

```sql
SELECT XLE.LEGAL_ENTITY_ID,
       XLE.NAME                   AS LEGAL_ENTITY_NAME,
       XLE.LEGAL_ENTITY_IDENTIFIER AS REG_IDENTIFIER,
       XLE.TRANSACTING_ENTITY_FLAG,
       XLE.EFFECTIVE_FROM,
       XLE.EFFECTIVE_TO,
       REG.REGISTRATION_NUMBER,
       (SELECT COUNTRY_CODE
          FROM FUSION.HZ_GEOGRAPHIES HG
         WHERE HG.GEOGRAPHY_ID = REG.LOCATION_ID
           AND ROWNUM = 1)        AS COUNTRY_CODE
  FROM FUSION.XLE_ENTITY_PROFILES XLE,
       FUSION.XLE_REGISTRATIONS REG
 WHERE XLE.LEGAL_ENTITY_ID = REG.SOURCE_ID(+)
   AND REG.SOURCE_TABLE(+) = 'XLE_ENTITY_PROFILES'
   AND REG.IDENTIFYING_FLAG(+) = 'Y'
 ORDER BY XLE.NAME
```

**Columns → Model Mapping:**

| BIP Column | `ref_fusion_legal_entity` Column |
|---|---|
| LEGAL_ENTITY_NAME | `legal_entity_name` (natural key) |
| REGISTRATION_NUMBER | `reg_number` |
| COUNTRY_CODE | `country_code` (ISO 3166-1 alpha-2) |

---

## 3. Enterprise Structure — Business Units

> **BIP Service:** FSCM | **Status:** READY
> **Target Table:** `ref_fusion_business_unit` (Client Data DB)

### 3.1 Business Units with Ledger & Legal Entity

**Saved Query Name:** `REF_ENT_BUSINESS_UNITS`

```sql
SELECT BU.BU_ID,
       BU.BU_NAME,
       BU.SHORT_CODE              AS BU_CODE,
       BU.DEFAULT_CURRENCY_CODE,
       BU.STATUS,
       BU.DATE_FROM               AS EFFECTIVE_FROM,
       BU.DATE_TO                 AS EFFECTIVE_TO,
       BU.PROFIT_CENTER_FLAG,
       XLE.NAME                   AS LEGAL_ENTITY_NAME,
       XLE.LEGAL_ENTITY_ID,
       GL.NAME                    AS LEDGER_NAME,
       GL.LEDGER_ID,
       GL.CURRENCY_CODE           AS LEDGER_CURRENCY
  FROM FUSION.FUN_ALL_BUSINESS_UNITS_V BU,
       FUSION.XLE_ENTITY_PROFILES XLE,
       FUSION.GL_LEDGERS GL
 WHERE BU.LEGAL_ENTITY_ID = XLE.LEGAL_ENTITY_ID(+)
   AND BU.PRIMARY_LEDGER_ID = GL.LEDGER_ID(+)
 ORDER BY BU.BU_NAME
```

### 3.2 BU ↔ Legal Entity Mapping (Effective-Dated)

**Saved Query Name:** `REF_ENT_BU_LE_MAP`

```sql
SELECT BU.BU_NAME,
       XLE.NAME                   AS LEGAL_ENTITY_NAME,
       BU.DATE_FROM               AS EFFECTIVE_START,
       BU.DATE_TO                 AS EFFECTIVE_END,
       BU.STATUS
  FROM FUSION.FUN_ALL_BUSINESS_UNITS_V BU,
       FUSION.XLE_ENTITY_PROFILES XLE
 WHERE BU.LEGAL_ENTITY_ID = XLE.LEGAL_ENTITY_ID
 ORDER BY BU.BU_NAME, BU.DATE_FROM
```

### 3.3 Ledger ↔ Legal Entity Mapping (via BSV)

**Saved Query Name:** `REF_ENT_LEDGER_LE_BSV`

```sql
SELECT V.LEDGER_ID,
       V.NAME                     AS LEDGER_NAME,
       V.LEGAL_ENTITY_ID,
       V.LEGAL_ENTITY_NAME,
       V.SEGMENT_VALUE            AS BALANCING_SEGMENT_VALUE,
       V.START_DATE,
       V.END_DATE,
       V.LEDGER_CATEGORY_CODE
  FROM FUSION.GL_LEDGER_LE_BSV_SPECIFIC_V V
 ORDER BY V.NAME, V.SEGMENT_VALUE
```

---

## 4. Enterprise Structure — Full Org Hierarchy

> **BIP Service:** FSCM | **Status:** READY
> **Purpose:** Single query showing BU → Inv Org → Legal Entity → Ledger relationships

### 4.1 Complete Enterprise Structure

**Saved Query Name:** `REF_ENT_ORG_HIERARCHY`

```sql
SELECT BU.BU_NAME,
       BU.BU_ID,
       BU.SHORT_CODE              AS BU_CODE,
       XLE.NAME                   AS LEGAL_ENTITY_NAME,
       GL.NAME                    AS LEDGER_NAME,
       GL.CURRENCY_CODE           AS LEDGER_CURRENCY,
       OP.ORGANIZATION_CODE       AS INV_ORG_CODE,
       HOU.NAME                   AS INV_ORG_NAME,
       (SELECT LOCATION_NAME
          FROM FUSION.HR_LOCATIONS_ALL
         WHERE LOCATION_ID = HOU.LOCATION_ID
           AND ROWNUM = 1)        AS ORG_LOCATION
  FROM FUSION.FUN_ALL_BUSINESS_UNITS_V BU,
       FUSION.XLE_ENTITY_PROFILES XLE,
       FUSION.GL_LEDGERS GL,
       FUSION.INV_ORG_PARAMETERS OP,
       FUSION.HR_ORGANIZATION_UNITS HOU,
       FUSION.HR_ORG_UNIT_CLASSIFICATIONS_X HOUC
 WHERE BU.LEGAL_ENTITY_ID = XLE.LEGAL_ENTITY_ID(+)
   AND BU.PRIMARY_LEDGER_ID = GL.LEDGER_ID(+)
   AND BU.BU_ID = OP.BUSINESS_UNIT_ID(+)
   AND OP.ORGANIZATION_ID = HOU.ORGANIZATION_ID(+)
   AND HOU.ORGANIZATION_ID = HOUC.ORGANIZATION_ID(+)
   AND HOUC.CLASSIFICATION_CODE(+) = 'INV'
 ORDER BY BU.BU_NAME, OP.ORGANIZATION_CODE
```

---

## 5. Lookups (FND Lookup Types & Values)

> **BIP Service:** FSCM | **Status:** READY
> **Target Table:** `ref_fusion_code_set` + `ref_fusion_code_value` (Client Data DB)

### 5.1 All Lookup Types (Header)

**Saved Query Name:** `REF_LOOKUP_TYPES`

```sql
SELECT LT.LOOKUP_TYPE,
       LT.MEANING                 AS TYPE_MEANING,
       LT.DESCRIPTION             AS TYPE_DESCRIPTION,
       LT.VIEW_APPLICATION_ID,
       LT.MODULE_ID
  FROM FUSION.FND_LOOKUP_TYPES_VL LT
 ORDER BY LT.LOOKUP_TYPE
```

**→ Maps to `ref_fusion_code_set`** with `code_set_kind = 'LOOKUP'`, `code_set_key = LOOKUP_TYPE`

### 5.2 Lookup Values for a Specific Type

**Saved Query Name:** `REF_LOOKUP_VALUES_BY_TYPE`
**Parameter:** Replace `'<LOOKUP_TYPE>'` with the desired type

```sql
SELECT LV.LOOKUP_TYPE,
       LV.LOOKUP_CODE             AS CODE,
       LV.MEANING,
       LV.DESCRIPTION,
       LV.ENABLED_FLAG,
       LV.START_DATE_ACTIVE,
       LV.END_DATE_ACTIVE,
       LV.TAG,
       LV.SET_ID
  FROM FUSION.FND_LOOKUP_VALUES_VL LV
 WHERE LV.LOOKUP_TYPE = '<LOOKUP_TYPE>'
   AND LV.ENABLED_FLAG = 'Y'
   AND (LV.END_DATE_ACTIVE IS NULL OR LV.END_DATE_ACTIVE >= SYSDATE)
 ORDER BY LV.LOOKUP_CODE
```

### 5.3 All Active Lookup Values (Bulk Extract)

**Saved Query Name:** `REF_LOOKUP_VALUES_ALL`

```sql
SELECT LV.LOOKUP_TYPE,
       LV.LOOKUP_CODE             AS CODE,
       LV.MEANING,
       LV.DESCRIPTION,
       LV.ENABLED_FLAG,
       LV.START_DATE_ACTIVE,
       LV.END_DATE_ACTIVE,
       LV.TAG
  FROM FUSION.FND_LOOKUP_VALUES_VL LV
 WHERE LV.ENABLED_FLAG = 'Y'
   AND (LV.END_DATE_ACTIVE IS NULL OR LV.END_DATE_ACTIVE >= SYSDATE)
 ORDER BY LV.LOOKUP_TYPE, LV.LOOKUP_CODE
```

### 5.4 Common Lookup Types for Data Conversion

These are the lookup types most frequently needed during ERP data migration:

| LOOKUP_TYPE | Module | Usage |
|---|---|---|
| `YES_NO` | Common | Boolean fields |
| `COUNTRY` | Common | Country codes |
| `CURRENCY` | GL | Currency codes |
| `COMMUNICATION_TYPE` | Common | Phone, Email, Fax |
| `PHONE_TYPE` | Common | Mobile, Work, Home |
| `ADDRESS_TYPE` | Common | Bill To, Ship To |
| `PARTY_SITE_USE_CODE` | HZ | Party site usage |
| `HZ_CPUI_CONTACT_POINT_TYPE` | TCA | Contact point types |
| `VENDOR_TYPE` | AP | Supplier classification |
| `EMPLOYEE_CATG` | AP | Employee categories |
| `MATCH_OPTION` | AP | PO matching |
| `PAY_GROUP` | AP | Payment groups |
| `INVOICE_TYPE_LOOKUP_CODE` | AP | Invoice types |
| `DISTRIBUTION_TYPE` | AP | Distribution types |
| `CUSTOMER_CLASS` | AR | Customer classification |
| `CUSTOMER_CATEGORY` | AR | Customer categories |
| `COLLECTOR` | AR | Collector assignments |
| `ASSET_CATEGORY_SEGMENT` | FA | Asset categories |
| `ASSET_TYPE` | FA | Asset type codes |
| `OWNERSHIP` | FA | Owned / Leased |
| `JOURNAL_SOURCE` | GL | Journal sources |
| `JOURNAL_CATEGORY` | GL | Journal categories |
| `USER_CONVERSION_TYPE` | GL | Currency conversion types |
| `GL_ASF_INTERCOMPANY_TYPES` | GL | Intercompany types |
| `ITEM_TYPE` | INV | Item type codes |
| `PLANNING_MAKE_BUY` | INV | Make / Buy |
| `MTL_PLANNING_METHOD` | INV | Planning method |
| `FREIGHT_TERMS` | PO | Freight terms |
| `FOB_POINT` | PO | FOB point codes |
| `UNIT_OF_MEASURE` | INV | UOM (see Category 8) |
| `PROJECT_TYPE` | PPM | Project type codes |

---

## 6. Value Sets (Flexfield Value Sets)

> **BIP Service:** FSCM | **Status:** READY
> **Target Table:** `ref_fusion_code_set` + `ref_fusion_code_value` (Client Data DB)

### 6.1 All Value Set Definitions

**Saved Query Name:** `REF_VS_DEFINITIONS`

```sql
SELECT VSS.VALUE_SET_ID,
       VSS.VALUE_SET_CODE,
       VSS.DESCRIPTION,
       VSS.MODULE_ID,
       VSS.VALIDATION_TYPE
  FROM FUSION.FND_VS_VALUE_SETS VSS
 ORDER BY VSS.VALUE_SET_CODE
```

**→ Maps to `ref_fusion_code_set`** with `code_set_kind = 'VALUE_SET'`, `code_set_key = VALUE_SET_CODE`

### 6.2 Value Set Values for a Specific Set

**Saved Query Name:** `REF_VS_VALUES_BY_SET`

```sql
SELECT VSS.VALUE_SET_CODE,
       V.VALUE,
       V.DESCRIPTION,
       V.ENABLED_FLAG,
       V.START_DATE_ACTIVE,
       V.END_DATE_ACTIVE,
       V.SUMMARY_FLAG,
       V.INDEPENDENT_VALUE
  FROM FUSION.FND_VS_VALUES_VL V,
       FUSION.FND_VS_VALUE_SETS VSS
 WHERE V.VALUE_SET_ID = VSS.VALUE_SET_ID
   AND VSS.VALUE_SET_CODE = '<VALUE_SET_CODE>'
   AND V.ENABLED_FLAG = 'Y'
 ORDER BY V.VALUE
```

### 6.3 All Active Value Set Values (Bulk)

**Saved Query Name:** `REF_VS_VALUES_ALL`

```sql
SELECT VSS.VALUE_SET_CODE,
       V.VALUE,
       V.DESCRIPTION,
       V.ENABLED_FLAG,
       V.START_DATE_ACTIVE,
       V.END_DATE_ACTIVE,
       V.SUMMARY_FLAG
  FROM FUSION.FND_VS_VALUES_VL V,
       FUSION.FND_VS_VALUE_SETS VSS
 WHERE V.VALUE_SET_ID = VSS.VALUE_SET_ID
   AND V.ENABLED_FLAG = 'Y'
 ORDER BY VSS.VALUE_SET_CODE, V.VALUE
```

---

## 7. Chart of Accounts

> **BIP Service:** FSCM | **Status:** READY
> **Target Tables:** `ref_fusion_coa`, `ref_fusion_coa_segment`, `ref_fusion_segment_value` (Client Data DB)

### 7.1 COA Structure & Segments

**Saved Query Name:** `REF_COA_STRUCTURE`

```sql
SELECT C.ID_FLEX_STRUCTURE_NAME   AS COA_NAME,
       C.ID_FLEX_NUM              AS CHART_OF_ACCOUNTS_ID,
       B.APPLICATION_COLUMN_NAME  AS SEGMENT_COLUMN,
       A.SEGMENT_NUM              AS SEGMENT_NUMBER,
       B.FORM_LEFT_PROMPT         AS SEGMENT_LABEL,
       A.SEGMENT_NAME             AS VALUE_SET_NAME,
       A.REQUIRED_FLAG,
       A.DISPLAY_FLAG,
       A.DISPLAY_SIZE
  FROM FUSION.FND_ID_FLEX_SEGMENTS A,
       FUSION.FND_ID_FLEX_SEGMENTS_TL B,
       FUSION.FND_ID_FLEX_STRUCTURES_VL C
 WHERE B.LANGUAGE = 'US'
   AND C.ID_FLEX_NUM = B.ID_FLEX_NUM
   AND C.ENABLED_FLAG = 'Y'
   AND B.APPLICATION_ID = A.APPLICATION_ID
   AND B.ID_FLEX_NUM = A.ID_FLEX_NUM
   AND B.APPLICATION_COLUMN_NAME = A.APPLICATION_COLUMN_NAME
   AND A.APPLICATION_ID = 101
   AND A.ID_FLEX_CODE = 'GL#'
 ORDER BY C.ID_FLEX_STRUCTURE_NAME, A.SEGMENT_NUM
```

### 7.2 COA Segment Values (via KF Flexfield Tables)

**Saved Query Name:** `REF_COA_SEGMENT_VALUES`
**Parameter:** Replace `<CHART_OF_ACCOUNTS_ID>` with the `ID_FLEX_NUM` from 7.1

```sql
SELECT SEGS.NAME                  AS SEGMENT_NAME,
       SEGS.SEGMENT_CODE,
       SEGS.PROMPT                AS SEGMENT_LABEL,
       SEGS.SEQUENCE_NUMBER       AS SEGMENT_NUMBER,
       VSS.VALUE_SET_CODE,
       V.VALUE,
       V.DESCRIPTION,
       V.ENABLED_FLAG,
       V.START_DATE_ACTIVE,
       V.END_DATE_ACTIVE,
       V.SUMMARY_FLAG
  FROM FUSION.FND_KF_STR_INSTANCES_VL SI,
       FUSION.FND_KF_STRUCTURES_VL STR,
       FUSION.FND_KF_SEGMENTS_VL SEGS,
       FUSION.FND_KF_SEGMENT_INSTANCES SINST,
       FUSION.FND_VS_VALUE_SETS VSS,
       FUSION.FND_VS_VALUES_VL V
 WHERE SI.STRUCTURE_INSTANCE_NUMBER = <CHART_OF_ACCOUNTS_ID>
   AND STR.STRUCTURE_ID = SI.STRUCTURE_ID
   AND SEGS.STRUCTURE_ID = STR.STRUCTURE_ID
   AND SI.KEY_FLEXFIELD_CODE = 'GL#'
   AND VSS.VALUE_SET_ID = SINST.VALUE_SET_ID
   AND SINST.STRUCTURE_INSTANCE_ID = SI.STRUCTURE_INSTANCE_ID
   AND SINST.SEGMENT_CODE = SEGS.SEGMENT_CODE
   AND SEGS.ENABLED_FLAG = 'Y'
   AND V.VALUE_SET_ID = VSS.VALUE_SET_ID
   AND V.ENABLED_FLAG = 'Y'
 ORDER BY SEGS.SEQUENCE_NUMBER, V.VALUE
```

### 7.3 GL Code Combinations (Active Accounts)

**Saved Query Name:** `REF_COA_CODE_COMBINATIONS`

```sql
SELECT GCC.CODE_COMBINATION_ID,
       GCC.CONCATENATED_SEGMENTS,
       GCC.SEGMENT1, GCC.SEGMENT2, GCC.SEGMENT3,
       GCC.SEGMENT4, GCC.SEGMENT5, GCC.SEGMENT6,
       GCC.SEGMENT7, GCC.SEGMENT8, GCC.SEGMENT9,
       GCC.SEGMENT10,
       GCC.ACCOUNT_TYPE,
       GCC.ENABLED_FLAG,
       GCC.DESCRIPTION,
       GCC.DETAIL_POSTING_ALLOWED_FLAG,
       GCC.DETAIL_BUDGETING_ALLOWED_FLAG,
       GCC.FINANCIAL_CATEGORY,
       GCC.START_DATE_ACTIVE,
       GCC.END_DATE_ACTIVE,
       GL.NAME                    AS LEDGER_NAME
  FROM FUSION.GL_CODE_COMBINATIONS GCC,
       FUSION.GL_LEDGERS GL
 WHERE GCC.CHART_OF_ACCOUNTS_ID = GL.CHART_OF_ACCOUNTS_ID
   AND GCC.ENABLED_FLAG = 'Y'
   AND GCC.SUMMARY_FLAG = 'N'
   AND (GCC.END_DATE_ACTIVE IS NULL OR GCC.END_DATE_ACTIVE >= SYSDATE)
 ORDER BY GL.NAME, GCC.CONCATENATED_SEGMENTS
```

### 7.4 COA Hierarchy / Tree (Segment Value Parent-Child)

**Saved Query Name:** `REF_COA_HIERARCHY`

```sql
SELECT TV.TREE_STRUCTURE_CODE,
       TV.TREE_CODE,
       TV.TREE_NAME,
       TV.TREE_VERSION_NAME       AS VERSION_NAME,
       TV.STATUS,
       TVPK.PK1_START_VALUE       AS CHILD_VALUE,
       TVPK.PK1_END_VALUE         AS CHILD_END_VALUE,
       TVPK.DEPTH,
       (SELECT P.PK1_START_VALUE
          FROM FUSION.FND_TREE_NODE P
         WHERE P.TREE_NODE_ID = TVPK.PARENT_TREE_NODE_ID
           AND P.TREE_VERSION_ID = TV.TREE_VERSION_ID
           AND ROWNUM = 1)        AS PARENT_VALUE
  FROM FUSION.FND_TREE_VERSION TV,
       FUSION.FND_TREE_NODE TVPK
 WHERE TV.TREE_VERSION_ID = TVPK.TREE_VERSION_ID
   AND TV.TREE_STRUCTURE_CODE = 'GL_ACCT_HIERARCHY'
   AND TV.STATUS = 'ACTIVE'
 ORDER BY TV.TREE_CODE, TVPK.DEPTH, TVPK.PK1_START_VALUE
```

---

## 8. HCM Reference Data

> **BIP Service:** HCM | **Status:** NOT SET UP
> **Target Tables:** `ref_fusion_department`, `ref_fusion_job`, `ref_fusion_grade`, `ref_fusion_position` (Client Data DB)
> **Action Required:** Deploy BIP passthrough data model to HCM pod, or use HCM REST APIs as fallback

### 8.1 Departments

**Saved Query Name:** `REF_HCM_DEPARTMENTS`

```sql
SELECT HAOUF.ORGANIZATION_ID,
       HAOUF.NAME                 AS DEPARTMENT_NAME,
       HAOUF.EFFECTIVE_START_DATE,
       HAOUF.EFFECTIVE_END_DATE,
       HAOUF.STATUS
  FROM FUSION.HR_ALL_ORGANIZATION_UNITS_F_VL HAOUF,
       FUSION.HR_ORG_UNIT_CLASSIFICATIONS_X HOUC
 WHERE HAOUF.ORGANIZATION_ID = HOUC.ORGANIZATION_ID
   AND HOUC.CLASSIFICATION_CODE = 'DEPARTMENT'
   AND SYSDATE BETWEEN HAOUF.EFFECTIVE_START_DATE AND HAOUF.EFFECTIVE_END_DATE
 ORDER BY HAOUF.NAME
```

### 8.2 Jobs

**Saved Query Name:** `REF_HCM_JOBS`

```sql
SELECT JOB_ID,
       NAME                       AS JOB_NAME,
       JOB_CODE,
       JOB_FAMILY_ID,
       EFFECTIVE_START_DATE,
       EFFECTIVE_END_DATE,
       ACTIVE_STATUS
  FROM FUSION.PER_JOBS_F_VL
 WHERE SYSDATE BETWEEN EFFECTIVE_START_DATE AND EFFECTIVE_END_DATE
 ORDER BY NAME
```

### 8.3 Grades

**Saved Query Name:** `REF_HCM_GRADES`

```sql
SELECT GRADE_ID,
       NAME                       AS GRADE_NAME,
       GRADE_CODE,
       EFFECTIVE_START_DATE,
       EFFECTIVE_END_DATE,
       ACTIVE_STATUS
  FROM FUSION.PER_GRADES_F_VL
 WHERE SYSDATE BETWEEN EFFECTIVE_START_DATE AND EFFECTIVE_END_DATE
 ORDER BY NAME
```

### 8.4 Positions

**Saved Query Name:** `REF_HCM_POSITIONS`

```sql
SELECT POSITION_ID,
       NAME                       AS POSITION_NAME,
       POSITION_CODE,
       ORGANIZATION_ID,
       JOB_ID,
       LOCATION_ID,
       EFFECTIVE_START_DATE,
       EFFECTIVE_END_DATE,
       ACTIVE_STATUS
  FROM FUSION.HR_ALL_POSITIONS_F_VL
 WHERE SYSDATE BETWEEN EFFECTIVE_START_DATE AND EFFECTIVE_END_DATE
 ORDER BY NAME
```

### 8.5 Locations

**Saved Query Name:** `REF_HCM_LOCATIONS`

```sql
SELECT LOCATION_ID,
       LOCATION_NAME,
       LOCATION_CODE,
       ADDRESS_LINE_1,
       ADDRESS_LINE_2,
       ADDRESS_LINE_3,
       TOWN_OR_CITY,
       REGION_1                   AS STATE_PROVINCE,
       REGION_2                   AS COUNTY,
       POSTAL_CODE,
       COUNTRY,
       EFFECTIVE_START_DATE,
       EFFECTIVE_END_DATE
  FROM FUSION.HR_LOCATIONS_ALL_F_VL
 WHERE SYSDATE BETWEEN EFFECTIVE_START_DATE AND EFFECTIVE_END_DATE
 ORDER BY LOCATION_NAME
```

---

## 9. Financial — Payment Terms

> **BIP Service:** FSCM | **Status:** READY
> **Target Table:** `ref_fusion_payment_term` (Client Data DB)

### 9.1 Payment Terms with Detail Lines

**Saved Query Name:** `REF_FIN_PAYMENT_TERMS`

```sql
SELECT T.TERM_ID,
       T.NAME                     AS TERM_NAME,
       T.DESCRIPTION,
       T.ENABLED_FLAG,
       T.START_DATE_ACTIVE,
       T.END_DATE_ACTIVE,
       T.DUE_CUTOFF_DAY,
       T.RANK,
       TL.SEQUENCE_NUM            AS LINE_NUM,
       TL.DUE_PERCENT,
       TL.DUE_DAYS,
       TL.DUE_DAY_OF_MONTH,
       TL.DISCOUNT_PERCENT,
       TL.DISCOUNT_DAYS
  FROM FUSION.AP_TERMS_VL T,
       FUSION.AP_TERMS_LINES TL
 WHERE T.TERM_ID = TL.TERM_ID
   AND T.ENABLED_FLAG = 'Y'
 ORDER BY T.NAME, TL.SEQUENCE_NUM
```

---

## 10. Financial — Tax Configuration

> **BIP Service:** FSCM | **Status:** READY
> **Target Table:** `ref_fusion_tax_code` (Client Data DB)

### 10.1 Tax Regimes

**Saved Query Name:** `REF_FIN_TAX_REGIMES`

```sql
SELECT RG.TAX_REGIME_CODE,
       RG.TAX_REGIME_NAME,
       RG.EFFECTIVE_FROM,
       RG.EFFECTIVE_TO,
       RG.COUNTRY_CODE,
       RG.GEOGRAPHY_TYPE,
       RG.HAS_SUB_REGIME_FLAG,
       RG.REGIME_TYPE_FLAG
  FROM FUSION.ZX_REGIMES_B RG
 WHERE (RG.EFFECTIVE_TO IS NULL OR RG.EFFECTIVE_TO >= SYSDATE)
 ORDER BY RG.TAX_REGIME_CODE
```

### 10.2 Tax Rates with Regime Hierarchy

**Saved Query Name:** `REF_FIN_TAX_RATES`

```sql
SELECT RG.TAX_REGIME_CODE,
       RG.TAX_REGIME_NAME,
       TX.TAX,
       TX.TAX_FULL_NAME,
       TX.TAX_TYPE_CODE,
       R.TAX_RATE_CODE,
       R.TAX_RATE_NAME,
       R.PERCENTAGE_RATE,
       R.RATE_TYPE_CODE,
       R.ACTIVE_FLAG,
       R.EFFECTIVE_FROM,
       R.EFFECTIVE_TO,
       R.DEFAULT_RATE_FLAG,
       R.TAX_STATUS_CODE,
       R.TAX_JURISDICTION_CODE,
       R.CONTENT_OWNER_ID
  FROM FUSION.ZX_RATES_B R,
       FUSION.ZX_REGIMES_B RG,
       FUSION.ZX_TAXES_B TX
 WHERE R.TAX_REGIME_CODE = RG.TAX_REGIME_CODE
   AND R.TAX = TX.TAX
   AND R.TAX_REGIME_CODE = TX.TAX_REGIME_CODE
   AND R.ACTIVE_FLAG = 'Y'
   AND (R.EFFECTIVE_TO IS NULL OR R.EFFECTIVE_TO >= SYSDATE)
 ORDER BY RG.TAX_REGIME_CODE, TX.TAX, R.TAX_RATE_CODE
```

---

## 11. Financial — Banks & Branches

> **BIP Service:** FSCM | **Status:** READY
> **Target Tables:** `ref_fusion_bank`, `ref_fusion_bank_branch` (Client Data DB)

### 11.1 Internal Bank Accounts (Organization's Own)

**Saved Query Name:** `REF_FIN_INTERNAL_BANK_ACCOUNTS`

```sql
SELECT CBA.BANK_ACCOUNT_ID,
       CBA.BANK_ACCOUNT_NAME,
       CBA.BANK_ACCOUNT_NUM,
       CBA.IBAN_NUMBER,
       CBA.CURRENCY_CODE,
       CBA.BANK_ACCOUNT_TYPE,
       CBV.BANK_NAME,
       CBV.BANK_NUMBER,
       CBV.COUNTRY                AS BANK_COUNTRY,
       CBBV.BANK_BRANCH_NAME,
       CBBV.BRANCH_NUMBER,
       CBBV.EFT_SWIFT_CODE        AS BIC_SWIFT,
       CBA.AP_USE_ALLOWED_FLAG,
       CBA.AR_USE_ALLOWED_FLAG,
       CBA.START_DATE,
       CBA.END_DATE,
       (SELECT NAME
          FROM FUSION.XLE_ENTITY_PROFILES
         WHERE LEGAL_ENTITY_ID = CBA.ACCOUNT_OWNER_ORG_ID
           AND ROWNUM = 1)        AS LEGAL_ENTITY_NAME
  FROM FUSION.CE_BANK_ACCOUNTS CBA,
       FUSION.CE_BANKS_V CBV,
       FUSION.CE_BANK_BRANCHES_V CBBV
 WHERE CBA.BANK_ID = CBV.BANK_PARTY_ID(+)
   AND CBA.BANK_BRANCH_ID = CBBV.BRANCH_PARTY_ID(+)
   AND CBA.ACCOUNT_CLASSIFICATION = 'INTERNAL'
   AND (CBA.END_DATE IS NULL OR CBA.END_DATE >= SYSDATE)
 ORDER BY CBA.BANK_ACCOUNT_NAME
```

### 11.2 External Bank Accounts (Supplier/Customer)

**Saved Query Name:** `REF_FIN_EXTERNAL_BANK_ACCOUNTS`

```sql
SELECT IEBA.EXT_BANK_ACCOUNT_ID,
       IEBA.BANK_ACCOUNT_NAME,
       IEBA.BANK_ACCOUNT_NUM,
       IEBA.IBAN,
       IEBA.CURRENCY_CODE,
       IEBA.COUNTRY_CODE,
       IEBA.BANK_NAME,
       IEBA.BANK_BRANCH_NAME,
       IEBA.BRANCH_NUMBER,
       IEBA.EFT_SWIFT_CODE        AS BIC_SWIFT,
       IEBA.FOREIGN_PAYMENT_USE_FLAG,
       IEBA.START_DATE,
       IEBA.END_DATE
  FROM FUSION.IBY_EXT_BANK_ACCOUNTS IEBA
 WHERE (IEBA.END_DATE IS NULL OR IEBA.END_DATE >= SYSDATE)
 ORDER BY IEBA.BANK_NAME, IEBA.BANK_BRANCH_NAME
```

---

## 12. Inventory — Organizations & UOM

> **BIP Service:** FSCM | **Status:** READY
> **Target Tables:** `ref_fusion_item_org`, `ref_fusion_uom` (Client Data DB)

### 12.1 Inventory Organizations

**Saved Query Name:** `REF_INV_ORGANIZATIONS`

```sql
SELECT OP.ORGANIZATION_ID,
       OP.ORGANIZATION_CODE,
       HOU.NAME                   AS ORGANIZATION_NAME,
       OP.BUSINESS_UNIT_ID,
       BU.BU_NAME                 AS BUSINESS_UNIT_NAME,
       OP.LEGAL_ENTITY_ID,
       OP.MASTER_ORGANIZATION_ID,
       OP.PROCESS_ENABLED_FLAG
  FROM FUSION.INV_ORG_PARAMETERS OP,
       FUSION.HR_ORGANIZATION_UNITS HOU,
       FUSION.FUN_ALL_BUSINESS_UNITS_V BU
 WHERE OP.ORGANIZATION_ID = HOU.ORGANIZATION_ID
   AND OP.BUSINESS_UNIT_ID = BU.BU_ID(+)
 ORDER BY OP.ORGANIZATION_CODE
```

### 12.2 Units of Measure

**Saved Query Name:** `REF_INV_UOM`

```sql
SELECT UOMB.UOM_CODE,
       UOMT.UNIT_OF_MEASURE       AS UOM_NAME,
       UOMT.DESCRIPTION,
       UOMB.UOM_CLASS,
       UOMB.BASE_UOM_FLAG,
       UOMB.DISABLE_DATE
  FROM FUSION.INV_UNITS_OF_MEASURE_B UOMB,
       FUSION.INV_UNITS_OF_MEASURE_TL UOMT
 WHERE UOMB.UNIT_OF_MEASURE_ID = UOMT.UNIT_OF_MEASURE_ID
   AND UOMT.LANGUAGE = USERENV('LANG')
   AND UOMB.DISABLE_DATE IS NULL
 ORDER BY UOMB.UOM_CLASS, UOMB.UOM_CODE
```

### 12.3 UOM Conversions (Standard)

**Saved Query Name:** `REF_INV_UOM_CONVERSIONS`

```sql
SELECT UC.FROM_UOM_CODE,
       UC.TO_UOM_CODE,
       UC.FROM_UOM_CLASS,
       UC.TO_UOM_CLASS,
       UC.CONVERSION_RATE,
       UC.DISABLE_DATE
  FROM FUSION.INV_UOM_CONVERSIONS UC
 WHERE UC.DISABLE_DATE IS NULL
 ORDER BY UC.FROM_UOM_CODE, UC.TO_UOM_CODE
```

---

## 13. Inventory — Category Sets & Categories

> **BIP Service:** FSCM | **Status:** READY
> **Target Tables:** `ref_fusion_category_set`, `ref_fusion_category` (Client Data DB)

### 13.1 Category Sets

**Saved Query Name:** `REF_INV_CATEGORY_SETS`

```sql
SELECT CSB.CATEGORY_SET_ID,
       CST.CATEGORY_SET_NAME,
       CST.DESCRIPTION,
       CSB.DEFAULT_CATEGORY_ID,
       CSB.CONTROL_LEVEL
  FROM FUSION.EGP_CATEGORY_SETS_B CSB,
       FUSION.EGP_CATEGORY_SETS_TL CST
 WHERE CSB.CATEGORY_SET_ID = CST.CATEGORY_SET_ID
   AND CST.LANGUAGE = USERENV('LANG')
 ORDER BY CST.CATEGORY_SET_NAME
```

### 13.2 Categories within Sets

**Saved Query Name:** `REF_INV_CATEGORIES`

```sql
SELECT CST.CATEGORY_SET_NAME,
       CT.CATEGORY_ID,
       CT.CATEGORY_NAME,
       CT.DESCRIPTION              AS CATEGORY_DESCRIPTION,
       CB.ENABLED_FLAG,
       CB.START_DATE_ACTIVE,
       CB.END_DATE_ACTIVE,
       CB.SEGMENT1, CB.SEGMENT2
  FROM FUSION.EGP_CATEGORY_SETS_B CSB,
       FUSION.EGP_CATEGORY_SETS_TL CST,
       FUSION.EGP_CATEGORIES_B CB,
       FUSION.EGP_CATEGORIES_TL CT,
       FUSION.EGP_CATEGORY_SET_VALID_CATS VC
 WHERE CSB.CATEGORY_SET_ID = CST.CATEGORY_SET_ID
   AND CST.LANGUAGE = USERENV('LANG')
   AND VC.CATEGORY_SET_ID = CSB.CATEGORY_SET_ID
   AND VC.CATEGORY_ID = CB.CATEGORY_ID
   AND CB.CATEGORY_ID = CT.CATEGORY_ID
   AND CT.LANGUAGE = USERENV('LANG')
   AND CB.ENABLED_FLAG = 'Y'
 ORDER BY CST.CATEGORY_SET_NAME, CT.CATEGORY_NAME
```

---

## 14. Geography & Locations (FSCM)

> **BIP Service:** FSCM | **Status:** READY
> **Target Table:** `ref_fusion_location` (Client Data DB)

### 14.1 Locations (FSCM Scope)

**Saved Query Name:** `REF_GEO_LOCATIONS`

```sql
SELECT LOC.LOCATION_ID,
       LOC.LOCATION_CODE,
       LOC.LOCATION_NAME,
       LOC.ADDRESS_LINE_1,
       LOC.ADDRESS_LINE_2,
       LOC.ADDRESS_LINE_3,
       LOC.TOWN_OR_CITY            AS CITY,
       LOC.REGION_1                AS STATE_PROVINCE,
       LOC.POSTAL_CODE,
       LOC.COUNTRY,
       LOC.EFFECTIVE_START_DATE,
       LOC.EFFECTIVE_END_DATE
  FROM FUSION.HR_LOCATIONS_ALL_F_VL LOC
 WHERE SYSDATE BETWEEN LOC.EFFECTIVE_START_DATE AND LOC.EFFECTIVE_END_DATE
 ORDER BY LOC.LOCATION_NAME
```

---

## 15. Hierarchies / Trees (Generic)

> **BIP Service:** FSCM | **Status:** READY
> **Target Tables:** `ref_fusion_hierarchy`, `ref_fusion_hierarchy_node`, `ref_fusion_hierarchy_edge` (Client Data DB)

### 15.1 All Tree Definitions

**Saved Query Name:** `REF_TREE_DEFINITIONS`

```sql
SELECT TS.TREE_STRUCTURE_CODE,
       TS.TREE_STRUCTURE_NAME,
       TV.TREE_CODE,
       TV.TREE_NAME,
       TV.TREE_VERSION_NAME        AS VERSION_NAME,
       TV.STATUS,
       TV.EFFECTIVE_START_DATE,
       TV.EFFECTIVE_END_DATE,
       TV.TREE_VERSION_ID
  FROM FUSION.FND_TREE_STRUCTURE TS,
       FUSION.FND_TREE_VERSION TV
 WHERE TS.TREE_STRUCTURE_CODE = TV.TREE_STRUCTURE_CODE
   AND TV.STATUS = 'ACTIVE'
 ORDER BY TS.TREE_STRUCTURE_CODE, TV.TREE_CODE
```

### 15.2 Tree Nodes (Parent-Child)

**Saved Query Name:** `REF_TREE_NODES`
**Parameter:** Replace `<TREE_VERSION_ID>` from 15.1

```sql
SELECT TN.TREE_NODE_ID,
       TN.PK1_START_VALUE          AS NODE_VALUE,
       TN.PK1_END_VALUE            AS NODE_END_VALUE,
       TN.DEPTH,
       TN.PARENT_TREE_NODE_ID,
       (SELECT P.PK1_START_VALUE
          FROM FUSION.FND_TREE_NODE P
         WHERE P.TREE_NODE_ID = TN.PARENT_TREE_NODE_ID
           AND P.TREE_VERSION_ID = TN.TREE_VERSION_ID
           AND ROWNUM = 1)         AS PARENT_VALUE,
       TN.DISPLAY_ORDER
  FROM FUSION.FND_TREE_NODE TN
 WHERE TN.TREE_VERSION_ID = <TREE_VERSION_ID>
 ORDER BY TN.DEPTH, TN.PK1_START_VALUE
```

### 15.3 Common Tree Structure Codes

| TREE_STRUCTURE_CODE | Usage | Category |
|---|---|---|
| `GL_ACCT_HIERARCHY` | GL Account hierarchies | COA |
| `FND_FLEX_VALUES` | Flexfield value hierarchies | COA |
| `PER_DEPT_TREE` | Department hierarchies | HCM |
| `PER_ORG_TREE` | Organization hierarchies | HCM |
| `PER_POSITION_TREE` | Position hierarchies | HCM |
| `EGP_CATEGORY_HIERARCHY` | Item category hierarchies | SCM |
| `HZ_GEO_HIERARCHY` | Geography hierarchies | TCA |
| `GL_INTERCO_HIERARCHY` | Intercompany hierarchies | GL |

---

## Implementation Tracking

### Saved Query Deployment Checklist

| # | Saved Query Name | Category | BIP Service | Status | Priority |
|---|---|---|---|---|---|
| 1 | `REF_ENT_LEDGERS` | Enterprise Structure | FSCM | `[ ]` | HIGH |
| 2 | `REF_ENT_LEGAL_ENTITIES` | Enterprise Structure | FSCM | `[ ]` | HIGH |
| 3 | `REF_ENT_BUSINESS_UNITS` | Enterprise Structure | FSCM | `[ ]` | HIGH |
| 4 | `REF_ENT_BU_LE_MAP` | Enterprise Structure | FSCM | `[ ]` | HIGH |
| 5 | `REF_ENT_LEDGER_LE_BSV` | Enterprise Structure | FSCM | `[ ]` | HIGH |
| 6 | `REF_ENT_ORG_HIERARCHY` | Enterprise Structure | FSCM | `[ ]` | HIGH |
| 7 | `REF_LOOKUP_TYPES` | Lookups | FSCM | `[ ]` | HIGH |
| 8 | `REF_LOOKUP_VALUES_BY_TYPE` | Lookups | FSCM | `[ ]` | HIGH |
| 9 | `REF_LOOKUP_VALUES_ALL` | Lookups | FSCM | `[ ]` | MEDIUM |
| 10 | `REF_VS_DEFINITIONS` | Value Sets | FSCM | `[ ]` | HIGH |
| 11 | `REF_VS_VALUES_BY_SET` | Value Sets | FSCM | `[ ]` | HIGH |
| 12 | `REF_VS_VALUES_ALL` | Value Sets | FSCM | `[ ]` | MEDIUM |
| 13 | `REF_COA_STRUCTURE` | Chart of Accounts | FSCM | `[ ]` | HIGH |
| 14 | `REF_COA_SEGMENT_VALUES` | Chart of Accounts | FSCM | `[ ]` | HIGH |
| 15 | `REF_COA_CODE_COMBINATIONS` | Chart of Accounts | FSCM | `[ ]` | MEDIUM |
| 16 | `REF_COA_HIERARCHY` | Chart of Accounts | FSCM | `[ ]` | MEDIUM |
| 17 | `REF_HCM_DEPARTMENTS` | HCM | HCM | `[ ] BLOCKED` | HIGH |
| 18 | `REF_HCM_JOBS` | HCM | HCM | `[ ] BLOCKED` | HIGH |
| 19 | `REF_HCM_GRADES` | HCM | HCM | `[ ] BLOCKED` | MEDIUM |
| 20 | `REF_HCM_POSITIONS` | HCM | HCM | `[ ] BLOCKED` | MEDIUM |
| 21 | `REF_HCM_LOCATIONS` | HCM | HCM | `[ ] BLOCKED` | MEDIUM |
| 22 | `REF_FIN_PAYMENT_TERMS` | Financial | FSCM | `[ ]` | HIGH |
| 23 | `REF_FIN_TAX_REGIMES` | Financial | FSCM | `[ ]` | HIGH |
| 24 | `REF_FIN_TAX_RATES` | Financial | FSCM | `[ ]` | HIGH |
| 25 | `REF_FIN_INTERNAL_BANK_ACCOUNTS` | Financial | FSCM | `[ ]` | HIGH |
| 26 | `REF_FIN_EXTERNAL_BANK_ACCOUNTS` | Financial | FSCM | `[ ]` | MEDIUM |
| 27 | `REF_INV_ORGANIZATIONS` | Inventory | FSCM | `[ ]` | HIGH |
| 28 | `REF_INV_UOM` | Inventory | FSCM | `[ ]` | HIGH |
| 29 | `REF_INV_UOM_CONVERSIONS` | Inventory | FSCM | `[ ]` | MEDIUM |
| 30 | `REF_INV_CATEGORY_SETS` | Inventory | FSCM | `[ ]` | MEDIUM |
| 31 | `REF_INV_CATEGORIES` | Inventory | FSCM | `[ ]` | MEDIUM |
| 32 | `REF_GEO_LOCATIONS` | Geography | FSCM | `[ ]` | MEDIUM |
| 33 | `REF_TREE_DEFINITIONS` | Hierarchies | FSCM | `[ ]` | MEDIUM |
| 34 | `REF_TREE_NODES` | Hierarchies | FSCM | `[ ]` | MEDIUM |

### BIP Setup Tasks

| # | Task | Status |
|---|---|---|
| B.1 | FSCM BIP passthrough deployed (`DFMiner_SQL.xdo`) | **DONE** |
| B.2 | Deploy HCM BIP passthrough data model | `[ ] NOT STARTED` |
| B.3 | Deploy CRM BIP passthrough data model (future) | `[ ] NOT STARTED` |

### DFMiner Automation Tasks

| # | Task | Status | Notes |
|---|---|---|---|
| A.1 | Save all 34 queries as `DFMinerSavedQuery` records | `[ ]` | `folder = 'Reference Data'`, `is_shared = true` |
| A.2 | Build "Extract All Reference Data" workflow | `[ ]` | Runs all queries sequentially, creates snapshot |
| A.3 | Map BIP results → `ref_fusion_*` staging → upsert | `[ ]` | Normalization + natural key dedup |
| A.4 | Snapshot diff API for environment comparison | `[ ]` | DEV vs UAT vs PROD |

### Data Flow Summary

```
                    ┌─────────────────────────────────────────────────┐
                    │           Oracle Fusion Cloud                    │
                    │  ┌───────────┐ ┌───────────┐ ┌───────────┐     │
                    │  │   FSCM    │ │    HCM    │ │    CRM    │     │
                    │  │  (READY)  │ │(NOT READY)│ │(NOT READY)│     │
                    │  └─────┬─────┘ └─────┬─────┘ └─────┬─────┘     │
                    └────────┼─────────────┼─────────────┼────────────┘
                             │             │             │
                    BIP SOAP │    BIP SOAP │    BIP SOAP │
                    (deployed)│  (pending) │   (future) │
                             ▼             ▼             ▼
                    ┌─────────────────────────────────────────────────┐
                    │              DFMiner (port 8001)                 │
                    │                                                  │
                    │  Saved Queries (REF_ENT_*, REF_LOOKUP_*, ...)   │
                    │         │                                        │
                    │         ▼                                        │
                    │  BIP Adapter → XML Parser → Columns + Rows      │
                    │         │                                        │
                    │         ▼                                        │
                    │  RefTableService / FileImportService             │
                    └─────────┬───────────────────────────────────────┘
                              │
                 ┌────────────┼────────────┐
                 ▼                         ▼
    ┌────────────────────┐    ┌────────────────────┐
    │   Platform DB      │    │  Client Data DB     │
    │                    │    │                      │
    │  ref_global_*      │    │  ref_fusion_*        │
    │  (ISO standards,   │    │  (BU, LE, Ledger,    │
    │   UOM, Tax IDs,    │    │   COA, Lookups,      │
    │   Phone formats)   │    │   HCM, Financial)    │
    │                    │    │                      │
    │  Global — all      │    │  Per-project,        │
    │  projects          │    │  per-snapshot         │
    └────────────────────┘    └────────────────────┘
```
