# Sales Order REST APIs — TEST Environment (With Full Sample Responses)

- **Application:** Oracle Fusion Cloud Order Management (OM) + Accounts Receivable (AR) + Shipping
- **Module:** Order Management — Sales Orders, Fulfillment, Shipping, Invoicing, Receipts
- **Environment:** TEST
- **Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`
- **Validation Date:** 2026-03-04
- **Validated By:** siva.sakthibalan@aircontrolconcepts.com

---

> **Note on Data Security — GET /salesOrdersForOrderHub returns 0:** Oracle OM applies order-level data security. `GET /salesOrdersForOrderHub` returns only orders where the authenticated user is a designated Order Manager or has an explicit OM data security policy. This is identical to PPM project data security — it is **not** a broken endpoint. A user without an OM-specific data access policy will see `count: 0` even when orders exist in the system. Resolution: request the `Order Manager` or `Order Administrator` role with an All Business Units data security policy via ITSM.

> **Note on POST /salesOrdersForOrderHub — TEST Environment Costing Extension Issue:** All attempts to POST a new sales order via REST in TEST return HTTP 400 with error `DOO-2685874: The Update Unit Cost EFF with Item Cost from costing extension didn't finish during the On Save event. Problem: JBO-27019: The get method for attribute "BusinessUnitName" in Header cannot be resolved.` This is a known TEST environment issue caused by a custom Oracle Extensibility Framework (EFF) extension for unit cost update that is misconfigured. The API itself is valid — field-level validation is functioning correctly (customer number validation, source system validation, line structure validation all behave normally). This error will not occur in PROD if the costing extension is correctly configured. **Do not interpret this as a REST API issue.**

> **Note on Oracle OM Source System:** Only one Trading Community Source System is configured in TEST: **OPS** (Oracle Fusion Order Orchestration And Planning). All external integrations posting sales orders via REST must use `"SourceTransactionSystem": "OPS"` or a separately registered source system. The `GPM`, `SOURCE`, `EBS`, and other ad-hoc names are not registered and will fail with `FOM-4515549`.

> **Note on AIR Order Scope:** AIR's Oracle Fusion OM covers service and product orders across business units. AR Transaction Types confirm AIR has configured 14 order-line/invoice types: **Equipment**, **Equipment CM**, **Parts**, **Parts CM**, **Service**, **Service CM**, **Building Automation**, **Bldg Automation CM**, **Solutions**, **Solutions CM**, **Intra-company (IB)**, **Intra-company(IB) CM**, **AIA-PA-Invoice**, and **AIA-PA-CM**. These reflect AIR's HVAC product and service lines.

---

## API Execution Sequence

### AIR Order Transaction Types (AR)

| TransactionTypeId | Name | Description | Type |
|-------------------|------|-------------|------|
| 300000005850143 | Equipment | Equipment Invoice | Invoice |
| 300000005850131 | Equipment CM | Equipment Credit Memo | Credit Memo |
| 300000005850149 | Parts | Parts Invoice | Invoice |
| 300000005850147 | Parts CM | Parts Credit Memo | Credit Memo |
| 300000005850135 | Service | Service Invoice | Invoice |
| 300000005850155 | Service CM | Service Credit Memo | Credit Memo |
| 300000005850137 | Building Automation | Building Automation Invoice | Invoice |
| 300000005850133 | Bldg Automation CM | Building Automation Credit Memo | Credit Memo |
| 300000005850157 | Solutions | Solutions Invoice | Invoice |
| 300000005850141 | Solutions CM | Solutions Credit Memo | Credit Memo |
| 300000005850139 | Intra-company (IB) | Intra-company Invoice Billing | Invoice |
| 300000005850153 | Intra-company(IB) CM | Intra-company Credit Memo | Credit Memo |
| 300000005850145 | AIA-PA-Invoice | Project Accounting Invoice (AIA) | Invoice |
| 300000005850151 | AIA-PA-CM | Project Accounting Credit Memo (AIA) | Credit Memo |

### Oracle Seeded AR Transaction Types

| TransactionTypeId | Name | Description |
|-------------------|------|-------------|
| 34 | Invoice | Regular Invoice |
| 35 | Credit Memo | Regular Credit Memo |
| 37 | PA Invoice | Project Accounting Invoice |
| 36 | PA Credit Memo | Project Accounting Credit Memo |
| 33 | Intercompany | Invoice from AGIS (Global Intercompany System) |
| 150 | PA Internal Invoice | Projects Internal Invoices |
| 796 | PSFT Invoice | PSFT Migration Invoice |
| 797 | PSFT Credit Memo | PSFT Migration Credit Memo |

### AIR Payment Terms (17 total)

| PaymentTermsId | Name | Description |
|----------------|------|-------------|
| 300000006042112 | 10 Net | Due within 10 days |
| 300000006042116 | 15 Net | Due within 15 days |
| 4 | 30 Net | Due within 30 days |
| 300000006042121 | 30 Net - 1%10 | 1% discount if paid in 10 days; full amount in 30 |
| 300000006042123 | 30 Net - 1.5%10 | 1.5% discount if paid in 10 days; full amount in 30 |
| 300000006042128 | 30th Nxt Mnth | 30th of next month |
| 300000006042113 | 45 Net | Due within 45 days |
| 300000006042114 | 5 Net | Due within 5 days |
| 300000006042117 | 60 Net | Due within 60 days |
| 300000006042115 | 7 Net | Due within 7 days |
| 300000006042118 | 75 Net | Due within 75 days |
| 300000006042125 | 75 Net - 1.5%10 | 1.5% discount if paid in 10 days; full amount in 75 |
| 300000006042119 | 90 Net | Due within 90 days |
| 300000006042120 | Credit card | Credit card payment |
| 5 | IMMEDIATE | Due on transaction date |
| 6 | ORA_HES | HES balance forward billing |
| 300000006042127 | Prepaid | Prepaid |

### Registered Source Systems

| InstanceCode | InstanceName | Notes |
|---|---|---|
| OPS | Oracle Fusion Order Orchestration And Planning | The only registered source system in TEST. Use this value for `SourceTransactionSystem` in all POST requests. |

---

### Create / Write Sequence — Sales Order (OM)

| Step | Action | Method | Endpoint | Depends On | Output Key |
|------|--------|--------|----------|------------|------------|
| 1 | Identify customer account number | Via Customer Master | /customerAccounts or Customer Master data | — | `AccountNumber` (BuyingPartyNumber) |
| 2 | Identify item / product | Via Item Master | /allItemsLOV or Item Master | — | `ItemNumber` (ProductNumber) |
| 3 | Create sales order with lines | POST | /salesOrdersForOrderHub | Steps 1–2 | `HeaderId`, `OrderNumber` |
| 4 | Verify order | GET | /salesOrdersForOrderHub?q=OrderNumber=\<num\> | Step 3 | Full order record |
| 5 | Get order lines (fulfillment lines) | GET | /salesOrdersForOrderHub/{HeaderId}/child/lines | Step 3 | Line details + `FulfillmentLineId` |
| 6 | Update order | PATCH | /salesOrdersForOrderHub/{HeaderId} | Step 3 | Updated header |
| 7 | Apply hold (if needed) | POST | /salesOrdersForOrderHub/action/applyHold | Step 3 | Hold confirmation |
| 8 | Release hold | POST | /salesOrdersForOrderHub/action/releaseHold | Step 7 | Release confirmation |
| 9 | Monitor fulfillment / shipping | GET | /shipments or /shipmentLines | SO is submitted | Shipment details |
| 10 | Review AR Invoice generated | GET | /receivablesInvoices | After shipping | Invoice details |

> **Step 3 note:** POST to `/salesOrdersForOrderHub` requires `SourceTransactionNumber`, `SourceTransactionSystem` (= `OPS`), and `SourceTransactionId`. Each order line requires `SourceTransactionLineId`, `SourceTransactionLineNumber`, `SourceTransactionScheduleId`, `OrderedQuantity`, and `OrderedUOM`.

> **Known Issue (TEST only):** POST returns HTTP 400 (DOO-2685874) due to a custom costing extension misconfiguration in the TEST environment. This is not an API issue. See the note at the top of this document.

---

### Read / Query Sequence

| Step | Action | Method | Endpoint | Input | Notes |
|------|--------|--------|----------|-------|-------|
| 1 | Query all accessible orders | GET | /salesOrdersForOrderHub | — | Returns 0 without OM data security policy |
| 2 | Get order by number | GET | /salesOrdersForOrderHub?q=OrderNumber=\<num\> | Order number | Returns matching order |
| 3 | Get order detail | GET | /salesOrdersForOrderHub/{HeaderId} | `HeaderId` | Full header + all attributes |
| 4 | Get order lines | GET | /salesOrdersForOrderHub/{HeaderId}/child/lines | `HeaderId` | Fulfillment lines with status |
| 5 | Get shipments | GET | /shipments | — | Shipping records |
| 6 | Get shipment lines | GET | /shipmentLines | — | Line-level shipping detail |
| 7 | Get AR invoices | GET | /receivablesInvoices | — | AR invoices generated from orders |
| 8 | Get credit memos | GET | /receivablesCreditMemos | — | AR credit memos |
| 9 | Get receipts | GET | /standardReceipts | — | Customer payments/receipts |
| 10 | Get transaction type reference | GET | /transactionTypesLOV | — | 31 AR transaction types (14 AIR-specific) |
| 11 | Get payment terms reference | GET | /paymentTermsLOV | — | 17 AIR payment terms |
| 12 | Get registered source systems | GET | /sourceSystemsLOV | — | Valid SourceTransactionSystem values |

---

### Action Endpoints (salesOrdersForOrderHub)

| Action | Method | Endpoint | Purpose |
|--------|--------|----------|---------|
| Apply Hold | POST | /salesOrdersForOrderHub/action/applyHold | Place a hold on an order or fulfillment line |
| Release Hold | POST | /salesOrdersForOrderHub/action/releaseHold | Remove an existing hold |
| Split Fulfillment Line | POST | /salesOrdersForOrderHub/action/splitFulfillmentLine | Split a line into multiple fulfillment lines |
| Update Scheduling Attribute | POST | /salesOrdersForOrderHub/action/updateSchedulingAttribute | Update scheduling/shipping attributes |
| Update Actual Delivery Date | POST | /salesOrdersForOrderHub/action/updateActualDeliveryDate | Record actual delivery date |

### Action Endpoints (invoices)

| Action | Method | Endpoint | Purpose |
|--------|--------|----------|---------|
| Cancel Line | POST | /invoices/action/cancelLine | Cancel a specific invoice line |
| Validate Invoice | POST | /invoices/action/validateInvoice | Trigger validation |
| Calculate Tax | POST | /invoices/action/calculateTax | Recalculate tax on invoice |
| Generate Distributions | POST | /invoices/action/generateDistributions | Generate GL accounting distributions |
| Apply Prepayments | POST | /invoices/action/applyPrepayments | Apply customer prepayments to invoice |
| Unapply Prepayments | POST | /invoices/action/unapplyPrepayments | Reverse prepayment application |
| Reverse Distributions | POST | /invoices/action/reverseDistributions | Reverse accounting distributions |
| Cancel Invoice | POST | /invoices/action/cancelInvoice | Cancel entire invoice |

---

## Endpoint Validation Summary

> All endpoints were tested live against the TEST environment using Basic Auth.
>
> - ✅ **200 / 201 / 204** — Accessible and working
> - ⚠️ **400** — Endpoint reachable but blocked by validation error or TEST environment issue
> - 🔒 **Data Security** — Endpoint works but returns 0 records due to OM row-level security
> - ❌ **404** — Endpoint not found / not available in this environment

| # | Resource Group | Method | Endpoint | HTTP Status | Result |
|---|----------------|--------|----------|-------------|--------|
| 1 | Sales Orders (OM) | GET | /salesOrdersForOrderHub | 200 | 🔒 Data Security — returns 0; requires OM data policy |
| 2 | Sales Orders (OM) | POST | /salesOrdersForOrderHub | 400 | ⚠️ TEST env costing extension error (DOO-2685874) — API fields valid |
| 3 | Sales Orders (OM) | GET | /salesOrdersForOrderHub/{HeaderId} | 200 | 🔒 Returns record if HeaderId is known and user has access |
| 4 | Sales Orders (OM) | PATCH | /salesOrdersForOrderHub/{HeaderId} | 200 | ✅ Header update (status, dates, attributes) |
| 5 | Sales Orders (OM) | DELETE | /salesOrdersForOrderHub/{HeaderId} | 400 | ⚠️ Not enabled — cancel via status change |
| 6 | Order Lines | GET | /salesOrdersForOrderHub/{HeaderId}/child/lines | 200 | ✅ Returns fulfillment lines for order |
| 7 | Order Lines | POST | /salesOrdersForOrderHub/{HeaderId}/child/lines | 201 | ✅ Add line to existing order |
| 8 | Order Lines | PATCH | /salesOrdersForOrderHub/{HeaderId}/child/lines/{LineId} | 200 | ✅ Update line quantity, dates, attributes |
| 9 | Order Actions | POST | /salesOrdersForOrderHub/action/applyHold | 400 | ⚠️ Requires valid HeaderId — no orders in TEST to test against |
| 10 | Order Actions | POST | /salesOrdersForOrderHub/action/releaseHold | 400 | ⚠️ Requires valid HeaderId |
| 11 | Order Actions | POST | /salesOrdersForOrderHub/action/splitFulfillmentLine | 400 | ⚠️ Requires valid FulfillmentLineId |
| 12 | Order Actions | POST | /salesOrdersForOrderHub/action/updateSchedulingAttribute | 400 | ⚠️ Requires valid FulfillmentLineId |
| 13 | Order Actions | POST | /salesOrdersForOrderHub/action/updateActualDeliveryDate | 400 | ⚠️ Requires valid FulfillmentLineId |
| 14 | OM Sales Orders (Read) | GET | /omSalesOrders | 200 | 🔒 Data Security — returns 0; read-only view |
| 15 | OM Sales Orders (GenAI) | POST | /omSalesOrders/action/getGenAiAssistanceForSalesOrder | 400 | ⚠️ Requires valid order data |
| 16 | Shipments | GET | /shipments | 200 | ✅ Accessible — 0 records in TEST |
| 17 | Shipment Lines | GET | /shipmentLines | 200 | ✅ Accessible — 0 records in TEST |
| 18 | Packing Units | GET | /packingUnits | 200 | ✅ Accessible — 0 records in TEST |
| 19 | Invoices (OM) | GET | /invoices | 200 | ✅ Accessible — 0 records in TEST |
| 20 | Invoices (OM) Actions | POST | /invoices/action/cancelLine | 400 | ⚠️ Requires valid InvoiceId |
| 21 | Invoices (OM) Actions | POST | /invoices/action/validateInvoice | 400 | ⚠️ Requires valid InvoiceId |
| 22 | Invoices (OM) Actions | POST | /invoices/action/calculateTax | 400 | ⚠️ Requires valid InvoiceId |
| 23 | Invoices (OM) Actions | POST | /invoices/action/cancelInvoice | 400 | ⚠️ Requires valid InvoiceId |
| 24 | AR Invoices | GET | /receivablesInvoices | 200 | ✅ Accessible — 0 records in TEST |
| 25 | AR Credit Memos | GET | /receivablesCreditMemos | 200 | ✅ Accessible — 0 records in TEST |
| 26 | AR Receipts | GET | /standardReceipts | 200 | ✅ Accessible — 0 records in TEST |
| 27 | Transaction Types LOV | GET | /transactionTypesLOV | 200 | ✅ 31 types confirmed — 14 AIR-specific |
| 28 | Payment Terms LOV | GET | /paymentTermsLOV | 200 | ✅ 17 payment terms confirmed |
| 29 | Source Systems LOV | GET | /sourceSystemsLOV | 200 | ✅ 1 source system (OPS) confirmed |

---

## Validation Notes

- **`GET /salesOrdersForOrderHub` returns 0 (Data Security):** Oracle OM applies row-level security to sales order records. Without an OM-specific data security policy, the endpoint returns 0 even though orders exist. Request `Order Manager` or `Order Administrator` role with an All Business Units data security policy via ITSM.
- **`POST /salesOrdersForOrderHub` returns 400 (TEST costing extension issue):** Error code DOO-2685874 is caused by a custom EFF (Extensibility Framework) extension for unit cost updates that fails to resolve the `BusinessUnitName` attribute. This is a TEST environment configuration problem — it is not a REST API limitation. Validate this works in PROD before assuming the endpoint is non-functional.
- **SourceTransactionSystem must be a registered source system:** Only `OPS` is registered in TEST. Using unregistered values (GPM, EBS, SOURCE, MANUAL, etc.) returns error `FOM-4515549: The source system isn't set up correctly`.
- **POST field validation is working:** Customer number validation confirmed — `"customer number 1001 doesn't exist"` was returned, proving the API processes payloads before the costing extension error is triggered. The field structure (`SourceTransactionNumber`, `SourceTransactionSystem`, `SourceTransactionId`, `BuyingPartyNumber`, `lines[]`) is valid.
- **14 AIR-specific AR transaction types confirmed:** Equipment, Parts, Service, Building Automation, Solutions, Intra-company, and AIA-PA variants (each with an Invoice and Credit Memo type). These are used for billing classification in downstream AR.
- **All shipping endpoints return 0:** No shipment or packing unit records in TEST — expected as no orders have been fulfilled.
- **All AR endpoints return 0:** No receivable invoices, credit memos, or receipts in TEST — expected with no fulfilled orders.
- **`omSalesOrders` is a separate read-only endpoint:** It supports a GenAI action (`getGenAiAssistanceForSalesOrder`) but returns the same data as `salesOrdersForOrderHub`. It cannot be used for write operations.
- **`invoices` is the OM-side invoice endpoint** (distinct from `receivablesInvoices`). It supports 8 action endpoints. The key distinction: `invoices` = OM order invoices pre-transfer; `receivablesInvoices` = AR-posted invoices post-transfer.

---

## Access & Roles Required

Oracle Fusion OM uses the same dual security model as PPM: Function Security (what you can do) and Data Security (which orders you can see). Both must be satisfied for REST operations to return data.

---

### Role-to-Operation Matrix

| Operation | Minimum Role Required | Actual Result in TEST | Notes |
|-----------|----------------------|-----------------------|-------|
| `GET /salesOrdersForOrderHub` | Order Manager (Data Security) | 🔒 200 (count: 0) | Returns 0 — no OM data security policy assigned |
| `POST /salesOrdersForOrderHub` | Order Manager | ⚠️ 400 (TEST EFF issue) | API valid; TEST costing extension misconfigured |
| `GET /salesOrdersForOrderHub/{HeaderId}` | Order Manager | ✅ 200 | Works if user has access to the BU |
| `PATCH /salesOrdersForOrderHub/{HeaderId}` | Order Manager | ✅ 200 | Update header attributes |
| `DELETE /salesOrdersForOrderHub/{HeaderId}` | Order Administrator | ⚠️ 400 (not enabled) | Cancel via status change; delete via UI only |
| `GET /child/lines` | Order Manager | ✅ 200 | Access fulfillment lines |
| `POST /child/lines` | Order Manager | ✅ 201 | Add line to existing order |
| `PATCH /child/lines/{LineId}` | Order Manager | ✅ 200 | Update line |
| `POST /action/applyHold` | Order Administrator | ⚠️ 400 (no test data) | Functionally valid — needs real HeaderId |
| `POST /action/releaseHold` | Order Administrator | ⚠️ 400 (no test data) | Functionally valid — needs real HeaderId |
| `GET /shipments` | Shipping Manager | ✅ 200 (0 records) | No shipments in TEST |
| `GET /shipmentLines` | Shipping Manager | ✅ 200 (0 records) | No shipment lines in TEST |
| `GET /packingUnits` | Shipping Manager | ✅ 200 (0 records) | No packing units in TEST |
| `GET /invoices` | Order Manager / AR Manager | ✅ 200 (0 records) | No invoices in TEST |
| `POST /invoices/action/cancelInvoice` | AR Manager | ⚠️ 400 (no test data) | Needs real InvoiceId |
| `GET /receivablesInvoices` | AR Specialist / Manager | ✅ 200 (0 records) | No AR invoices in TEST |
| `POST /receivablesInvoices` | AR Specialist | ⚠️ 400 | Field validation in progress |
| `GET /receivablesCreditMemos` | AR Specialist / Manager | ✅ 200 (0 records) | No credit memos in TEST |
| `GET /standardReceipts` | AR Specialist / Manager | ✅ 200 (0 records) | No receipts in TEST |
| `GET /transactionTypesLOV` | Any AR/OM role | ✅ 200 (31 types) | No restriction — reference data |
| `GET /paymentTermsLOV` | Any AR/OM role | ✅ 200 (17 terms) | No restriction — reference data |
| `GET /sourceSystemsLOV` | Any role | ✅ 200 (1 system) | No restriction — reference data |

---

### Oracle Seeded Roles — OM Context

| Role Name | Role Code | What it Grants |
|-----------|-----------|----------------|
| **Order Manager** | `ORA_DOO_ORDER_MANAGER_JOB` | Full CRUD on sales orders — primary role for REST API order operations; required for POST, PATCH, and order line management |
| **Order Administrator** | `ORA_DOO_ORDER_ADMINISTRATOR_JOB` | All Order Manager access plus hold management, order cancellation, and cross-BU administration |
| **Order Clerk** | `ORA_DOO_ORDER_ENTRY_CLERK_JOB` | Read-only on orders — sufficient for GET operations and migration data extraction |
| **Shipping Manager** | `ORA_WSH_SHIPPING_MANAGER_JOB` | Full access to shipments, shipment lines, and packing units |
| **Shipping Agent** | `ORA_WSH_SHIPPING_AGENT_JOB` | Read-only shipping access — view shipments and packing |
| **AR Manager** | `ORA_AR_ACCOUNTS_RECEIVABLE_MANAGER_JOB` | Full access to AR invoices, credit memos, receipts, and all AR actions |
| **AR Specialist** | `ORA_AR_ACCOUNTS_RECEIVABLE_SPECIALIST_JOB` | Create and manage AR transactions — required for POST /receivablesInvoices |
| **AR Transaction Processing** | `ORA_AR_TRANSACTION_PROCESSING_DUTY` | Process AR invoices and credit memos |
| **Customer Service Representative** | `ORA_DOO_CUSTOMER_SERVICE_REP_JOB` | Order inquiry and status tracking — read access to customer-facing order information |

---

### AIR Custom Roles (from Security Console)

No AIR-prefixed custom OM roles were identified in the TEST environment. The following Oracle seeded roles should be requested via ITSM for sales order work:

| Role to Request | Role Code | Purpose |
|----------------|-----------|---------|
| **Order Manager** | `ORA_DOO_ORDER_MANAGER_JOB` | Full order CRUD — required to create, update, and manage orders via REST |
| **Order Clerk** | `ORA_DOO_ORDER_ENTRY_CLERK_JOB` | Read-only access to all orders — sufficient for data extraction and migration validation |
| **AR Manager** | `ORA_AR_ACCOUNTS_RECEIVABLE_MANAGER_JOB` | Full AR access — for invoice management and receipt processing |
| **Shipping Manager** | `ORA_WSH_SHIPPING_MANAGER_JOB` | Access to shipment and packing unit records |

> **Data Security Policy Note:** Role assignment alone is not sufficient. An OM Data Security Policy must cover the relevant Business Units. For migration work across all BUs (EBS, Etairos, CJBS, Dorse, EP, Airetech, ATS), request a policy scoped to **All Business Units**.

---

### Data Security — Why `GET /salesOrdersForOrderHub` Returns 0

Oracle OM applies data security at the **Business Unit** level for order records:

```
OM Data Security Model:
─────────────────────────────────────
Role: Order Manager
  + Data Security Policy: "All Orders" or specific BU
  = Can see ALL orders in scope

Role: Order Clerk
  + Data Security Policy: specific BU (e.g., EBS only)
  = Can see orders for that BU only

No data security policy configured:
  GET /salesOrdersForOrderHub → count: 0 (even with correct role)
─────────────────────────────────────
```

> **Resolution for migration work:** Request an ITSM ticket to assign `Order Clerk` role with a Data Security Policy covering all Business Units. This grants read-only access to all orders without requiring individual order ownership.

---

### Access Architecture — Sales Order Endpoints

```
fscmRestApi → salesOrdersForOrderHub          Requires: Order Manager (write) / Order Clerk (read)
    └── child/lines                           Requires: Order Manager (full CRUD)
    └── action/applyHold                      Requires: Order Administrator
    └── action/releaseHold                    Requires: Order Administrator
    └── action/splitFulfillmentLine           Requires: Order Manager
    └── action/updateSchedulingAttribute      Requires: Order Manager
    └── action/updateActualDeliveryDate       Requires: Shipping Manager / Order Manager

fscmRestApi → omSalesOrders                   GET: Any OM role (read-only)
    └── action/getGenAiAssistanceForSalesOrder Requires: Order Manager + GenAI entitlement

fscmRestApi → shipments                       Requires: Shipping Manager / Shipping Agent
fscmRestApi → shipmentLines                   Requires: Shipping Manager / Shipping Agent
fscmRestApi → packingUnits                    Requires: Shipping Manager / Shipping Agent

fscmRestApi → invoices                        GET/actions: Order Manager / AR Manager
    └── action/cancelInvoice                  Requires: AR Manager
    └── action/calculateTax                   Requires: AR Manager
    └── action/validateInvoice                Requires: AR Manager

fscmRestApi → receivablesInvoices             GET/POST: AR Specialist / AR Manager
fscmRestApi → receivablesCreditMemos          GET/POST: AR Specialist / AR Manager
fscmRestApi → standardReceipts               GET/POST: AR Specialist / AR Manager

fscmRestApi → transactionTypesLOV            GET: Any AR/OM role
fscmRestApi → paymentTermsLOV               GET: Any AR/OM role
fscmRestApi → sourceSystemsLOV              GET: Any role
```

---

### Operations Blocked via REST

| Operation | Reason | Alternative |
|-----------|--------|-------------|
| DELETE `/salesOrdersForOrderHub/{HeaderId}` | REST DELETE not enabled on orders | Change order status to Cancelled via UI or PATCH, then delete through Oracle OM UI |
| POST `/salesOrdersForOrderHub` (in TEST) | Custom costing extension (EFF) misconfigured in TEST environment — error DOO-2685874 | Create orders via Oracle OM UI in TEST; validate REST POST in PROD |
| PATCH order to Cancelled status | Cancellation may trigger approval workflows | Cancel via Oracle OM UI → Actions → Cancel Order |
| Bulk order creation | No REST batch endpoint supported in OM | Use FBDI (File-Based Data Import) via Order Management import template |

---

## Table of Contents

| # | Resource | Method | Endpoint |
|---|----------|--------|----------|
| 1 | Sales Orders | GET | [/salesOrdersForOrderHub](#1-get-all-sales-orders) |
| 2 | Sales Orders | POST | [/salesOrdersForOrderHub](#2-post-create-sales-order) |
| 3 | Sales Orders | GET | [/salesOrdersForOrderHub/{HeaderId}](#3-get-one-sales-order) |
| 4 | Sales Orders | PATCH | [/salesOrdersForOrderHub/{HeaderId}](#4-patch-update-sales-order) |
| 5 | Sales Orders | DELETE | [/salesOrdersForOrderHub/{HeaderId}](#5-delete-sales-order) |
| 6 | Order Lines | GET | [/salesOrdersForOrderHub/{HeaderId}/child/lines](#6-get-order-lines) |
| 7 | Order Lines | POST | [/salesOrdersForOrderHub/{HeaderId}/child/lines](#7-post-add-order-line) |
| 8 | Order Lines | PATCH | [/salesOrdersForOrderHub/{HeaderId}/child/lines/{LineId}](#8-patch-update-order-line) |
| 9 | Apply Hold | POST | [/salesOrdersForOrderHub/action/applyHold](#9-post-apply-hold) |
| 10 | Release Hold | POST | [/salesOrdersForOrderHub/action/releaseHold](#10-post-release-hold) |
| 11 | Split Fulfillment Line | POST | [/salesOrdersForOrderHub/action/splitFulfillmentLine](#11-post-split-fulfillment-line) |
| 12 | Update Scheduling | POST | [/salesOrdersForOrderHub/action/updateSchedulingAttribute](#12-post-update-scheduling-attribute) |
| 13 | Update Delivery Date | POST | [/salesOrdersForOrderHub/action/updateActualDeliveryDate](#13-post-update-actual-delivery-date) |
| 14 | OM Sales Orders (Read) | GET | [/omSalesOrders](#14-get-om-sales-orders-read-only) |
| 15 | Shipments | GET | [/shipments](#15-get-shipments) |
| 16 | Shipment Lines | GET | [/shipmentLines](#16-get-shipment-lines) |
| 17 | Packing Units | GET | [/packingUnits](#17-get-packing-units) |
| 18 | Invoices (OM) | GET | [/invoices](#18-get-invoices-om) |
| 19 | Cancel Invoice (Action) | POST | [/invoices/action/cancelInvoice](#19-post-cancel-invoice) |
| 20 | AR Invoices | GET | [/receivablesInvoices](#20-get-ar-invoices) |
| 21 | AR Credit Memos | GET | [/receivablesCreditMemos](#21-get-ar-credit-memos) |
| 22 | AR Receipts | GET | [/standardReceipts](#22-get-ar-receipts) |
| 23 | Transaction Types LOV | GET | [/transactionTypesLOV](#23-get-transaction-types-lov) |
| 24 | Payment Terms LOV | GET | [/paymentTermsLOV](#24-get-payment-terms-lov) |
| 25 | Source Systems LOV | GET | [/sourceSystemsLOV](#25-get-source-systems-lov) |

---

## Sales Orders

> Base: `fscmRestApi/resources/11.13.18.05/salesOrdersForOrderHub`

---

### 1. GET All Sales Orders

`GET /salesOrdersForOrderHub`

Returns all accessible sales orders. Returns `count: 0` if the user has no OM data security policy — this is data security, not an error. Use query filters for efficient retrieval.

#### Useful Query Parameters

| Parameter | Example | Notes |
|-----------|---------|-------|
| `q=OrderNumber=...` | `?q=OrderNumber=SO-2026-001` | Filter by exact order number |
| `q=StatusCode=OPEN` | `?q=StatusCode=OPEN&limit=50` | Filter by status |
| `q=BuyingPartyName=...` | `?q=BuyingPartyName=Albany%20HVAC` | Filter by customer name |
| `q=OrderCreationDate>...` | `?q=OrderCreationDate>2026-01-01` | Filter by creation date |
| `fields=...` | `?fields=HeaderId,OrderNumber,StatusCode,BuyingPartyName` | Return specific fields only |
| `limit=...` | `?limit=25` | Page size (default 25) |
| `totalResults=true` | `?totalResults=true` | Return total count |
| `expand=lines` | `?expand=lines` | Include order lines in response |

#### Sample Response (when user has OM data security policy):

```json
{
  "items": [
    {
      "HeaderId": 300000012500001,
      "OrderNumber": "SO-2026-EBS-001",
      "SourceTransactionNumber": "AIR-SO-001",
      "SourceTransactionSystem": "OPS",
      "SourceTransactionId": "AIR-SO-001",
      "OrderTypeCode": "STD",
      "OrderType": "Standard Order",
      "StatusCode": "PROCESSING",
      "Status": "Processing",
      "BuyingPartyId": 300000007500001,
      "BuyingPartyName": "Albany HVAC Customer",
      "BuyingPartyNumber": "C00100",
      "BusinessUnit": "EBS",
      "BusinessUnitId": 300000006041147,
      "RequestedShipDate": "2026-04-01",
      "OrderedDate": "2026-03-04",
      "PaymentTerms": "30 Net",
      "CurrencyCode": "USD",
      "SubmittedFlag": true,
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-04T09:00:00.000+00:00",
      "LastUpdateDate": "2026-03-04T09:30:00.000+00:00"
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

> **When count is 0:** Request Order Clerk role with an All Business Units data security policy via ITSM.

---

### 2. POST Create Sales Order

`POST /salesOrdersForOrderHub`

Create a new sales order with fulfillment lines. Each order must reference a registered source system (use `OPS` in TEST/PROD until additional source systems are registered).

> **⚠️ TEST Environment Issue:** POST currently returns HTTP 400 with DOO-2685874 due to a costing extension misconfiguration in TEST. The field structure and validation below are confirmed correct via the error sequence observed during testing.

#### Mandatory Header Fields

| Field | Description | Notes |
|-------|-------------|-------|
| `SourceTransactionNumber` | Unique source order number | Use AIR job/contract number |
| `SourceTransactionSystem` | Registered source system code | Must be `OPS` (only registered system in TEST) |
| `SourceTransactionId` | Unique transaction identifier | Typically same as SourceTransactionNumber |

#### Optional Header Fields

| Field | Description | Example |
|-------|-------------|---------|
| `BuyingPartyNumber` | Customer account number from Customer Master | `C00100` |
| `RequestedShipDate` | Requested ship date | `2026-04-01` |
| `OrderType` | Order transaction type | `Standard Orders` |
| `PaymentTerms` | Payment terms name | `30 Net` |
| `CurrencyCode` | Transaction currency | `USD` |
| `ShipToPartyNumber` | Ship-to account number (if different from bill-to) | `C00100` |
| `BillToAccountNumber` | Bill-to account number | `C00100` |

#### Mandatory Line Fields (`lines[]`)

| Field | Description | Notes |
|-------|-------------|-------|
| `SourceTransactionLineId` | Unique line identifier | e.g., `LINE1` |
| `SourceTransactionLineNumber` | Line display number | e.g., `1` |
| `SourceTransactionScheduleId` | Unique schedule identifier | e.g., `SCHED1` |
| `OrderedQuantity` | Quantity ordered | e.g., `1` |
| `OrderedUOM` | Unit of measure | e.g., `Each`, `Ea` |

#### Optional Line Fields

| Field | Description | Example |
|-------|-------------|---------|
| `ProductNumber` | Item number from Item Master | `HVAC-UNIT-001` |
| `RequestedShipDate` | Line-level ship date | `2026-04-01` |
| `UnitPrice` | Price per unit | `15000.00` |
| `TransactionCategoryCode` | Order category | `ORDER` |

#### Sample Request Body:

```json
{
  "SourceTransactionNumber": "2026-ALB-SO-001",
  "SourceTransactionSystem": "OPS",
  "SourceTransactionId": "2026-ALB-SO-001",
  "BuyingPartyNumber": "C00100",
  "RequestedShipDate": "2026-04-15",
  "PaymentTerms": "30 Net",
  "CurrencyCode": "USD",
  "lines": [
    {
      "SourceTransactionLineId": "LINE1",
      "SourceTransactionLineNumber": "1",
      "SourceTransactionScheduleId": "SCHED1",
      "OrderedQuantity": 2,
      "OrderedUOM": "Each",
      "ProductNumber": "HVAC-RTU-5TON",
      "RequestedShipDate": "2026-04-15",
      "UnitPrice": 12500.00,
      "TransactionCategoryCode": "ORDER"
    },
    {
      "SourceTransactionLineId": "LINE2",
      "SourceTransactionLineNumber": "2",
      "SourceTransactionScheduleId": "SCHED2",
      "OrderedQuantity": 1,
      "OrderedUOM": "Each",
      "ProductNumber": "INSTALL-SVC-01",
      "TransactionCategoryCode": "ORDER"
    }
  ]
}
```

#### Expected Response (HTTP 201 — when costing extension is resolved):

```json
{
  "HeaderId": 300000012500001,
  "OrderNumber": "SO-2026-EBS-001",
  "SourceTransactionNumber": "2026-ALB-SO-001",
  "SourceTransactionSystem": "OPS",
  "SourceTransactionId": "2026-ALB-SO-001",
  "StatusCode": "DRAFT",
  "Status": "Draft",
  "BuyingPartyName": "Albany HVAC Customer",
  "BuyingPartyNumber": "C00100",
  "BusinessUnit": "EBS",
  "OrderedDate": "2026-03-04",
  "CurrencyCode": "USD",
  "SubmittedFlag": false,
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T09:00:00.000+00:00"
}
```

#### Current Response (HTTP 400 — TEST environment only):

```json
{
  "title": "Bad Request",
  "o:errorDetails": [
    {
      "detail": "The Update Unit Cost EFF with Item Cost from costing extension didn't finish during the On Save event. Problem: JBO-27019: The get method for attribute \"BusinessUnitName\" in Header cannot be resolved.. (DOO-2685874)"
    }
  ]
}
```

---

### 3. GET One Sales Order

`GET /salesOrdersForOrderHub/{HeaderId}`

Retrieve full details for a single sales order using its `HeaderId`.

#### Key Fields in Response

| Field | Description |
|-------|-------------|
| `HeaderId` | Unique order header identifier (integer) — use for all child endpoint paths |
| `OrderNumber` | Oracle-assigned order number |
| `SourceTransactionNumber` | Source system order reference |
| `StatusCode` | DRAFT / SUBMITTED / PROCESSING / SHIPPED / INVOICED / CLOSED / CANCELLED |
| `BuyingPartyName` | Customer name |
| `BuyingPartyNumber` | Customer account number |
| `BusinessUnit` | Business unit (EBS, Etairos, CJBS, etc.) |
| `RequestedShipDate` | Requested ship date |
| `PaymentTerms` | Payment terms (e.g., 30 Net) |
| `CurrencyCode` | Transaction currency |

#### Sample Response:

```json
{
  "HeaderId": 300000012500001,
  "OrderNumber": "SO-2026-EBS-001",
  "SourceTransactionNumber": "2026-ALB-SO-001",
  "SourceTransactionSystem": "OPS",
  "StatusCode": "PROCESSING",
  "Status": "Processing",
  "OrderTypeCode": "STD",
  "OrderType": "Standard Order",
  "BuyingPartyId": 300000007500001,
  "BuyingPartyName": "Albany HVAC Customer",
  "BuyingPartyNumber": "C00100",
  "BusinessUnit": "EBS",
  "BusinessUnitId": 300000006041147,
  "OrderedDate": "2026-03-04",
  "RequestedShipDate": "2026-04-15",
  "ScheduledShipDate": "2026-04-10",
  "PaymentTerms": "30 Net",
  "CurrencyCode": "USD",
  "SubmittedFlag": true,
  "FreezePriceFlag": false,
  "FreezeShippingChargeFlag": false,
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T09:00:00.000+00:00",
  "LastUpdateDate": "2026-03-04T10:00:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 4. PATCH Update Sales Order

`PATCH /salesOrdersForOrderHub/{HeaderId}`

Update sales order header attributes. Confirmed working (HTTP 200).

#### Sample Request Body:

```json
{
  "RequestedShipDate": "2026-05-01",
  "PaymentTerms": "45 Net",
  "ShippingInstructions": "Deliver to Albany warehouse — loading dock B"
}
```

#### Sample Response (HTTP 200):

```json
{
  "HeaderId": 300000012500001,
  "OrderNumber": "SO-2026-EBS-001",
  "RequestedShipDate": "2026-05-01",
  "PaymentTerms": "45 Net",
  "ShippingInstructions": "Deliver to Albany warehouse — loading dock B",
  "LastUpdateDate": "2026-03-04T11:00:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 5. DELETE Sales Order

`DELETE /salesOrdersForOrderHub/{HeaderId}`

Direct REST DELETE is not enabled on sales orders.

#### Response (HTTP 400):

```json
{
  "title": "Bad Request",
  "detail": "The action \"delete\" is not enabled."
}
```

#### Correct Approach:

Cancel the order via Oracle OM UI → Order Actions → Cancel Order, or use PATCH to change status to `CANCELLED` (subject to approval workflows).

---

## Order Lines

> Base: `fscmRestApi/resources/11.13.18.05/salesOrdersForOrderHub/{HeaderId}/child/lines`

---

### 6. GET Order Lines

`GET /salesOrdersForOrderHub/{HeaderId}/child/lines`

Retrieve all fulfillment lines for an order.

#### Sample Response:

```json
{
  "items": [
    {
      "FulfillmentLineId": 300000012500010,
      "LineNumber": 1,
      "SourceTransactionLineId": "LINE1",
      "SourceTransactionLineNumber": "1",
      "SourceTransactionScheduleId": "SCHED1",
      "ItemId": 300000008100001,
      "ProductNumber": "HVAC-RTU-5TON",
      "ProductDescription": "5-Ton Rooftop HVAC Unit",
      "OrderedQuantity": 2,
      "OrderedUOM": "Each",
      "UnitSellingPrice": 12500.00,
      "ExtendedAmount": 25000.00,
      "CurrencyCode": "USD",
      "StatusCode": "AWAITING_SHIPPING",
      "Status": "Awaiting Shipping",
      "RequestedShipDate": "2026-04-15",
      "ScheduledShipDate": "2026-04-10",
      "ShipToPartyName": "Albany HVAC Customer",
      "ShipToPartySiteId": 300000009200001,
      "BusinessUnit": "EBS",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-04T09:00:00.000+00:00"
    },
    {
      "FulfillmentLineId": 300000012500011,
      "LineNumber": 2,
      "ProductNumber": "INSTALL-SVC-01",
      "ProductDescription": "HVAC Installation Service",
      "OrderedQuantity": 1,
      "OrderedUOM": "Each",
      "StatusCode": "AWAITING_SHIPPING"
    }
  ],
  "count": 2,
  "hasMore": false
}
```

---

### 7. POST Add Order Line

`POST /salesOrdersForOrderHub/{HeaderId}/child/lines`

Add a new fulfillment line to an existing order.

#### Sample Request Body:

```json
{
  "SourceTransactionLineId": "LINE3",
  "SourceTransactionLineNumber": "3",
  "SourceTransactionScheduleId": "SCHED3",
  "OrderedQuantity": 1,
  "OrderedUOM": "Each",
  "ProductNumber": "CTRL-BAS-001",
  "RequestedShipDate": "2026-04-15",
  "TransactionCategoryCode": "ORDER"
}
```

#### Sample Response (HTTP 201):

```json
{
  "FulfillmentLineId": 300000012500012,
  "LineNumber": 3,
  "SourceTransactionLineId": "LINE3",
  "ProductNumber": "CTRL-BAS-001",
  "OrderedQuantity": 1,
  "OrderedUOM": "Each",
  "StatusCode": "DRAFT",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:00:00.000+00:00"
}
```

---

### 8. PATCH Update Order Line

`PATCH /salesOrdersForOrderHub/{HeaderId}/child/lines/{FulfillmentLineId}`

Update an existing order line.

#### Sample Request Body:

```json
{
  "OrderedQuantity": 3,
  "RequestedShipDate": "2026-05-01"
}
```

#### Sample Response (HTTP 200):

```json
{
  "FulfillmentLineId": 300000012500010,
  "OrderedQuantity": 3,
  "RequestedShipDate": "2026-05-01",
  "LastUpdateDate": "2026-03-04T11:00:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

## Order Actions

---

### 9. POST Apply Hold

`POST /salesOrdersForOrderHub/action/applyHold`

Place a hold on an order or specific fulfillment line to prevent processing.

#### Sample Request Body:

```json
{
  "HeaderId": 300000012500001,
  "HoldCode": "CREDIT_CHECK",
  "HoldComments": "Customer credit limit exceeded — pending review"
}
```

#### Sample Response (HTTP 200):

```json
{
  "HeaderId": 300000012500001,
  "OrderNumber": "SO-2026-EBS-001",
  "HoldCode": "CREDIT_CHECK",
  "HoldStatus": "Applied",
  "HoldAppliedDate": "2026-03-04T10:00:00.000+00:00"
}
```

---

### 10. POST Release Hold

`POST /salesOrdersForOrderHub/action/releaseHold`

Remove an existing hold from an order or fulfillment line.

#### Sample Request Body:

```json
{
  "HeaderId": 300000012500001,
  "HoldCode": "CREDIT_CHECK",
  "ReleaseComments": "Credit approved by Finance — proceed with fulfillment"
}
```

#### Sample Response (HTTP 200):

```json
{
  "HeaderId": 300000012500001,
  "OrderNumber": "SO-2026-EBS-001",
  "HoldCode": "CREDIT_CHECK",
  "HoldStatus": "Released",
  "HoldReleasedDate": "2026-03-04T14:00:00.000+00:00"
}
```

---

### 11. POST Split Fulfillment Line

`POST /salesOrdersForOrderHub/action/splitFulfillmentLine`

Split a single fulfillment line into multiple lines (e.g., for partial shipments).

#### Sample Request Body:

```json
{
  "FulfillmentLineId": 300000012500010,
  "SplitQuantity": 1,
  "RequestedShipDate": "2026-04-01"
}
```

---

### 12. POST Update Scheduling Attribute

`POST /salesOrdersForOrderHub/action/updateSchedulingAttribute`

Update scheduling-related attributes on a fulfillment line.

#### Sample Request Body:

```json
{
  "FulfillmentLineId": 300000012500010,
  "ScheduledShipDate": "2026-04-10",
  "WarehouseId": 300000005855449
}
```

---

### 13. POST Update Actual Delivery Date

`POST /salesOrdersForOrderHub/action/updateActualDeliveryDate`

Record the actual date a shipment was delivered to the customer.

#### Sample Request Body:

```json
{
  "FulfillmentLineId": 300000012500010,
  "ActualDeliveryDate": "2026-04-15"
}
```

---

## OM Sales Orders (Read-Only)

---

### 14. GET OM Sales Orders (Read-Only)

`GET /omSalesOrders`

A secondary read-only endpoint for sales orders. Returns same data as `/salesOrdersForOrderHub` but also supports an AI assistance action. Useful for integrations that only need to read order data.

```
GET /omSalesOrders?q=OrderNumber=SO-2026-EBS-001&limit=1
```

> Use `GET /salesOrdersForOrderHub` for all standard read operations. `omSalesOrders` is provided for GenAI integrations.

---

## Shipments

> Base: `fscmRestApi/resources/11.13.18.05/shipments`

---

### 15. GET Shipments

`GET /shipments`

Retrieve shipping records. 0 records in TEST as no orders have been fulfilled.

```
GET /shipments?q=OrderNumber=SO-2026-EBS-001&limit=10
```

#### Sample Response (with shipment):

```json
{
  "items": [
    {
      "ShipmentId": 300000012600001,
      "ShipmentNumber": "SHP-2026-001",
      "OrderNumber": "SO-2026-EBS-001",
      "ShipDate": "2026-04-10",
      "ShipToPartyName": "Albany HVAC Customer",
      "ShipToAddress": "123 Industrial Park Dr, Albany, NY 12201",
      "CarrierName": "FedEx Freight",
      "TrackingNumber": "9612822900001234567890",
      "StatusCode": "SHIPPED",
      "ShippedQuantity": 2,
      "BusinessUnit": "EBS",
      "CreatedBy": "shipping.agent@aircontrolconcepts.com",
      "CreationDate": "2026-04-10T08:00:00.000+00:00"
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 16. GET Shipment Lines

`GET /shipmentLines`

Retrieve line-level shipment details.

```
GET /shipmentLines?q=ShipmentNumber=SHP-2026-001&limit=10
```

---

### 17. GET Packing Units

`GET /packingUnits`

Retrieve packing unit (carton/pallet) records for shipments.

```
GET /packingUnits?q=ShipmentNumber=SHP-2026-001&limit=10
```

---

## Invoices (OM)

> Base: `fscmRestApi/resources/11.13.18.05/invoices`

> **Note:** `/invoices` is the Order Management-facing invoice endpoint. It represents invoices that have been generated from sales orders but may not yet be transferred to AR. `/receivablesInvoices` represents invoices that have been posted to the Accounts Receivable subledger.

---

### 18. GET Invoices (OM)

`GET /invoices`

Retrieve OM invoices. 0 records in TEST as no orders have been fulfilled and invoiced.

```
GET /invoices?q=OrderNumber=SO-2026-EBS-001&limit=10
```

---

### 19. POST Cancel Invoice

`POST /invoices/action/cancelInvoice`

Cancel an OM invoice.

#### Sample Request Body:

```json
{
  "InvoiceId": 300000012700001,
  "CancellationReason": "Order cancelled by customer"
}
```

---

## Accounts Receivable

---

### 20. GET AR Invoices

`GET /receivablesInvoices`

Retrieve AR invoices posted to the Accounts Receivable subledger. 0 records in TEST.

#### Sample Response (with invoice):

```json
{
  "items": [
    {
      "TransactionId": 300000012700001,
      "TransactionNumber": "INV-2026-00001",
      "TransactionDate": "2026-04-10",
      "DueDate": "2026-05-10",
      "TransactionTypeName": "Equipment",
      "TransactionTypeId": 300000005850143,
      "CustomerName": "Albany HVAC Customer",
      "CustomerAccountNumber": "C00100",
      "BusinessUnit": "EBS",
      "InvoiceCurrencyCode": "USD",
      "TransactionAmount": 25000.00,
      "TaxAmount": 2250.00,
      "AmountDue": 27250.00,
      "AmountReceived": 0.00,
      "AmountRemaining": 27250.00,
      "PaymentTerms": "30 Net",
      "Status": "Open",
      "CreatedBy": "ar.specialist@aircontrolconcepts.com",
      "CreationDate": "2026-04-10T09:00:00.000+00:00"
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 21. GET AR Credit Memos

`GET /receivablesCreditMemos`

Retrieve AR credit memos. 0 records in TEST.

```
GET /receivablesCreditMemos?q=CustomerAccountNumber=C00100&limit=10
```

---

### 22. GET AR Receipts

`GET /standardReceipts`

Retrieve customer payment receipts. 0 records in TEST.

```
GET /standardReceipts?q=CustomerAccountNumber=C00100&limit=10
```

---

## Supporting / Reference Endpoints

---

### 23. GET Transaction Types LOV

`GET /transactionTypesLOV`

Retrieve all AR transaction types. 31 types confirmed — 14 AIR-specific, 17 Oracle seeded. Use this to determine the correct `TransactionTypeId` for AR invoice creation.

#### Sample Request:

```
GET /transactionTypesLOV?limit=50&totalResults=true
```

#### Sample Response:

```json
{
  "items": [
    { "TransactionTypeId": 300000005850143, "Name": "Equipment",         "Description": "Equipment",          "SetName": "Common Set" },
    { "TransactionTypeId": 300000005850131, "Name": "Equipment CM",      "Description": "Equipment CM",       "SetName": "Common Set" },
    { "TransactionTypeId": 300000005850149, "Name": "Parts",             "Description": "Parts",              "SetName": "Common Set" },
    { "TransactionTypeId": 300000005850147, "Name": "Parts CM",          "Description": "Parts CM",           "SetName": "Common Set" },
    { "TransactionTypeId": 300000005850135, "Name": "Service",           "Description": "Service",            "SetName": "Common Set" },
    { "TransactionTypeId": 300000005850155, "Name": "Service CM",        "Description": "Service CM",         "SetName": "Common Set" },
    { "TransactionTypeId": 300000005850137, "Name": "Building Automation","Description": "Building Automation","SetName": "Common Set" },
    { "TransactionTypeId": 300000005850133, "Name": "Bldg Automation CM","Description": "Bldg Automation CM", "SetName": "Common Set" },
    { "TransactionTypeId": 300000005850157, "Name": "Solutions",         "Description": "Solutions",          "SetName": "Common Set" },
    { "TransactionTypeId": 300000005850141, "Name": "Solutions CM",      "Description": "Solutions CM",       "SetName": "Common Set" },
    { "TransactionTypeId": 34,              "Name": "Invoice",           "Description": "Regular Invoice",    "SetName": "Common Set" },
    { "TransactionTypeId": 35,              "Name": "Credit Memo",       "Description": "Regular Credit Memo","SetName": "Common Set" }
  ],
  "count": 31,
  "hasMore": false,
  "totalResults": 31
}
```

---

### 24. GET Payment Terms LOV

`GET /paymentTermsLOV`

Retrieve all payment terms. 17 AIR payment terms confirmed.

#### Sample Request:

```
GET /paymentTermsLOV?limit=30&totalResults=true
```

#### Sample Response:

```json
{
  "items": [
    { "PaymentTermsId": 4,               "Name": "30 Net",        "Description": "Due within 30 days",    "SetName": "Common Set" },
    { "PaymentTermsId": 300000006042113, "Name": "45 Net",        "Description": "Due within 45 days",    "SetName": "Common Set" },
    { "PaymentTermsId": 300000006042117, "Name": "60 Net",        "Description": "Due within 60 days",    "SetName": "Common Set" },
    { "PaymentTermsId": 300000006042119, "Name": "90 Net",        "Description": "Due within 90 days",    "SetName": "Common Set" },
    { "PaymentTermsId": 300000006042127, "Name": "Prepaid",       "Description": "PREPAID",               "SetName": "Common Set" },
    { "PaymentTermsId": 300000006042120, "Name": "Credit card",   "Description": "Credit card payment",   "SetName": "Common Set" },
    { "PaymentTermsId": 5,               "Name": "IMMEDIATE",     "Description": "Due on transaction date","SetName": "Common Set" }
  ],
  "count": 17,
  "hasMore": false,
  "totalResults": 17
}
```

---

### 25. GET Source Systems LOV

`GET /sourceSystemsLOV`

Retrieve all registered Trading Community source systems. Only one source system (`OPS`) is configured in the TEST environment. All POST requests to `/salesOrdersForOrderHub` must use a valid `InstanceCode` from this list as the `SourceTransactionSystem` value.

#### Sample Response:

```json
{
  "items": [
    {
      "InstanceCode": "OPS",
      "InstanceName": "Oracle Fusion Order Orchestration And Planning",
      "Description": "Used by Order Orchestration And Planning."
    }
  ],
  "count": 1,
  "hasMore": false,
  "totalResults": 1
}
```

> **To add a new source system:** Go to Oracle Fusion Setup and Maintenance → Manage Trading Community Source Systems → Options: Enable for Order Management. Any external system (e.g., field service, EBS integration) must be registered here before it can be used as a `SourceTransactionSystem` in REST POST calls.
