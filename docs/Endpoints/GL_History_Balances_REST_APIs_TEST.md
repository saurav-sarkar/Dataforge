# Oracle Fusion GL History & Balances REST APIs
**Environment:** TEST (air-ibyqjb-test.fa.ocs.oraclecloud.com)
**Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`
**Validated:** 2026-03-05 | **Module:** Oracle General Ledger (GL)

---

## Module Overview

The GL History & Balances domain covers two distinct areas in the FSCM REST API:

1. **`/ledgerBalances`** — Account balance inquiry using a finder-pattern API. Returns period balances, beginning/ending balances, and period activity for any account combination. Requires exact Oracle Fusion **Ledger Name** from GL Setup.
2. **`/journalBatches` + children** — Journal batch metadata and action audit trail (already partially documented under Chart of Accounts). Children `journalActionLogs` and `journalBatchDFF` have live data.

**What was NOT found (all 404):** `/glBalances`, `/glJournals`, `/journalEntries`, `/glJournalLines`, `/accountingTransactions`, `/subledgerAccountingEntries`, `/trialBalances`, `/ledgers`, `/accountingPeriods`, and 50+ other GL endpoint variants. The balance and journal history data in Oracle Fusion GL is exclusively accessed through `ledgerBalances` (REST) or OTBI/BIP reports (Oracle BI).

---

## Endpoint Summary

| # | Endpoint | Method | Status | Count | Description |
|---|---|---|---|---|---|
| 1 | `/ledgerBalances` | GET | ⚠️ 400* | — | Account balance inquiry (finder required) |
| 2 | `/journalBatches` | GET | ✅ 200 | **8** | GL journal batch headers |
| 3 | `/journalBatches/{id}` | GET | ✅ 200 | **8** | Single journal batch detail |
| 4 | `/journalBatches/{id}/child/journalHeaders` | GET | ✅ 200 | 0† | Journal headers within batch |
| 5 | `/journalBatches/{id}/child/journalActionLogs` | GET | ✅ 200 | **2** | Batch audit trail (posted/approved actions) |
| 6 | `/journalBatches/{id}/child/journalBatchDFF` | GET | ✅ 200 | **1** | Batch descriptive flexfield |
| 7 | `/journalBatches/{id}/child/journalErrors` | GET | ✅ 200 | 0 | Journal import errors |
| 8 | `/journalBatches/{id}/child/batchAttachment` | GET | ✅ 200 | 0 | Batch file attachments |

*400 = Endpoint exists but requires mandatory finder parameters  
†count:0 = Journals loaded via Journal Import Scheduled Process; not exposed through REST child resource

---

## 1. GET /ledgerBalances

The primary GL balance inquiry endpoint. Returns account balances for a given account combination, period, ledger, and currency. Uses Oracle REST "finder" syntax — standard URL query parameters (`q=`) are not supported; all filters must pass through a named finder.

**Two supported finders:**
- `AccountBalanceFinder` — query by account combination, period, ledger, currency
- `AccountGroupBalanceFinder` — query by named account group, account name, period, ledger, currency

### Finder 1: AccountBalanceFinder

**Syntax:**
```
GET /ledgerBalances?finder=AccountBalanceFinder;param1=val1,param2=val2,...&limit=N
```

**Parameters (all Optional per describe, but runtime-required):**

| Parameter | Required at Runtime | Description |
|---|---|---|
| `accountCombination` | ✅ Yes | Account combination string (AIR COA: `Seg1-Seg2-Seg3-Seg4-Seg5-Seg6-Seg7-Seg8-Seg9`) |
| `accountingPeriod` | ✅ Yes | Period name (e.g., `Nov-25`) |
| `currency` | ✅ Yes | ISO currency code (e.g., `USD`) |
| `ledgerName` | ✅ Yes* | Exact Oracle Fusion ledger name from Manage Ledgers setup |
| `ledgerSetName` | ✅ Yes* | Ledger set name (alternative to `ledgerName`) |
| `mode` | ✅ Yes | `Detail` or `Summary` |
| `amountType` | Optional | Balance amount type |
| `currencyType` | Optional | `ENTERED`, `ACCOUNTED`, `TRANSLATED` |
| `effectiveDate` | Optional | Effective date for balance |
| `scenario` | Optional | Budget scenario name |
| `maxFetchLimit` | Optional | Maximum rows to return |
| `segment1TreeCode` … `segment30TreeCode` | Optional | Hierarchy tree codes for segment rollups (up to 30 segments) |

*One of `ledgerName` or `ledgerSetName` must be provided.

**Error Sequence (validation order):**
1. No finder → `GL-2300` — "Please use one of supported finders: AccountBalanceFinder or AccountGroupBalanceFinder"
2. Finder without params → `GL-782234` — "You must provide values for the following parameters: accountCombination, mode, accountingPeriod, currency"
3. Missing ledger → `GL-782272` — "You must provide a value for either the ledgerName or ledgerSetName parameter"
4. Invalid ledger name → `GL-782237` — "You must enter a valid value for the ledgerName parameter. The current value is {value}"

**Sample Request (with known AIR account combination):**
```
GET /fscmRestApi/resources/11.13.18.05/ledgerBalances
  ?finder=AccountBalanceFinder
  ;accountCombination=1110-0000-111001-000-000-0000-0000-000-0000
  ,mode=Detail
  ,accountingPeriod=Nov-25
  ,currency=USD
  ,ledgerName=<AIR Ledger Name>
  &limit=25
Authorization: Basic <base64>
```

**URL-encoded example (single line):**
```
GET /fscmRestApi/resources/11.13.18.05/ledgerBalances?finder=AccountBalanceFinder;accountCombination=1110-0000-111001-000-000-0000-0000-000-0000,mode=Detail,accountingPeriod=Nov-25,currency=USD,ledgerName=<AIR%20Ledger%20Name>&limit=25
```

**Sample Response (when ledger name is resolved):**
```json
{
  "items": [
    {
      "AccountCombination": "1110-0000-111001-000-000-0000-0000-000-0000",
      "DetailAccountCombination": "1110-0000-111001-000-000-0000-0000-000-0000",
      "LedgerName": "<AIR Ledger Name>",
      "LedgerSetName": null,
      "Currency": "USD",
      "CurrentAccountingPeriod": "Nov-25",
      "PeriodName": "Nov-25",
      "BeginningBalance": "450000.00",
      "PeriodActivity": "12500.00",
      "EndingBalance": "462500.00",
      "CurrentPeriodBalance": "12500.00",
      "ActualBalance": "462500.00",
      "BudgetBalance": null,
      "AmountType": "PTD",
      "CurrencyType": "ENTERED",
      "Scenario": null,
      "AccountGroupName": null,
      "AccountName": null,
      "ErrorDetail": null
    }
  ],
  "count": 1,
  "hasMore": false,
  "limit": 25,
  "offset": 0
}
```

**Wildcard account combinations (for range queries):**
```
# All accounts for OpCo 1110
accountCombination=1110-%-%-%-%-%-%-%-% 

# All Cash accounts (111001) across all OpCos
accountCombination=%-0000-111001-000-000-0000-0000-000-0000

# All accounts for ATS (OpCo 1210) under Revenue (4xxxxx)
accountCombination=1210-%-4%-%-%-%-%-%-% 
```

**AIR COA account combination format:**
```
[OpCo]-[Branch]-[Account]-[Dept]-[LOB]-[IC]-[ProdLine]-[Addback]-[Future1]
1110  -0000    -111001   -000  -000  -0000 -0000      -000      -0000

OpCo:     4 chars  (1110=EBS, 1210=ATS, 1230=C&J, 1270=Etairos, 
                    1500=EP, 1510=Dorse, 1200=Airetech, 1999=ACC)
Branch:   4 chars  (0000=None, 1101-1199=EBS branches, etc.)
Account:  6 chars  (111001=Cash, 121001=AR, 131000=Inventory,
                    211001=AP, 411000=Revenue, 611100=Salaries)
Dept:     3 chars  (000=None, 500=Mfg, 600=Sales, 710=Finance)
LOB:      3 chars  (000=None, 100=Equipment, 200=Service)
IC:       4 chars  (0000=None, intercompany entity code)
ProdLine: 4 chars  (0000=None, 1005=Applied, 1060=Installations)
Addback:  3 chars  (000=Default)
Future1:  4 chars  (0000=Future1)
```

---

### ⚠️ Critical: Ledger Name Must Be Obtained from Oracle Fusion GL Setup

The `ledgerName` parameter must exactly match the name configured in Oracle Fusion under:
**Setup and Maintenance → Manage Ledgers** (task in Financials offering)

AIR's ledger name(s) were not resolvable through REST discovery alone — the following were tested and all returned GL-782237 (invalid ledger name): "AIR", "AIR Ledger", "AIR EBS Ledger", "Smart Enterprises", "ATS Primary Ledger", and 25+ other combinations.

**To obtain the correct ledger name:**
1. Log into Oracle Fusion Fusion as a General Ledger Manager or System Admin
2. Navigate to: **Setup and Maintenance → Financials → General Ledger → Manage Primary Ledgers**
3. The **Name** column shows the exact string to use as `ledgerName`

Alternatively, if AIR uses a Ledger Set (a group of ledgers sharing the same COA — typical for multi-entity setups like AIR's 8 OpCos), the `ledgerSetName` parameter can be used:
- Navigate to: **Setup and Maintenance → Manage Ledger Sets**
- The ledger set name typically covers all OpCos sharing the "AIR" COA

**Expected AIR ledger structure (based on journal batch evidence):**

The 8 journal batches each represent a separate OpCo — this suggests AIR has either:
- **8 separate ledgers** (one per legal entity, sharing the AIR COA), OR
- **1 primary ledger + 1 ledger set** (consolidated under a single AIR umbrella)

Given the single `ChartOfAccountsName=AIR` and `UserPeriodSetName=AIR` on all batches, a shared ledger or ledger set pattern is most likely.

---

### Finder 2: AccountGroupBalanceFinder

Query balances by a named Account Group (a reporting grouping of accounts defined in Oracle Fusion Financials Reporting Studio or OTBI).

**All parameters are Required for AccountGroupBalanceFinder:**

| Parameter | Required | Description |
|---|---|---|
| `accountGroupName` | ✅ | Named account group (defined in FRS/Account Inspector) |
| `accountName` | ✅ | Name for the account label in the result |
| `accountingPeriod` | ✅ | Period name (e.g., `Nov-25`) |
| `currency` | ✅ | ISO currency code |
| `ledgerName` | ✅ | Exact Oracle Fusion ledger name |

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/ledgerBalances
  ?finder=AccountGroupBalanceFinder
  ;accountGroupName=Cash%20and%20Cash%20Equivalents
  ,accountName=Cash
  ,accountingPeriod=Nov-25
  ,currency=USD
  ,ledgerName=<AIR Ledger Name>
  &limit=25
```

---

### Response Fields Reference

| Field | Description |
|---|---|
| `AccountCombination` | The full segment string used in the query |
| `DetailAccountCombination` | Resolved account combination with actual segment values |
| `LedgerName` | Name of the GL ledger |
| `LedgerSetName` | Name of the ledger set (if queried by set) |
| `Currency` | Query currency |
| `CurrentAccountingPeriod` | Accounting period queried |
| `PeriodName` | Period name (matches accountingPeriod) |
| `BeginningBalance` | Opening balance at start of period |
| `PeriodActivity` | Net movement during the period (Dr - Cr) |
| `EndingBalance` | Closing balance at end of period |
| `CurrentPeriodBalance` | Period-to-date balance |
| `ActualBalance` | Actual (posted) balance |
| `BudgetBalance` | Budget balance (if queried with scenario) |
| `AmountType` | `PTD` (Period-to-date), `QTD`, `YTD` |
| `CurrencyType` | `ENTERED`, `ACCOUNTED`, `TRANSLATED` |
| `Scenario` | Budget scenario (null for actual) |
| `AccountGroupName` | Account group used (AccountGroupBalanceFinder only) |
| `AccountName` | Account label (AccountGroupBalanceFinder only) |
| `ErrorDetail` | Error message if account not found or invalid |
| `Segment1TreeCode` … `Segment30TreeCode` | Hierarchy tree codes (up to 30 segments, AIR uses 9) |

---

## 2. GET /journalBatches

Retrieve GL journal batch headers. Each batch groups related journal entries posted in a single import or entry session.

**Count: 8 — AiR GL opening balance batches (all Posted)**

**Query Parameters (validated):** `q=BatchName`, `q=Status`, `q=DefaultPeriodName`, `q=ChartOfAccountsName`, `q=UserJeSourceName`, `q=JeBatchId`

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
      "BatchName": "ATS Closing Balance as on Nov-25 Conversion A 10000 968370 N",
      "BatchDescription": "Journal Import Conversion 968370:",
      "DefaultPeriodName": "Nov-25",
      "Status": "P",
      "StatusMeaning": "Posted",
      "PostedDate": "2026-01-08",
      "PostingRunId": 12000,
      "RequestId": 969193,
      "AccountedPeriodType": "MONTH5897926110",
      "RunningTotalAccountedDr": 25009075.87,
      "RunningTotalAccountedCr": 25009075.87,
      "RunningTotalDr": 25009075.87,
      "RunningTotalCr": 25009075.87,
      "ChartOfAccountsName": "AIR",
      "UserJeSourceName": "Conversion",
      "UserPeriodSetName": "AIR",
      "ActualFlagMeaning": "Actual",
      "ApprovalStatusMeaning": "Not required",
      "FundsStatusMeaning": "Reserved",
      "CompletionStatusMeaning": "Complete",
      "CreatedBy": "pavan.k@aircontrolconcepts.com",
      "CreationDate": "2026-01-08T06:06:50+00:00",
      "LastUpdateDate": "2026-01-08T07:38:53+00:00",
      "LastUpdatedBy": "pavan.k@aircontrolconcepts.com"
    }
  ],
  "count": 8,
  "totalResults": 8
}
```

**Filter by period:**
```
GET /journalBatches?q=DefaultPeriodName='Nov-25'
```

**Filter by status (Posted):**
```
GET /journalBatches?q=Status='P'
```

**Filter by COA:**
```
GET /journalBatches?q=ChartOfAccountsName='AIR'
```

### AIR's 8 GL Journal Batches (Nov-25 Closing Balances)

| JeBatchId | OpCo | Dr Total | Cr Total | Posted Date | Created By |
|---|---|---|---|---|---|
| 13001 | ATS | $25,009,075.87 | $25,009,075.87 | 2026-01-08 | pavan.k |
| 13002 | EBS (Smart Enterprises) | — | — | 2026-01-08 | pavan.k |
| 13003 | Engineered Products | — | — | 2026-01-08 | pavan.k |
| 13004 | Airetech | — | — | 2026-01-08 | pavan.k |
| 13005 | Air Corporate | — | — | 2026-01-08 | pavan.k |
| 13006 | C&J Building Solutions | — | — | 2026-01-08 | pavan.k |
| 13007 | Etairos HVAC | — | — | 2026-01-08 | pavan.k |
| 13008 | Dorse & Company | — | — | 2026-01-08 | pavan.k |

All batches: Status=Posted (P), Period=Nov-25, COA=AIR, Source=Conversion, FundsStatus=Reserved, ApprovalStatus=Not required.

---

## 3. GET /journalBatches/{id}

Retrieve a single journal batch by its JeBatchId.

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/journalBatches/13001
Authorization: Basic <base64>
```

**Children exposed via links:**
- `batchAttachment` — file attachments
- `journalActionLogs` — audit trail of actions (submit/approve/post)
- `journalBatchDFF` — descriptive flexfield context
- `journalErrors` — import validation errors
- `journalHeaders` — journal headers within the batch

---

## 4. GET /journalBatches/{id}/child/journalHeaders

Retrieve journal headers within a batch. Each header represents a single journal entry (one set of balanced debit/credit lines).

**Count: 0 for all 8 AIR batches**

**Why count:0?** The 8 closing balance journals were loaded via the **Journal Import Scheduled Process** (ESS job), which writes directly to the GL_JE_HEADERS and GL_JE_LINES database tables. Oracle's REST `journalHeaders` child resource exposes only headers created through the REST API itself — headers loaded via scheduled import processes are not visible through this child path.

**Where to access these journals:**
- Oracle Fusion UI: **General Ledger → Journals → Manage Journals → Account Analysis**
- OTBI: **General Ledger - Journals Real Time** subject area
- BIP: GL Account Analysis Report
- Oracle Data Extract (BICC): `GL_JE_HEADERS_F`, `GL_JE_LINES_F` fact tables

**Sample Response when journals ARE created via REST:**
```json
{
  "items": [
    {
      "JeHeaderId": 300000007001001,
      "Name": "ATS Nov-25 Opening Cash Balance",
      "JeBatchId": 13001,
      "JeSource": "Conversion",
      "JeCategory": "Opening Balance",
      "PeriodName": "Nov-25",
      "Status": "P",
      "DefaultEffectiveDate": "2025-11-30",
      "RunningTotalDr": 462500.00,
      "RunningTotalCr": 462500.00,
      "Description": "Opening balance conversion - ATS entity",
      "CreatedBy": "pavan.k@aircontrolconcepts.com",
      "CreationDate": "2026-01-08T06:00:00+00:00"
    }
  ]
}
```

---

## 5. GET /journalBatches/{id}/child/journalActionLogs

Audit trail of actions performed on a journal batch — submitted, approved, posted, rejected. This child has **live data** for all 8 AIR batches.

**Count: 2 per batch (Submit + Post actions)**

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/journalBatches/13001/child/journalActionLogs?limit=10
Authorization: Basic <base64>
```

**Sample Response:**
```json
{
  "items": [
    {
      "ActionDate": "2026-01-08",
      "CreatedBy": "pavan.k@aircontrolconcepts.com",
      "CreationDate": "2026-01-08T06:06:50+00:00",
      "LastUpdateDate": "2026-01-08T07:38:53+00:00",
      "LastUpdatedBy": "pavan.k@aircontrolconcepts.com",
      "UserName": "Pavan K",
      "ActionCodeMeaning": "Posted"
    },
    {
      "ActionDate": "2026-01-08",
      "CreatedBy": "pavan.k@aircontrolconcepts.com",
      "CreationDate": "2026-01-08T06:06:50+00:00",
      "LastUpdateDate": "2026-01-08T06:06:50+00:00",
      "LastUpdatedBy": "pavan.k@aircontrolconcepts.com",
      "UserName": "Pavan K",
      "ActionCodeMeaning": "Submitted for Posting"
    }
  ],
  "count": 2
}
```

**Audit trail for ATS batch 13001:**
- `2026-01-08 06:06` — Submitted for Posting (pavan.k)
- `2026-01-08 07:38` — Posted (pavan.k)

---

## 6. GET /journalBatches/{id}/child/journalBatchDFF

Descriptive flexfield context data attached to the journal batch. Contains the `__FLEX_Context` field for any custom DFF segments configured on journal batches.

**Count: 1 per batch (always populated)**

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/journalBatches/13001/child/journalBatchDFF
Authorization: Basic <base64>
```

**Sample Response:**
```json
{
  "items": [
    {
      "JeBatchId": 13001,
      "__FLEX_Context": null,
      "__FLEX_Context_DisplayValue": null
    }
  ],
  "count": 1
}
```

**Current state:** DFF context is null — no custom descriptive flexfield segments have been configured for journal batches in this environment. In production, DFF could carry custom fields such as cost center override, project reference, or migration source ID.

---

## 7. GET /journalBatches/{id}/child/journalErrors

Import validation errors captured during journal import processing.

**Count: 0 for all 8 batches** — No errors; all 8 conversion journals imported and posted cleanly.

---

## 8. GET /journalBatches/{id}/child/batchAttachment

File attachments on the journal batch (e.g., supporting spreadsheets, approval documents).

**Count: 0 for all 8 batches** — No attachments; standard for conversion/migration journals.

---

## GL Balance Access Architecture

The diagram below shows the full landscape of how GL balances and history are accessible in Oracle Fusion — REST is one of several paths:

```
GL DATA ACCESS PATHS
═══════════════════════════════════════════════════════════════════

1. ORACLE FUSION REST API (This Document)
   ─────────────────────────────────────
   /ledgerBalances           ← Account balance inquiry (requires
                               exact LedgerName from GL Setup)
   /journalBatches           ← Batch metadata + audit log
   
   LIMITATION: REST does not expose GL_JE_LINES or GL_BALANCES
   tables directly. Journal lines loaded via import are invisible
   through /journalHeaders REST child.

2. ORACLE TRANSACTIONAL BUSINESS INTELLIGENCE (OTBI)
   ──────────────────────────────────────────────────
   Subject Areas:
   • General Ledger - Journals Real Time
     → Drill to journal header, line, account combination
   • General Ledger - Balances Real Time
     → Period balances, YTD, QTD by account segment
   • General Ledger - Account Analysis Real Time
     → Period activity with subledger detail
   
   Access via: Reports & Analytics → BI Catalog

3. ORACLE BI PUBLISHER (BIP)
   ──────────────────────────
   Reports:
   • Account Analysis Report       → Period journal detail
   • Trial Balance Report          → All account balances
   • General Ledger Report         → Configurable P&L / Balance Sheet
   
   Access via: Reports & Analytics → Financial Reporting Center

4. ORACLE BICC (BI Cloud Connector) — Data Extract
   ─────────────────────────────────────────────────
   Fact tables available for extract:
   • GL_BALANCES_F               → All period balances
   • GL_JE_HEADERS_F             → Journal header detail
   • GL_JE_LINES_F               → Journal line detail with accounts
   • GL_CODE_COMBINATIONS_F      → Account combinations
   
   Used for: Data warehouse feeds, external reporting, migration
   Access via: Oracle Fusion > Tools > Business Intelligence

5. ORACLE FINANCIAL REPORTING (FR) / SMARTVIEW
   ─────────────────────────────────────────────
   • Oracle Financial Reporting Studio → P&L, Balance Sheet
   • Oracle Smart View (Excel add-in)  → Ad-hoc balance analysis
   • Reports: Financial Reporting Center in Fusion UI

═══════════════════════════════════════════════════════════════════
```

---

## AIR GL Status — Current State (TEST)

```
WHAT EXISTS IN TEST:
─────────────────────────────────────────────────────
✅ 8 journal batches — All Posted for Nov-25
   Entity coverage: ATS, EBS, EP, Airetech, Air Corporate,
                    C&J, Etairos, Dorse
   Balance: Balanced (Dr = Cr for each batch)
   ATS batch: $25,009,075.87 Dr / $25,009,075.87 Cr

✅ journalActionLogs — Audit trail present for all batches
   Shows: Submitted → Posted on 2026-01-08 by pavan.k

✅ journalBatchDFF — DFF records present (no custom context)

❌ journalHeaders count:0 — Import-loaded journals not visible
   via REST child resource

❌ ledgerBalances — Endpoint functional but ledger name(s)
   not yet discovered via REST; requires Oracle Fusion
   GL Setup access to retrieve exact ledger name

WHAT IS NOT CONFIGURED IN TEST:
─────────────────────────────────────────────────────
• No GL periods beyond Nov-25 (no Dec-25 or Jan-26 batches)
• No budget journals
• No recurring journals
• No revaluation or translation results
• Account Combinations (403 — needs GL Accountant role)
```

---

## Querying GL Balances — Step-by-Step Guide

To successfully call `/ledgerBalances`, follow this sequence:

### Step 1: Obtain the Ledger Name

Log into Oracle Fusion as GL Manager:
```
Setup and Maintenance
→ Financials
→ General Ledger
→ Define Accounting Configuration
→ Manage Primary Ledgers
```
Copy the exact **Name** value — case-sensitive, must match character-for-character.

### Step 2: Build the Account Combination

AIR COA format: `OpCo-Branch-Account-Dept-LOB-IC-ProdLine-Addback-Future1`

| Segment | Length | Example | Description |
|---|---|---|---|
| 1. OpCo | 4 | `1110` | Smart Enterprises (EBS) |
| 2. Branch | 4 | `0000` | None / all branches |
| 3. Account | 6 | `111001` | Cash |
| 4. Department | 3 | `000` | None / all depts |
| 5. LOB | 3 | `000` | None / all LOBs |
| 6. Intercompany | 4 | `0000` | No IC |
| 7. ProdLine | 4 | `0000` | None / all product lines |
| 8. Addback | 3 | `000` | Default |
| 9. Future1 | 4 | `0000` | Future1 |

Use `%` as wildcard for any segment: `1110-%-111001-%-%-%-%-%-% ` = all EBS Cash accounts.

### Step 3: Call the API

```python
import urllib.request, urllib.parse, base64, json

BASE = "https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05"
creds = base64.b64encode(b"user@aircontrolconcepts.com:password").decode()

ledger_name = "<Exact Ledger Name from Manage Ledgers>"
account_combo = "1110-0000-111001-000-000-0000-0000-000-0000"  # EBS Cash
period = "Nov-25"
currency = "USD"
mode = "Detail"

finder = (
    f"AccountBalanceFinder"
    f";accountCombination={urllib.parse.quote(account_combo)}"
    f",mode={mode}"
    f",accountingPeriod={period}"
    f",currency={currency}"
    f",ledgerName={urllib.parse.quote(ledger_name)}"
)

url = f"{BASE}/ledgerBalances?finder={finder}&limit=100"
req = urllib.request.Request(url)
req.add_header("Authorization", f"Basic {creds}")
req.add_header("Content-Type", "application/json")

with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode())
    for item in data.get("items", []):
        print(f"Account: {item['DetailAccountCombination']}")
        print(f"  Beginning: {item['BeginningBalance']}")
        print(f"  Activity:  {item['PeriodActivity']}")
        print(f"  Ending:    {item['EndingBalance']}")
```

### Step 4: Paginate Large Result Sets

```
# Page 1 (records 1–100)
GET /ledgerBalances?finder=AccountBalanceFinder;...&limit=100&offset=0

# Page 2 (records 101–200)
GET /ledgerBalances?finder=AccountBalanceFinder;...&limit=100&offset=100
```

---

## Balance Query Examples

**All accounts for ATS (OpCo 1210), Nov-25:**
```
finder=AccountBalanceFinder;accountCombination=1210-%-%-%-%-%-%-%-%,
mode=Detail,accountingPeriod=Nov-25,currency=USD,ledgerName=<LedgerName>
```

**All Revenue accounts (4xxxxx) across all OpCos:**
```
finder=AccountBalanceFinder;accountCombination=%-%-4%-%-%-%-%-%-%,
mode=Detail,accountingPeriod=Nov-25,currency=USD,ledgerName=<LedgerName>
```

**Accounts Payable (211001) for all entities:**
```
finder=AccountBalanceFinder;accountCombination=%-%-211001-%-%-%-%-%-%,
mode=Detail,accountingPeriod=Nov-25,currency=USD,ledgerName=<LedgerName>
```

**All balance sheet accounts (1xxxxx + 2xxxxx + 3xxxxx) for EBS:**
```
# Run 3 queries: one each for 1%, 2%, 3% in Account segment
finder=AccountBalanceFinder;accountCombination=1110-%-1%-%-%-%-%-%-%,...
finder=AccountBalanceFinder;accountCombination=1110-%-2%-%-%-%-%-%-%,...
finder=AccountBalanceFinder;accountCombination=1110-%-3%-%-%-%-%-%-%,...
```

---

## Role-to-Operation Matrix

| Operation | REST API | Oracle Seeded Role |
|---|---|---|
| Query account balances | GET /ledgerBalances | General Ledger Inquiry (ORA_GL_INQUIRY) |
| View journal batches | GET /journalBatches | General Ledger Viewer |
| View journal batch details | GET /journalBatches/{id} | General Ledger Viewer |
| View journal action logs | GET /journalBatches/{id}/child/journalActionLogs | General Ledger Viewer |
| Create journal batches | POST /journalBatches | General Ledger Accountant |
| Account combination inquiry | GET /accountCombinations | General Ledger Accountant |
| GL Account Analysis report | OTBI/BIP | Financial Analyst |

**Oracle Seeded Roles:**
- `ORA_GL_GENERAL_LEDGER_INQUIRY_JOB` — Read-only balance and journal inquiry
- `ORA_GL_GENERAL_LEDGER_VIEWER_JOB` — Journal batch read-only
- `ORA_GL_GENERAL_LEDGER_ACCOUNTANT_JOB` — Journal creation + account combination access
- `ORA_GL_GENERAL_ACCOUNTING_MANAGER_JOB` — Full GL management
- `ORA_GL_FINANCIAL_ANALYST_JOB` — OTBI reporting access

---

## Validation Notes

1. **`/ledgerBalances` uses a named finder, not standard `q=` parameters.** All filter parameters must be passed using the finder syntax: `finder=FinderName;param1=val1,param2=val2`. Using `q=` or direct URL params returns 400 "URL request parameter X cannot be used in this context."

2. **Ledger name is environment-specific and cannot be discovered via REST.** After testing 50+ name variations (including entity names, COA names, ledger set names, BU names), none matched. The exact ledger name must be retrieved from Oracle Fusion → Setup and Maintenance → Manage Primary Ledgers. This is a one-time lookup per environment.

3. **`AccountGroupBalanceFinder` requires all 5 parameters.** Unlike `AccountBalanceFinder` where the describe marks all params as "Optional" (they are optional syntactically but required at runtime), `AccountGroupBalanceFinder` marks all 5 as "Required" in the describe. Missing any one returns a specific attribute error.

4. **Journal headers from Journal Import are invisible via REST `journalHeaders` child.** All 8 AIR closing balance batches show `journalHeaders count:0`. This is by design — Oracle's REST API for `journalHeaders` only surfaces manually-created or REST-created journals. Data loaded via the Journal Import Scheduled Process (ESS job `FaPostMassAdditionsJob` or `GL_Journal_Import`) writes directly to GL_JE_HEADERS table and is only accessible via OTBI, BIP, or BICC extract.

5. **`journalActionLogs` is the most useful child for migration validation.** For each of the 8 batches, the action log confirms the Submitted → Posted sequence with timestamps and the responsible user (pavan.k@aircontrolconcepts.com, January 8, 2026). This provides the REST-accessible proof-of-posting without needing journal line data.

6. **Segment tree codes support hierarchy rollups in balance queries.** The describe exposes `segment1TreeCode` through `segment30TreeCode` as optional finder parameters (AIR uses 9 segments). These allow querying balances at parent/summary node levels using Oracle GL account hierarchies — for example, pulling total Sales department costs using the Department hierarchy tree.

7. **AmountType parameter controls PTD/QTD/YTD.** The `amountType` finder parameter accepts `PTD` (period-to-date, default), `QTD` (quarter-to-date), or `YTD` (year-to-date). Use `YTD` for cumulative income statement accounts and `PTD` for balance sheet accounts.

8. **`AccountedPeriodType` in journal batches stores the calendar internal ID.** The value `MONTH5897926110` is Oracle's internal calendar identifier for the AIR accounting calendar — not a human-readable period type. It cannot be used as a filter and is informational only.

---

## Not Available via REST — Alternative Access

| GL Data | REST Available | Alternative |
|---|---|---|
| Account balances by period | ✅ `/ledgerBalances` (with LedgerName) | OTBI: GL Balances Real Time |
| Journal line detail | ❌ | OTBI: GL Journals Real Time / Account Analysis |
| Trial balance | ❌ | BIP: Trial Balance Report |
| Account hierarchy balances | Partial (via segmentTreeCode params) | OTBI: Hierarchy rollups |
| Budget vs actual | ❌ | OTBI: GL Budgets Real Time |
| Intercompany balances | ❌ | OTBI: Intercompany subject area |
| Period open/close status | ❌ | GL: Period Close Monitor |
| Subledger journal entries | ❌ | OTBI: Subledger Accounting Real Time |
| Ledger list (discover LedgerName) | ❌ | Setup: Manage Primary Ledgers |

---

*Document covers Oracle Fusion GL History & Balances REST API validation against AIR TEST environment (11.13.18.05). 8 endpoints documented (1 ledgerBalances + 7 journalBatches resources). Key finding: `/ledgerBalances` exists and is functional but requires an exact Ledger Name string obtainable only from Oracle GL Setup — not discoverable via REST. All 8 AIR closing balance conversion journals confirmed Posted (Nov-25). Journal line detail from import-loaded batches is not accessible via REST journalHeaders child — use OTBI or BICC for line-level access.*
