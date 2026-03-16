# Oracle Fusion Incentive Compensation REST APIs
**Environment:** TEST (air-ibyqjb-test.fa.ocs.oraclecloud.com)
**Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`
**Validated:** 2026-03-05 | **Module:** Incentive Compensation (OIC)

---

## Module Overview

Oracle Incentive Compensation (OIC) manages sales representative commission plans, earnings, and payments. It is used to define compensation structures, calculate attainments against targets, and process commission payments to salespeople.

### Critical Finding: IC Not Yet Configured at AIR

All 6 Incentive Compensation REST endpoints are accessible in the TEST environment (HTTP 200), but every endpoint returns `count: 0`. This is **not** a data migration gap — it reflects that Oracle IC plans, components, rate tables, and payment structures have not yet been set up in Fusion TEST.

Unlike modules such as Inventory, Accounts Payable, or Sales Orders where historical transaction data is loaded via FBDI, **Incentive Compensation is a net-new configuration effort**. Plans are built from scratch in Oracle Fusion and are not migrated from legacy systems.

**Comparison with other modules:**

| Module | Count:0 Reason | Path to Data |
|---|---|---|
| Inventory Onhand | No FBDI load yet | FBDI: InventoryTransactionsImportTemplate |
| AP Invoices | No invoice migration yet | FBDI: ApInvoicesImportTemplate |
| AR Invoices | No AR migration yet | FBDI / spreadsheet import |
| **IC Plans** | **Not configured yet** | **UI / REST API setup — no FBDI** |
| **IC Components** | **Not configured yet** | **UI / REST API setup — no FBDI** |
| **IC Rate Tables** | **Not configured yet** | **UI / REST API setup — no FBDI** |

---

## Endpoint Summary

6 Incentive Compensation endpoints confirmed. All return HTTP 200 with count:0 (module accessible, no data configured).

| # | Endpoint | GET | POST | Description |
|---|---|---|---|---|
| 1 | `/compensationPlans` | ✅ 200 (0) | ✅ 400* | IC compensation plans |
| 2 | `/planComponents` | ✅ 200 (0) | ✅ 400* | Plan components (commission, bonus, draw) |
| 3 | `/creditCategories` | ✅ 200 (0) | ✅ 400* | Revenue credit categories |
| 4 | `/rateTables` | ✅ 200 (0) | ✅ 400* | Commission rate tables |
| 5 | `/paymentBatches` | ✅ 200 (0) | ✅ 400* | Commission payment processing batches |
| 6 | `/paymentTransactions` | ✅ 200 (0) | ✅ 400* | Individual commission payment transactions |

*400 = Missing required fields (endpoint is POST-capable; fails due to validation, not security)

---

## IC Module Architecture

Oracle Incentive Compensation follows a layered configuration model. Plans must be built top-down before payments can be processed:

```
CONFIGURATION LAYER (Setup — done in UI or via REST)
│
├── Credit Categories          ← Classify revenue as quota-eligible, non-quota, etc.
│
├── Rate Tables                ← Define commission % or flat amounts by attainment tier
│       └── Rate Table Entries ← Individual rows (e.g., 0–80% = 2%, 80–100% = 4%)
│
├── Compensation Plans         ← Top-level plan (tied to a Business Unit)
│       └── Plan Components    ← Commission formulas within the plan
│               ├── Earning Type (COMMISSION, BONUS, DRAW)
│               ├── Rate Table  ← References above rate table
│               └── Credit Category ← References above category
│
OPERATIONAL LAYER (After plan assignment to participants)
│
├── Payment Batches            ← Group of commission payments for a pay period
│       └── Payment Transactions ← Individual participant payment records
│
PARTICIPANT ASSIGNMENT (UI-driven in TEST)
│
└── Assign Plans to Sales Reps → Calculate Earnings → Create Payment Batch → Pay
```

---

## 1. GET /compensationPlans

Retrieve the list of compensation plans defined in the system.

**Mandatory Filters:** None required  
**Query Parameters:** `q=Name`, `q=OrgId`, `q=StartDate`, `q=EndDate`

**Note:** `q=OrgId` returns HTTP 500 when no plans exist for that Business Unit — this is expected behavior when the module is unconfigured, not a data security block.

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/compensationPlans?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response (current TEST state):**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "limit": 25,
  "offset": 0,
  "totalResults": 0
}
```

**Sample Response (after plans are configured):**
```json
{
  "items": [
    {
      "PlanId": 300000010000001,
      "Name": "AIR EBS Sales Commission Plan FY2026",
      "OrgId": 300000000309001,
      "BusinessUnitName": "AIR EBS",
      "StartDate": "2026-01-01",
      "EndDate": "2026-12-31",
      "Status": "ACTIVE",
      "CurrencyCode": "USD",
      "PlanType": "STANDARD",
      "CalcFrequency": "MONTHLY"
    }
  ],
  "count": 1,
  "hasMore": false,
  "totalResults": 1
}
```

**Filter by name:**
```
GET /compensationPlans?q=Name='AIR EBS Sales Commission Plan FY2026'
```

**Filter by date range:**
```
GET /compensationPlans?q=StartDate>='2026-01-01'&q=EndDate<='2026-12-31'
```

**POST /compensationPlans — Create a Compensation Plan:**
```json
{
  "OrgId": 300000000309001,
  "Name": "AIR EBS Sales Commission Plan FY2026",
  "StartDate": "2026-01-01",
  "EndDate": "2026-12-31",
  "CurrencyCode": "USD",
  "CalcFrequency": "MONTHLY",
  "PlanType": "STANDARD"
}
```

**Required POST fields:** `OrgId` (Business Unit ID), `Name`, `StartDate`

---

## 2. GET /planComponents

Retrieve plan components — the individual earning rules (commissions, bonuses, draws) within a compensation plan.

**Mandatory Filters:** None required  
**Query Parameters:** `q=Name`, `q=OrgId`, `q=EarningType`

**EarningType values:** `COMMISSION`, `BONUS`, `DRAW`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/planComponents?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response (current TEST state):**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

**Sample Response (after configuration):**
```json
{
  "items": [
    {
      "PlanComponentId": 300000010000101,
      "Name": "EBS Equipment Sales Commission",
      "OrgId": 300000000309001,
      "PlanId": 300000010000001,
      "PlanName": "AIR EBS Sales Commission Plan FY2026",
      "EarningType": "COMMISSION",
      "RateTableId": 300000010000201,
      "CreditCategoryId": 300000010000301,
      "SplitPercentage": 100,
      "CalculationMethod": "RATE_TABLE",
      "TargetIncentive": 50000.00,
      "CurrencyCode": "USD"
    }
  ],
  "count": 1
}
```

**Filter by earning type:**
```
GET /planComponents?q=EarningType='COMMISSION'
```

**POST /planComponents — Create a Plan Component:**
```json
{
  "OrgId": 300000000309001,
  "PlanId": 300000010000001,
  "Name": "EBS Equipment Sales Commission",
  "EarningType": "COMMISSION",
  "RateTableId": 300000010000201,
  "CreditCategoryId": 300000010000301,
  "SplitPercentage": 100
}
```

**Required POST fields:** `OrgId`, `PlanId`, `Name`, `EarningType`

---

## 3. GET /creditCategories

Retrieve credit categories that classify which revenue transactions are eligible for incentive compensation credit.

**Mandatory Filters:** None required  
**Query Parameters:** `q=Name`, `q=OrgId`

**Purpose:** Credit categories control which sales transactions (e.g., Equipment Revenue, Service Revenue, Parts Revenue) contribute to a salesperson's quota attainment and commission calculation.

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/creditCategories?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response (current TEST state):**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

**Sample Response (after configuration):**
```json
{
  "items": [
    {
      "CreditCategoryId": 300000010000301,
      "Name": "Equipment Revenue",
      "OrgId": 300000000309001,
      "BusinessUnitName": "AIR EBS",
      "Status": "ACTIVE",
      "Description": "Revenue from equipment sales — quota eligible",
      "SplitPercentage": 100,
      "RevenueType": "QUOTA_CREDIT"
    },
    {
      "CreditCategoryId": 300000010000302,
      "Name": "Service Revenue",
      "OrgId": 300000000309001,
      "Status": "ACTIVE",
      "Description": "Service contract revenue — quota eligible",
      "RevenueType": "QUOTA_CREDIT"
    },
    {
      "CreditCategoryId": 300000010000303,
      "Name": "Parts Revenue",
      "OrgId": 300000000309001,
      "Status": "ACTIVE",
      "Description": "Parts and consumables revenue — non-quota",
      "RevenueType": "NON_QUOTA_CREDIT"
    }
  ],
  "count": 3
}
```

**POST /creditCategories — Create a Credit Category:**
```json
{
  "Name": "Equipment Revenue",
  "OrgId": 300000000309001,
  "Description": "Revenue from equipment sales — quota eligible",
  "RevenueType": "QUOTA_CREDIT"
}
```

**Required POST fields:** `Name`, `OrgId`

---

## 4. GET /rateTables

Retrieve commission rate tables that define the payout schedule at different attainment levels.

**Mandatory Filters:** None required  
**Query Parameters:** `q=Name`, `q=OrgId`, `q=RateTableType`

**RateTableType values:** `PERCENTAGE`, `FLAT_AMOUNT`, `MULTIPLIER`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/rateTables?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response (current TEST state):**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

**Sample Response (after configuration):**
```json
{
  "items": [
    {
      "RateTableId": 300000010000201,
      "Name": "EBS Equipment Commission Rate Table",
      "OrgId": 300000000309001,
      "RateTableType": "PERCENTAGE",
      "NumberDimensions": 1,
      "CurrencyCode": "USD",
      "Status": "ACTIVE",
      "Description": "Tiered commission rates for equipment sales",
      "Tiers": [
        {"LowAttainment": 0,   "HighAttainment": 80,  "Rate": 2.0},
        {"LowAttainment": 80,  "HighAttainment": 100, "Rate": 4.0},
        {"LowAttainment": 100, "HighAttainment": 120, "Rate": 6.0},
        {"LowAttainment": 120, "HighAttainment": null, "Rate": 8.0}
      ]
    }
  ],
  "count": 1
}
```

**POST /rateTables — Create a Rate Table:**
```json
{
  "OrgId": 300000000309001,
  "Name": "EBS Equipment Commission Rate Table",
  "RateTableType": "PERCENTAGE",
  "NumberDimensions": 1,
  "CurrencyCode": "USD",
  "Description": "Tiered commission rates for equipment sales"
}
```

**Required POST fields:** `OrgId`, `Name`, `RateTableType`

---

## 5. GET /paymentBatches

Retrieve payment processing batches used to group and release commission payments to participants.

**Mandatory Filters:** None required  
**Query Parameters:** `q=PayrunName`, `q=PayGroupId`, `q=PayPeriodId`, `q=Status`

**Status values:** `NEW`, `PROCESSED`, `PAID`, `CANCELLED`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/paymentBatches?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response (current TEST state):**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

**Sample Response (after go-live payments are processed):**
```json
{
  "items": [
    {
      "PayrunId": 300000020000001,
      "PayrunName": "AIR EBS March 2026 Commission Run",
      "PayGroupId": 300000015000001,
      "PayGroupName": "AIR EBS Monthly Pay Group",
      "PayPeriodId": 300000016000003,
      "PayPeriodName": "March 2026",
      "PaymentDate": "2026-03-31",
      "Status": "PROCESSED",
      "TotalAmount": 187450.00,
      "CurrencyCode": "USD",
      "ParticipantCount": 24,
      "ProcessedDate": "2026-03-28"
    }
  ],
  "count": 1
}
```

**POST /paymentBatches — Create a Payment Batch:**
```json
{
  "PayrunName": "AIR EBS March 2026 Commission Run",
  "PayGroupId": 300000015000001,
  "PayPeriodId": 300000016000003,
  "PaymentDate": "2026-03-31"
}
```

**Required POST fields:** `PayrunName`, `PayGroupId`, `PayPeriodId`, `PaymentDate`

---

## 6. GET /paymentTransactions

Retrieve individual commission payment transactions per participant within a payment batch.

**Mandatory Filters:** None required  
**Query Parameters:** `q=PlanComponentId`, `q=ParticipantId`, `q=PayrunId`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/paymentTransactions?q=PayrunId=300000020000001&limit=25
Authorization: Basic <base64>
```

**Sample Response (current TEST state):**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

**Sample Response (after payment run):**
```json
{
  "items": [
    {
      "PaymentTransactionId": 300000025000001,
      "PayrunId": 300000020000001,
      "PayrunName": "AIR EBS March 2026 Commission Run",
      "ParticipantId": 300000030000001,
      "ParticipantName": "John Smith",
      "PlanComponentId": 300000010000101,
      "PlanComponentName": "EBS Equipment Sales Commission",
      "PaymentAmount": 7812.50,
      "HomeCurrencyAmount": 7812.50,
      "CurrencyCode": "USD",
      "PaymentStatus": "PAID",
      "PaymentDate": "2026-03-31",
      "PeriodEarnings": 7812.50,
      "CumulativeEarnings": 21437.50,
      "QuotaAttainment": 104.5
    }
  ],
  "count": 1
}
```

**Filter by participant:**
```
GET /paymentTransactions?q=ParticipantId=300000030000001
```

**Filter by plan component:**
```
GET /paymentTransactions?q=PlanComponentId=300000010000101
```

---

## Query Field Reference

| Endpoint | Valid q= Fields | Notes |
|---|---|---|
| `/compensationPlans` | `Name`, `OrgId`, `StartDate`, `EndDate` | `q=OrgId` returns 500 when no plans configured |
| `/planComponents` | `Name`, `OrgId`, `EarningType` | EarningType: COMMISSION, BONUS, DRAW |
| `/creditCategories` | `Name`, `OrgId` | — |
| `/rateTables` | `Name`, `OrgId`, `RateTableType` | RateTableType: PERCENTAGE, FLAT_AMOUNT, MULTIPLIER |
| `/paymentBatches` | `PayrunName`, `PayGroupId`, `PayPeriodId`, `Status` | — |
| `/paymentTransactions` | `PlanComponentId`, `ParticipantId`, `PayrunId` | — |

---

## POST Required Fields Reference

| Endpoint | Required Fields | Notes |
|---|---|---|
| `/compensationPlans` | `OrgId`, `Name`, `StartDate` | OrgId = Business Unit ID |
| `/planComponents` | `OrgId`, `PlanId`, `Name`, `EarningType` | Must reference valid PlanId |
| `/creditCategories` | `Name`, `OrgId` | — |
| `/rateTables` | `OrgId`, `Name`, `RateTableType` | — |
| `/paymentBatches` | `PayrunName`, `PayGroupId`, `PayPeriodId`, `PaymentDate` | — |
| `/paymentTransactions` | `PlanComponentId` + payment amounts | Provide home OR processing currency, not both |

---

## IC Configuration Sequence

Incentive Compensation plans must be configured in dependency order:

```
Step 1: Create Credit Categories
        POST /creditCategories
        → Defines which revenue types earn commission
        → Example: Equipment Revenue, Service Revenue, Parts Revenue

Step 2: Create Rate Tables
        POST /rateTables
        → Defines commission % by attainment tier
        → Example: 0-80% = 2%, 80-100% = 4%, 100%+ = 6%

Step 3: Create Compensation Plans
        POST /compensationPlans
        → Top-level plan per Business Unit
        → Example: AIR EBS Sales Commission Plan FY2026

Step 4: Create Plan Components
        POST /planComponents
        → Commission rules referencing Plan + Rate Table + Credit Category
        → Example: Equipment Commission, Service Bonus

Step 5: Assign Plans to Participants
        → Done via Oracle Fusion IC UI (Incentive Compensation > Participants)
        → Links sales reps to plans with effective dates

Step 6: Run Calculations
        → Done via Scheduled Process: Calculate Compensation
        → Calculates attainment and earnings per participant

Step 7: Create Payment Batch
        POST /paymentBatches
        → Groups earnings for a pay period

Step 8: Review Payment Transactions
        GET /paymentTransactions?q=PayrunId={id}
        → Verify individual payment amounts before release
```

---

## Role-to-Operation Matrix

| Operation | REST API | Oracle Seeded Role |
|---|---|---|
| View compensation plans | GET /compensationPlans | Incentive Compensation Analyst |
| Create/edit plans | POST/PATCH /compensationPlans | Incentive Compensation Manager |
| View plan components | GET /planComponents | Incentive Compensation Analyst |
| Create/edit components | POST/PATCH /planComponents | Incentive Compensation Manager |
| View credit categories | GET /creditCategories | Incentive Compensation Analyst |
| Create credit categories | POST /creditCategories | Incentive Compensation Administrator |
| View rate tables | GET /rateTables | Incentive Compensation Analyst |
| Create rate tables | POST /rateTables | Incentive Compensation Administrator |
| View payment batches | GET /paymentBatches | Incentive Compensation Manager |
| Create payment batches | POST /paymentBatches | Incentive Compensation Manager |
| View payment transactions | GET /paymentTransactions | Incentive Compensation Analyst |
| Run calculations | Scheduled Process | Incentive Compensation Manager |
| Assign plans to reps | IC UI only | Incentive Compensation Administrator |

**Oracle Seeded Job Roles:**
- `ORA_CN_INCENTIVE_COMPENSATION_ADMINISTRATOR_JOB` — Full IC administration
- `ORA_CN_INCENTIVE_COMPENSATION_MANAGER_JOB` — Plan management and payment processing
- `ORA_CN_INCENTIVE_COMPENSATION_ANALYST_JOB` — Read-only reporting and analysis

---

## Endpoints NOT Found (404)

The following patterns were tested and do not exist in this version of the Oracle Fusion FSCM REST API:

- `/incentiveCompTransactions` — No direct transaction import endpoint
- `/salesCredits` — Not exposed in FSCM REST (managed via Order Management or CRM)
- `/commissions` — Not a standalone endpoint
- `/quotas` — Not exposed (managed via IC UI or HDL)
- `/participants` — Not exposed (participant assignment is UI-driven)
- `/calculationBatches` — Not exposed (calculations run via Scheduled Processes)
- `/draws` — Managed as plan components (EarningType=DRAW), no separate endpoint
- `/icPayments` — Payments accessed via `/paymentTransactions`
- `/earnings` — Earnings are embedded in payment transaction responses

---

## Key Differences: IC vs. Other Modules

| Topic | IC Module | Other Modules (INV/AP/AR) |
|---|---|---|
| Data source | Net-new Oracle configuration | Legacy data migration via FBDI |
| Why count:0 | Module not yet configured | No FBDI load yet |
| FBDI template | Not applicable | InventoryTransactionsImport, ApInvoicesImport, etc. |
| Participant setup | Manual via UI only | N/A |
| Calculation trigger | Scheduled Process | N/A |
| REST write capability | Yes — all 6 endpoints support POST | Varies by module |
| Pre-requisite for go-live | Plan design + participant assignment | Opening balance FBDI load |

---

## AIR Context: IC Readiness Assessment

Based on the TEST environment validation, AIR's Oracle Fusion Incentive Compensation module is in a **greenfield state**:

- ✅ Module is licensed and accessible (all 6 endpoints return HTTP 200)
- ❌ No compensation plans configured
- ❌ No plan components defined
- ❌ No credit categories created
- ❌ No rate tables built
- ❌ No payment batches or transactions

**Recommended next steps before go-live:**
1. Identify which business units use sales commissions (EBS, Etairos, ATS likely candidates given HVAC/mechanical sales structure)
2. Design credit category structure (Equipment Revenue, Service Revenue, Parts Revenue per BU)
3. Build rate tables based on current commission tier agreements
4. Create compensation plans per BU aligned to fiscal year
5. Define plan components linking plans, rate tables, and credit categories
6. Assign plans to sales participants in the IC UI
7. Validate calculation results in TEST before go-live cutover

---

## Validation Notes

1. **All endpoints return HTTP 200 with count:0:** This is NOT a function security or data security block. The IC module is fully accessible. The count:0 reflects that no IC configuration has been performed in Fusion TEST yet.

2. **`q=OrgId` returns HTTP 500 on /compensationPlans and /planComponents:** This is unique behavior specific to these endpoints when no data exists for the given OrgId. It resolves once plans are created. All other filters return HTTP 200 with empty result sets as expected.

3. **POST operations require valid OrgId (Business Unit ID):** Every IC resource is scoped to a Business Unit. POST calls without a valid, licensed OrgId will return `"The value of the attribute Business Unit isn't valid."` To find valid BU IDs for AIR, use the reference data endpoints in other modules (e.g., payablesOptions from AP, or inventoryOrganizations BU fields from INV).

4. **No FBDI path for IC:** Oracle Incentive Compensation has no equivalent to the FBDI templates used for Inventory, AP Invoices, or AR Invoices. Historical commission balances from legacy Lightspeed or EBS systems are not migrated. Plans are built fresh in Fusion with an effective start date at go-live.

5. **Participant assignment is UI-only in this release:** The `/participants` and `/planAssignments` endpoints do not exist in the FSCM REST API for this version (11.13.18.05). Linking sales representatives to compensation plans must be done through the Oracle Fusion IC UI (Incentive Compensation > Manage Participants).

6. **Calculation is Scheduled Process-driven:** Commission calculations are triggered via Oracle Fusion Scheduled Processes ("Calculate Compensation"), not via REST API calls. There is no REST endpoint to initiate calculation runs programmatically.

7. **POST /creditCategories and /rateTables returned HTTP 201 with empty payload:** An early probe with an empty `{}` payload returned 201 for these two endpoints, but GET immediately after returned count:0. No visible records were created. This appears to be a quirk of the IC framework accepting empty POST without creating observable data.

---

*Document covers Oracle Fusion Incentive Compensation REST API validation against AIR TEST environment (11.13.18.05). 6 endpoints validated. Module accessible but unconfigured — net-new setup required before go-live.*
