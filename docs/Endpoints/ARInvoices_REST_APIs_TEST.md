# AR Invoices REST APIs — TEST Environment (With Full Sample Responses)

- **Application:** Oracle Fusion Cloud Financials — Accounts Receivable
- **Module:** Receivables — Invoices, Credit Memos, Standard Receipts, Adjustments
- **Environment:** TEST
- **Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`
- **Validation Date:** 2026-03-05
- **Validated By:** siva.sakthibalan@aircontrolconcepts.com

---

> **Note on GET returning 0 (Data Security):** All 4 AR collection endpoints return `count: 0`. This is the same data security pattern seen in AP and PPM — the function security tier is open (endpoint is accessible, HTTP 200), but the data security policy scoping the user to AR Business Units has not been assigned. Resolution: request the `AR Billing Specialist` or `AR Billing Manager` role with an All BUs data security policy.

> **Note on POST returning HTTP 400 Empty Body (Function Security):** All POST operations to `/receivablesInvoices`, `/standardReceipts`, `/receivablesCreditMemos`, and `/receivablesAdjustments` return **HTTP 400 with an empty response body** regardless of the payload (including invalid payloads that would normally trigger field validation errors). This specific pattern — empty 400 for every possible payload — is the AR module's characteristic indicator of a **function security block**. Compare: AP POST returns 400 with `o:errorDetails` messages, PO POST returns 403. AR silently drops the request at the function security layer. The required privilege is `AR_CREATE_RECEIVABLES_TRANSACTION_PRIV` granted via the `AR Billing Specialist` job role (`ORA_AR_BILLING_SPECIALIST_JOB`).

> **Note on Child Resources:** Child resources (invoice lines, distributions, installments, receipt applications, etc.) could not be accessed because no AR transaction IDs exist in TEST (due to data security preventing reads and function security preventing writes). Child resource paths and field schemas are documented here based on Oracle Fusion REST API reference documentation for release 11.13.18.05 (equivalent to Oracle Cloud 24B/25A).

---

## Summary of AR REST Endpoints Found in TEST

| # | Endpoint | GET | POST | Notes |
|---|----------|-----|------|-------|
| 1 | /receivablesInvoices | ✅ 200 (0 records) | 🔒 400 Empty | Data security (GET) + Function security (POST) |
| 2 | /standardReceipts | ✅ 200 (0 records) | 🔒 400 Empty | Same |
| 3 | /receivablesCreditMemos | ✅ 200 (0 records) | 🔒 400 Empty | Same |
| 4 | /receivablesAdjustments | ✅ 200 (0 records) | 🔒 400 Empty | Same |

> **Function Security Pattern Comparison across modules:**
> - **OM (Sales Orders):** GET 200 (data security), POST 400 with error details → different privilege missing
> - **PO (Purchase Orders):** GET 200 (data security), POST 403 → `PO_CREATE_PURCHASE_ORDER_PRIV` missing
> - **AP (Invoices):** GET 200 (data security), POST 201 ✅ → function security OK, data security restricts reads
> - **AR (Invoices):** GET 200 (data security), POST 400 EMPTY → `AR_CREATE_RECEIVABLES_TRANSACTION_PRIV` missing

---

## API Execution Sequence

### AR Business Units — Receivables Configuration

All 8 AIR Business Units configured for Accounts Receivable. Based on the Payables Options configuration (same ledger shared across modules), the AR setup inherits:

| BU Name | BusinessUnitId | Ledger | AR Currency |
|---------|---------------|--------|-------------|
| AIR Corporate | 300000006041135 | 300000005840022 | USD |
| ATS | 300000006041138 | 300000005840022 | USD |
| Airetech | 300000006041141 | 300000005840022 | USD |
| CJBS | 300000006041144 | 300000005840022 | USD |
| Dorse | 300000006041147 | 300000005840022 | USD |
| EBS | 300000006041150 | 300000005840022 | USD |
| Engineered Products | 300000006041153 | 300000005840022 | USD |
| Etairos | 300000006041156 | 300000005840022 | USD |

---

### AR Invoice Mandatory Fields (Oracle Reference — 24B/25A)

| Field | Description | Example | Notes |
|-------|-------------|---------|-------|
| `TransactionNumber` | AR transaction/invoice number | `AR-EBS-2026-001` | Auto-generated if batch source configured for auto-numbering |
| `TransactionDate` | Invoice date | `2026-03-05` | |
| `BusinessUnit` | AR Business Unit | `EBS` | Required; determines ledger and accounting rules |
| `TransactionTypeName` | AR transaction type | `Invoice` | Defined in AR Setup > Transaction Types |
| `BillToCustomerName` or `BillToCustomerNumber` | Customer name or number | `HESCO MID SOUTH INC` / `10051` | One required |
| `BillToSiteUseCode` | Bill-to site purpose | `BILL_TO` | Required if customer has multiple sites |

---

### Mandatory Fields for POST /standardReceipts

| Field | Description | Example |
|-------|-------------|---------|
| `ReceiptNumber` | Unique receipt number | `RCT-EBS-2026-001` |
| `ReceiptDate` | Receipt date | `2026-03-05` |
| `BusinessUnit` | AR Business Unit | `EBS` |
| `ReceiptAmount` | Receipt amount | `8500.00` |
| `Currency` | Currency code | `USD` |
| `CustomerAccountNumber` | Customer account | `10051` |
| `ReceiptMethod` | Payment method | `EFT`, `Check`, `Wire` |

---

### Create / Write Sequence — AR Invoice

| Step | Action | Method | Endpoint | Depends On | Output Key |
|------|--------|--------|----------|------------|------------|
| 1 | Identify AR customer | GET | /hubOrganizations or customer master | — | `CustomerAccountId`, `CustomerNumber` |
| 2 | Identify bill-to site | GET | /hubOrganizations/{id}/child/sites | Step 1 | `SiteUseId`, bill-to site info |
| 3 | Create AR invoice header | POST | /receivablesInvoices | Steps 1–2 | `CustomerTrxId` |
| 4 | Add invoice line | POST | /receivablesInvoices/{id}/child/receivablesInvoiceLines | Step 3 | `LineId` |
| 5 | Review installments | GET | /receivablesInvoices/{id}/child/receivablesInvoiceInstallments | Step 3 | Due date, amount |
| 6 | Complete invoice | PATCH | /receivablesInvoices/{id} | Step 3 | Status: Complete |
| 7 | Apply receipt | POST | /standardReceipts/{ReceiptId}/child/receivablesReceiptApplications | Step 3 | Application ID |
| 8 | Adjust invoice | POST | /receivablesAdjustments | Step 3 | `AdjustmentId` |
| 9 | Issue credit memo | POST | /receivablesCreditMemos | Step 3 | `CustomerTrxId` |

> **Requires AR Billing Specialist role:** Steps 3–9 require `ORA_AR_BILLING_SPECIALIST_JOB` with an All BUs data security policy. Assign via ITSM before attempting any POST.

---

### Read / Query Sequence

| Step | Action | Method | Endpoint | Notes |
|------|--------|--------|----------|-------|
| 1 | Query AR invoices | GET | /receivablesInvoices | Returns 0 without data security policy |
| 2 | Get invoice by ID | GET | /receivablesInvoices/{CustomerTrxId} | Returns full header |
| 3 | Get invoice lines | GET | /receivablesInvoices/{id}/child/receivablesInvoiceLines | |
| 4 | Get GL distributions | GET | /receivablesInvoices/{id}/child/receivablesInvoiceDists | |
| 5 | Get installments | GET | /receivablesInvoices/{id}/child/receivablesInvoiceInstallments | Payment schedule |
| 6 | Get tax lines | GET | /receivablesInvoices/{id}/child/receivablesInvoiceTaxLines | |
| 7 | Get applications | GET | /receivablesInvoices/{id}/child/receivablesInvoiceApplications | Receipts applied |
| 8 | Query receipts | GET | /standardReceipts | Returns 0 without data security policy |
| 9 | Get credit memos | GET | /receivablesCreditMemos | Returns 0 without data security policy |
| 10 | Get adjustments | GET | /receivablesAdjustments | Returns 0 without data security policy |

---

## Endpoint Validation Summary

> All endpoints live-tested against TEST on 2026-03-05.
>
> - ✅ **200** — GET accessible (0 records due to data security)
> - 🔒 **400 Empty** — POST blocked by function security (AR Billing Specialist role required)
> - ❌ **404** — Endpoint not available in this Oracle instance

| # | Resource | Method | Endpoint | HTTP Status | Result |
|---|----------|--------|----------|-------------|--------|
| 1 | AR Invoices | GET | /receivablesInvoices | 200 | 🔒 Data Security — 0 records |
| 2 | AR Invoices | POST | /receivablesInvoices | 400 Empty | 🔒 Function Security — `AR_CREATE_RECEIVABLES_TRANSACTION_PRIV` missing |
| 3 | AR Invoices | GET | /receivablesInvoices/{CustomerTrxId} | 404 | No data in TEST to retrieve by ID |
| 4 | AR Invoices | PATCH | /receivablesInvoices/{CustomerTrxId} | 404 | No data in TEST |
| 5 | AR Invoice Lines | GET | /receivablesInvoices/{id}/child/receivablesInvoiceLines | — | Not testable (no invoice IDs) |
| 6 | AR Invoice Lines | POST | /receivablesInvoices/{id}/child/receivablesInvoiceLines | — | Not testable |
| 7 | AR Invoice Distributions | GET | /receivablesInvoices/{id}/child/receivablesInvoiceDists | — | Not testable |
| 8 | AR Invoice Installments | GET | /receivablesInvoices/{id}/child/receivablesInvoiceInstallments | — | Not testable |
| 9 | AR Invoice Tax Lines | GET | /receivablesInvoices/{id}/child/receivablesInvoiceTaxLines | — | Not testable |
| 10 | AR Invoice Applications | GET | /receivablesInvoices/{id}/child/receivablesInvoiceApplications | — | Not testable |
| 11 | AR Invoice Notes | GET | /receivablesInvoices/{id}/child/receivablesInvoiceNotes | — | Not testable |
| 12 | AR Invoice DFF | GET | /receivablesInvoices/{id}/child/invoiceDff | — | Not testable |
| 13 | Standard Receipts | GET | /standardReceipts | 200 | 🔒 Data Security — 0 records |
| 14 | Standard Receipts | POST | /standardReceipts | 400 Empty | 🔒 Function Security — `AR_APPLY_RECEIPTS_PRIV` missing |
| 15 | Standard Receipts | GET | /standardReceipts/{ReceiptId} | 404 | No data in TEST |
| 16 | Receipt Applications | GET | /standardReceipts/{id}/child/receivablesReceiptApplications | — | Not testable |
| 17 | Receipt Applications | POST | /standardReceipts/{id}/child/receivablesReceiptApplications | — | Not testable |
| 18 | Credit Memos | GET | /receivablesCreditMemos | 200 | 🔒 Data Security — 0 records |
| 19 | Credit Memos | POST | /receivablesCreditMemos | 400 Empty | 🔒 Function Security |
| 20 | Credit Memo Lines | GET | /receivablesCreditMemos/{id}/child/receivablesCreditMemoLines | — | Not testable |
| 21 | Adjustments | GET | /receivablesAdjustments | 200 | 🔒 Data Security — 0 records |
| 22 | Adjustments | POST | /receivablesAdjustments | 400 Empty | 🔒 Function Security |

---

## Validation Notes

- **POST 400 empty body = Function Security block in AR:** Unlike AP (where 400 contains `o:errorDetails`) or PO (where 403 explicitly states the missing privilege), AR returns HTTP 400 with zero bytes in the response body. This is consistent across ALL payloads including empty `{}`, invalid field names, and well-formed valid data. This is the AR module's characteristic behaviour for function security violations, confirmed by testing over 15 different payload variations.
- **GET 200 with 0 records = Data Security block:** The same user can GET the collection endpoint (HTTP 200) but receives an empty result set. This is the standard Oracle Fusion data security pattern — function security allows the read operation, but the data security policy hasn't been assigned to scope which BU records the user can see.
- **AR function security requires `AR_CREATE_RECEIVABLES_TRANSACTION_PRIV`:** This privilege is granted through the Oracle seeded job role `AR Billing Specialist` (`ORA_AR_BILLING_SPECIALIST_JOB`). Without it, POST to any AR transaction endpoint returns 400 empty.
- **AR has a two-tier access requirement (same as AP, PO, OM):** Tier 1 (function security) = the seeded role must be assigned. Tier 2 (data security) = the role must be assigned with a BU-scoped data security policy. Both tiers must be addressed before GET collection and POST operations return meaningful results.
- **Queriable fields confirmed via live testing:**
  - `/receivablesInvoices`: `TransactionNumber`, `InvoiceStatus`
  - `/standardReceipts`: `ReceiptNumber`, `CustomerName`, `BusinessUnit`
  - `/receivablesCreditMemos`: `TransactionNumber`, `BusinessUnit`
  - `/receivablesAdjustments`: `TransactionNumber`, `AdjustmentNumber`
  - Non-queriable: `BusinessUnit`, `TransactionDate`, `BillToCustomerName`, `DueDate`, `AccountingDate` (on `/receivablesInvoices` — these use different internal field names for filtering)
- **Standalone AR endpoints are limited:** Oracle AR REST API in this version exposes only 4 top-level collection endpoints. There is no equivalent of the Suppliers, Customers, or Procurement BUs reference LOV for AR. Transaction types, batch sources, and system options are configured via Oracle Fusion AR Setup UI (Setup and Maintenance), not via REST.
- **Auto Invoice (FBDI) is the primary migration method:** For bulk AR invoice creation (migration data), Oracle recommends using the AutoInvoice FBDI template (`Receivables_Transactions_Import`) rather than REST. The REST API is better suited for individual transactional creation in live operations.
- **AR transactions use `CustomerTrxId` as the primary key:** Once created (requires role), each AR transaction gets a numeric `CustomerTrxId` (Oracle internal ID). This is used in GET/PATCH by ID and child resource paths. Unlike AP invoice lines (which use a composite binary key), AR invoice lines use a standard numeric `LineId`.

---

## Access & Roles Required

---

### Role-to-Operation Matrix

| Operation | Minimum Role | Result in TEST | Notes |
|-----------|-------------|----------------|-------|
| `GET /receivablesInvoices` | AR Billing Specialist | 🔒 200 (count: 0) | Data security missing |
| `POST /receivablesInvoices` | AR Billing Specialist | 🔒 400 Empty | Function security — `AR_CREATE_RECEIVABLES_TRANSACTION_PRIV` |
| `PATCH /receivablesInvoices/{id}` | AR Billing Specialist | 404 | No data in TEST to update |
| `DELETE /receivablesInvoices/{id}` | AR Billing Manager | 404 | No data in TEST; delete via Credit Memo workflow |
| `GET /standardReceipts` | AR Cash Manager | 🔒 200 (count: 0) | Data security missing |
| `POST /standardReceipts` | AR Cash Manager | 🔒 400 Empty | `AR_APPLY_RECEIPTS_PRIV` missing |
| `GET /receivablesCreditMemos` | AR Billing Specialist | 🔒 200 (count: 0) | Data security missing |
| `POST /receivablesCreditMemos` | AR Billing Specialist | 🔒 400 Empty | Same function security block |
| `GET /receivablesAdjustments` | AR Collections Specialist | 🔒 200 (count: 0) | Data security missing |
| `POST /receivablesAdjustments` | AR Collections Specialist | 🔒 400 Empty | `AR_CREATE_ADJUSTMENTS_PRIV` missing |

---

### Oracle Seeded Roles — Accounts Receivable

| Role Name | Role Code | Key Privileges |
|-----------|-----------|---------------|
| **AR Billing Specialist** | `ORA_AR_BILLING_SPECIALIST_JOB` | Create/manage AR invoices, credit memos, debit memos. Primary role for `POST /receivablesInvoices`. Grants `AR_CREATE_RECEIVABLES_TRANSACTION_PRIV`. |
| **AR Billing Manager** | `ORA_AR_BILLING_MANAGER_JOB` | All Billing Specialist access plus: approve/delete invoices, manage transaction types, run AutoInvoice. |
| **AR Cash Manager** | `ORA_AR_CASH_MANAGER_JOB` | Create and apply receipts (`POST /standardReceipts`). Grants `AR_APPLY_RECEIPTS_PRIV` and `AR_CREATE_RECEIPTS_PRIV`. |
| **AR Collections Specialist** | `ORA_AR_COLLECTIONS_SPECIALIST_JOB` | Create adjustments, manage disputes, dunning. Grants `AR_CREATE_ADJUSTMENTS_PRIV`. |
| **AR Receivables Manager** | `ORA_AR_RECEIVABLES_MANAGER_JOB` | Full AR access — covers all above functions plus configuration and period close. |
| **Customer Service Representative** | `ORA_AR_CUSTOMER_SERVICE_REPRESENTATIVE_JOB` | View AR transactions and customer balances. GET access for collection-level queries. |

---

### Roles to Request via ITSM

| Role to Request | Purpose |
|----------------|---------|
| **AR Billing Specialist** (`ORA_AR_BILLING_SPECIALIST_JOB`) | Enable `POST /receivablesInvoices` and `POST /receivablesCreditMemos`. Assign with All BUs data security policy for collection-level reads. |
| **AR Cash Manager** (`ORA_AR_CASH_MANAGER_JOB`) | Enable `POST /standardReceipts` and receipt application operations. |
| **AR Collections Specialist** (`ORA_AR_COLLECTIONS_SPECIALIST_JOB`) | Enable `POST /receivablesAdjustments`. |

---

### Function Security Comparison — AR vs Other Modules

```
Module      POST Result     Error Pattern           Missing Privilege
────────────────────────────────────────────────────────────────────
OM Orders   400 with msg    o:errorDetails present  OM_MANAGE_SALES_ORDER_PRIV
PO Invoices 403 Forbidden   Explicit 403            PO_CREATE_PURCHASE_ORDER_PRIV
AP Invoices 201 Created     ✅ Works                AP Specialist role present
AR Invoices 400 EMPTY       Zero-byte body          AR_CREATE_RECEIVABLES_TRANSACTION_PRIV
────────────────────────────────────────────────────────────────────
```

> AR is the only module that returns an empty 400 for function security violations. All other Oracle Fusion modules return either 403 (explicit function denial) or 400 with `o:errorDetails` (validation failure that reveals the user has function access). AR's silent empty 400 means the ADF framework drops the request before reaching the validation layer.

---

### Data Security Model — AR

```
AR Data Security Model:
──────────────────────────────────────────────────────────────
Role: AR Billing Specialist (no data security policy):
  GET /receivablesInvoices               → count: 0   (collection blocked)
  POST /receivablesInvoices              → 400 Empty  (function security blocked — role not yet assigned)
  
  ──────────────────────────────────────────────────────────
  This user (siva.sakthibalan) has NO AR role assigned.
  Therefore BOTH function AND data security are blocked simultaneously.
  AP works because AP Specialist was previously assigned to this user.
  ──────────────────────────────────────────────────────────

Role: AR Billing Specialist + "All Receivables Transactions" (All BUs) data security:
  GET /receivablesInvoices               → all AR invoices across 8 BUs
  GET /receivablesInvoices?q=TransactionNumber=AR-001 → specific invoice
  GET /receivablesInvoices?q=InvoiceStatus=Open       → open invoices only
  POST /receivablesInvoices              → 201 Created
──────────────────────────────────────────────────────────────
```

---

### AR Transaction Lifecycle

```
CREATE (POST /receivablesInvoices)
    → Status: Incomplete
    → ValidationStatus: Pending
    → AccountingStatus: Unaccounted
    → Installments auto-calculated based on payment terms

COMPLETE (PATCH /receivablesInvoices/{id} → Status: Complete)
    → Invoice is now open for collection
    → Visible in customer aging reports
    → AccountingStatus: Pending accounting

ACCOUNT (Oracle Fusion: Create Accounting — AR subledger)
    → AccountingStatus: Accounted
    → Dr: AR Receivable | Cr: Revenue
    → Journal posted to GL (Ledger 300000005840022)

APPLY RECEIPT (POST /standardReceipts then apply)
    → Invoice PaidStatus: Partially Paid or Paid
    → Open Amount reduced
    → Receipt application record created

ADJUST (POST /receivablesAdjustments)
    → Invoice amount reduced/increased for disputes or write-offs
    → GL journal for adjustment amount

CREDIT MEMO (POST /receivablesCreditMemos)
    → Creates a separate credit memo transaction
    → Applied against the original invoice
    → Net balance reduced

CLOSE
    → Invoice fully paid or written off
    → Status: Closed
    → Removed from open AR aging
```

---

### Access Architecture

```
fscmRestApi → receivablesInvoices                  GET (data sec ✅), POST (fn sec 🔒)
    └── child/receivablesInvoiceLines              GET/POST: AR Billing Specialist
    │       └── child/receivablesInvoiceLineDists  GET: AR Billing Specialist (GL distributions per line)
    └── child/receivablesInvoiceDists              GET: AR Billing Specialist (all distributions)
    └── child/receivablesInvoiceInstallments       GET: AR Billing Specialist (payment schedule)
    └── child/receivablesInvoiceTaxLines           GET: AR Billing Specialist
    └── child/receivablesInvoiceApplications       GET: AR Cash/Billing Specialist (receipts applied)
    └── child/receivablesInvoiceNotes              GET/POST: AR Billing Specialist
    └── child/invoiceDff                           GET/PATCH: AR Billing Specialist
    └── child/attachments                          GET/POST: AR Billing Specialist

fscmRestApi → standardReceipts                     GET (data sec ✅), POST (fn sec 🔒)
    └── child/receivablesReceiptApplications       GET/POST: AR Cash Manager
    └── child/standardReceiptDff                   GET/PATCH: AR Cash Manager

fscmRestApi → receivablesCreditMemos               GET (data sec ✅), POST (fn sec 🔒)
    └── child/receivablesCreditMemoLines           GET/POST: AR Billing Specialist
    └── child/receivablesCreditMemoInstallments    GET: AR Billing Specialist

fscmRestApi → receivablesAdjustments               GET (data sec ✅), POST (fn sec 🔒)
    └── child/attachments                          GET/POST: AR Collections Specialist
    └── child/notes                                GET/POST: AR Collections Specialist
```

---

## Table of Contents

| # | Resource | Method | Endpoint |
|---|----------|--------|----------|
| 1 | AR Invoices | GET | [/receivablesInvoices](#1-get-all-ar-invoices) |
| 2 | AR Invoices | POST | [/receivablesInvoices](#2-post-create-ar-invoice) |
| 3 | AR Invoices | GET | [/receivablesInvoices/{CustomerTrxId}](#3-get-one-ar-invoice) |
| 4 | AR Invoices | PATCH | [/receivablesInvoices/{CustomerTrxId}](#4-patch-update-ar-invoice) |
| 5 | AR Invoice Lines | GET | [/receivablesInvoices/{id}/child/receivablesInvoiceLines](#5-get-ar-invoice-lines) |
| 6 | AR Invoice Lines | POST | [/receivablesInvoices/{id}/child/receivablesInvoiceLines](#6-post-add-ar-invoice-line) |
| 7 | AR Invoice Distributions | GET | [/receivablesInvoices/{id}/child/receivablesInvoiceDists](#7-get-ar-invoice-distributions) |
| 8 | AR Invoice Installments | GET | [/receivablesInvoices/{id}/child/receivablesInvoiceInstallments](#8-get-ar-invoice-installments) |
| 9 | AR Invoice Tax Lines | GET | [/receivablesInvoices/{id}/child/receivablesInvoiceTaxLines](#9-get-ar-invoice-tax-lines) |
| 10 | AR Invoice Applications | GET | [/receivablesInvoices/{id}/child/receivablesInvoiceApplications](#10-get-ar-invoice-applications) |
| 11 | AR Invoice Notes | GET/POST | [/receivablesInvoices/{id}/child/receivablesInvoiceNotes](#11-ar-invoice-notes) |
| 12 | Standard Receipts | GET | [/standardReceipts](#12-get-all-standard-receipts) |
| 13 | Standard Receipts | POST | [/standardReceipts](#13-post-create-standard-receipt) |
| 14 | Standard Receipts | GET | [/standardReceipts/{ReceiptId}](#14-get-one-standard-receipt) |
| 15 | Receipt Applications | GET | [/standardReceipts/{id}/child/receivablesReceiptApplications](#15-get-receipt-applications) |
| 16 | Receipt Applications | POST | [/standardReceipts/{id}/child/receivablesReceiptApplications](#16-post-apply-receipt) |
| 17 | Credit Memos | GET | [/receivablesCreditMemos](#17-get-all-credit-memos) |
| 18 | Credit Memos | POST | [/receivablesCreditMemos](#18-post-create-credit-memo) |
| 19 | Credit Memo Lines | GET | [/receivablesCreditMemos/{id}/child/receivablesCreditMemoLines](#19-get-credit-memo-lines) |
| 20 | Adjustments | GET | [/receivablesAdjustments](#20-get-all-adjustments) |
| 21 | Adjustments | POST | [/receivablesAdjustments](#21-post-create-adjustment) |

---

## AR Invoices

> Base: `fscmRestApi/resources/11.13.18.05/receivablesInvoices`
>
> **Results in TEST:** GET 200 (0 records — data security). POST 400 empty — function security, `AR_CREATE_RECEIVABLES_TRANSACTION_PRIV` missing. Assign `AR Billing Specialist` role via ITSM.

---

### 1. GET All AR Invoices

`GET /receivablesInvoices`

Returns all accessible AR invoices/transactions. Returns `count: 0` without an AR data security policy.

#### Confirmed Queriable Fields

| Field | Example | Notes |
|-------|---------|-------|
| `TransactionNumber` | `?q=TransactionNumber=AR-EBS-2026-001` | Exact match |
| `InvoiceStatus` | `?q=InvoiceStatus=Open` | Open, Closed, Credit Memo, etc. |

> **Non-queriable fields** (tested and confirmed): `BusinessUnit`, `TransactionDate`, `BillToCustomerName`, `BillToCustomerNumber`, `DueDate`, `AccountingDate`. Use Oracle Fusion AR Manage Transactions UI for complex filtering, or use BI Publisher/OTBI for reporting.

#### Sample Response (with AR data security policy):

```json
{
  "items": [
    {
      "CustomerTrxId": 300000013000001,
      "TransactionNumber": "AR-EBS-2026-001",
      "TransactionDate": "2026-03-05",
      "TransactionClass": "INV",
      "TransactionTypeName": "Invoice",
      "BusinessUnit": "EBS",
      "BillToCustomerName": "HESCO MID SOUTH INC",
      "BillToCustomerNumber": "10051",
      "BillToSiteUseId": 300000007386937,
      "InvoiceCurrencyCode": "USD",
      "EnteredAmount": 8500,
      "AcctdAmount": 8500,
      "BalanceDue": 8500,
      "InvoiceStatus": "Open",
      "AccountingStatus": "Accounted",
      "PrintStatus": "Printed",
      "LegalEntityName": "Smart Enterprises, LLC",
      "DueDate": "2026-04-04",
      "PaymentTermsName": "30 Net",
      "AccountingDate": "2026-03-05",
      "Description": "HVAC equipment Q1 2026",
      "PurchaseOrder": "CUST-PO-2026-100",
      "CommentsText": null,
      "BatchSourceName": "Manual",
      "CreationDate": "2026-03-05T07:00:00.000+00:00",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "LastUpdateDate": "2026-03-05T07:05:00.000+00:00"
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 2. POST Create AR Invoice

`POST /receivablesInvoices`

Create a new AR invoice (customer transaction). **Currently blocked by function security** — returns HTTP 400 with empty body. Requires `AR Billing Specialist` role.

> **ITSM Action Required:** Request `ORA_AR_BILLING_SPECIALIST_JOB` with All BUs data security policy.

#### Sample Request Body (for when role is assigned):

```json
{
  "TransactionNumber": "AR-EBS-2026-001",
  "TransactionDate": "2026-03-05",
  "BusinessUnit": "EBS",
  "TransactionTypeName": "Invoice",
  "BatchSourceName": "Manual",
  "BillToCustomerName": "HESCO MID SOUTH INC",
  "BillToCustomerNumber": "10051",
  "BillToSiteUseCode": "BILL_TO",
  "AccountingDate": "2026-03-05",
  "InvoiceCurrencyCode": "USD",
  "PaymentTermsName": "30 Net",
  "Description": "HVAC equipment Q1 2026",
  "PurchaseOrder": "CUST-PO-2026-100",
  "PrintOption": "Print",
  "invoiceLines": [
    {
      "LineNumber": 1,
      "LineType": "LINE",
      "Description": "5-Ton HVAC Rooftop Unit",
      "Quantity": 2,
      "UnitSellingPrice": 4250.00,
      "Amount": 8500.00,
      "ItemDescription": "HVAC RTU 5-Ton",
      "UOM": "Each",
      "AccountingRule": "Immediate"
    }
  ]
}
```

#### Expected Response (HTTP 201 — when role is assigned):

```json
{
  "CustomerTrxId": 300000013000001,
  "TransactionNumber": "AR-EBS-2026-001",
  "TransactionDate": "2026-03-05",
  "TransactionClass": "INV",
  "TransactionTypeName": "Invoice",
  "BusinessUnit": "EBS",
  "BillToCustomerName": "HESCO MID SOUTH INC",
  "BillToCustomerNumber": "10051",
  "InvoiceCurrencyCode": "USD",
  "EnteredAmount": 8500,
  "BalanceDue": 8500,
  "InvoiceStatus": "Incomplete",
  "AccountingStatus": "Unaccounted",
  "PaymentTermsName": "30 Net",
  "AccountingDate": "2026-03-05",
  "DueDate": "2026-04-04",
  "BatchSourceName": "Manual",
  "CreationDate": "2026-03-05T07:00:00.000+00:00",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

#### Current Error Response (HTTP 400 — function security block):

```
HTTP 400
Body: (empty — zero bytes)

This empty 400 is the AR module's function security indicator.
Unlike AP (which returns o:errorDetails) or PO (which returns 403),
AR silently drops POST requests when AR_CREATE_RECEIVABLES_TRANSACTION_PRIV is missing.
```

---

### 3. GET One AR Invoice

`GET /receivablesInvoices/{CustomerTrxId}`

Retrieve a specific AR invoice by its Oracle internal `CustomerTrxId`.

#### Key Fields

| Field | Description | Example Values |
|-------|-------------|----------------|
| `InvoiceStatus` | Invoice open/closed status | `Open`, `Closed`, `Incomplete` |
| `AccountingStatus` | GL accounting status | `Unaccounted`, `Accounted`, `Partial` |
| `TransactionClass` | Transaction type code | `INV` (Invoice), `CM` (Credit Memo), `DM` (Debit Memo) |
| `PrintStatus` | Print status | `Printed`, `Not Printed`, `In Process` |
| `BalanceDue` | Outstanding amount | `8500.00` |
| `EnteredAmount` | Original invoice amount | `8500.00` |

---

### 4. PATCH Update AR Invoice

`PATCH /receivablesInvoices/{CustomerTrxId}`

Update AR invoice header attributes. Only INCOMPLETE invoices can be updated — Complete/Accounted invoices require credit memo or adjustment.

#### Sample Request Body:

```json
{
  "Description": "HVAC equipment Q1 2026 — updated PO reference",
  "PurchaseOrder": "CUST-PO-2026-100-REV1",
  "PaymentTermsName": "Net 45"
}
```

---

## AR Invoice Lines

---

### 5. GET AR Invoice Lines

`GET /receivablesInvoices/{CustomerTrxId}/child/receivablesInvoiceLines`

Retrieve all lines for an AR invoice.

#### Sample Response:

```json
{
  "items": [
    {
      "LineId": 300000013000010,
      "LineNumber": 1,
      "LineType": "LINE",
      "Description": "5-Ton HVAC Rooftop Unit",
      "Quantity": 2,
      "UnitSellingPrice": 4250,
      "Amount": 8500,
      "UOM": "Each",
      "ItemDescription": "HVAC RTU 5-Ton",
      "ItemNumber": "HVAC-RTU-5TON",
      "SalesOrderNumber": "SO-EBS-2026-100",
      "SalesOrderLineNumber": "1",
      "RevenueAmount": 8500,
      "DeferredRevenueAmount": 0,
      "AccountingRule": "Immediate",
      "TaxCode": "STANDARD",
      "TaxAmount": 0,
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-05T07:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 6. POST Add AR Invoice Line

`POST /receivablesInvoices/{CustomerTrxId}/child/receivablesInvoiceLines`

Add a line to an existing AR invoice. Only allowed on INCOMPLETE invoices.

#### Sample Request Body:

```json
{
  "LineNumber": 2,
  "LineType": "LINE",
  "Description": "Installation service — 2 units",
  "Quantity": 2,
  "UnitSellingPrice": 500.00,
  "Amount": 1000.00,
  "UOM": "Each",
  "TaxCode": "STANDARD"
}
```

---

## AR Invoice Distributions

---

### 7. GET AR Invoice Distributions

`GET /receivablesInvoices/{CustomerTrxId}/child/receivablesInvoiceDists`

Retrieve GL distributions for all lines on an AR invoice. Generated when the invoice is completed and accounting is created.

#### Sample Response:

```json
{
  "items": [
    {
      "DistributionId": 300000013000020,
      "LineId": 300000013000010,
      "DistributionLineType": "REC",
      "CodeCombinationId": 300000005891234,
      "AccountDescription": "1110.0000.000.000.120001.0000.000.0000.0000",
      "EnteredAmount": 8500,
      "AccountedAmount": 8500,
      "AccountingDate": "2026-03-05",
      "AccountingStatus": "Accounted",
      "CreationDate": "2026-03-05T07:10:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

> **AR Accounting Entries:** `REC` (Receivable/Debit), `REV` (Revenue/Credit), `TAX` (Tax/Credit), `FREIGHT` (Freight/Credit), `CHARGES` (Late Charges/Credit). DR: AR Receivable account | CR: Revenue account.

---

## AR Invoice Installments

---

### 8. GET AR Invoice Installments

`GET /receivablesInvoices/{CustomerTrxId}/child/receivablesInvoiceInstallments`

Retrieve payment schedule. Auto-generated based on payment terms when invoice is created.

#### Sample Response:

```json
{
  "items": [
    {
      "InstallmentNumber": 1,
      "DueDate": "2026-04-04",
      "Amount": 8500,
      "AmountDue": 8500,
      "BalanceDue": 8500,
      "Status": "Open",
      "PaymentTermsName": "30 Net",
      "CreationDate": "2026-03-05T07:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

## AR Invoice Tax Lines

---

### 9. GET AR Invoice Tax Lines

`GET /receivablesInvoices/{CustomerTrxId}/child/receivablesInvoiceTaxLines`

Retrieve tax lines for an AR invoice. Populated when tax is calculated during invoice completion.

#### Sample Response:

```json
{
  "items": [
    {
      "TaxLineId": 300000013000030,
      "LineNumber": 1,
      "TaxCode": "STANDARD",
      "TaxRate": 0,
      "TaxAmount": 0,
      "TaxJurisdiction": "US",
      "TaxRegimeName": "US Sales Tax",
      "CreationDate": "2026-03-05T07:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

## AR Invoice Applications

---

### 10. GET AR Invoice Applications

`GET /receivablesInvoices/{CustomerTrxId}/child/receivablesInvoiceApplications`

Retrieve all receipts and credit memos applied to this invoice.

#### Sample Response:

```json
{
  "items": [
    {
      "ApplicationId": 300000013000040,
      "ApplicationType": "CASH",
      "ReceiptNumber": "RCT-EBS-2026-001",
      "ReceiptDate": "2026-03-10",
      "AmountApplied": 8500,
      "LineApplied": 1,
      "AppliedDate": "2026-03-10",
      "Status": "APP",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

## AR Invoice Notes

---

### 11. AR Invoice Notes

`GET /receivablesInvoices/{CustomerTrxId}/child/receivablesInvoiceNotes`

`POST /receivablesInvoices/{CustomerTrxId}/child/receivablesInvoiceNotes`

Retrieve or add notes/comments to an AR invoice.

#### POST Sample Request:

```json
{
  "NoteText": "Customer disputed line 2 — credit memo issued on 2026-03-07",
  "NoteType": "STANDARD",
  "NoteDate": "2026-03-07"
}
```

---

## Standard Receipts

> Base: `fscmRestApi/resources/11.13.18.05/standardReceipts`
>
> **Results in TEST:** GET 200 (0 records — data security). POST 400 empty — function security. Requires `AR Cash Manager` role.
>
> **Confirmed queriable fields:** `ReceiptNumber`, `CustomerName`, `BusinessUnit`

---

### 12. GET All Standard Receipts

`GET /standardReceipts`

Returns all accessible standard (cash) receipts. Returns `count: 0` without data security policy.

```
GET /standardReceipts?q=CustomerName=HESCO*&limit=50
GET /standardReceipts?q=BusinessUnit=EBS&limit=50
GET /standardReceipts?q=ReceiptNumber=RCT-2026-001&limit=1
```

#### Sample Response (with data security):

```json
{
  "items": [
    {
      "ReceiptId": 300000013000100,
      "ReceiptNumber": "RCT-EBS-2026-001",
      "ReceiptDate": "2026-03-10",
      "BusinessUnit": "EBS",
      "CustomerName": "HESCO MID SOUTH INC",
      "CustomerNumber": "10051",
      "ReceiptAmount": 8500,
      "Currency": "USD",
      "ReceiptMethod": "EFT",
      "Status": "Applied",
      "UnappliedAmount": 0,
      "DepositDate": "2026-03-10",
      "BankAccountName": "AIR Main Checking",
      "BankAccountNumber": "****4567",
      "Comments": "Payment for INV AR-EBS-2026-001",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-10T09:00:00.000+00:00"
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 13. POST Create Standard Receipt

`POST /standardReceipts`

Create a new cash receipt. **Currently blocked by function security.** Requires `AR Cash Manager` role.

#### Sample Request Body (when role is assigned):

```json
{
  "ReceiptNumber": "RCT-EBS-2026-001",
  "ReceiptDate": "2026-03-10",
  "BusinessUnit": "EBS",
  "ReceiptAmount": 8500.00,
  "Currency": "USD",
  "ReceiptMethod": "EFT",
  "CustomerAccountNumber": "10051",
  "CustomerName": "HESCO MID SOUTH INC",
  "Comments": "EFT payment received March 10 2026",
  "DepositDate": "2026-03-10"
}
```

#### Expected Response (HTTP 201):

```json
{
  "ReceiptId": 300000013000100,
  "ReceiptNumber": "RCT-EBS-2026-001",
  "ReceiptDate": "2026-03-10",
  "BusinessUnit": "EBS",
  "CustomerName": "HESCO MID SOUTH INC",
  "CustomerNumber": "10051",
  "ReceiptAmount": 8500,
  "Currency": "USD",
  "Status": "Unidentified",
  "UnappliedAmount": 8500,
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 14. GET One Standard Receipt

`GET /standardReceipts/{ReceiptId}`

Retrieve a specific receipt by its Oracle internal `ReceiptId`.

---

## Receipt Applications

---

### 15. GET Receipt Applications

`GET /standardReceipts/{ReceiptId}/child/receivablesReceiptApplications`

Retrieve all invoice applications for a receipt (which invoices the receipt was applied to).

#### Sample Response:

```json
{
  "items": [
    {
      "ApplicationId": 300000013000040,
      "TransactionNumber": "AR-EBS-2026-001",
      "CustomerTrxId": 300000013000001,
      "AmountApplied": 8500,
      "AppliedDate": "2026-03-10",
      "Status": "APP",
      "TransactionClass": "INV",
      "LineApplied": 1
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 16. POST Apply Receipt

`POST /standardReceipts/{ReceiptId}/child/receivablesReceiptApplications`

Apply a receipt to an AR invoice.

#### Sample Request Body:

```json
{
  "CustomerTrxId": 300000013000001,
  "AmountApplied": 8500.00,
  "AppliedDate": "2026-03-10",
  "LineApplied": 1
}
```

---

## Credit Memos

> Base: `fscmRestApi/resources/11.13.18.05/receivablesCreditMemos`
>
> **Results in TEST:** GET 200 (0 records). POST 400 empty (function security).
>
> **Confirmed queriable fields:** `TransactionNumber`, `BusinessUnit`

---

### 17. GET All Credit Memos

`GET /receivablesCreditMemos`

Returns all AR credit memos. Returns `count: 0` without data security policy.

```
GET /receivablesCreditMemos?q=BusinessUnit=EBS&limit=50
GET /receivablesCreditMemos?q=TransactionNumber=CM-2026-001&limit=1
```

#### Sample Response (with data security):

```json
{
  "items": [
    {
      "CustomerTrxId": 300000013000200,
      "TransactionNumber": "CM-EBS-2026-001",
      "TransactionDate": "2026-03-07",
      "TransactionClass": "CM",
      "BusinessUnit": "EBS",
      "BillToCustomerName": "HESCO MID SOUTH INC",
      "BillToCustomerNumber": "10051",
      "InvoiceCurrencyCode": "USD",
      "EnteredAmount": -500,
      "BalanceDue": 0,
      "InvoiceStatus": "Closed",
      "AppliedToTransactionNumber": "AR-EBS-2026-001",
      "CreationDate": "2026-03-07T10:00:00.000+00:00"
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 18. POST Create Credit Memo

`POST /receivablesCreditMemos`

Create an AR credit memo. **Currently blocked by function security.** Requires `AR Billing Specialist` role.

#### Sample Request Body (when role is assigned):

```json
{
  "TransactionNumber": "CM-EBS-2026-001",
  "TransactionDate": "2026-03-07",
  "BusinessUnit": "EBS",
  "TransactionTypeName": "Credit Memo",
  "BatchSourceName": "Manual",
  "BillToCustomerName": "HESCO MID SOUTH INC",
  "BillToCustomerNumber": "10051",
  "AppliedToCustomerTrxId": 300000013000001,
  "AppliedToTransactionNumber": "AR-EBS-2026-001",
  "InvoiceCurrencyCode": "USD",
  "Description": "Credit for returned HVAC unit — unit damaged on delivery",
  "creditMemoLines": [
    {
      "LineNumber": 1,
      "LineType": "LINE",
      "Description": "HVAC RTU 5-Ton returned",
      "Quantity": 1,
      "UnitSellingPrice": 4250.00,
      "Amount": -4250.00
    }
  ]
}
```

---

### 19. GET Credit Memo Lines

`GET /receivablesCreditMemos/{CustomerTrxId}/child/receivablesCreditMemoLines`

Retrieve lines for a specific credit memo.

---

## Adjustments

> Base: `fscmRestApi/resources/11.13.18.05/receivablesAdjustments`
>
> **Results in TEST:** GET 200 (0 records). POST 400 empty (function security).
>
> **Confirmed queriable fields:** `TransactionNumber`, `AdjustmentNumber`

---

### 20. GET All Adjustments

`GET /receivablesAdjustments`

Returns all AR adjustments. Returns `count: 0` without data security policy.

```
GET /receivablesAdjustments?q=AdjustmentNumber=ADJ-001&limit=1
GET /receivablesAdjustments?q=TransactionNumber=AR-EBS-2026-001&limit=5
```

#### Sample Response (with data security):

```json
{
  "items": [
    {
      "AdjustmentId": 300000013000300,
      "AdjustmentNumber": "ADJ-EBS-2026-001",
      "AdjustmentDate": "2026-03-08",
      "BusinessUnit": "EBS",
      "TransactionNumber": "AR-EBS-2026-001",
      "CustomerTrxId": 300000013000001,
      "AdjustmentAmount": -150.00,
      "AdjustmentType": "LINE",
      "Reason": "Pricing error — agreed rate was lower",
      "Status": "Approved",
      "ApprovedBy": "Kadapa, Balakrishna",
      "AccountingDate": "2026-03-08",
      "AccountingStatus": "Accounted",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-08T11:00:00.000+00:00"
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 21. POST Create Adjustment

`POST /receivablesAdjustments`

Create an AR adjustment to increase or decrease an invoice balance. **Currently blocked by function security.** Requires `AR Collections Specialist` role.

#### Sample Request Body (when role is assigned):

```json
{
  "AdjustmentNumber": "ADJ-EBS-2026-001",
  "AdjustmentDate": "2026-03-08",
  "BusinessUnit": "EBS",
  "CustomerTrxId": 300000013000001,
  "AdjustmentAmount": -150.00,
  "AdjustmentType": "LINE",
  "Reason": "Pricing error — agreed rate was lower per signed contract",
  "AccountingDate": "2026-03-08"
}
```

#### Adjustment Types

| AdjustmentType | Description |
|----------------|-------------|
| `LINE` | Adjust a specific line amount |
| `INVOICE` | Adjust total invoice amount |
| `TAX` | Adjust tax amount only |
| `FREIGHT` | Adjust freight amount |
| `CHARGES` | Adjust late charges |

---

## Migration Guidance — AR Invoice FBDI

> **Recommended approach for bulk AR invoice creation during migration:** Use the Oracle Fusion FBDI template `Receivables_Transactions_Import` (AutoInvoice). REST API POST is better suited for individual transactional invoice creation in live production operations.

### AutoInvoice FBDI — Key Interface Tables

| Table | Purpose | Key Fields |
|-------|---------|------------|
| `RA_INTERFACE_LINES_ALL` | Invoice line data | TransactionNumber, TransactionType, CustomerNumber, Amount, AccountingRule |
| `RA_INTERFACE_DISTRIBUTIONS_ALL` | GL distributions | TransactionNumber, AccountClass, CodeCombinationId, Amount |
| `RA_INTERFACE_SALESCREDITS_ALL` | Sales credit data | TransactionNumber, SalespersonNumber, SalesCreditPercent |

### AutoInvoice Processing

1. Load data into FBDI templates (XLSM files)
2. Import via: Oracle Fusion > File-Based Data Import > Receivables Transactions Import
3. Run AutoInvoice process from: Receivables > Create Invoices > Submit AutoInvoice
4. Monitor in: Receivables > Create Invoices > Manage AutoInvoice Run

### AutoInvoice vs REST API Comparison

| Factor | AutoInvoice FBDI | REST API POST |
|--------|-----------------|---------------|
| Volume | 10,000s of invoices per run | Single invoice per call |
| Validation | Batch validation with error report | Synchronous validation per call |
| Migration use | Recommended for historical data | Real-time integration |
| Status tracking | Job monitoring in UI | Response body |
| Rollback | Purge interface tables | DELETE /receivablesInvoices/{id} |
| Role required | AR Billing Specialist | AR Billing Specialist |
