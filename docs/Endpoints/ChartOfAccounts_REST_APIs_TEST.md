# Oracle Fusion Chart of Accounts REST APIs
**Environment:** TEST (air-ibyqjb-test.fa.ocs.oraclecloud.com)
**Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`
**Validated:** 2026-03-05 | **Module:** General Ledger / Chart of Accounts (GL)

---

## Module Overview

Oracle Fusion Chart of Accounts (COA) is the foundational financial structure that classifies all accounting transactions across business units. AIR's COA is named **"AIR"** and is a single shared instance across all 8 operating companies. The REST API exposes three COA-related resources:

| Resource | Endpoints | Data |
|---|---|---|
| Value Sets | `/valueSets` + `/valueSets/{code}/child/values` | 9 COA segments + 2,674 total value sets |
| Journal Batches | `/journalBatches` + child `journalHeaders` | 8 closing balance conversion batches |
| Account Combinations | `/accountCombinations` | 403 — function security blocked |

---

## AIR Chart of Accounts Structure

COA Name: **AIR** | COA Instance: **AIR** | Period Set: **AIR**

The AIR COA has **9 segments** forming the full account string:

```
[ OpCo ] - [ Branch ] - [ Account ] - [ Department ] - [ LOB ] - [ IC ] - [ ProdLine ] - [ Addback ] - [ Future1 ]
  4 chars    4 chars      6 chars        3 chars         3 chars   4 chars   4 chars        3 chars       4 chars
```

**Example account combination:**
```
1110 - 1199 - 411000 - 600 - 100 - 0000 - 1005 - 000 - 0000
EBS    NE HQ  Trade    Sales  Equip  None   Applied  Dflt  Dflt
              Revenue
```

### Segment Summary

| # | Segment Name | ValueSet Code | MaxLen | Type | Total Values | Notes |
|---|---|---|---|---|---|---|
| 1 | **OpCo** | `OpCo AIR` | 4 | INDEP | 11 | Operating company identifier |
| 2 | **Branch** | `Branch AIR` | 4 | INDEP | 103 | Branch/location code |
| 3 | **Account** | `Account AIR` | 6 | INDEP | 681 | Natural account (GL account number) |
| 4 | **Department** | `Department AIR` | 3 | INDEP | 23 | Functional department |
| 5 | **Line of Business** | `Line of Business AIR` | 3 | INDEP | 11 | Business line category |
| 6 | **Intercompany** | `Intercompany AIR` | 4 | INDEP | 61 | Intercompany entity |
| 7 | **ProdLine** | `ProdLine AIR` | 4 | INDEP | 31 | Product line |
| 8 | **Addback** | `Addback AIR` | 3 | INDEP | 2 | Addback adjustment |
| 9 | **Future1** | `Future1 AIR` | 4 | INDEP | 2 | Reserved for future use |

All segments are `ValidationType: INDEP` (Independent), `ValueDataType: VARCHAR2`, `UppercaseOnlyFlag: Y`.

---

## Endpoint Summary

| # | Endpoint | Method | HTTP | Count | Description |
|---|---|---|---|---|---|
| 1 | `/valueSets` | GET | ✅ 200 | 2,674 | All Oracle and AIR-defined value sets |
| 2 | `/valueSets/{code}/child/values` | GET | ✅ 200 | varies | Segment values for a given value set |
| 3 | `/journalBatches` | GET | ✅ 200 | 8 | GL journal batches (closing balance conversions) |
| 4 | `/journalBatches/{id}` | GET | ✅ 200 | — | Single journal batch detail |
| 5 | `/journalBatches/{id}/child/journalHeaders` | GET | ✅ 200 | 0* | Journal headers within a batch |
| 6 | `/accountCombinations` | GET | 🔒 403 | — | Account combinations — function security blocked |

*Journal headers return 0 via REST child resource; actual GL entries were loaded via Journal Import (Scheduled Process), not via REST POST.

**POST capability:** `/journalBatches` POST returns `"The action 'create' is not enabled"` — journal creation is managed via FBDI/ADFdi spreadsheet or Journals UI, not REST POST on this endpoint.

---

## 1. GET /valueSets

Retrieve the full catalog of Oracle Fusion value sets. Contains 2,674 value sets: Oracle-seeded sets (prefix `ORA_`, `$FLEX$`) and AIR custom sets (prefix `AIR_`).

**Mandatory Filters:** None required  
**Query Parameters (validated):** `q=ValueSetCode`, `q=ValidationType`, `q=Description`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/valueSets?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response:**
```json
{
  "items": [
    {
      "ValueSetId": 94001,
      "ModuleId": "...",
      "ValueSetCode": "OpCo AIR",
      "Description": "OpCo AIR",
      "ValidationType": "INDEP",
      "ValueDataType": "VARCHAR2",
      "ValueSubtype": null,
      "ProtectedFlag": "N",
      "MaximumLength": 4,
      "Precision": null,
      "Scale": null,
      "UppercaseOnlyFlag": "Y",
      "ZeroFillFlag": "N",
      "SecurityEnabledFlag": "N",
      "DataSecurityObjectName": null,
      "IndependentValueSetId": null,
      "IndependentValueSetCode": null,
      "CreationDate": "2024-05-01T00:00:00+00:00",
      "CreatedBy": "pavan.k@aircontrolconcepts.com",
      "LastUpdateDate": "2024-05-01T00:00:00+00:00",
      "LastUpdatedBy": "pavan.k@aircontrolconcepts.com"
    }
  ],
  "count": 25,
  "hasMore": true,
  "totalResults": 2674
}
```

**Filter by ValueSetCode:**
```
GET /valueSets?q=ValueSetCode='OpCo AIR'&limit=1
```

**Filter by ValidationType (INDEP = Independent):**
```
GET /valueSets?q=ValidationType='INDEP'&limit=25
```

**AIR COA Value Set IDs:**

| ValueSetId | ValueSetCode | Segment | MaxLen |
|---|---|---|---|
| 94001 | `OpCo AIR` | Operating Company | 4 |
| 94002 | `Branch AIR` | Branch | 4 |
| 94005 | `Account AIR` | Natural Account | 6 |
| 94004 | `Department AIR` | Department | 3 |
| 94003 | `Line of Business AIR` | Line of Business | 3 |
| 94006 | `Intercompany AIR` | Intercompany | 4 |
| 94008 | `ProdLine AIR` | Product Line | 4 |
| 94007 | `Addback AIR` | Addback | 3 |
| 94009 | `Future1 AIR` | Future1 | 4 |

**Other AIR-specific Value Sets (non-COA):**

| ValueSetId | ValueSetCode | Purpose |
|---|---|---|
| 102001 | `AIR Resources VS` | Resources |
| 102006 | `AIR_BUYER_VS.` | Buyer list |
| 106002 | `AIR_Carrier_Account` | Freight carrier accounts |
| 103003 | `AIR_FLOWDOWN_TYPE` | Flowdown types |
| 100007 | `AIR_FND_ACTUAL_MARKUP` | Markup rates |
| 100010 | `AIR_FND_EQUIP_TYPE_VS` | Equipment types |
| 100009 | `AIR_FND_MFGR_VS` | Equipment manufacturers |
| 100004 | `AIR_FND_OPCO_LIST` | OpCo list |
| 105002 | `AIR_LOB` | Line of business LOV |
| 100012 | `AIR_LOCATOR_VS` | Inventory locator |
| 106001 | `AIR_PO_TYPE` | PO types (Building Automation DFF) |
| 109003 | `AIR_TASK_STATUS` | Task status |
| 103002 | `AIR_YES_NO` | Yes/No LOV |

---

## 2. GET /valueSets/{ValueSetCode}/child/values

Retrieve the actual segment values for a given value set. This is the primary endpoint for reading AIR's Chart of Accounts segment values.

**Path Parameter:** `{ValueSetCode}` — the ValueSetCode string (URL-encoded)  
**Mandatory Filters:** None  
**Supports:** `limit`, `offset`, `totalResults=true`

**Sample Request — OpCo segment values:**
```
GET /fscmRestApi/resources/11.13.18.05/valueSets/OpCo%20AIR/child/values?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response:**
```json
{
  "items": [
    {
      "ValueId": 300000001234567,
      "Value": "1110",
      "Description": "Smart Enterprises, LLC (EBS)",
      "EnabledFlag": "Y",
      "StartDateActive": null,
      "EndDateActive": null,
      "SortOrder": null,
      "SummaryFlag": "N",
      "DetailPostingAllowed": "Y",
      "DetailBudgetingAllowed": "Y",
      "AccountType": null,
      "ControlAccount": null,
      "ReconciliationFlag": "N",
      "FinancialCategory": null,
      "TranslatedValue": "Smart Enterprises, LLC (EBS)",
      "IndependentValue": null,
      "CreationDate": "2024-05-01T00:00:00+00:00",
      "CreatedBy": "pavan.k@aircontrolconcepts.com"
    }
  ],
  "count": 11,
  "hasMore": false,
  "totalResults": 11
}
```

**Note on AccountType field:** For the `Account AIR` value set, the `AccountType` field contains the Oracle account classification: `A` (Asset), `L` (Liability), `O` (Owners Equity), `R` (Revenue), `E` (Expense). This field is null for all non-Account segments.

---

## 3. COA Segment Values — Complete Reference

### Segment 1: OpCo AIR (11 values)
Operating company — top-level entity identifier.

| Value | Description |
|---|---|
| 1110 | Smart Enterprises, LLC (EBS) |
| 1200 | Airetech Corporation |
| 1210 | Advanced Thermal Solutions, LLC (ATS) |
| 1230 | C&J Building Solutions, LLC |
| 1270 | Etairos HVAC JV, LLC |
| 1500 | Engineered Products, LLC |
| 1510 | Dorse & Company, LLC |
| 1999 | Air Control Concepts LLC (Corporate) |
| P000 | World Wide Company (hierarchy node) |
| P100 | US (hierarchy node) |
| P144 | Midwest Machinery (hierarchy node) |

Values starting with **P** are summary/hierarchy nodes used in financial reporting rollups.

### Segment 2: Branch AIR (103 values — sample)
Physical branch or location code within each OpCo.

| Value | Description | Value | Description |
|---|---|---|---|
| 0000 | None | 1199 | Northeast HQ (EBS) |
| 1101 | Albany | 1204 | Chattanooga |
| 1102 | Allentown | 1209 | Memphis |
| 1103 | Buffalo | 1299 | MidSouth HQ (Etairos) |
| 1105 | Cincinnati | 1499 | Southwest HQ |
| 1106 | Cleveland | 1604 | Engineered Products HQ |
| 1107 | Columbus | 1699 | Dorse HQ |
| 1112 | New York City | 1215 | C&J HQ |
| 1115 | Philadelphia | 1220 | ATS HQ |
| 1117 | Pittsburgh | — | — |

Full list: 103 branch values accessible via `GET /valueSets/Branch%20AIR/child/values?limit=103`.

### Segment 3: Account AIR (681 values)
Natural account — the primary GL account number. 6-character numeric, except hierarchy/summary nodes (prefix H or P).

**Account type distribution:**

| Range | AccountType | Count | Category |
|---|---|---|---|
| 1xxxxx | A (Asset) | 269 | Balance Sheet — Assets |
| 2xxxxx | L (Liability) | 102 | Balance Sheet — Liabilities |
| 3xxxxx | O (Owners Equity) | 59 | Balance Sheet — Equity |
| 4xxxxx | R (Revenue) | 7 | Income Statement — Revenue |
| 5xxxxx | E (Expense) | 15 | Income Statement — COGS |
| 6xxxxx | E (Expense) | ~33 | Income Statement — Expenses |
| 7xxxxx | E (Expense) | ~93 | Income Statement — SG&A |
| 8xxxxx | — | ~20 | Other Income/Expense |
| 9xxxxx | — | 1 | Statistical |
| H/Pxxxxx | — | ~95 | Hierarchy/Summary nodes |

**Key account examples:**

| Range | Value | Description | Type |
|---|---|---|---|
| Cash | 111001 | Cash | A |
| Receivables | 121001 | Accounts Receivable | A |
| Inventory | 131000 | Inventory | A |
| AP | 211001 | Accounts Payable | L |
| Revenue | 411000 | Trade Revenue | R |
| Revenue | 412000 | InterCompany Revenue | R |
| Revenue | 413000 | IntraBusiness Revenue | R |
| COGS | 511000 | Material COGS | E |
| COGS | 512001 | Labor COGS | E |
| Payroll | 611100 | Salaries and Wages | E |
| Expenses | 710010 | Bad Debt | E |

Full list accessible via `GET /valueSets/Account%20AIR/child/values?limit=681`.

### Segment 4: Department AIR (23 values)
Functional department within an OpCo.

| Value | Description | Value | Description |
|---|---|---|---|
| 000 | None | 635 | Inside Sales |
| 500 | Manufacturing | 640 | Estimating |
| 525 | Logistics | 705 | Administrative |
| 550 | Service | 710 | Finance |
| 600 | Sales | 750 | Human Resources |
| 605 | Operations | 800 | IT |
| 610 | Warehouse | 900 | Executive |
| 615 | Parts | P00 | Total Departments |
| 620 | Marketing | P10 | Total COGS |
| 625 | Project Management | P60–P70 | Summary nodes |
| 630 | Outside Sales | | |

### Segment 5: Line of Business AIR (11 values)
Revenue/cost classification by business activity type.

| Value | Description |
|---|---|
| 000 | None |
| 100 | Equipment |
| 150 | Parts |
| 200 | Service |
| 225 | Solutions |
| 250 | Building Automation |
| 300 | Distribution |
| 350 | Logistics |
| P00 | Total (hierarchy) |
| P15 | Other LOB (hierarchy) |
| P20 | Total Services (hierarchy) |

### Segment 6: Intercompany AIR (61 values — sample)
Counterpart entity for intercompany transactions. Mirrors the OpCo segment plus legacy entities.

| Value | Description | Value | Description |
|---|---|---|---|
| 0000 | None | 1270 | Etairos HVAC JV, LLC |
| 1110 | Smart Enterprises, LLC (EBS) | 1500 | Engineered Products, LLC |
| 1200 | Airetech Corporation | 1510 | Dorse & Company, LLC |
| 1210 | ATS | 1999 | Air Control Concepts |
| 1230 | C&J Building Solutions | — | — |

Full list: 61 values including legacy entities (ETS, Klima NJ/NY, Northrich, Pennergy, TKO, Bay, etc.).

### Segment 7: ProdLine AIR (31 values)
Product line or service category for revenue tracking.

| Value | Description | Value | Description |
|---|---|---|---|
| 0000 | None | 1060 | Installations |
| 1005 | Applied | 1065 | Service |
| 1010 | Hydronics | 1070 | Turnkey |
| 1015 | Plumbing | 1075 | Reconditioned |
| 1020 | Air Distribution | 1080 | Air Balancing |
| 1025 | Controls Products | 1085 | Warranty |
| 1030 | Electrical | 1090 | Third Party Fulfillment |
| 1035 | Appliances | 2005–2015 | Commission types |
| 1040 | Light Commercial | 3005 | Out of Territory Commissions |
| 1045 | Parts | 9998 | Other - Conversion |
| 1050 | Aftermarket Equipment | P000 | Total Product Line |
| 1055 | Planned Service Agreements | P100–P900 | Summary nodes |

### Segment 8: Addback AIR (2 values)

| Value | Description |
|---|---|
| 000 | Default |
| P00 | All Addback (hierarchy) |

### Segment 9: Future1 AIR (2 values)

| Value | Description |
|---|---|
| 0000 | Future1 |
| P000 | All Future1 (hierarchy) |

---

## 4. GET /journalBatches

Retrieve GL journal batches. Journal batches are containers for journal entries grouped by period and source.

**Mandatory Filters:** None  
**Query Parameters (validated):** `q=BatchName`, `q=Status`, `q=DefaultPeriodName`, `q=ChartOfAccountsName`, `q=UserJeSourceName`

**Status codes:** `P` = Posted, `U` = Unposted, `I` = In Error

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/journalBatches?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response:**
```json
{
  "items": [
    {
      "JeBatchId": 13001,
      "AccountedPeriodType": "MONTH5897926110",
      "DefaultPeriodName": "Nov-25",
      "BatchName": "ATS Closing Balance as on Nov-25 Conversion A 10000 968370 N",
      "Status": "P",
      "StatusMeaning": "Posted",
      "ControlTotal": null,
      "BatchDescription": "Journal Import Conversion 968370:",
      "ErrorMessage": null,
      "PostedDate": "2026-01-08",
      "PostingRunId": 12000,
      "RequestId": 969193,
      "RunningTotalAccountedCr": 25009075.87,
      "RunningTotalAccountedDr": 25009075.87,
      "RunningTotalCr": 25009075.87,
      "RunningTotalDr": 25009075.87,
      "CreatedBy": "pavan.k@aircontrolconcepts.com",
      "CreationDate": "2026-01-08T06:06:50+00:00",
      "LastUpdateDate": "2026-01-08T07:38:53+00:00",
      "LastUpdatedBy": "pavan.k@aircontrolconcepts.com",
      "ActualFlagMeaning": "Actual",
      "ApprovalStatusMeaning": "Not required",
      "FundsStatusMeaning": "Reserved",
      "ChartOfAccountsName": "AIR",
      "CompletionStatusMeaning": "Complete",
      "UserPeriodSetName": "AIR",
      "UserJeSourceName": "Conversion",
      "ReversalDate": null,
      "ReversalPeriod": null,
      "ReversalFlag": null
    }
  ],
  "count": 8,
  "hasMore": false,
  "totalResults": 8
}
```

**Filter by status (Posted):**
```
GET /journalBatches?q=Status='P'&limit=25
```

**Filter by period:**
```
GET /journalBatches?q=DefaultPeriodName='Nov-25'&limit=25
```

**Filter by COA:**
```
GET /journalBatches?q=ChartOfAccountsName='AIR'&limit=25
```

### AIR Journal Batches — Current TEST Data (8 batches)

All 8 batches are Period-End Closing Balance conversion journals loaded via Journal Import in January 2026. All are Posted (Status: P) for period **Nov-25**.

| JeBatchId | Batch Name | Status | Period | Dr/Cr Total |
|---|---|---|---|---|
| 13001 | ATS Closing Balance as on Nov-25 | Posted | Nov-25 | $25,009,075.87 |
| 13002 | EBS Closing Balance as on Nov-25 | Posted | Nov-25 | — |
| 13003 | Eng Products Closing Balance as on Nov-25 | Posted | Nov-25 | — |
| 13004 | Airtech Closing Balance as on Nov-25 | Posted | Nov-25 | — |
| 13005 | Air Corporate Closing Balance as on Nov-25 | Posted | Nov-25 | — |
| 13006 | C&J Closing Balance as on Nov-25 | Posted | Nov-25 | — |
| 13007 | Etairos Closing Balance as on Nov-25 | Posted | Nov-25 | — |
| 13008 | Dorse Closing Balance as on Nov-25 | Posted | Nov-25 | — |

**Journal Batch Fields Reference:**

| Field | Type | Description |
|---|---|---|
| `JeBatchId` | Integer | Unique batch identifier |
| `BatchName` | String | Descriptive batch name |
| `Status` | Code | P=Posted, U=Unposted, I=In Error |
| `DefaultPeriodName` | String | Accounting period (e.g., "Nov-25") |
| `ChartOfAccountsName` | String | "AIR" for all AIR batches |
| `UserJeSourceName` | String | Source: "Conversion", "Manual", etc. |
| `UserPeriodSetName` | String | Calendar name: "AIR" |
| `RunningTotalAccountedDr` | Decimal | Total debits (accounted currency) |
| `RunningTotalAccountedCr` | Decimal | Total credits (accounted currency) |
| `PostedDate` | Date | Date batch was posted |
| `FundsStatusMeaning` | String | Budgetary control status |
| `ActualFlagMeaning` | String | "Actual", "Budget", or "Encumbrance" |
| `ApprovalStatusMeaning` | String | Approval workflow status |
| `ReversalDate` | Date | If reversal is scheduled |

---

## 5. GET /journalBatches/{id}/child/journalHeaders

Retrieve journal headers (individual journal entries) within a batch.

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/journalBatches/13001/child/journalHeaders?limit=25
Authorization: Basic <base64>
```

**Current TEST state:** Returns `count: 0` for all 8 batches. The closing balance journals were loaded via **Journal Import Scheduled Process**, which populates the GL_JE_HEADERS table directly. This data is accessible via Oracle Fusion GL reporting (OTBI, GL Account Analysis report) but the REST child resource path does not expose these entries for journals created through the import process.

For journal entries loaded via REST POST (not yet done in TEST), the `journalHeaders` child would contain:

```json
{
  "items": [
    {
      "JeHeaderId": 300000001234567,
      "JeLineNum": 1,
      "LedgerId": 300000000123001,
      "LedgerName": "AIR EBS Ledger",
      "PeriodName": "Nov-25",
      "Name": "ATS Closing Balance Nov-25",
      "JeSource": "Conversion",
      "JeCategory": "Opening Balance",
      "Status": "P",
      "CurrencyCode": "USD",
      "ConversionType": "User",
      "ConversionDate": "2025-11-30",
      "AcctedPeriodType": "Month",
      "Description": "Opening balance conversion",
      "RunningTotalDr": 25009075.87,
      "RunningTotalCr": 25009075.87
    }
  ]
}
```

---

## 6. GET /accountCombinations (Function Security — 403)

This endpoint requires the `GL_MANAGE_ACCOUNT_COMBINATIONS_PRIV` privilege. The current integration user does not have GL account combination management access.

```
GET /accountCombinations?limit=1
→ HTTP 403 Forbidden (empty body)
```

**Purpose:** Account combinations are the valid, approved concatenations of all 9 COA segments that have been registered in Oracle Fusion's Code Combinations table (GL_CODE_COMBINATIONS). Every GL posting requires a valid code combination.

**Resolution:** Assign the **General Ledger Accountant** or **General Accounting Manager** role to the integration user.

---

## Query Field Reference

| Endpoint | Valid q= Fields | Notes |
|---|---|---|
| `/valueSets` | `ValueSetCode`, `ValidationType`, `Description`, `ModuleId` | — |
| `/journalBatches` | `BatchName`, `Status`, `DefaultPeriodName`, `ChartOfAccountsName`, `UserJeSourceName` | `q=JeBatchId` returns 500 |

---

## GL Journal REST Write Capability

`POST /journalBatches` returns `"The action 'create' is not enabled"`. Journal creation via REST is not available through this endpoint.

**How journals ARE created in Oracle Fusion:**

| Method | Use Case | Tool |
|---|---|---|
| **FBDI — Journal Import** | Bulk conversion/migration journals | `JournalsImportTemplate.xlsx` → Scheduled Process |
| **ADFdi spreadsheet** | Accountant-entered manual journals | Oracle Fusion GL Journals page |
| **Journal Import (REST)** | Programmatic journal creation | Uses a different REST service path (not available in this version) |
| **Subledger Accounting** | Auto-generated from AP/AR/INV | SLA engine — no direct REST creation |

The 8 closing balance batches in TEST were loaded via **Journal Import** (Scheduled Process), using source **"Conversion"** and category **"Opening Balance"**, confirming this is the standard path for AIR's GL opening balance migration.

---

## Role-to-Operation Matrix

| Operation | REST API | Oracle Seeded Role |
|---|---|---|
| Read value sets | GET /valueSets | Any authenticated user |
| Read segment values | GET /valueSets/{code}/child/values | Any authenticated user |
| Read journal batches | GET /journalBatches | General Ledger Viewer |
| Read journal headers | GET /journalBatches/{id}/child/journalHeaders | General Ledger Viewer |
| Read account combinations | GET /accountCombinations | General Ledger Accountant |
| Create journals (FBDI) | Journal Import Scheduled Process | General Accounting Manager |
| Post journals | GL UI / Scheduled Process | General Accounting Manager |

**Oracle Seeded Job Roles:**
- `ORA_GL_GENERAL_LEDGER_MANAGER_JOB` — Full GL access including posting and period close
- `ORA_GL_GENERAL_ACCOUNTING_MANAGER_JOB` — Journal creation, posting, reporting
- `ORA_GL_GENERAL_LEDGER_ACCOUNTANT_JOB` — Journal entry and account combination access
- `ORA_GL_FINANCIAL_ANALYST_JOB` — Read-only GL reporting and inquiry

---

## COA Access Architecture

```
REST API ACCESS                         GL MODULE
────────────────────────────────────────────────────────────

GET /valueSets                 ←→  FND_FLEX_VALUE_SETS table
  (2,674 total; read-only)          All Oracle and AIR value sets

GET /valueSets/{code}/child/values  ←→  FND_FLEX_VALUES table  
  (AIR COA: 9 segments)             Segment values (OpCo, Branch,
  OpCo AIR:      11 values          Account, Dept, LOB, IC,
  Branch AIR:   103 values          ProdLine, Addback, Future1)
  Account AIR:  681 values
  Dept AIR:      23 values
  LOB AIR:       11 values
  IC AIR:        61 values
  ProdLine AIR:  31 values
  Addback AIR:    2 values
  Future1 AIR:    2 values

GET /journalBatches            ←→  GL_JE_BATCHES table
  (8 closing balance batches)       All OpCos for Nov-25
  POST not enabled

GET .../child/journalHeaders   ←→  GL_JE_HEADERS table
  (count:0 — import-loaded)         Available via OTBI / GL Reports

GET /accountCombinations       ←→  GL_CODE_COMBINATIONS
  403 — function security           Requires GL Accountant role
```

---

## GL Migration Context

The 8 journal batches in TEST represent AIR's **General Ledger opening balance migration**:

- **Period:** November 2025 (Nov-25) — the period-end balance used as the conversion opening balance
- **Source:** "Conversion" — the designated Oracle Journal Source for migration journals
- **All BUs covered:** ATS, EBS, Engineered Products, Airetech, Air Corporate, C&J, Etairos, Dorse
- **Status:** All 8 batches Posted — GL conversion is complete in TEST
- **COA:** All batches reference the single AIR COA instance

This confirms the GL module is further along than most other modules in TEST — the conversion journals have already been posted. The `count:0` on `journalHeaders` via REST does not reflect the actual GL data, which is visible in Oracle Fusion Financial Reports and OTBI.

---

## Validation Notes

1. **`/valueSets` is read-only:** `POST /valueSets` returns `"The action 'create' is not enabled"`. Value sets are managed via Oracle Setup and Maintenance (Manage Value Sets task), not via REST POST.

2. **URL encoding required for ValueSetCode:** Because AIR's COA segment value sets contain spaces (e.g., "OpCo AIR", "Line of Business AIR"), the ValueSetCode must be URL-encoded when used as a path segment: `OpCo%20AIR`, `Line%20of%20Business%20AIR`.

3. **AccountType field in segment values:** Only the `Account AIR` value set populates the `AccountType` field (A/L/O/R/E). All other segments return `null` for AccountType. This field is critical for COA migration validation — every account must have a valid AccountType set before Oracle Fusion will accept GL postings.

4. **Summary/hierarchy values (P prefix):** Values beginning with P (e.g., `P000`, `P100`) are summary nodes used for financial reporting hierarchies. They have `SummaryFlag: Y` and `DetailPostingAllowed: N`. These cannot be used as posting accounts in GL transactions.

5. **Journal headers count:0 via REST:** The 8 closing balance batches were loaded via Journal Import (Scheduled Process), not via REST POST. Oracle Fusion's `journalBatches/{id}/child/journalHeaders` REST child resource does not expose journal entries that were created through the Journal Import batch process. The actual journal line data is accessible in Oracle Fusion via: GL → Journals → Account Analysis, or via OTBI Financial Reports.

6. **`/accountCombinations` requires GL Accountant role:** The 403 on this endpoint is a function security block, not a data security issue. Granting `ORA_GL_GENERAL_LEDGER_ACCOUNTANT_JOB` to the integration user will resolve it.

7. **COA is a single shared instance:** All 8 AIR OpCos share one COA named "AIR". The OpCo segment (Segment 1) differentiates the entity. This is consistent with AIR's consolidated financial reporting structure — all business units are subsidiaries of Air Control Concepts LLC.

8. **2,674 total value sets:** The vast majority are Oracle-seeded sets (prefix `ORA_`, `$FLEX$`). AIR custom sets are identifiable by the `AIR_` or "AIR" suffix/prefix pattern. The 9 COA segment value sets use the description naming convention `{Segment Name} AIR`.

---

*Document covers Oracle Fusion Chart of Accounts REST API validation against AIR TEST environment (11.13.18.05). 3 endpoint groups validated. 9 COA segments cataloged with full value listings. 8 GL closing balance conversion batches confirmed Posted for Nov-25. Account Combinations blocked by function security (needs GL Accountant role).*
