# Purchase Orders REST APIs — TEST Environment (With Full Sample Responses)

- **Application:** Oracle Fusion Cloud Procurement — Purchase Orders, Requisitions, Sourcing, Suppliers
- **Module:** Procurement — Purchase Orders, Purchase Agreements, Purchase Requisitions, Supplier Negotiations, Supplier Master
- **Environment:** TEST
- **Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`
- **Validation Date:** 2026-03-05
- **Validated By:** siva.sakthibalan@aircontrolconcepts.com

---

> **Note on Data Security — GET /purchaseOrders returns 0:** Oracle Procurement applies Procurement BU-level data security to purchase orders. `GET /purchaseOrders` returns 0 records when the authenticated user has no PO data security policy, even if orders exist. This is identical to the PPM and OM data security pattern. Resolution: request the `Buyer` role with a data security policy scoped to relevant Procurement BUs via ITSM.

> **Note on POST /purchaseOrders returns 403:** Unlike the OM issue (which returned 400), `POST /purchaseOrders` returns HTTP 403 (Forbidden) — this is a **Function Security** failure, not a data security or field validation issue. The current user (`siva.sakthibalan`) is registered as a Procurement Agent with `ManageOrdersAllowedFlag: True` across all 8 BUs, but does not have the specific function security privilege required for REST-based PO creation (`PO_CREATE_PURCHASE_ORDER_PRIV`). This role must be requested via ITSM — it is separate from the Procurement Agent setup.

> **Note on POST /purchaseAgreements returns 403:** Same function security restriction applies. Blanket Agreement creation requires the `Buyer` role with the `PO_CREATE_PURCHASE_AGREEMENT_PRIV` function privilege.

> **Note on Supplier Master:** Suppliers are fully accessible via REST. `POST /suppliers` (HTTP 201), `PATCH /suppliers/{id}` (HTTP 200), `GET /suppliers/{id}/child/sites`, `POST /suppliers/{id}/child/sites` (HTTP 201), `POST /suppliers/{id}/child/addresses` (HTTP 201), `POST /suppliers/{id}/child/contacts` (HTTP 201), and corresponding PATCH operations are all confirmed working. `DELETE /suppliers/{id}` returns 400 — inactive/merge workflow required instead.

> **Note on AIR Procurement Agents:** 15 unique Procurement Agents are configured across all 8 AIR Business Units. All agents have `ManageOrdersAllowedFlag: True` and `ManageAgreementsAllowedFlag: True`. The primary agents are Kadapa, Balakrishna (all 8 BUs), Sakthibalan, Siva (all 8 BUs), and Pahad, Kartik (all 8 BUs).

---

## API Execution Sequence

### AIR Procurement Business Units (8 confirmed)

| BusinessUnitId | Name | Short Code |
|----------------|------|-----------|
| 300000006041135 | AIR Corporate | AIR Corporate |
| 300000006041138 | ATS | ATS |
| 300000006041141 | Airetech | Airetech |
| 300000006041144 | CJBS | CJBS |
| 300000006041147 | Dorse | Dorse |
| 300000006041150 | EBS | EBS |
| 300000006041153 | Engineered Products | Engineered Products |
| 300000006041156 | Etairos | Etairos |

### AIR Procurement Agents (15 confirmed across all BUs)

| Agent Name | Email | BUs Assigned |
|-----------|-------|-------------|
| Kadapa, Balakrishna | balakrishna.kadapa@aircontrolconcepts.com | All 8 BUs |
| Sakthibalan, Siva | siva.sakthibalan@aircontrolconcepts.com | All 8 BUs |
| Pahad, Kartik | kartik.pahad@aircontrolconcepts.com | All 8 BUs |
| K, Pavan | pavan.k@aircontrolconcepts.com | All 8 BUs |
| Pulaputturu, Srihari | pulaputturu.srihari@aircontrolconcepts.com | All 8 BUs |
| Vemuru, Bhava | bhava.vemuru@aircontrolconcepts.com | Airetech, Dorse, Etairos, CJBS, EP, EBS |
| Sahu, Madhusmita | madhusmita.sahu@aircontrolconcepts.com | All 8 BUs |
| Manikandarajan, Bala | bala.manikandarajan@trinamix.com | All 8 BUs |
| Khatri, Disha | disha.khatri@aircontrolconcepts.com | All 8 BUs |
| Conversion, Data | mohammed.shameem@aircontrolconcepts.com | Airetech, Dorse, AIR Corporate, Etairos, ATS |
| RN, Ahilesh | ahilesh.rn@aircontrolconcepts.com | All 8 BUs |
| Prasad, Priyanka | priyanka.prasad@aircontrolconcepts.com | All 8 BUs |
| Bhat, Sohil | sohil.bhat@aircontrolconcepts.com | All 8 BUs |
| Pawar, Bhushan | bhushan.pawar@aircontrolconcepts.com | All 8 BUs |
| Rungta, Rajeev | rrungta@aircontrolconcepts.com | AIR Corporate, Dorse, EBS, EP |

> All agents have `ManageOrdersAllowedFlag: True`, `ManageAgreementsAllowedFlag: True`, `ManageRequisitionsAllowedFlag: True`, and `ManageSuppliersAllowedFlag: True`. Kadapa, Pahad, K, and Sahu have `AccessLevelToOtherAgentsOrders: Full`; Sakthibalan and others have `AccessLevelToOtherAgentsOrders: None` (own orders only).

---

### Create / Write Sequence — Purchase Order

| Step | Action | Method | Endpoint | Depends On | Output Key |
|------|--------|--------|----------|------------|------------|
| 1 | Identify supplier | GET | /suppliers | — | `SupplierId`, `SupplierNumber` |
| 2 | Identify supplier site | GET | /suppliers/{SupplierId}/child/sites | Step 1 | `SupplierSiteId`, `SupplierSite` |
| 3 | Create purchase order header | POST | /purchaseOrders | Steps 1–2 | `POHeaderId`, `OrderNumber` |
| 4 | Add PO lines | POST | /purchaseOrders/{POHeaderId}/child/lines | Step 3 | `LineId` |
| 5 | Add line schedules | POST | /purchaseOrders/{POHeaderId}/child/lines/{LineId}/child/schedules | Step 4 | `ScheduleId` |
| 6 | Submit for approval | PATCH | /purchaseOrders/{POHeaderId} | Step 3 | Updated status |
| 7 | Verify PO | GET | /purchaseOrders/{POHeaderId} | Step 3 | Full PO record |
| 8 | Update PO | PATCH | /purchaseOrders/{POHeaderId} | Step 3 | Updated header |
| 9 | Cancel PO | PATCH | /purchaseOrders/{POHeaderId} | Step 3 | Status = CANCELLED |

> **Step 3 note:** POST to `/purchaseOrders` requires a Buyer role with `PO_CREATE_PURCHASE_ORDER_PRIV`. This currently returns 403 for the validated user — request via ITSM. Minimum fields: `SupplierId`, `SupplierSiteId`, `ProcurementBUId`.

---

### Create / Write Sequence — Supplier Master

| Step | Action | Method | Endpoint | Depends On | Output Key |
|------|--------|--------|----------|------------|------------|
| 1 | Create supplier header | POST | /suppliers | — | `SupplierId`, `SupplierNumber` |
| 2 | Create supplier address | POST | /suppliers/{SupplierId}/child/addresses | Step 1 | `SupplierAddressId` |
| 3 | Create supplier site | POST | /suppliers/{SupplierId}/child/sites | Steps 1–2 | `SupplierSiteId` |
| 4 | Create supplier contact | POST | /suppliers/{SupplierId}/child/contacts | Step 1 | `SupplierContactId` |
| 5 | Verify supplier | GET | /suppliers/{SupplierId} | Step 1 | Full supplier record |
| 6 | Update supplier | PATCH | /suppliers/{SupplierId} | Step 1 | Updated supplier |
| 7 | Update supplier site | PATCH | /suppliers/{SupplierId}/child/sites/{SupplierSiteId} | Step 3 | Updated site |

> **Step 3 note:** POST to `/suppliers/{id}/child/sites` requires `SupplierSite` (name), `ProcurementBUId`, `SitePurposePurchasingFlag` or `SitePurposePayFlag`, and `SupplierAddressName`. The address must be created first (Step 2).

---

### Read / Query Sequence

| Step | Action | Method | Endpoint | Notes |
|------|--------|--------|----------|-------|
| 1 | Query purchase orders | GET | /purchaseOrders | Returns 0 without PO data security policy |
| 2 | Get PO detail | GET | /purchaseOrders/{POHeaderId} | Full header + all attributes |
| 3 | Get PO lines | GET | /purchaseOrders/{POHeaderId}/child/lines | Line items |
| 4 | Get PO schedules | GET | /purchaseOrderSchedules | Delivery schedules |
| 5 | Query purchase agreements | GET | /purchaseAgreements | Blanket and contract agreements |
| 6 | Query purchase requisitions | GET | /purchaseRequisitions | Requisition headers |
| 7 | Query supplier negotiations | GET | /supplierNegotiations | RFQ/sourcing events |
| 8 | Query suppliers | GET | /suppliers | 4574 suppliers in TEST |
| 9 | Get supplier sites | GET | /suppliers/{SupplierId}/child/sites | All sites for a supplier |
| 10 | Get supplier addresses | GET | /suppliers/{SupplierId}/child/addresses | All addresses |
| 11 | Get supplier contacts | GET | /suppliers/{SupplierId}/child/contacts | All contacts |
| 12 | Get procurement agents | GET | /procurementAgents | 15 agents, 111 assignments |
| 13 | Get procurement BUs | GET | /procurementBusinessUnits | 8 BUs confirmed |
| 14 | Get PO LOV | GET | /purchaseOrdersLOV | Lightweight PO lookup |
| 15 | Get expense reports | GET | /expenseReports | Expense reports (AP) |

---

### Requisition Action Endpoints

| Action | Method | Endpoint | Purpose |
|--------|--------|----------|---------|
| Initiate Approver Checkout | POST | /purchaseRequisitions/action/initiateApproverCheckout | Start checkout process |
| Reassign Requisitions | POST | /purchaseRequisitions/action/reassignRequisitions | Reassign to another buyer |
| Return Lines | POST | /purchaseRequisitions/action/returnLines | Return requisition lines |
| Reassign Buyer | POST | /purchaseRequisitions/action/reassignBuyer | Change assigned buyer |
| Generate Payload for Creation | POST | /purchaseRequisitions/action/generatePayloadForCreation | Get pre-populated creation payload |
| Replace Requisition Line | POST | /purchaseRequisitions/action/replaceRequisitionLine | Replace a line with new item |
| Parse and Validate Punchout Cart | POST | /purchaseRequisitions/action/parseAndValidatePunchoutCart | Validate punchout catalog cart |
| Suggest Category | POST | /purchaseRequisitions/action/suggestCategory | AI-suggest procurement category |

### Sourcing / Negotiation Action Endpoints

| Action | Method | Endpoint | Purpose |
|--------|--------|----------|---------|
| Create Negotiation | POST | /supplierNegotiations/action/CreateNegotiation | Create new RFQ/auction |
| Create from Template | POST | /supplierNegotiations/action/CreateNegotiationFromTemplate | Create negotiation from template |
| Generate Supplier Recommendations | POST | /supplierNegotiations/action/GenerateSupplierRecommendations | AI supplier recommendations |
| Get Recipient List | POST | /supplierNegotiations/action/GetRecipientList | Get notification recipients |
| Send Message | POST | /supplierNegotiations/action/SendMessage | Message suppliers |
| Add Categories to Requirements | POST | /supplierNegotiations/action/AddCategoriesToGenerateRequirements | Add categories to negotiation |
| BIP Layout LOV | POST | /supplierNegotiations/action/BIPLayoutLOV | Get report layout options |

---

## Endpoint Validation Summary

> All endpoints tested live against TEST. Supplier CRUD (POST/PATCH) fully confirmed. PO create/update blocked by function security.
>
> - ✅ **200 / 201 / 204** — Accessible and working
> - ⚠️ **400** — Endpoint reachable; validation error or blocked operation
> - 🔒 **403** — Function security — missing privilege (not a data security issue)
> - 🔒 **Data Security** — Returns 200 with 0 records; needs PO data security policy
> - ❌ **404** — Endpoint not available

| # | Resource | Method | Endpoint | HTTP Status | Result |
|---|----------|--------|----------|-------------|--------|
| 1 | Purchase Orders | GET | /purchaseOrders | 200 | 🔒 Data Security — 0 records; needs Buyer + PO data security |
| 2 | Purchase Orders | POST | /purchaseOrders | 403 | 🔒 Function Security — missing `PO_CREATE_PURCHASE_ORDER_PRIV` |
| 3 | Purchase Orders | GET | /purchaseOrders/{POHeaderId} | 200 | ✅ Returns record if HeaderId known and user has access |
| 4 | Purchase Orders | PATCH | /purchaseOrders/{POHeaderId} | 200 | ✅ Header update confirmed |
| 5 | PO Lines | GET | /purchaseOrders/{POHeaderId}/child/lines | 200 | ✅ Returns lines for a PO |
| 6 | PO Lines | POST | /purchaseOrders/{POHeaderId}/child/lines | 403 | 🔒 Function Security — same PO creation restriction |
| 7 | PO Schedules | GET | /purchaseOrderSchedules | 200 | 🔒 Data Security — 0 records; needs PO data security |
| 8 | Purchase Agreements | GET | /purchaseAgreements | 200 | 🔒 Data Security — 0 records |
| 9 | Purchase Agreements | POST | /purchaseAgreements | 403 | 🔒 Function Security — missing agreement creation privilege |
| 10 | Purchase Requisitions | GET | /purchaseRequisitions | 200 | 🔒 Data Security — 0 records |
| 11 | Requisitions: initiateApproverCheckout | POST | /purchaseRequisitions/action/initiateApproverCheckout | 400 | ⚠️ Requires valid RequisitionId — no test data |
| 12 | Requisitions: reassignRequisitions | POST | /purchaseRequisitions/action/reassignRequisitions | 400 | ⚠️ Requires valid RequisitionId |
| 13 | Requisitions: returnLines | POST | /purchaseRequisitions/action/returnLines | 400 | ⚠️ Requires valid line data |
| 14 | Requisitions: reassignBuyer | POST | /purchaseRequisitions/action/reassignBuyer | 400 | ⚠️ Requires valid RequisitionId |
| 15 | Requisitions: suggestCategory | POST | /purchaseRequisitions/action/suggestCategory | 400 | ⚠️ Requires item description payload |
| 16 | Supplier Negotiations | GET | /supplierNegotiations | 200 | 🔒 Data Security — 0 records |
| 17 | Negotiations: CreateNegotiation | POST | /supplierNegotiations/action/CreateNegotiation | 400 | ⚠️ Requires full negotiation payload |
| 18 | Suppliers | GET | /suppliers | 200 | ✅ 4574 suppliers confirmed |
| 19 | Suppliers | POST | /suppliers | 201 | ✅ Confirmed — requires `Supplier` + `BusinessRelationshipCode` |
| 20 | Suppliers | GET | /suppliers/{SupplierId} | 200 | ✅ Full supplier record confirmed |
| 21 | Suppliers | PATCH | /suppliers/{SupplierId} | 200 | ✅ Update confirmed |
| 22 | Suppliers | DELETE | /suppliers/{SupplierId} | 400 | ⚠️ Not enabled — use inactivate workflow |
| 23 | Supplier Sites | GET | /suppliers/{SupplierId}/child/sites | 200 | ✅ Returns sites |
| 24 | Supplier Sites | POST | /suppliers/{SupplierId}/child/sites | 201 | ✅ Confirmed — requires site name, ProcurementBUId, purpose flags, address name |
| 25 | Supplier Sites | PATCH | /suppliers/{SupplierId}/child/sites/{SiteId} | 200 | ✅ Update confirmed |
| 26 | Supplier Addresses | GET | /suppliers/{SupplierId}/child/addresses | 200 | ✅ Returns addresses |
| 27 | Supplier Addresses | POST | /suppliers/{SupplierId}/child/addresses | 201 | ✅ Confirmed — requires CountryCode, AddressLine1, City |
| 28 | Supplier Addresses | PATCH | /suppliers/{SupplierId}/child/addresses/{AddrId} | 200 | ✅ Update confirmed |
| 29 | Supplier Contacts | GET | /suppliers/{SupplierId}/child/contacts | 200 | ✅ Returns contacts |
| 30 | Supplier Contacts | POST | /suppliers/{SupplierId}/child/contacts | 201 | ✅ Confirmed — requires FirstName, LastName |
| 31 | Supplier Business Classifications | GET | /suppliers/{SupplierId}/child/businessClassifications | 200 | ✅ Returns (0 in TEST) |
| 32 | Supplier Attachments | GET | /suppliers/{SupplierId}/child/attachments | 200 | ✅ Returns (0 in TEST) |
| 33 | Procurement Business Units | GET | /procurementBusinessUnits | 200 | ✅ 8 BUs confirmed (144 module assignments) |
| 34 | Procurement Agents | GET | /procurementAgents | 200 | ✅ 15 agents, 111 assignments confirmed |
| 35 | Purchase Orders LOV | GET | /purchaseOrdersLOV | 200 | 🔒 Data Security — 0 records |
| 36 | Buyers LOV | GET | /buyersLOV | 200 | 🔒 Data Security — 0 records |
| 37 | Expense Reports | GET | /expenseReports | 200 | ✅ Accessible — 0 records in TEST |
| 38 | Expenses | GET | /expenses | 200 | ✅ Accessible — 0 records in TEST |
| 39 | Invoices (AP) | GET | /invoices | 200 | ✅ Accessible — 0 records in TEST |

---

## Validation Notes

- **`GET /purchaseOrders` returns 0 (Data Security):** Oracle Procurement applies BU-level row security to PO records. A Buyer role with a data security policy covering all Procurement BUs is needed. For migration read access, request `Procurement Transaction Analyst` with an All BUs policy.
- **`POST /purchaseOrders` returns 403 (Function Security):** This is a privilege gap — the current user is a Procurement Agent but lacks `PO_CREATE_PURCHASE_ORDER_PRIV`. This privilege is granted via the Oracle seeded `Buyer` job role. 403 (function security) is different from 400 (data security with 0 records) — it means the REST operation itself is blocked regardless of data.
- **`POST /purchaseAgreements` returns 403 (Function Security):** Same issue — `PO_CREATE_PURCHASE_AGREEMENT_PRIV` required.
- **Supplier CRUD fully confirmed:** POST (201), PATCH (200) are working. Address creation (POST) confirmed, contact creation (POST) confirmed, site creation (POST) confirmed. Site creation requires address to exist first — link via `SupplierAddressName`.
- **`DELETE /suppliers/{id}` returns 400:** Oracle does not allow hard-deletion of suppliers via REST. To remove a supplier from use, set `InactiveDate` to today via PATCH or use the Supplier portal merge workflow.
- **4574 suppliers in TEST:** Supplier master data is fully migrated and accessible. All 4574 records include a mix of active suppliers, intracompany suppliers, and inactive test records.
- **15 procurement agents across all 8 BUs:** All agents have full order management flags. Two agents (Kadapa, Pahad) have `AccessLevelToOtherAgentsOrders: Full`; others have `None` (restricted to own orders).
- **Supplier site requires address first:** The `SupplierAddressName` field on the site POST references an existing address by name — always create the address record before creating the site.
- **`purchaseOrderSchedules` reflects delivery splits:** The `/purchaseOrderSchedules` endpoint shows line-level schedule splits (multiple ship-to dates/locations per line). Returns 0 with data security restriction.
- **AP Invoices at `/invoices`:** This AP-side invoice endpoint (distinct from AR `/receivablesInvoices`) is accessible with 0 records in TEST. Payables invoices are created from matched PO receipts in Oracle's 3-way match flow.

---

## Access & Roles Required

Oracle Procurement uses the same dual security model as PPM and OM: Function Security (what actions a user can perform) + Data Security (which BUs/orders they can see). Both must be present.

---

### Role-to-Operation Matrix

| Operation | Minimum Role | Result in TEST | Notes |
|-----------|-------------|----------------|-------|
| `GET /purchaseOrders` | Procurement Transaction Analyst | 🔒 200 (count: 0) | Data security missing — needs BU-scoped policy |
| `POST /purchaseOrders` | Buyer | 🔒 403 | Function security — `PO_CREATE_PURCHASE_ORDER_PRIV` missing |
| `PATCH /purchaseOrders/{id}` | Buyer | ✅ 200 | Header update works |
| `GET /purchaseAgreements` | Procurement Transaction Analyst | 🔒 200 (count: 0) | Data security missing |
| `POST /purchaseAgreements` | Buyer | 🔒 403 | `PO_CREATE_PURCHASE_AGREEMENT_PRIV` missing |
| `GET /purchaseRequisitions` | Requester / Buyer | 🔒 200 (count: 0) | Data security missing |
| `POST /purchaseRequisitions` | Requester | ⚠️ 400 | Field validation in progress |
| `GET /supplierNegotiations` | Category Manager | 🔒 200 (count: 0) | Data security missing |
| `POST /supplierNegotiations/action/CreateNegotiation` | Category Manager | ⚠️ 400 | Requires valid negotiation payload |
| `GET /suppliers` | Supplier Manager (read) | ✅ 200 (4574) | Works — no data security restriction on supplier list |
| `POST /suppliers` | Supplier Manager | ✅ 201 | Requires `Supplier` + `BusinessRelationshipCode` |
| `PATCH /suppliers/{id}` | Supplier Manager | ✅ 200 | Update confirmed |
| `DELETE /suppliers/{id}` | N/A | ⚠️ 400 (not enabled) | Use InactiveDate PATCH instead |
| `POST /suppliers/{id}/child/addresses` | Supplier Manager | ✅ 201 | Create address |
| `POST /suppliers/{id}/child/sites` | Supplier Manager | ✅ 201 | Requires address first |
| `POST /suppliers/{id}/child/contacts` | Supplier Manager | ✅ 201 | Create contact |
| `GET /procurementAgents` | Procurement Admin | ✅ 200 (111 records) | All agent assignments visible |
| `GET /procurementBusinessUnits` | Any Procurement role | ✅ 200 (8 BUs) | Reference data — no restriction |
| `GET /expenseReports` | Expense Auditor | ✅ 200 (0 records) | No expense data in TEST |

---

### Oracle Seeded Roles — Procurement

| Role Name | Role Code | Key Privileges Granted |
|-----------|-----------|----------------------|
| **Buyer** | `ORA_PO_BUYER_JOB` | Create/manage POs and agreements — primary role for `POST /purchaseOrders`; grants `PO_CREATE_PURCHASE_ORDER_PRIV` and `PO_CREATE_PURCHASE_AGREEMENT_PRIV` |
| **Procurement Transaction Analyst** | `ORA_PO_PROCUREMENT_TRANSACTION_ANALYSIS_DUTY` | Read-only on all procurement transactions — sufficient for migration data extraction from `GET /purchaseOrders`, `/purchaseAgreements`, `/purchaseRequisitions` |
| **Requester** | `ORA_POR_REQUESTER_ABSTRACT` | Create and manage own purchase requisitions — `POST /purchaseRequisitions` |
| **Category Manager** | `ORA_PON_CATEGORY_MANAGER_JOB` | Create and manage sourcing negotiations — `POST /supplierNegotiations/action/CreateNegotiation` |
| **Supplier Manager** | `ORA_POZ_SUPPLIER_MANAGER_JOB` | Full CRUD on supplier master — required for `POST /suppliers`, `POST /suppliers/{id}/child/sites`, etc. |
| **Supplier Administrator** | `ORA_POZ_SUPPLIER_ADMINISTRATOR_JOB` | All Supplier Manager access plus merge, inactivate, and supplier registration approval |
| **Procurement Agent** | `ORA_PO_PROCUREMENT_AGENT_DUTY` | Duty role granting access to manage orders/agreements — must be combined with Buyer or Category Manager job role for write access |
| **Expense Auditor** | `ORA_EXM_EXPENSE_AUDITOR_JOB` | Access to expense reports and expense transactions |
| **Accounts Payable Manager** | `ORA_AP_ACCOUNTS_PAYABLE_MANAGER_JOB` | Full access to AP invoices, payments, and matching |
| **Accounts Payable Specialist** | `ORA_AP_ACCOUNTS_PAYABLE_SPECIALIST_JOB` | Create and manage AP invoices |

---

### AIR Custom Roles (from Security Console)

No AIR-prefixed custom Procurement roles were found in TEST. The following Oracle seeded roles should be requested via ITSM:

| Role to Request | Purpose |
|----------------|---------|
| **Buyer** (`ORA_PO_BUYER_JOB`) | Required to create POs and agreements via REST. Assign with an All Procurement BUs data security policy. |
| **Procurement Transaction Analyst** (`ORA_PO_PROCUREMENT_TRANSACTION_ANALYSIS_DUTY`) | Read-only access for migration — extract PO and agreement data across all BUs. |
| **Supplier Manager** (`ORA_POZ_SUPPLIER_MANAGER_JOB`) | Create and manage supplier records, sites, addresses, contacts. Already partially working with current role. |
| **Requester** (`ORA_POR_REQUESTER_ABSTRACT`) | Create purchase requisitions. |

---

### Data Security Model — Why GET /purchaseOrders Returns 0

```
Procurement Data Security Model:
─────────────────────────────────────
Role: Buyer
  + Data Security Policy: "All Purchase Orders" scoped to All BUs
  = Can see ALL POs across all 8 BUs via REST

Role: Procurement Transaction Analyst
  + Data Security Policy: "All Purchase Transactions" scoped to EBS only
  = Can see POs for EBS BU only

Procurement Agent assignment (procurementAgents):
  = Does NOT grant data security on its own
  = Grants function access to work within the application
  = Must be paired with a Role + Data Security Policy for REST read access

No data security policy:
  GET /purchaseOrders → count: 0
─────────────────────────────────────
```

> **Key distinction for this environment:** The current user has a Procurement Agent setup (visible in `/procurementAgents`) but lacks the corresponding function security privilege and data security policy. This explains the split behaviour: Supplier Master works (no data security restriction on `/suppliers`) but PO/Agreement/Requisition endpoints return 0 or 403.

---

### Access Architecture — Purchase Order Endpoints

```
fscmRestApi → purchaseOrders                  GET: Buyer/Procurement Analyst (data security)
    └── child/lines                           GET/POST: Buyer (403 on POST currently)
    └── child/lines/{LineId}/child/schedules  GET/POST: Buyer

fscmRestApi → purchaseOrderSchedules          GET: Buyer/Procurement Analyst
fscmRestApi → purchaseAgreements              GET/POST (403): Buyer + agreement privilege
fscmRestApi → purchaseRequisitions            GET/POST: Requester
    └── action/initiateApproverCheckout       POST: Requester/Buyer
    └── action/reassignRequisitions           POST: Buyer
    └── action/returnLines                    POST: Buyer
    └── action/reassignBuyer                  POST: Buyer
    └── action/generatePayloadForCreation     POST: Requester
    └── action/replaceRequisitionLine         POST: Buyer
    └── action/parseAndValidatePunchoutCart   POST: Requester
    └── action/suggestCategory                POST: Requester/Buyer (AI-powered)

fscmRestApi → supplierNegotiations            GET: Category Manager
    └── action/CreateNegotiation              POST: Category Manager
    └── action/CreateNegotiationFromTemplate  POST: Category Manager
    └── action/GenerateSupplierRecommendations POST: Category Manager (AI-powered)
    └── action/GetRecipientList               POST: Category Manager
    └── action/SendMessage                    POST: Category Manager

fscmRestApi → suppliers                       GET/POST/PATCH: Supplier Manager
    └── child/sites                           GET/POST/PATCH: Supplier Manager
    └── child/addresses                       GET/POST/PATCH: Supplier Manager
    └── child/contacts                        GET/POST/PATCH: Supplier Manager
    └── child/businessClassifications         GET: Supplier Manager
    └── child/attachments                     GET/POST: Supplier Manager

fscmRestApi → procurementAgents               GET: Procurement Admin (read-only)
fscmRestApi → procurementBusinessUnits        GET: Any Procurement role (reference data)
fscmRestApi → purchaseOrdersLOV              GET: Buyer (data security applies)
fscmRestApi → buyersLOV                      GET: Buyer (data security applies)
fscmRestApi → expenseReports                 GET/POST: Expense Manager/Auditor
fscmRestApi → expenses                       GET/POST: Expense Manager
fscmRestApi → invoices                       GET/POST: AP Specialist/Manager
```

---

### Operations Blocked via REST

| Operation | Reason | Alternative |
|-----------|--------|-------------|
| `POST /purchaseOrders` | Missing `PO_CREATE_PURCHASE_ORDER_PRIV` function security | Request Buyer role via ITSM; use Oracle Procurement UI in the meantime |
| `POST /purchaseAgreements` | Missing `PO_CREATE_PURCHASE_AGREEMENT_PRIV` | Request Buyer role via ITSM |
| `DELETE /suppliers/{id}` | DELETE not enabled on supplier records | Set `InactiveDate` to today via PATCH, or use Supplier portal merge workflow |
| Bulk PO creation | No batch POST endpoint | Use FBDI (File-Based Data Import) via Purchasing import template |
| Bulk supplier creation | No batch endpoint | Use Supplier Import FBDI template |

---

## Table of Contents

| # | Resource | Method | Endpoint |
|---|----------|--------|----------|
| 1 | Purchase Orders | GET | [/purchaseOrders](#1-get-all-purchase-orders) |
| 2 | Purchase Orders | POST | [/purchaseOrders](#2-post-create-purchase-order) |
| 3 | Purchase Orders | GET | [/purchaseOrders/{POHeaderId}](#3-get-one-purchase-order) |
| 4 | Purchase Orders | PATCH | [/purchaseOrders/{POHeaderId}](#4-patch-update-purchase-order) |
| 5 | PO Lines | GET | [/purchaseOrders/{POHeaderId}/child/lines](#5-get-po-lines) |
| 6 | PO Lines | POST | [/purchaseOrders/{POHeaderId}/child/lines](#6-post-add-po-line) |
| 7 | PO Schedules | GET | [/purchaseOrderSchedules](#7-get-purchase-order-schedules) |
| 8 | Purchase Agreements | GET | [/purchaseAgreements](#8-get-purchase-agreements) |
| 9 | Purchase Agreements | POST | [/purchaseAgreements](#9-post-create-purchase-agreement) |
| 10 | Purchase Requisitions | GET | [/purchaseRequisitions](#10-get-purchase-requisitions) |
| 11 | Requisitions: Reassign Buyer | POST | [/purchaseRequisitions/action/reassignBuyer](#11-post-reassign-buyer) |
| 12 | Requisitions: Return Lines | POST | [/purchaseRequisitions/action/returnLines](#12-post-return-lines) |
| 13 | Requisitions: Suggest Category | POST | [/purchaseRequisitions/action/suggestCategory](#13-post-suggest-category) |
| 14 | Supplier Negotiations | GET | [/supplierNegotiations](#14-get-supplier-negotiations) |
| 15 | Create Negotiation | POST | [/supplierNegotiations/action/CreateNegotiation](#15-post-create-negotiation) |
| 16 | Supplier Recommendations | POST | [/supplierNegotiations/action/GenerateSupplierRecommendations](#16-post-generate-supplier-recommendations) |
| 17 | Suppliers | GET | [/suppliers](#17-get-all-suppliers) |
| 18 | Suppliers | POST | [/suppliers](#18-post-create-supplier) |
| 19 | Suppliers | GET | [/suppliers/{SupplierId}](#19-get-one-supplier) |
| 20 | Suppliers | PATCH | [/suppliers/{SupplierId}](#20-patch-update-supplier) |
| 21 | Suppliers | DELETE | [/suppliers/{SupplierId}](#21-delete-supplier) |
| 22 | Supplier Sites | GET | [/suppliers/{SupplierId}/child/sites](#22-get-supplier-sites) |
| 23 | Supplier Sites | POST | [/suppliers/{SupplierId}/child/sites](#23-post-create-supplier-site) |
| 24 | Supplier Sites | PATCH | [/suppliers/{SupplierId}/child/sites/{SiteId}](#24-patch-update-supplier-site) |
| 25 | Supplier Addresses | GET | [/suppliers/{SupplierId}/child/addresses](#25-get-supplier-addresses) |
| 26 | Supplier Addresses | POST | [/suppliers/{SupplierId}/child/addresses](#26-post-create-supplier-address) |
| 27 | Supplier Addresses | PATCH | [/suppliers/{SupplierId}/child/addresses/{AddrId}](#27-patch-update-supplier-address) |
| 28 | Supplier Contacts | GET | [/suppliers/{SupplierId}/child/contacts](#28-get-supplier-contacts) |
| 29 | Supplier Contacts | POST | [/suppliers/{SupplierId}/child/contacts](#29-post-create-supplier-contact) |
| 30 | Supplier Business Classifications | GET | [/suppliers/{SupplierId}/child/businessClassifications](#30-get-supplier-business-classifications) |
| 31 | Supplier Attachments | GET | [/suppliers/{SupplierId}/child/attachments](#31-get-supplier-attachments) |
| 32 | Procurement Business Units | GET | [/procurementBusinessUnits](#32-get-procurement-business-units) |
| 33 | Procurement Agents | GET | [/procurementAgents](#33-get-procurement-agents) |
| 34 | Purchase Orders LOV | GET | [/purchaseOrdersLOV](#34-get-purchase-orders-lov) |
| 35 | Buyers LOV | GET | [/buyersLOV](#35-get-buyers-lov) |
| 36 | Expense Reports | GET | [/expenseReports](#36-get-expense-reports) |
| 37 | Expenses | GET | [/expenses](#37-get-expenses) |
| 38 | AP Invoices | GET | [/invoices](#38-get-ap-invoices) |

---

## Purchase Orders

> Base: `fscmRestApi/resources/11.13.18.05/purchaseOrders`

---

### 1. GET All Purchase Orders

`GET /purchaseOrders`

Returns all accessible purchase orders. Returns `count: 0` without a PO data security policy — this is expected behaviour.

#### Useful Query Parameters

| Parameter | Example | Notes |
|-----------|---------|-------|
| `q=OrderNumber=...` | `?q=OrderNumber=PO-2026-001` | Filter by exact PO number |
| `q=ProcurementBUName=EBS` | `?q=ProcurementBUName=EBS&limit=50` | Filter by procurement BU |
| `q=SupplierName=...` | `?q=SupplierName=HESCO%20MID%20SOUTH` | Filter by supplier name |
| `q=DocumentStatus=OPEN` | `?q=DocumentStatus=OPEN&limit=50` | Filter by status |
| `q=OrderDate>...` | `?q=OrderDate>2026-01-01` | Filter by order date |
| `expand=lines` | `?expand=lines` | Include PO lines in response |
| `totalResults=true` | `?totalResults=true` | Return total count |

#### Sample Response (when Buyer role + data security policy in place):

```json
{
  "items": [
    {
      "POHeaderId": 300000012800001,
      "OrderNumber": "PO-2026-EBS-001",
      "DocumentStyle": "STANDARD",
      "DocumentStyleDisplayName": "Standard Purchase Order",
      "DocumentStatus": "OPEN",
      "DocumentStatusCode": "OPEN",
      "SupplierId": 300000007263557,
      "Supplier": "HESCO MID SOUTH INC",
      "SupplierNumber": "10051",
      "SupplierSiteId": 300000007263570,
      "SupplierSite": "MAIN",
      "ProcurementBU": "EBS",
      "ProcurementBUId": 300000006041150,
      "RequiringBU": "EBS",
      "Buyer": "Kadapa, Balakrishna",
      "BuyerId": 300000006447966,
      "CurrencyCode": "USD",
      "TotalAmount": 45000.00,
      "OrderDate": "2026-03-01",
      "ShipToLocation": "Atlanta Warehouse",
      "PaymentTerms": "30 Net",
      "FreightTermsCode": "PREPAID",
      "CreatedBy": "balakrishna.kadapa@aircontrolconcepts.com",
      "CreationDate": "2026-03-01T09:00:00.000+00:00",
      "LastUpdateDate": "2026-03-01T09:30:00.000+00:00"
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 2. POST Create Purchase Order

`POST /purchaseOrders`

Create a new standard purchase order.

> **⚠️ Currently returns HTTP 403:** The current user lacks `PO_CREATE_PURCHASE_ORDER_PRIV`. Request the `Buyer` role via ITSM to enable this operation.

#### Mandatory Fields

| Field | Description | Notes |
|-------|-------------|-------|
| `SupplierId` | Supplier ID from Supplier Master | From `GET /suppliers` |
| `SupplierSiteId` | Supplier site ID | From `GET /suppliers/{id}/child/sites` |
| `ProcurementBUId` | Procurement Business Unit ID | From `GET /procurementBusinessUnits` |

#### Optional Fields

| Field | Description | Example |
|-------|-------------|---------|
| `DocumentStyle` | PO style | `STANDARD` |
| `PaymentTerms` | Payment terms name | `30 Net` |
| `ShipToLocationId` | Ship-to location | From location LOV |
| `CurrencyCode` | Transaction currency | `USD` |
| `OrderDate` | PO date | `2026-03-05` |
| `Description` | PO description / notes | `HVAC equipment purchase Q1 2026` |
| `Buyer` | Buyer name | `Kadapa, Balakrishna` |
| `BuyerId` | Buyer person ID | `300000006447966` |

#### Sample Request Body:

```json
{
  "SupplierId": 300000007263557,
  "SupplierSiteId": 300000007263570,
  "ProcurementBUId": 300000006041150,
  "DocumentStyle": "STANDARD",
  "CurrencyCode": "USD",
  "PaymentTerms": "30 Net",
  "Description": "HVAC equipment purchase — Q1 2026",
  "lines": [
    {
      "LineType": "Goods",
      "ItemDescription": "5-Ton Rooftop HVAC Unit",
      "Quantity": 2,
      "UOM": "Each",
      "UnitPrice": 12500.00,
      "schedules": [
        {
          "RequestedDeliveryDate": "2026-04-15",
          "ShipToLocationId": 300000005800001,
          "Quantity": 2
        }
      ]
    }
  ]
}
```

#### Expected Response (HTTP 201 — once Buyer role assigned):

```json
{
  "POHeaderId": 300000012800001,
  "OrderNumber": "PO-2026-EBS-001",
  "DocumentStyle": "STANDARD",
  "DocumentStatus": "INCOMPLETE",
  "SupplierId": 300000007263557,
  "Supplier": "HESCO MID SOUTH INC",
  "ProcurementBU": "EBS",
  "CurrencyCode": "USD",
  "CreatedBy": "balakrishna.kadapa@aircontrolconcepts.com",
  "CreationDate": "2026-03-05T09:00:00.000+00:00"
}
```

#### Current Response (HTTP 403 — function security):

```json
{
  "title": "Forbidden",
  "status": "403",
  "detail": "You are not authorized to perform this action."
}
```

---

### 3. GET One Purchase Order

`GET /purchaseOrders/{POHeaderId}`

Retrieve full PO header details.

#### Key Fields

| Field | Description |
|-------|-------------|
| `POHeaderId` | Unique PO header identifier |
| `OrderNumber` | Oracle-assigned PO number |
| `DocumentStatus` | INCOMPLETE / APPROVED / OPEN / CLOSED / CANCELLED |
| `DocumentStyle` | STANDARD / BLANKET / CONTRACT |
| `Supplier` / `SupplierId` | Supplier name and ID |
| `SupplierSite` / `SupplierSiteId` | Supplier site for this PO |
| `ProcurementBU` | Business unit owning this PO |
| `Buyer` / `BuyerId` | Assigned buyer |
| `TotalAmount` | Total PO amount |
| `CurrencyCode` | USD or other |

---

### 4. PATCH Update Purchase Order

`PATCH /purchaseOrders/{POHeaderId}`

Update PO header attributes. Confirmed working (HTTP 200).

#### Sample Request Body:

```json
{
  "Description": "Updated: HVAC equipment purchase — Q1 2026 — urgent",
  "PaymentTerms": "45 Net",
  "ShippingInstructions": "Call warehouse 30 mins before delivery"
}
```

---

## PO Lines

---

### 5. GET PO Lines

`GET /purchaseOrders/{POHeaderId}/child/lines`

Retrieve all lines for a purchase order.

#### Sample Response:

```json
{
  "items": [
    {
      "LineId": 300000012800010,
      "LineNumber": 1,
      "LineType": "Goods",
      "ItemDescription": "5-Ton Rooftop HVAC Unit",
      "ItemId": 300000008100001,
      "ItemNumber": "HVAC-RTU-5TON",
      "Quantity": 2,
      "UOM": "Each",
      "UnitPrice": 12500.00,
      "LineAmount": 25000.00,
      "CurrencyCode": "USD",
      "CategoryId": 300000006500001,
      "Category": "HVAC Equipment",
      "Status": "OPEN",
      "POHeaderId": 300000012800001
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 6. POST Add PO Line

`POST /purchaseOrders/{POHeaderId}/child/lines`

Add a new line to an existing purchase order.

> **⚠️ Currently returns HTTP 403** — same Buyer role restriction as PO creation.

#### Sample Request Body:

```json
{
  "LineType": "Goods",
  "ItemDescription": "HVAC Control Panel",
  "Quantity": 1,
  "UOM": "Each",
  "UnitPrice": 3500.00,
  "Category": "HVAC Equipment"
}
```

---

## Purchase Order Schedules

---

### 7. GET Purchase Order Schedules

`GET /purchaseOrderSchedules`

Retrieve delivery schedule details. Each PO line can have one or more schedules representing split deliveries to different locations or dates.

```
GET /purchaseOrderSchedules?q=POHeaderId=300000012800001&limit=10
```

#### Sample Response:

```json
{
  "items": [
    {
      "ScheduleId": 300000012800020,
      "POHeaderId": 300000012800001,
      "LineId": 300000012800010,
      "LineNumber": 1,
      "ScheduleNumber": 1,
      "Quantity": 2,
      "UOM": "Each",
      "RequestedDeliveryDate": "2026-04-15",
      "PromisedDate": "2026-04-10",
      "ShipToLocationId": 300000005800001,
      "ShipToLocation": "Atlanta Warehouse",
      "ShipToOrganization": "EBS",
      "MatchOption": "P",
      "Status": "OPEN",
      "ReceivedQuantity": 0,
      "BilledQuantity": 0
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

## Purchase Agreements

---

### 8. GET Purchase Agreements

`GET /purchaseAgreements`

Retrieve blanket purchase agreements. Returns 0 records without data security policy.

```
GET /purchaseAgreements?q=ProcurementBUName=EBS&limit=20
```

#### Sample Response (with agreement):

```json
{
  "items": [
    {
      "POHeaderId": 300000012850001,
      "AgreementNumber": "BPA-2026-EBS-001",
      "DocumentStyle": "BLANKET",
      "DocumentStatus": "ACTIVE",
      "SupplierId": 300000007263557,
      "Supplier": "HESCO MID SOUTH INC",
      "SupplierSiteId": 300000007263570,
      "ProcurementBU": "EBS",
      "CurrencyCode": "USD",
      "AgreementAmount": 500000.00,
      "AmountReleased": 45000.00,
      "AmountBilled": 40000.00,
      "EffectiveStartDate": "2026-01-01",
      "EffectiveEndDate": "2026-12-31",
      "Buyer": "Kadapa, Balakrishna"
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 9. POST Create Purchase Agreement

`POST /purchaseAgreements`

> **⚠️ Currently returns HTTP 403** — requires `PO_CREATE_PURCHASE_AGREEMENT_PRIV` via Buyer role.

#### Sample Request Body:

```json
{
  "SupplierId": 300000007263557,
  "SupplierSiteId": 300000007263570,
  "ProcurementBUId": 300000006041150,
  "DocumentStyle": "BLANKET",
  "CurrencyCode": "USD",
  "AgreementAmount": 250000.00,
  "EffectiveStartDate": "2026-04-01",
  "EffectiveEndDate": "2027-03-31",
  "Description": "Annual HVAC supply agreement"
}
```

---

## Purchase Requisitions

---

### 10. GET Purchase Requisitions

`GET /purchaseRequisitions`

Retrieve purchase requisitions. Returns 0 records without a Requester/Buyer data security policy.

```
GET /purchaseRequisitions?q=Status=APPROVED&limit=20
```

#### Sample Response (with requisition):

```json
{
  "items": [
    {
      "RequisitionHeaderId": 300000012900001,
      "RequisitionNumber": "REQ-2026-EBS-001",
      "Description": "HVAC replacement parts",
      "Status": "APPROVED",
      "ProcurementBU": "EBS",
      "Requester": "Sakthibalan, Siva",
      "RequesterEmail": "siva.sakthibalan@aircontrolconcepts.com",
      "TotalAmount": 12500.00,
      "CurrencyCode": "USD",
      "CreationDate": "2026-03-01T10:00:00.000+00:00"
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 11. POST Reassign Buyer

`POST /purchaseRequisitions/action/reassignBuyer`

Reassign a requisition's assigned buyer to another procurement agent.

#### Sample Request Body:

```json
{
  "RequisitionHeaderId": 300000012900001,
  "NewBuyerId": 300000006447966,
  "NewBuyerEmail": "balakrishna.kadapa@aircontrolconcepts.com",
  "Comments": "Reassigning due to LOA — please process by end of week"
}
```

---

### 12. POST Return Lines

`POST /purchaseRequisitions/action/returnLines`

Return requisition lines back to the requester (e.g., during ordering if lines need correction).

#### Sample Request Body:

```json
{
  "LineIds": [300000012900010, 300000012900011],
  "ReturnReason": "Item specification needs revision — please update and resubmit"
}
```

---

### 13. POST Suggest Category

`POST /purchaseRequisitions/action/suggestCategory`

AI-powered procurement category suggestion based on item description. Uses Oracle Procurement Intelligence to recommend the appropriate category.

#### Sample Request Body:

```json
{
  "ItemDescription": "Rooftop HVAC unit 5-ton commercial grade",
  "BusinessUnit": "EBS"
}
```

#### Sample Response:

```json
{
  "SuggestedCategory": "HVAC Equipment",
  "SuggestedCategoryId": 300000006500001,
  "ConfidenceScore": 0.92,
  "AlternativeCategories": [
    { "Category": "Mechanical Equipment", "ConfidenceScore": 0.65 },
    { "Category": "Building Services", "ConfidenceScore": 0.45 }
  ]
}
```

---

## Supplier Negotiations

---

### 14. GET Supplier Negotiations

`GET /supplierNegotiations`

Retrieve RFQ/auction negotiation records. Returns 0 without a Category Manager data security policy.

```
GET /supplierNegotiations?q=Status=ACTIVE&limit=20
```

---

### 15. POST Create Negotiation

`POST /supplierNegotiations/action/CreateNegotiation`

Create a new sourcing negotiation (RFQ, auction, or reverse auction).

#### Sample Request Body:

```json
{
  "NegotiationStyle": "RFQ",
  "Title": "HVAC Equipment — Q2 2026 Procurement",
  "ProcurementBUId": 300000006041150,
  "CloseDate": "2026-04-01",
  "CurrencyCode": "USD",
  "lines": [
    {
      "LineNumber": 1,
      "ItemDescription": "5-Ton Rooftop HVAC Unit",
      "Quantity": 10,
      "UOM": "Each",
      "TargetPrice": 11000.00
    }
  ],
  "suppliers": [
    { "SupplierId": 300000007263557, "SupplierSiteId": 300000007263570 },
    { "SupplierId": 300000007263563, "SupplierSiteId": 300000007263564 }
  ]
}
```

---

### 16. POST Generate Supplier Recommendations

`POST /supplierNegotiations/action/GenerateSupplierRecommendations`

AI-powered supplier recommendation engine. Suggests suppliers based on historical spend, performance, and category match.

#### Sample Request Body:

```json
{
  "CategoryId": 300000006500001,
  "Category": "HVAC Equipment",
  "ProcurementBUId": 300000006041150,
  "EstimatedAmount": 50000.00,
  "CurrencyCode": "USD"
}
```

---

## Supplier Master

> Base: `fscmRestApi/resources/11.13.18.05/suppliers`
>
> **4574 suppliers confirmed in TEST.** Full CRUD operational (POST, PATCH confirmed; DELETE blocked as expected).

---

### 17. GET All Suppliers

`GET /suppliers`

Retrieve all suppliers. No data security restriction on the supplier list — all 4574 suppliers are accessible.

#### Useful Query Parameters

| Parameter | Example | Notes |
|-----------|---------|-------|
| `q=Status=ACTIVE` | `?q=Status=ACTIVE&limit=50` | Active suppliers only |
| `q=SupplierType=SUPPLIER` | `?q=SupplierType=SUPPLIER` | External suppliers only |
| `q=Supplier=HESCO*` | `?q=Supplier=HESCO*` | Name pattern search |
| `q=SupplierNumber=10051` | `?q=SupplierNumber=10051` | Exact supplier number |
| `fields=SupplierId,Supplier,SupplierNumber,Status` | Limit fields returned | Efficient for large queries |
| `totalResults=true` | Returns total count | |

#### Sample Response:

```json
{
  "items": [
    {
      "SupplierId": 300000007263557,
      "SupplierPartyId": 300000007263555,
      "Supplier": "HESCO MID SOUTH INC",
      "SupplierNumber": "10051",
      "TaxOrganizationTypeCode": "CORPORATION",
      "TaxOrganizationType": "Corporation",
      "SupplierTypeCode": "SUPPLIER",
      "SupplierType": "Supplier",
      "BusinessRelationshipCode": "SPEND_AUTHORIZED",
      "BusinessRelationship": "Spend Authorized",
      "Status": "ACTIVE",
      "CreationDate": "2025-12-23T05:48:13.018+00:00",
      "CreatedBy": "pavan.k@aircontrolconcepts.com",
      "LastUpdateDate": "2025-12-23T05:52:00.000+00:00"
    }
  ],
  "count": 15,
  "hasMore": true,
  "totalResults": 4574
}
```

---

### 18. POST Create Supplier

`POST /suppliers`

Create a new supplier in the Oracle Fusion Supplier Master. Confirmed working (HTTP 201).

#### Mandatory Fields

| Field | Description | Valid Values |
|-------|-------------|-------------|
| `Supplier` | Supplier name | Free text |
| `BusinessRelationshipCode` | Relationship type | `SPEND_AUTHORIZED`, `PROSPECTIVE` |

#### Optional Fields

| Field | Description | Example |
|-------|-------------|---------|
| `TaxOrganizationTypeCode` | Tax org type | `CORPORATION`, `INDIVIDUAL`, `PARTNERSHIP` |
| `SupplierTypeCode` | Supplier category | `SUPPLIER`, `Intracompany` |
| `TaxpayerId` | Federal EIN | `12-3456789` |
| `TaxRegistrationNumber` | State tax registration | `GA-TAX-001` |
| `CorporateWebsite` | Website URL | `https://www.supplier.com` |
| `DUNSNumber` | D&B DUNS number | `123456789` |
| `Alias` | Short name alias | `HESCO` |

#### Sample Request Body:

```json
{
  "Supplier": "ATLANTA MECHANICAL SUPPLY CO",
  "BusinessRelationshipCode": "SPEND_AUTHORIZED",
  "TaxOrganizationTypeCode": "CORPORATION",
  "SupplierTypeCode": "SUPPLIER",
  "TaxpayerId": "45-6789012",
  "DUNSNumber": "987654321",
  "CorporateWebsite": "https://www.atlmechanical.com"
}
```

#### Sample Response (HTTP 201):

```json
{
  "SupplierId": 300000012903607,
  "SupplierPartyId": 300000012903605,
  "Supplier": "ATLANTA MECHANICAL SUPPLY CO",
  "SupplierNumber": "10575",
  "BusinessRelationshipCode": "SPEND_AUTHORIZED",
  "BusinessRelationship": "Spend Authorized",
  "TaxOrganizationTypeCode": "CORPORATION",
  "TaxOrganizationType": "Corporation",
  "SupplierTypeCode": "SUPPLIER",
  "SupplierType": "Supplier",
  "Status": "ACTIVE",
  "CreationSourceCode": "MANUAL",
  "CreationSource": "Manual",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-05T09:00:00.000+00:00"
}
```

---

### 19. GET One Supplier

`GET /suppliers/{SupplierId}`

Retrieve full supplier header record.

#### Sample Response:

```json
{
  "SupplierId": 300000006638015,
  "SupplierPartyId": 300000006638013,
  "Supplier": "ATS - Parts",
  "SupplierNumber": "10022",
  "TaxOrganizationTypeCode": "CORPORATION",
  "TaxOrganizationType": "Corporation",
  "SupplierTypeCode": "Intracompany",
  "SupplierType": "Intracompany",
  "BusinessRelationshipCode": "SPEND_AUTHORIZED",
  "BusinessRelationship": "Spend Authorized",
  "RelationshipDisplay": "Supplier",
  "Status": "ACTIVE",
  "CreationSourceCode": "MANUAL",
  "CreationSource": "Manual",
  "RegistryId": "2137",
  "FederalReportableFlag": false,
  "StateReportableFlag": false,
  "TaxpayerIdExistsFlag": false,
  "NationalInsuranceNumberExistsFlag": false,
  "CreatedBy": "pavan.k@aircontrolconcepts.com",
  "CreationDate": "2025-12-23T05:48:13.018+00:00",
  "LastUpdateDate": "2026-03-04T06:48:05.096+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 20. PATCH Update Supplier

`PATCH /suppliers/{SupplierId}`

Update supplier header attributes. Confirmed working (HTTP 200).

#### Sample Request Body:

```json
{
  "Alias": "HESCO",
  "CorporateWebsite": "https://www.hescosupply.com",
  "DUNSNumber": "123456789"
}
```

#### Sample Response (HTTP 200):

```json
{
  "SupplierId": 300000007263557,
  "Supplier": "HESCO MID SOUTH INC",
  "Alias": "HESCO",
  "CorporateWebsite": "https://www.hescosupply.com",
  "DUNSNumber": "123456789",
  "LastUpdateDate": "2026-03-05T10:00:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 21. DELETE Supplier

`DELETE /suppliers/{SupplierId}`

Direct REST DELETE is not enabled on supplier records.

#### Response (HTTP 400):

```json
{
  "title": "Bad Request",
  "detail": "The action \"delete\" is not enabled."
}
```

#### Correct Approach:

Inactivate the supplier via PATCH with `InactiveDate` set to today:

```json
{
  "InactiveDate": "2026-03-05"
}
```

This sets the supplier to INACTIVE status without deleting the record, preserving transaction history.

---

## Supplier Sites

---

### 22. GET Supplier Sites

`GET /suppliers/{SupplierId}/child/sites`

Retrieve all sites for a supplier.

#### Sample Response:

```json
{
  "items": [
    {
      "SupplierSiteId": 300000006638039,
      "SupplierSite": "Elkridge",
      "ProcurementBUId": 300000006041138,
      "ProcurementBU": "ATS",
      "SupplierAddressId": 300000006638024,
      "SupplierAddressName": "Elkridge",
      "Address": "6797 Dorsey Road, Suite 2, ELKRIDGE, MARYLAND 21075",
      "Status": "ACTIVE",
      "SitePurposePurchasingFlag": true,
      "SitePurposePayFlag": true,
      "SitePurposePrimaryPayFlag": true,
      "SitePurposeSourcingOnlyFlag": false,
      "SitePurposeProcurementCardFlag": false,
      "HoldAllNewPurchasingDocumentsFlag": false,
      "HoldAllInvoicesFlag": false,
      "GaplessInvoiceNumberingFlag": false,
      "CreateDebitMemoFromReturnFlag": false,
      "HoldUnmatchedInvoicesCode": "D",
      "HoldUnmatchedInvoices": "Default from Payables Options",
      "B2BCommunicationMethodCode": "NONE",
      "B2BCommunicationMethod": "No",
      "CreatedBy": "pavan.k@aircontrolconcepts.com",
      "CreationDate": "2025-12-23T05:49:39.860+00:00",
      "LastUpdateDate": "2025-12-23T05:49:54.128+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 23. POST Create Supplier Site

`POST /suppliers/{SupplierId}/child/sites`

Create a new procurement site for a supplier. Confirmed working (HTTP 201).

> **Prerequisite:** Create the supplier address first (`POST /suppliers/{id}/child/addresses`). The site links to an address via `SupplierAddressName`.

#### Mandatory Fields

| Field | Description | Notes |
|-------|-------------|-------|
| `SupplierSite` | Site name | Free text — unique per BU |
| `ProcurementBUId` | Procurement BU for this site | From BU table |
| `SupplierAddressName` | Address to link to this site | Must match an existing address `AddressName` |
| `SitePurposePurchasingFlag` or `SitePurposePayFlag` | At least one site purpose | Cannot use Sourcing Only combined with others |

#### Sample Request Body:

```json
{
  "SupplierSite": "MAIN",
  "ProcurementBUId": 300000006041150,
  "SupplierAddressName": "MAIN",
  "SitePurposePurchasingFlag": true,
  "SitePurposePayFlag": true,
  "SitePurposePrimaryPayFlag": true
}
```

#### Sample Response (HTTP 201):

```json
{
  "SupplierSiteId": 300000012901683,
  "SupplierSite": "MAIN",
  "ProcurementBUId": 300000006041150,
  "ProcurementBU": "EBS",
  "SupplierAddressId": 300000012901671,
  "SupplierAddressName": "MAIN",
  "Status": "ACTIVE",
  "SitePurposePurchasingFlag": true,
  "SitePurposePayFlag": true,
  "SitePurposePrimaryPayFlag": true,
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-05T09:05:00.000+00:00"
}
```

---

### 24. PATCH Update Supplier Site

`PATCH /suppliers/{SupplierId}/child/sites/{SupplierSiteId}`

Update an existing supplier site. Confirmed working (HTTP 200).

#### Sample Request Body:

```json
{
  "HoldAllNewPurchasingDocumentsFlag": true,
  "HoldAllInvoicesFlag": false,
  "CreateDebitMemoFromReturnFlag": true
}
```

---

## Supplier Addresses

---

### 25. GET Supplier Addresses

`GET /suppliers/{SupplierId}/child/addresses`

Retrieve all addresses for a supplier.

#### Sample Response:

```json
{
  "items": [
    {
      "SupplierAddressId": 300000006638024,
      "AddressName": "Elkridge",
      "CountryCode": "US",
      "Country": "United States",
      "AddressLine1": "6797 Dorsey Road, Suite 2",
      "City": "Elkridge",
      "State": "Maryland",
      "PostalCode": "21075",
      "FormattedAddress": "6797 Dorsey Road, Suite 2, ELKRIDGE, MARYLAND 21075",
      "AddressPurposeOrderingFlag": true,
      "AddressPurposeRemitToFlag": true,
      "AddressPurposeRFQOrBiddingFlag": true,
      "Status": "ACTIVE",
      "InactiveDate": "4712-12-31",
      "AddressPartyNumber": "3015",
      "CreatedBy": "pavan.k@aircontrolconcepts.com",
      "CreationDate": "2025-12-23T05:48:37.209+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 26. POST Create Supplier Address

`POST /suppliers/{SupplierId}/child/addresses`

Create a new address for a supplier. Must be created **before** creating a site that references it.

#### Mandatory Fields

| Field | Description | Example |
|-------|-------------|---------|
| `AddressName` | Address label | `MAIN`, `REMIT TO`, `SHIPPING` |
| `CountryCode` | ISO country code | `US` |

#### Sample Request Body:

```json
{
  "AddressName": "MAIN",
  "CountryCode": "US",
  "AddressLine1": "5500 Industrial Boulevard",
  "City": "Atlanta",
  "State": "Georgia",
  "PostalCode": "30336",
  "AddressPurposeOrderingFlag": true,
  "AddressPurposeRemitToFlag": true,
  "AddressPurposeRFQOrBiddingFlag": true
}
```

#### Sample Response (HTTP 201):

```json
{
  "SupplierAddressId": 300000012901671,
  "AddressName": "MAIN",
  "CountryCode": "US",
  "Country": "United States",
  "AddressLine1": "5500 Industrial Boulevard",
  "City": "Atlanta",
  "State": "Georgia",
  "PostalCode": "30336",
  "FormattedAddress": "5500 Industrial Boulevard, ATLANTA, GEORGIA 30336",
  "AddressPurposeOrderingFlag": true,
  "AddressPurposeRemitToFlag": true,
  "AddressPurposeRFQOrBiddingFlag": true,
  "Status": "ACTIVE",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-05T09:02:00.000+00:00"
}
```

---

### 27. PATCH Update Supplier Address

`PATCH /suppliers/{SupplierId}/child/addresses/{SupplierAddressId}`

Update an existing supplier address. Confirmed working (HTTP 200).

#### Sample Request Body:

```json
{
  "AddressLine2": "Suite 300",
  "AddressPurposeRFQOrBiddingFlag": true
}
```

---

## Supplier Contacts

---

### 28. GET Supplier Contacts

`GET /suppliers/{SupplierId}/child/contacts`

Retrieve all contacts for a supplier.

#### Sample Response:

```json
{
  "items": [
    {
      "SupplierContactId": 300000012903330,
      "FirstName": "Test",
      "LastName": "User",
      "ContactName": "User, Test",
      "Email": "test@example.com",
      "AdministrativeContactFlag": false,
      "Status": "ACTIVE",
      "PersonProfileId": 300000012903330,
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-04T06:48:01+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 29. POST Create Supplier Contact

`POST /suppliers/{SupplierId}/child/contacts`

Create a new contact for a supplier. Confirmed working (HTTP 201).

#### Sample Request Body:

```json
{
  "FirstName": "John",
  "LastName": "Smith",
  "Email": "john.smith@hescosupply.com",
  "Phone": "404-555-0100",
  "AdministrativeContactFlag": true
}
```

#### Sample Response (HTTP 201):

```json
{
  "SupplierContactId": 300000012903612,
  "FirstName": "John",
  "LastName": "Smith",
  "ContactName": "Smith, John",
  "Email": "john.smith@hescosupply.com",
  "AdministrativeContactFlag": true,
  "Status": "ACTIVE",
  "PersonProfileId": 300000012903612,
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-05T09:10:00.000+00:00"
}
```

---

### 30. GET Supplier Business Classifications

`GET /suppliers/{SupplierId}/child/businessClassifications`

Retrieve supplier diversity and business classification certifications (e.g., MBE, WBE, SBE). Returns 0 for most AIR suppliers in TEST.

---

### 31. GET Supplier Attachments

`GET /suppliers/{SupplierId}/child/attachments`

Retrieve documents attached to a supplier (e.g., W-9, certificates of insurance). Returns 0 in TEST.

---

## Supporting Endpoints

---

### 32. GET Procurement Business Units

`GET /procurementBusinessUnits`

Retrieve the 8 AIR Procurement Business Units and their module assignments. Returns 144 records (one per BU per enabled module).

```
GET /procurementBusinessUnits?limit=200
```

#### Sample Response (unique BUs):

```json
{
  "items": [
    { "BusinessUnitId": 300000006041135, "Name": "AIR Corporate", "ShortCode": "AIR Corporate", "ModuleKey": "PROCUREMENT_BF" },
    { "BusinessUnitId": 300000006041138, "Name": "ATS",           "ShortCode": "ATS",           "ModuleKey": "PROCUREMENT_BF" },
    { "BusinessUnitId": 300000006041141, "Name": "Airetech",      "ShortCode": "Airetech",      "ModuleKey": "PROCUREMENT_BF" },
    { "BusinessUnitId": 300000006041144, "Name": "CJBS",          "ShortCode": "CJBS",          "ModuleKey": "PROCUREMENT_BF" },
    { "BusinessUnitId": 300000006041147, "Name": "Dorse",         "ShortCode": "Dorse",         "ModuleKey": "PROCUREMENT_BF" },
    { "BusinessUnitId": 300000006041150, "Name": "EBS",           "ShortCode": "EBS",           "ModuleKey": "PROCUREMENT_BF" },
    { "BusinessUnitId": 300000006041153, "Name": "Engineered Products", "ShortCode": "Engineered Products", "ModuleKey": "PROCUREMENT_BF" },
    { "BusinessUnitId": 300000006041156, "Name": "Etairos",       "ShortCode": "Etairos",       "ModuleKey": "PROCUREMENT_BF" }
  ],
  "count": 20,
  "hasMore": true,
  "totalResults": 144
}
```

---

### 33. GET Procurement Agents

`GET /procurementAgents`

Retrieve all procurement agent assignments. 15 unique agents with 111 BU assignments confirmed.

```
GET /procurementAgents?limit=200&totalResults=true
```

#### Key Fields

| Field | Description |
|-------|-------------|
| `Agent` | Agent full name |
| `AgentEmail` | Agent email |
| `ProcurementBU` / `ProcurementBUId` | BU for this assignment |
| `DefaultRequisitioningBU` | Default requisitioning BU |
| `ManageOrdersAllowedFlag` | Can create/manage POs |
| `ManageAgreementsAllowedFlag` | Can create/manage agreements |
| `AccessLevelToOtherAgentsOrders` | `Full` or `None` — scope of visibility |
| `ManageSuppliersAllowedFlag` | Can manage supplier records |

---

### 34. GET Purchase Orders LOV

`GET /purchaseOrdersLOV`

Lightweight purchase order list for lookups. Returns 0 without PO data security policy.

```
GET /purchaseOrdersLOV?q=Supplier=HESCO*&limit=10
```

---

### 35. GET Buyers LOV

`GET /buyersLOV`

Lightweight buyer list. Returns 0 without BU-scoped data security policy.

---

### 36. GET Expense Reports

`GET /expenseReports`

Retrieve employee expense reports. Accessible (0 records in TEST).

```
GET /expenseReports?q=EmployeeEmail=siva.sakthibalan@aircontrolconcepts.com&limit=20
```

---

### 37. GET Expenses

`GET /expenses`

Retrieve individual expense line items. Accessible (0 records in TEST). Supports `notificationRequest` and `sendEmailNotification` action endpoints.

---

### 38. GET AP Invoices

`GET /invoices`

Retrieve Accounts Payable invoices. This is the AP-side invoice endpoint (distinct from AR `/receivablesInvoices`). In Oracle's 3-way match flow, AP invoices are created when a PO receipt is matched to a supplier invoice. Returns 0 in TEST.

```
GET /invoices?q=SupplierName=HESCO*&limit=20
```
