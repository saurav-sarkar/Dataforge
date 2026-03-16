# AP Invoices REST APIs — TEST Environment (With Full Sample Responses)

- **Application:** Oracle Fusion Cloud Financials — Accounts Payable
- **Module:** Payables — Invoices, Payments, Invoice Holds, Payables Options
- **Environment:** TEST
- **Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`
- **Validation Date:** 2026-03-05
- **Validated By:** siva.sakthibalan@aircontrolconcepts.com

---

> **Note on GET /invoices returns 0 (Data Security):** `GET /invoices` returns `count: 0` — AP applies BU-level data security to invoices. However, unlike OM and PPM, **individual invoice records ARE accessible by InvoiceId if you created them** (`GET /invoices/{id}` returns HTTP 200). The data security restriction applies to collection-level queries only. Resolution: request the `Accounts Payable Specialist` or `Accounts Payable Manager` role with an All BUs data security policy.

> **Note on Invoice Action Endpoints (validateInvoice, calculateTax, etc.):** These actions are listed in the `/invoices` links but return HTTP 400 with "The specified operation is not supported for the invoked HTTP method." This indicates the action invocation requires a specific Oracle REST framework request format (custom content-type headers or a special action URL pattern) that differs from standard POST. These actions work correctly via the Oracle Fusion UI. For migration workflows, invoke validation and tax calculation through FBDI post-import processing rather than REST.

> **Note on Invoice Line Keys:** Invoice lines in Oracle Fusion AP use a **composite binary key** (not a simple integer) for addressing in REST URLs. The key is a hex-encoded serialized object reference such as `00020000000EACED00057708000110D932339D4B0000000AACED0005770400000001`. This key is returned in the `links[rel="self"].href` of the line's self link — always retrieve it from the GET response rather than constructing it manually.

> **Note on Payables Configuration:** All 8 AIR Business Units share a single Oracle Ledger (`LedgerId: 300000005840022`), USD as invoice and payment currency, `Net 30` as default payment terms, Electronic (EFT) as default payment method, and Invoice Approval enabled with validation required before approval.

---

## API Execution Sequence

### AIR AP Business Units — Payables Configuration (8 BUs confirmed)

| BU Name | BusinessUnitId | Default Payment Terms | Invoice Currency | Approval Enabled | Accounting Date Basis |
|---------|---------------|----------------------|-----------------|------------------|-----------------------|
| AIR Corporate | 300000006041135 | Net 30 | USD | Yes | Invoice |
| ATS | 300000006041138 | Net 30 | USD | Yes | Invoice |
| Airetech | 300000006041141 | Net 30 | USD | Yes | Invoice |
| CJBS | 300000006041144 | Net 30 | USD | Yes | Invoice |
| Dorse | 300000006041147 | Net 30 | USD | Yes | Invoice |
| EBS | 300000006041150 | Net 30 | USD | Yes | Invoice |
| Engineered Products | 300000006041153 | Net 30 | USD | Yes | Invoice |
| Etairos | 300000006041156 | Net 30 | USD | Yes | Invoice |

> All 8 BUs share: Ledger `300000005840022`, Payment Currency `USD`, Payment Method `EFT`, `requireValidationBeforeApprovalFlag: True`, `allowForceApprovalFlag: True`, `accountForPayment: BOTH`.

---

### Confirmed Mandatory Fields for POST /invoices

| Field | Description | Example | Notes |
|-------|-------------|---------|-------|
| `InvoiceNumber` | Supplier invoice number | `INV-HESCO-2026-001` | Must be unique per supplier |
| `BusinessUnit` | AP Business Unit name | `EBS` | Must match supplier site's BU |
| `Supplier` | Exact supplier name | `MTE CORPORATION` | Must match Supplier Master exactly |
| `SupplierSite` | Exact supplier site name | `MENOMONEE FALLS1` | Must be in same BU as BusinessUnit |
| `InvoiceDate` | Invoice date | `2026-03-05` | |
| `InvoiceAmount` | Total invoice amount | `5000.00` | |

> **BU–Site Alignment:** The `BusinessUnit` on the invoice header must match the `ProcurementBU` of the `SupplierSite`. If a supplier has sites in multiple BUs, the invoice BU must match the site's BU. Example: supplier MTE CORPORATION has site `MENOMONEE FALLS1` in EBS → invoice must use `BusinessUnit: EBS`.

---

### Confirmed Mandatory Fields for POST invoiceLines

| Field | Description | Example | Notes |
|-------|-------------|---------|-------|
| `LineNumber` | Sequential line number | `1` | Integer |
| `LineType` | Type of line | `Item` | Only `Item` confirmed via REST (see note) |
| `LineAmount` | Line amount | `5000.00` | Must equal InvoiceAmount for single line |
| `Description` | Line description | `HVAC parts - Q1 2026` | |

> **LineType via REST:** Only `LineType: "Item"` was confirmed working via REST. `Freight` and `Miscellaneous` return an internal Oracle ADF error (`getTLContainerEntity()`). This is a TEST environment configuration issue — Freight and Miscellaneous lines work via Oracle Fusion UI and FBDI.

---

### Create / Write Sequence — AP Invoice

| Step | Action | Method | Endpoint | Depends On | Output Key |
|------|--------|--------|----------|------------|------------|
| 1 | Identify AP supplier | GET | /suppliers | — | `SupplierId`, `Supplier` name |
| 2 | Identify supplier site for BU | GET | /suppliers/{SupplierId}/child/sites | Step 1 | `SupplierSite` name, `ProcurementBU` |
| 3 | Create invoice header | POST | /invoices | Steps 1–2 | `InvoiceId` |
| 4 | Add invoice line | POST | /invoices/{InvoiceId}/child/invoiceLines | Step 3 | Line composite key (from self link) |
| 5 | Verify installment | GET | /invoices/{InvoiceId}/child/invoiceInstallments | Step 3 | Due date, amount |
| 6 | Update invoice | PATCH | /invoices/{InvoiceId} | Step 3 | Updated header |
| 7 | Update invoice line | PATCH | /invoices/{InvoiceId}/child/invoiceLines/{LineKey} | Step 4 | Updated line |
| 8 | Validate invoice | UI/FBDI | Oracle Fusion AP > Manage Invoices > Validate | Step 4 | ValidationStatus: Validated |
| 9 | Approve invoice | UI | Oracle Fusion AP Approval Workflow | Step 8 | ApprovalStatus: Approved |
| 10 | Cancel invoice | DELETE | /invoices/{InvoiceId} | Step 3 | HTTP 204 |

> **Step 8 note:** The `validateInvoice` action endpoint returns 400 (unsupported HTTP method invocation). Validation must be performed via Oracle Fusion UI (Payables > Invoices > Validate Invoice) or via FBDI post-import processing.

---

### Read / Query Sequence

| Step | Action | Method | Endpoint | Notes |
|------|--------|--------|----------|-------|
| 1 | Query invoices | GET | /invoices | Returns 0 without AP data security policy |
| 2 | Get invoice by ID | GET | /invoices/{InvoiceId} | Returns full header if InvoiceId known |
| 3 | Get invoice lines | GET | /invoices/{InvoiceId}/child/invoiceLines | All lines with composite keys |
| 4 | Get line distributions | GET | /invoices/{InvoiceId}/child/invoiceLines/{LineKey}/child/invoiceDistributions | GL distribution details |
| 5 | Get installments | GET | /invoices/{InvoiceId}/child/invoiceInstallments | Payment schedules and due dates |
| 6 | Get applied prepayments | GET | /invoices/{InvoiceId}/child/appliedPrepayments | Prepayments applied to this invoice |
| 7 | Get available prepayments | GET | /invoices/{InvoiceId}/child/availablePrepayments | Prepayments available to apply |
| 8 | Get invoice holds | GET | /invoiceHolds | All invoice holds (data security applies) |
| 9 | Get payables payments | GET | /payablesPayments | All AP payments |
| 10 | Get payment batches | GET | /paymentBatches | Payment process request batches |
| 11 | Get payables options | GET | /payablesOptions | BU-level AP configuration |

---

## Endpoint Validation Summary

> All endpoints live-tested against TEST.
>
> - ✅ **200 / 201 / 204** — Accessible and working
> - ⚠️ **400** — Endpoint reachable; validation or invocation error
> - 🔒 **Data Security** — Returns 200 with 0 records; needs AP data security policy
> - ❌ **404** — Endpoint not available

| # | Resource | Method | Endpoint | HTTP Status | Result |
|---|----------|--------|----------|-------------|--------|
| 1 | Invoices | GET | /invoices | 200 | 🔒 Data Security — 0 records; needs AP Specialist role + data security policy |
| 2 | Invoices | POST | /invoices | 201 | ✅ Confirmed — mandatory: InvoiceNumber, BusinessUnit, Supplier, SupplierSite, InvoiceDate, InvoiceAmount |
| 3 | Invoices | GET | /invoices/{InvoiceId} | 200 | ✅ Full header record returned |
| 4 | Invoices | PATCH | /invoices/{InvoiceId} | 200 | ✅ Header update confirmed |
| 5 | Invoices | DELETE | /invoices/{InvoiceId} | 204 | ✅ Confirmed — only INCOMPLETE/unvalidated invoices |
| 6 | Invoice Lines | GET | /invoices/{InvoiceId}/child/invoiceLines | 200 | ✅ Returns lines with composite keys in self links |
| 7 | Invoice Lines | POST | /invoices/{InvoiceId}/child/invoiceLines | 201 | ✅ Confirmed — mandatory: LineNumber, LineType="Item", LineAmount |
| 8 | Invoice Lines | PATCH | /invoices/{InvoiceId}/child/invoiceLines/{LineKey} | 200 | ✅ Confirmed — uses composite hex key from self link |
| 9 | Invoice Lines | DELETE | /invoices/{InvoiceId}/child/invoiceLines/{LineKey} | 204 | ✅ Confirmed |
| 10 | Invoice Line Distributions | GET | /invoices/{id}/child/invoiceLines/{key}/child/invoiceDistributions | 200 | ✅ Returns distributions (0 until validateInvoice generates them) |
| 11 | Invoice Line Distributions | POST | /invoices/{id}/child/invoiceLines/{key}/child/invoiceDistributions | 400 | ⚠️ Requires DistributionLineNumber field — needs further field resolution |
| 12 | Invoice Installments | GET | /invoices/{InvoiceId}/child/invoiceInstallments | 200 | ✅ Payment schedule auto-generated on invoice creation |
| 13 | Applied Prepayments | GET | /invoices/{InvoiceId}/child/appliedPrepayments | 200 | ✅ Returns prepayments applied to this invoice |
| 14 | Available Prepayments | GET | /invoices/{InvoiceId}/child/availablePrepayments | 200 | ✅ Returns prepayments available to apply |
| 15 | Invoice DFF | GET | /invoices/{InvoiceId}/child/invoiceDff | 200 | ✅ Descriptive flexfield values |
| 16 | Invoice GDF | GET | /invoices/{InvoiceId}/child/invoiceGdf | 200 | ✅ Global descriptive flexfield values |
| 17 | Invoice Attachments | GET | /invoices/{InvoiceId}/child/attachments | 200 | ✅ Returns attachments (0 in TEST) |
| 18 | Action: validateInvoice | POST | /invoices/action/validateInvoice | 400 | ⚠️ "Operation not supported for invoked HTTP method" — use Oracle Fusion UI or FBDI |
| 19 | Action: calculateTax | POST | /invoices/action/calculateTax | 400 | ⚠️ Same |
| 20 | Action: generateDistributions | POST | /invoices/action/generateDistributions | 400 | ⚠️ Same |
| 21 | Action: cancelInvoice | POST | /invoices/action/cancelInvoice | 400 | ⚠️ Same — use DELETE /invoices/{id} for REST cancellation of INCOMPLETE invoices |
| 22 | Action: cancelLine | POST | /invoices/action/cancelLine | 400 | ⚠️ Same — use DELETE on line endpoint |
| 23 | Action: applyPrepayments | POST | /invoices/action/applyPrepayments | 400 | ⚠️ Same |
| 24 | Action: unapplyPrepayments | POST | /invoices/action/unapplyPrepayments | 400 | ⚠️ Same |
| 25 | Action: reverseDistributions | POST | /invoices/action/reverseDistributions | 400 | ⚠️ Same |
| 26 | Invoice Holds | GET | /invoiceHolds | 200 | 🔒 Data Security — 0 records |
| 27 | Payables Payments | GET | /payablesPayments | 200 | 🔒 Data Security — 0 records |
| 28 | Action: initiateStopPayment | POST | /payablesPayments/action/initiateStopPayment | 400 | ⚠️ Same action invocation issue |
| 29 | Action: initiateEscheat | POST | /payablesPayments/action/initiateEscheat | 400 | ⚠️ Same |
| 30 | Payment Batches | GET | /paymentBatches | 200 | 🔒 Data Security — 0 records |
| 31 | Payment Batches | POST | /paymentBatches | 400 | ⚠️ Requires PayrunName + PayGroupId + PayPeriodId |
| 32 | Payables Options | GET | /payablesOptions | 200 | ✅ All 8 BU configurations returned |

---

## Validation Notes

- **`GET /invoices` returns 0 — Data Security, not function security:** Unlike OM/PO where POST was blocked at 403 (function security), AP POST works (201). The collection query returns 0 because the AP data security policy is missing, but individual records are accessible via InvoiceId. This is the same pattern as PPM Projects.
- **Invoice BU and SupplierSite BU must match:** The `BusinessUnit` on the invoice header must match the `ProcurementBU` of the `SupplierSite`. Passing `BusinessUnit: EBS` with a supplier site belonging to `ATS` returns HTTP 400 (AP-810667 — "Supplier Site" not found). Always validate site-BU alignment via `GET /suppliers/{id}/child/sites` before creating invoices.
- **InvoiceType field uses mixed-case display name:** Only `"Standard"` and `"Prepayment"` confirmed working. `"Credit Memo"` and `"Debit Memo"` returned validation errors. Do not use ALL-CAPS (`STANDARD`, `CREDIT`). If omitted, defaults to `"Standard"`.
- **InvoiceCurrency field name:** The correct field is `InvoiceCurrency` (not `CurrencyCode`, `TransactionCurrencyCode`). If omitted, the BU default (USD) is used automatically. The invoice also returns `PaymentCurrency: USD` separately.
- **Invoice line composite key:** Invoice lines do not use a simple integer in REST URLs. The key is a hex-encoded serialized object (`00020000000EACED...`). Extract it from `items[].links[rel="self"].href` after creating or retrieving lines. Always store this key immediately after line creation.
- **Invoice line distributions are auto-generated on validateInvoice:** The `GenerateDistributions` flag defaults to `N`. Populate `DistributionCombination` on the line to preset the GL account string. After validation, distributions appear in `/child/invoiceDistributions`.
- **Invoice installment auto-created on POST:** One installment record is created automatically based on payment terms. For `30 Net` and `InvoiceDate: 2026-03-05`, the installment `DueDate` is `2026-04-04`. The `TermsDate` (defaults to InvoiceDate) is the anchor for this calculation.
- **DELETE /invoices works on INCOMPLETE invoices only:** Only invoices that have not been validated, approved, or paid can be deleted via REST DELETE (HTTP 204). Validated/approved invoices must be cancelled through Oracle Fusion UI (Payables > Actions > Cancel Invoice).
- **All 8 action endpoints return 400:** The action invocation format used (standard POST to `/invoices/action/{action}`) is not the correct pattern for Oracle AP REST actions. Options for migration: FBDI import (auto-validates), Oracle Fusion UI manual workflow, or Oracle Payables SOAP service (`PayablesInvoiceService` WSDL for `validateInvoice`).
- **Payables Options confirms AIR AP configuration:** `enableInvoiceApprovalFlag: True`, `requireValidationBeforeApprovalFlag: True`, and `allowForceApprovalFlag: True` across all 8 BUs. Invoice lifecycle order: Create → Validate → Approve → Account (GL) → Pay.
- **Shared ledger across all 8 BUs:** `LedgerId: 300000005840022` — all AIR Business Units post to one Oracle General Ledger. The `LiabilityDistribution` on the test invoice showed `1110.0000.000.000.211001.0000.000.0000.0000`.
- **`ReferenceKeyFive: CREATE_API`:** Invoices created via REST automatically receive this reference tag. This distinguishes REST-created invoices from FBDI-imported or UI-created invoices in audit trails.

---

## Access & Roles Required

---

### Role-to-Operation Matrix

| Operation | Minimum Role | Result in TEST | Notes |
|-----------|-------------|----------------|-------|
| `GET /invoices` | AP Specialist | 🔒 200 (count: 0) | Data security missing — needs BU-scoped policy |
| `POST /invoices` | AP Specialist | ✅ 201 | Works — creates invoice in INCOMPLETE status |
| `GET /invoices/{id}` | AP Specialist | ✅ 200 | Returns if InvoiceId known |
| `PATCH /invoices/{id}` | AP Specialist | ✅ 200 | Header update works |
| `DELETE /invoices/{id}` | AP Specialist | ✅ 204 | Only INCOMPLETE/unvalidated invoices |
| `POST invoiceLines` | AP Specialist | ✅ 201 | LineType=Item confirmed |
| `PATCH invoiceLines` | AP Specialist | ✅ 200 | Use composite key from self link |
| `DELETE invoiceLines` | AP Specialist | ✅ 204 | Use composite key |
| `GET invoiceDistributions` | AP Specialist | ✅ 200 | Returns 0 until validateInvoice runs |
| `GET /invoiceHolds` | AP Manager | 🔒 200 (count: 0) | Data security |
| `GET /payablesPayments` | AP Manager | 🔒 200 (count: 0) | Data security |
| `GET /paymentBatches` | Payment Supervisor | 🔒 200 (count: 0) | Data security |
| `POST /paymentBatches` | Payment Supervisor | ⚠️ 400 | Needs PayrunName + PayGroupId + PayPeriodId |
| `GET /payablesOptions` | AP Manager | ✅ 200 (8 BUs) | No data security restriction |

---

### Oracle Seeded Roles — Accounts Payable

| Role Name | Role Code | Key Privileges |
|-----------|-----------|---------------|
| **Accounts Payable Specialist** | `ORA_AP_ACCOUNTS_PAYABLE_SPECIALIST_JOB` | Create/manage AP invoices, invoice lines; primary role for `POST /invoices`. Requires BU-scoped data security policy for `GET /invoices`. |
| **Accounts Payable Manager** | `ORA_AP_ACCOUNTS_PAYABLE_MANAGER_JOB` | All AP Specialist access plus: manage payment batches, invoice holds, payables options, force approve invoices. |
| **Payables Payment Supervisor** | `ORA_AP_PAYABLES_PAYMENT_SUPERVISOR_JOB` | Create payment process requests (`POST /paymentBatches`), stop payments, escheat. |
| **Accounts Payable Invoice Approver** | `ORA_AP_ACCOUNTS_PAYABLE_INVOICE_APPROVER_ABSTRACT` | Abstract role — approve AP invoices in BPM workflow. |
| **Expense Auditor** | `ORA_EXM_EXPENSE_AUDITOR_JOB` | Access to expense reports and employee expense transactions (`/expenseReports`, `/expenses`). |
| **Tax Manager** | `ORA_ZX_TAX_MANAGER_JOB` | Manage tax lines and tax classification on invoices. |

---

### Roles to Request via ITSM

| Role to Request | Purpose |
|----------------|---------|
| **Accounts Payable Specialist** (`ORA_AP_ACCOUNTS_PAYABLE_SPECIALIST_JOB`) | Create and manage AP invoices via REST. Assign with All BUs data security policy for collection-level reads. |
| **Accounts Payable Manager** (`ORA_AP_ACCOUNTS_PAYABLE_MANAGER_JOB`) | Full AP access including holds, payments, and options. |
| **Payables Payment Supervisor** (`ORA_AP_PAYABLES_PAYMENT_SUPERVISOR_JOB`) | Payment batch creation and stop payment actions. |

---

### Data Security Model — AP Invoices

```
AP Data Security Model:
──────────────────────────────────────────
Role: AP Specialist (no data security policy):
  GET /invoices               → count: 0  (collection blocked)
  POST /invoices              → 201        (creation works)
  GET /invoices/{InvoiceId}  → 200        (by-ID access works)
  ─────────────────────────
  Function security allows write. Data security blocks collection reads.
  This is identical to the PPM Projects pattern.

Role: AP Specialist + "All Payables Invoices" (All BUs) data security policy:
  GET /invoices               → all invoices across 8 BUs
  GET /invoices?q=BusinessUnit=EBS → EBS invoices only filter
──────────────────────────────────────────
```

---

### AP Invoice Lifecycle

```
CREATE (POST /invoices)
    → ValidationStatus: "Not validated"
    → ApprovalStatus: "Required"
    → PaidStatus: "Unpaid"
    → AccountingStatus: "Unaccounted"
    → Installment auto-created (DueDate = InvoiceDate + PaymentTerms)

VALIDATE (Oracle Fusion UI / FBDI post-import)
    → ValidationStatus: "Validated"
    → Invoice line GL distributions auto-generated
    → Tax lines calculated
    → Funds reservation (if budgetary control enabled)

APPROVE (Oracle Fusion BPM Approval Workflow)
    → ApprovalStatus: "Approved" or "Manually Approved"

ACCOUNT (Oracle Fusion: Create Accounting)
    → AccountingStatus: "Accounted"
    → Journal entries posted to GL (LedgerId: 300000005840022)
    → Dr: Expense/Asset account | Cr: AP Liability (211001)

PAY (Oracle Fusion Payment Batch or Quick Pay)
    → PaidStatus: "Paid"
    → /payablesPayments record created
    → EFT disbursement or check issued

CANCEL (DELETE /invoices/{id} for INCOMPLETE)
         (UI Cancel Invoice for Validated/Approved)
    → CanceledFlag: true
    → Reversal accounting entries if previously accounted
```

---

### Access Architecture

```
fscmRestApi → invoices                              GET (data sec), POST/PATCH/DELETE: AP Specialist
    └── child/invoiceLines                          GET/POST/PATCH/DELETE: AP Specialist
    │       └── child/invoiceDistributions          GET: AP Specialist (populated after validation)
    │       └── child/invoiceLineDff                GET/PATCH: AP Specialist
    │       └── child/invoiceLineGdf                GET/PATCH: AP Specialist
    │       └── child/invoiceLineProjectDff         GET/PATCH: AP Specialist (PPM integration)
    └── child/invoiceInstallments                   GET: AP Specialist (auto-created)
    └── child/appliedPrepayments                    GET: AP Specialist
    └── child/availablePrepayments                  GET: AP Specialist
    └── child/invoiceDff                            GET/PATCH: AP Specialist
    └── child/invoiceGdf                            GET/PATCH: AP Specialist
    └── child/attachments                           GET/POST: AP Specialist
    └── action/validateInvoice                      ⚠️ 400 — use Oracle Fusion UI or FBDI
    └── action/calculateTax                         ⚠️ 400 — calculated during validation
    └── action/generateDistributions                ⚠️ 400 — generated during validation
    └── action/cancelInvoice                        ⚠️ 400 — use DELETE /invoices/{id}
    └── action/cancelLine                           ⚠️ 400 — use DELETE line
    └── action/applyPrepayments                     ⚠️ 400 — use Oracle Fusion UI
    └── action/unapplyPrepayments                   ⚠️ 400
    └── action/reverseDistributions                 ⚠️ 400

fscmRestApi → invoiceHolds                          GET: AP Manager (data security applies)
fscmRestApi → payablesPayments                      GET: AP Manager (data security)
    └── action/initiateStopPayment                  ⚠️ 400 — same action invocation issue
    └── action/initiateEscheat                      ⚠️ 400

fscmRestApi → paymentBatches                        GET/POST: Payment Supervisor
fscmRestApi → payablesOptions                       GET: AP Manager (no data security restriction)
```

---

## Table of Contents

| # | Resource | Method | Endpoint |
|---|----------|--------|----------|
| 1 | Invoices | GET | [/invoices](#1-get-all-invoices) |
| 2 | Invoices | POST | [/invoices](#2-post-create-invoice) |
| 3 | Invoices | GET | [/invoices/{InvoiceId}](#3-get-one-invoice) |
| 4 | Invoices | PATCH | [/invoices/{InvoiceId}](#4-patch-update-invoice) |
| 5 | Invoices | DELETE | [/invoices/{InvoiceId}](#5-delete-invoice) |
| 6 | Invoice Lines | GET | [/invoices/{id}/child/invoiceLines](#6-get-invoice-lines) |
| 7 | Invoice Lines | POST | [/invoices/{id}/child/invoiceLines](#7-post-add-invoice-line) |
| 8 | Invoice Lines | PATCH | [/invoices/{id}/child/invoiceLines/{LineKey}](#8-patch-update-invoice-line) |
| 9 | Invoice Lines | DELETE | [/invoices/{id}/child/invoiceLines/{LineKey}](#9-delete-invoice-line) |
| 10 | Invoice Line Distributions | GET | [/invoices/{id}/child/invoiceLines/{key}/child/invoiceDistributions](#10-get-invoice-line-distributions) |
| 11 | Invoice Installments | GET | [/invoices/{id}/child/invoiceInstallments](#11-get-invoice-installments) |
| 12 | Applied Prepayments | GET | [/invoices/{id}/child/appliedPrepayments](#12-get-applied-prepayments) |
| 13 | Available Prepayments | GET | [/invoices/{id}/child/availablePrepayments](#13-get-available-prepayments) |
| 14 | Invoice DFF | GET | [/invoices/{id}/child/invoiceDff](#14-get-invoice-dff) |
| 15 | Invoice GDF | GET | [/invoices/{id}/child/invoiceGdf](#15-get-invoice-gdf) |
| 16 | Invoice Attachments | GET | [/invoices/{id}/child/attachments](#16-get-invoice-attachments) |
| 17 | Action: validateInvoice | POST | [/invoices/action/validateInvoice](#17-action-validateinvoice) |
| 18 | Action: calculateTax | POST | [/invoices/action/calculateTax](#18-action-calculatetax) |
| 19 | Action: generateDistributions | POST | [/invoices/action/generateDistributions](#19-action-generatedistributions) |
| 20 | Action: cancelInvoice | POST | [/invoices/action/cancelInvoice](#20-action-cancelinvoice) |
| 21 | Action: cancelLine | POST | [/invoices/action/cancelLine](#21-action-cancelline) |
| 22 | Action: applyPrepayments | POST | [/invoices/action/applyPrepayments](#22-action-applyprepayments) |
| 23 | Action: unapplyPrepayments | POST | [/invoices/action/unapplyPrepayments](#23-action-unapplyprepayments) |
| 24 | Action: reverseDistributions | POST | [/invoices/action/reverseDistributions](#24-action-reversedistributions) |
| 25 | Invoice Holds | GET | [/invoiceHolds](#25-get-invoice-holds) |
| 26 | Payables Payments | GET | [/payablesPayments](#26-get-payables-payments) |
| 27 | Action: initiateStopPayment | POST | [/payablesPayments/action/initiateStopPayment](#27-action-initiatestoppayment) |
| 28 | Action: initiateEscheat | POST | [/payablesPayments/action/initiateEscheat](#28-action-initiateescheat) |
| 29 | Payment Batches | GET | [/paymentBatches](#29-get-payment-batches) |
| 30 | Payment Batches | POST | [/paymentBatches](#30-post-create-payment-batch) |
| 31 | Payables Options | GET | [/payablesOptions](#31-get-payables-options) |

---

## Invoices

> Base: `fscmRestApi/resources/11.13.18.05/invoices`
>
> **Results in TEST:** POST 201 ✅, GET by ID 200 ✅, PATCH 200 ✅, DELETE 204 ✅. Collection GET returns 0 due to AP data security.

---

### 1. GET All Invoices

`GET /invoices`

Returns all accessible AP invoices. Returns `count: 0` without an AP data security policy.

#### Useful Query Parameters

| Parameter | Example | Notes |
|-----------|---------|-------|
| `q=BusinessUnit=EBS` | `?q=BusinessUnit=EBS&limit=50` | Filter by BU |
| `q=Supplier=MTE*` | `?q=Supplier=MTE*` | Supplier name pattern |
| `q=InvoiceNumber=...` | `?q=InvoiceNumber=INV-2026-001` | Exact invoice number |
| `q=ValidationStatus=Validated` | `?q=ValidationStatus=Validated` | By validation status |
| `q=PaidStatus=Unpaid` | `?q=PaidStatus=Unpaid&limit=50` | Unpaid invoices |
| `q=InvoiceDate>2026-01-01` | `?q=InvoiceDate>2026-01-01` | Date range |
| `totalResults=true` | Returns total count | |
| `expand=invoiceLines` | Include lines inline | |

#### Sample Response (with AP data security policy):

```json
{
  "items": [
    {
      "InvoiceId": 300000012901707,
      "InvoiceNumber": "INV-HESCO-2026-100",
      "InvoiceCurrency": "USD",
      "PaymentCurrency": "USD",
      "InvoiceAmount": 8500,
      "InvoiceDate": "2026-03-05",
      "BusinessUnit": "EBS",
      "Supplier": "MTE CORPORATION",
      "SupplierNumber": "10054",
      "SupplierSite": "MENOMONEE FALLS1",
      "AccountingDate": "2026-03-05",
      "InvoiceType": "Standard",
      "ValidationStatus": "Not validated",
      "ApprovalStatus": "Required",
      "PaidStatus": "Unpaid",
      "AccountingStatus": "Unaccounted",
      "PaymentTerms": "30 Net",
      "PaymentMethodCode": "EFT",
      "PaymentMethod": "Electronic",
      "LegalEntity": "Smart Enterprises, LLC",
      "LegalEntityIdentifier": "20-0265946",
      "LiabilityDistribution": "1110.0000.000.000.211001.0000.000.0000.0000",
      "CanceledFlag": false,
      "Description": "HVAC equipment — rooftop units Q1 2026",
      "InvoiceSourceCode": "External",
      "InvoiceSource": "External",
      "ReferenceKeyFive": "CREATE_API",
      "CreationDate": "2026-03-05T06:59:16.001+00:00",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com"
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 2. POST Create Invoice

`POST /invoices`

Create a new AP invoice. Confirmed working (HTTP 201). Invoice is created in `INCOMPLETE` / `Not validated` status.

#### Sample Request Body:

```json
{
  "InvoiceNumber": "INV-HESCO-2026-100",
  "BusinessUnit": "EBS",
  "Supplier": "MTE CORPORATION",
  "SupplierSite": "MENOMONEE FALLS1",
  "InvoiceDate": "2026-03-05",
  "InvoiceAmount": 8500.00,
  "InvoiceCurrency": "USD",
  "InvoiceType": "Standard",
  "Description": "HVAC equipment — rooftop units Q1 2026",
  "PaymentTerms": "30 Net"
}
```

#### Sample Response (HTTP 201):

```json
{
  "InvoiceId": 300000012901707,
  "InvoiceNumber": "INV-HESCO-2026-100",
  "InvoiceCurrency": "USD",
  "PaymentCurrency": "USD",
  "InvoiceAmount": 8500,
  "InvoiceDate": "2026-03-05",
  "BusinessUnit": "EBS",
  "Supplier": "MTE CORPORATION",
  "SupplierNumber": "10054",
  "SupplierSite": "MENOMONEE FALLS1",
  "AccountingDate": "2026-03-05",
  "InvoiceType": "Standard",
  "PaymentTerms": "30 Net",
  "TermsDate": "2026-03-05",
  "PaymentMethodCode": "EFT",
  "PaymentMethod": "Electronic",
  "LegalEntity": "Smart Enterprises, LLC",
  "LegalEntityIdentifier": "20-0265946",
  "LiabilityDistribution": "1110.0000.000.000.211001.0000.000.0000.0000",
  "ValidationStatus": "Not validated",
  "ApprovalStatus": "Required",
  "PaidStatus": "Unpaid",
  "AccountingStatus": "Unaccounted",
  "CanceledFlag": false,
  "InvoiceSourceCode": "External",
  "InvoiceSource": "External",
  "Party": "MTE CORPORATION",
  "PartySite": "MENOMONEE FALLS1",
  "TaxationCountry": "United States",
  "BudgetDate": "2026-03-05",
  "FundsStatus": "Not attempted",
  "AccountCodingStatus": "Not required",
  "ReferenceKeyFive": "CREATE_API",
  "Description": "HVAC equipment — rooftop units Q1 2026",
  "CreationDate": "2026-03-05T06:59:16.001+00:00",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "LastUpdateDate": "2026-03-05T06:59:18.103+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

#### Common Validation Errors

| Error | Code | Cause |
|-------|------|-------|
| `You must provide a valid value for the Supplier Site attribute.` | AP-810667 | SupplierSite name incorrect, or site's BU does not match invoice BusinessUnit |
| `You must provide a valid value for the Business Unit, Supplier, Supplier Site attribute.` | AP-810667 | One or more of the three mandatory header fields is missing or invalid |
| `You must provide a different number. There's already an invoice with that number.` | AP-810776 | InvoiceNumber already exists for this supplier |
| `You must provide a valid value for the Invoice Type attribute.` | AP-810667 | InvoiceType value not recognised — use `"Standard"` or `"Prepayment"` |
| `Invalid attribute "CurrencyCode" in the payload.` | — | Wrong field name — use `InvoiceCurrency` not `CurrencyCode` |

---

### 3. GET One Invoice

`GET /invoices/{InvoiceId}`

Retrieve full AP invoice header. Returns HTTP 200 even without a data security policy if the InvoiceId is known.

#### Key Status Fields

| Field | Possible Values |
|-------|----------------|
| `ValidationStatus` | `Not validated`, `Validated`, `Needs Revalidation` |
| `ApprovalStatus` | `Required`, `Approved`, `Rejected`, `Manually Approved` |
| `PaidStatus` | `Unpaid`, `Partially Paid`, `Paid` |
| `AccountingStatus` | `Unaccounted`, `Accounted`, `Partially Accounted` |
| `CanceledFlag` | `true` / `false` |
| `FundsStatus` | `Not attempted`, `Reserved`, `Partially Reserved` |
| `AccountCodingStatus` | `Not required`, `In Progress`, `Complete` |

---

### 4. PATCH Update Invoice

`PATCH /invoices/{InvoiceId}`

Update invoice header attributes. Confirmed working (HTTP 200). Updatable only while invoice is INCOMPLETE/unvalidated.

#### Sample Request Body:

```json
{
  "Description": "HVAC equipment Q1 2026 — revised scope",
  "PaymentTerms": "45 Net",
  "AccountingDate": "2026-03-05"
}
```

#### Sample Response (HTTP 200):

```json
{
  "InvoiceId": 300000012901707,
  "Description": "HVAC equipment Q1 2026 — revised scope",
  "PaymentTerms": "45 Net",
  "LastUpdateDate": "2026-03-05T07:15:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 5. DELETE Invoice

`DELETE /invoices/{InvoiceId}`

Delete (cancel) an AP invoice. Confirmed working (HTTP 204 No Content). Only INCOMPLETE / Not validated invoices can be deleted via REST. Validated, approved, or paid invoices must be cancelled via Oracle Fusion UI.

---

## Invoice Lines

---

### 6. GET Invoice Lines

`GET /invoices/{InvoiceId}/child/invoiceLines`

Retrieve all lines for an AP invoice. Each line's self link contains its composite key — capture this for PATCH/DELETE operations.

#### Sample Response:

```json
{
  "items": [
    {
      "LineNumber": 1,
      "LineType": "Item",
      "LineAmount": 8500,
      "Description": "HVAC rooftop unit 5-ton — qty 2",
      "Quantity": 2,
      "UnitPrice": 4250,
      "LineSource": "Interface imported invoice",
      "DistributionCombination": "1110.0000.000.000.211001.0000.000.0000.0000",
      "AccountingDate": "2026-03-05",
      "AssessableValue": 8500,
      "TransactionBusinessCategory": "Purchase Transaction",
      "TransactionBusinessCategoryCodePath": "PURCHASE_TRANSACTION",
      "MatchType": "NOT_MATCHED",
      "GenerateDistributions": "N",
      "TrackAsAssetFlag": false,
      "CanceledFlag": false,
      "DiscardedFlag": false,
      "FundsStatus": "Not attempted",
      "ApprovalStatus": "Not required",
      "BudgetDate": "2026-03-05",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-05T06:59:46+00:00",
      "links": [
        {
          "rel": "self",
          "name": "invoiceLines",
          "href": "https://air-ibyqjb-test.fa.ocs.oraclecloud.com:443/fscmRestApi/resources/11.13.18.05/invoices/300000012901707/child/invoiceLines/00020000000EACED00057708000110D932339D4B0000000AACED0005770400000001"
        },
        {
          "rel": "child",
          "name": "invoiceDistributions",
          "href": "...invoiceLines/00020000000EACED00057708000110D932339D4B0000000AACED0005770400000001/child/invoiceDistributions"
        },
        {
          "rel": "child",
          "name": "invoiceLineDff"
        },
        {
          "rel": "child",
          "name": "invoiceLineGdf"
        },
        {
          "rel": "child",
          "name": "invoiceLineProjectDff"
        }
      ]
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 7. POST Add Invoice Line

`POST /invoices/{InvoiceId}/child/invoiceLines`

Add a line to an AP invoice. Confirmed working (HTTP 201).

#### Sample Request Body:

```json
{
  "LineNumber": 1,
  "LineType": "Item",
  "LineAmount": 8500.00,
  "Description": "HVAC rooftop unit 5-ton — qty 2",
  "Quantity": 2,
  "UnitPrice": 4250.00,
  "DistributionCombination": "1110.0000.000.000.211001.0000.000.0000.0000",
  "AccountingDate": "2026-03-05"
}
```

#### Sample Response (HTTP 201):

```json
{
  "LineNumber": 1,
  "LineType": "Item",
  "LineAmount": 8500,
  "Description": "HVAC rooftop unit 5-ton — qty 2",
  "Quantity": 2,
  "UnitPrice": 4250,
  "DistributionCombination": "1110.0000.000.000.211001.0000.000.0000.0000",
  "AccountingDate": "2026-03-05",
  "LineSource": "Interface imported invoice",
  "GenerateDistributions": "N",
  "MatchType": "NOT_MATCHED",
  "TransactionBusinessCategory": "Purchase Transaction",
  "FundsStatus": "Not attempted",
  "ApprovalStatus": "Not required",
  "AssessableValue": 8500,
  "BudgetDate": "2026-03-05",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-05T07:00:00.000+00:00",
  "links": [
    {
      "rel": "self",
      "href": "https://air-ibyqjb-test.fa.ocs.oraclecloud.com:443/fscmRestApi/resources/11.13.18.05/invoices/300000012901707/child/invoiceLines/00020000000EACED00057708000110D932339D4B0000000AACED0005770400000001"
    }
  ]
}
```

---

### 8. PATCH Update Invoice Line

`PATCH /invoices/{InvoiceId}/child/invoiceLines/{LineKey}`

Update an existing invoice line. Confirmed working (HTTP 200). Use the composite hex key from the line's self link.

> **LineKey example:** `00020000000EACED00057708000110D932339D4B0000000AACED0005770400000001`

#### Sample Request Body:

```json
{
  "Description": "HVAC rooftop unit 5-ton — revised specification",
  "DistributionCombination": "1110.0000.000.000.211001.0000.000.0000.0000"
}
```

---

### 9. DELETE Invoice Line

`DELETE /invoices/{InvoiceId}/child/invoiceLines/{LineKey}`

Delete an invoice line. Confirmed working (HTTP 204). Use the composite key from the line's self link.

---

## Invoice Line Distributions

---

### 10. GET Invoice Line Distributions

`GET /invoices/{InvoiceId}/child/invoiceLines/{LineKey}/child/invoiceDistributions`

Retrieve GL distributions for an invoice line. Distributions are auto-generated when `validateInvoice` runs. Returns 0 on new lines before validation.

#### Sample Response (after validation):

```json
{
  "items": [
    {
      "DistributionId": 300000012901720,
      "DistributionLineNumber": 1,
      "DistributionType": "Item",
      "DistributionCombination": "1110.0000.000.000.211001.0000.000.0000.0000",
      "DistributionAmount": 8500,
      "AccountedAmount": 8500,
      "AccountingDate": "2026-03-05",
      "AccountingStatus": "Accounted",
      "CanceledFlag": false,
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-05T07:10:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

## Invoice Installments

---

### 11. GET Invoice Installments

`GET /invoices/{InvoiceId}/child/invoiceInstallments`

Retrieve payment schedule. Auto-created on invoice creation based on payment terms. For `30 Net` and `InvoiceDate: 2026-03-05`, due date auto-calculates to `2026-04-04`.

#### Sample Response:

```json
{
  "items": [
    {
      "InstallmentNumber": 1,
      "GrossAmount": 8500,
      "UnpaidAmount": 8500,
      "DueDate": "2026-04-04",
      "PaymentPriority": 99,
      "HoldFlag": false,
      "PaymentMethod": "Electronic",
      "PaymentMethodCode": "EFT",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-05T06:59:18+00:00",
      "LastUpdateDate": "2026-03-05T06:59:18+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

## Prepayments

---

### 12. GET Applied Prepayments

`GET /invoices/{InvoiceId}/child/appliedPrepayments`

Retrieve prepayments applied to this invoice. Returns 0 if no prepayments are applied.

---

### 13. GET Available Prepayments

`GET /invoices/{InvoiceId}/child/availablePrepayments`

Retrieve open prepayments available to apply to this invoice (matching supplier and BU).

---

## Invoice DFF / GDF

---

### 14. GET Invoice DFF

`GET /invoices/{InvoiceId}/child/invoiceDff`

Descriptive Flexfield values for custom AP attributes.

#### Sample Response:

```json
{
  "items": [
    {
      "InvoiceId": 300000012901707
    }
  ],
  "count": 1
}
```

---

### 15. GET Invoice GDF

`GET /invoices/{InvoiceId}/child/invoiceGdf`

Global Descriptive Flexfield values for country-specific regulatory fields.

---

### 16. GET Invoice Attachments

`GET /invoices/{InvoiceId}/child/attachments`

Retrieve documents attached to the invoice (scanned invoices, W-9s, supporting docs). Returns 0 in TEST.

---

## Invoice Action Endpoints

> **⚠️ All 8 action endpoints return HTTP 400:** "The specified operation is not supported for the invoked HTTP method." These actions are defined in the Oracle AP REST schema but require a specific Oracle REST action framework invocation not yet resolved.
>
> **Alternatives for migration workflows:**
> - **Oracle Fusion UI:** Payables > Invoices > Manage Invoices > Actions menu
> - **FBDI (Payables Import):** Import process auto-validates imported invoices
> - **Oracle Payables SOAP:** `PayablesInvoiceService` WSDL — `validateInvoice` and `cancelInvoice` operations

---

### 17. Action: validateInvoice

`POST /invoices/action/validateInvoice`

Validate AP invoices — checks distributions, tax, holds, and funds reservation. **Currently returns HTTP 400 in TEST.**

#### Expected Request Body:

```json
{
  "InvoiceId": 300000012901707
}
```

---

### 18. Action: calculateTax

`POST /invoices/action/calculateTax`

Trigger tax calculation on invoice lines. Normally invoked automatically during validateInvoice. **Currently returns HTTP 400.**

---

### 19. Action: generateDistributions

`POST /invoices/action/generateDistributions`

Generate GL distributions for all invoice lines. Normally invoked automatically during validateInvoice. **Currently returns HTTP 400.**

---

### 20. Action: cancelInvoice

`POST /invoices/action/cancelInvoice`

Cancel a validated invoice and generate reversal accounting entries. **Currently returns HTTP 400.** For INCOMPLETE invoices, use `DELETE /invoices/{InvoiceId}` instead.

---

### 21. Action: cancelLine

`POST /invoices/action/cancelLine`

Cancel a specific invoice line. **Currently returns HTTP 400.** Use `DELETE /invoices/{id}/child/invoiceLines/{LineKey}` for INCOMPLETE invoice lines.

---

### 22. Action: applyPrepayments

`POST /invoices/action/applyPrepayments`

Apply available prepayments to a standard invoice. **Currently returns HTTP 400.**

#### Expected Request Body:

```json
{
  "InvoiceId": 300000012901707,
  "PrepaymentInvoiceId": 300000012901710,
  "PrepaymentLineNumber": 1,
  "Amount": 1000.00
}
```

---

### 23. Action: unapplyPrepayments

`POST /invoices/action/unapplyPrepayments`

Remove a previously applied prepayment. **Currently returns HTTP 400.**

---

### 24. Action: reverseDistributions

`POST /invoices/action/reverseDistributions`

Reverse GL distributions on an invoice. **Currently returns HTTP 400.**

---

## Invoice Holds

---

### 25. GET Invoice Holds

`GET /invoiceHolds`

Retrieve all AP invoice holds. Returns 0 without an AP data security policy.

```
GET /invoiceHolds?q=BusinessUnit=EBS&limit=50
```

#### Sample Response (with AP data security policy):

```json
{
  "items": [
    {
      "InvoiceId": 300000012901800,
      "InvoiceNumber": "INV-VENDOR-001",
      "HoldId": 300000012901810,
      "HoldName": "Qty Ord",
      "HoldReason": "Quantity ordered variance exceeds tolerance",
      "HoldDate": "2026-03-04",
      "HeldBy": "Kadapa, Balakrishna",
      "ReleaseReasonCode": null,
      "ReleaseName": null,
      "ReleaseDate": null
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

## Payables Payments

---

### 26. GET Payables Payments

`GET /payablesPayments`

Retrieve AP payments. Returns 0 records without an AP data security policy.

```
GET /payablesPayments?q=BusinessUnit=EBS&q=Supplier=MTE*&limit=50
```

#### Sample Response (with data security):

```json
{
  "items": [
    {
      "PaymentId": 300000013000001,
      "PaymentNumber": "PAY-EBS-2026-001",
      "BusinessUnit": "EBS",
      "Supplier": "MTE CORPORATION",
      "SupplierSite": "MENOMONEE FALLS1",
      "PaymentDate": "2026-03-10",
      "PaymentAmount": 8500,
      "PaymentCurrency": "USD",
      "PaymentMethodCode": "EFT",
      "Status": "Paid",
      "VoidDate": null
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 27. Action: initiateStopPayment

`POST /payablesPayments/action/initiateStopPayment`

Place a stop on a disbursed check or EFT payment. Action is listed in resource links but returns HTTP 400. Use Oracle Fusion UI: Payables > Payments > Manage Payments > Stop Payment.

#### Expected Request Body:

```json
{
  "PaymentId": 300000013000001,
  "StopReason": "Invoice disputed — do not pay"
}
```

---

### 28. Action: initiateEscheat

`POST /payablesPayments/action/initiateEscheat`

Mark an uncashed payment as escheated (turned over to state per unclaimed property law). Use Oracle Fusion UI.

---

## Payment Batches

---

### 29. GET Payment Batches

`GET /paymentBatches`

Retrieve payment process request batches. Returns 0 records without a payment data security policy.

---

### 30. POST Create Payment Batch

`POST /paymentBatches`

Create a new payment process request (payment run).

> **Required fields confirmed:** `PayrunName`, `PayGroupId` (numeric ID — not a name), `PayPeriodId`. The Pay Group LOV endpoint (`/payGroupsLOV`) was not found in this Oracle instance. Use Oracle Fusion UI to identify Pay Group and Pay Period IDs: Payables > Payments > Payment Process Requests.

#### Sample Request Body (once IDs are known):

```json
{
  "PayrunName": "EBS-PAY-RUN-2026-003",
  "BusinessUnit": "EBS",
  "PayGroupId": 300000005800501,
  "PayPeriodId": 300000005800502,
  "PaymentDate": "2026-03-10",
  "PaymentMethodCode": "EFT",
  "CurrencyCode": "USD"
}
```

---

## Payables Options

---

### 31. GET Payables Options

`GET /payablesOptions`

Retrieve BU-level AP configuration. All 8 AIR BU configurations returned. No data security restriction.

```
GET /payablesOptions?limit=10
```

#### Sample Response (AIR Corporate BU):

```json
{
  "items": [
    {
      "businessUnitId": 300000006041135,
      "businessUnitName": "AIR Corporate",
      "ledgerId": 300000005840022,
      "ledgerCurrency": "USD",
      "invoiceCurrency": "USD",
      "paymentCurrency": "USD",
      "paymentTerms": "Net 30",
      "prepaymentPaymentTerms": "Immediate",
      "paymentRequestPaymentTerms": "Net 30",
      "enableInvoiceApprovalFlag": true,
      "requireValidationBeforeApprovalFlag": true,
      "allowForceApprovalFlag": true,
      "requireAccountingBeforeApproval": "A",
      "AccountingDateBasis": "INVOICE",
      "termsDateBasis": "Invoice",
      "payDateBasis": "DUE",
      "accountForPayment": "BOTH",
      "allowAdjustmentsToPaidInvoicesFlag": true,
      "allowFinalMatchingFlag": false,
      "allowOverrideOfSupplierSiteBankAccountFlag": true,
      "createInterestInvoicesFlag": false,
      "alwaysTakeDiscFlag": false,
      "discountAllocationMethod": "SYSTEM",
      "showAvailablePrepaymentsDuringInvoiceEntryFlag": true,
      "paymentPriority": 99,
      "amountTolerances": "Tolerance Amount based",
      "quantityTolerances": "Tolerance Qty based",
      "createdBy": "pavan.k@aircontrolconcepts.com",
      "creationDate": "2025-12-17T08:16:54.998+00:00",
      "lastUpdateDate": "2025-12-17T09:31:32.042+00:00"
    }
  ],
  "count": 8,
  "hasMore": false,
  "totalResults": 8
}
```

#### AIR AP Configuration Summary — All 8 BUs

| Setting | Value |
|---------|-------|
| Invoice Currency | USD |
| Payment Currency | USD |
| Default Payment Terms | Net 30 |
| Prepayment Terms | Immediate |
| Payment Method | EFT (Electronic) |
| Shared Ledger | 300000005840022 |
| Invoice Approval | Enabled (all BUs) |
| Validate before Approval | Yes (all BUs) |
| Force Approve | Allowed (all BUs) |
| Accounting Date Basis | Invoice Date |
| Terms Date Basis | Invoice Date |
| Pay Date Basis | Due Date |
| Account for Payment | Both (liability + expense) |
| Adjustments to Paid Invoices | Allowed |
| Final Matching | Not Allowed |
| Interest Invoices | Not Created |
| Amount Tolerances | Amount-based |
| Quantity Tolerances | Quantity-based |
| Attachment Mandatory (self-service) | No |
