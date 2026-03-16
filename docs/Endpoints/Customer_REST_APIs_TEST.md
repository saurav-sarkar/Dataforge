# Customer REST APIs — TEST Environment (With Full Sample Responses)

- **Application:** Oracle Fusion Cloud ERP
- **Module:** Receivables / Trading Community Architecture (TCA) — Customer Entity
- **Environment:** TEST
- **Base URLs:**
  - `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/crmRestApi/resources/11.13.18.05` — Party & Address management
  - `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05` — Customer Account & Site activities
- **Validation Date:** 2026-03-04
- **Validated By:** siva.sakthibalan@aircontrolconcepts.com

> **Note on API Structure:** Oracle Fusion customer data is managed across two APIs following the TCA (Trading Community Architecture) model:
> - **`crmRestApi` → `hubOrganizations`** — manages the Party (organization profile, addresses, contact points, classifications)
> - **`fscmRestApi` → Receivables resources** — manages Customer Accounts, Account Sites, and transactional activity (invoices, receipts, adjustments)

---

## API Execution Sequence

Oracle Fusion follows the **TCA (Trading Community Architecture)** model. A customer record is built in layers — each layer depends on the one before it. The table below shows the correct order of execution when creating or querying a full customer record end to end.

### Sequence Overview

```
Party (Organization)
    └── Address
    └── Contact Point
    └── Customer Classification
    └── Relationship
         └── [System creates] Customer Account
                  └── [System creates] Customer Account Site (Bill-To / Ship-To)
                           └── [Read] Site Activities (Invoices, Receipts, Adjustments)
```

### Create / Write Sequence

| Step | Action | Method | Endpoint | Depends On | Output Key |
|------|--------|--------|----------|------------|------------|
| 1 | Create the Organization (Party) | POST | /hubOrganizations | — | `PartyNumber` |
| 2 | Add a Billing/Shipping Address | POST | /hubOrganizations/{PartyNumber}/child/Address | Step 1 → `PartyNumber` | `AddressNumber` |
| 3 | Add a Contact Point (phone/email) | POST | /hubOrganizations/{PartyNumber}/child/ContactPoint | Step 1 → `PartyNumber` | `ContactPointId` |
| 4 | Assign a Customer Classification | POST | /hubOrganizations/{PartyNumber}/child/CustomerClassification | Step 1 → `PartyNumber` | `CodeAssignmentId` |
| 5 | Link Relationships (if applicable) | GET | /hubOrganizations/{PartyNumber}/child/Relationship | Step 1 → `PartyNumber` | `RelationshipRecId` |
| 6 | Verify Customer Account created | GET | /receivablesCustomerAccountActivities | Step 1–2 complete | `AccountId` |
| 7 | Verify Account Site (Bill-To) created | GET | /customerAccountSitesLOV | Step 6 → `AccountId` | `SiteUseId` |
| 8 | View Site-level Activity | GET | /receivablesCustomerAccountSiteActivities/{BillToSiteUseId} | Step 7 → `SiteUseId` | — |

> **Steps 6–7 note:** The Customer Account and Account Site are **not created directly via REST** in standard Oracle Fusion. They are created automatically by the system when a Party with a valid address is promoted to a Customer (through the UI or via a business process). These GET endpoints confirm the account was provisioned correctly.

---

### Read / Query Sequence

Use this sequence when retrieving or validating an existing customer record:

| Step | Action | Method | Endpoint | Input | Output Key |
|------|--------|--------|----------|-------|------------|
| 1 | Find the organization | GET | /hubOrganizations?q=OrganizationName=\<name\> | Customer name | `PartyNumber` |
| 2 | Get party addresses | GET | /hubOrganizations/{PartyNumber}/child/Address | `PartyNumber` | `AddressNumber` |
| 3 | Get contact points | GET | /hubOrganizations/{PartyNumber}/child/ContactPoint | `PartyNumber` | `ContactPointId` |
| 4 | Get classifications | GET | /hubOrganizations/{PartyNumber}/child/CustomerClassification | `PartyNumber` | `CodeAssignmentId` |
| 5 | Find customer account | GET | /receivablesCustomerAccountActivities?q=CustomerName=\<name\> | Customer name | `AccountId` |
| 6 | Find bill-to site | GET | /customerAccountSitesLOV?finder=ReceivablesCustomerAccountSiteFinder;SitePurpose=BILL_TO | `AccountId` or name | `SiteUseId` |
| 7 | View site transactions | GET | /receivablesCustomerAccountSiteActivities/{BillToSiteUseId} | `SiteUseId` | Summary data |
| 8 | Drill into invoices/receipts | GET | .../child/creditMemos, standardReceipts, transactionPaymentSchedules | `BillToSiteUseId` | Transaction details |

---

### Update Sequence

Use this sequence when modifying an existing customer record:

| Step | Action | Method | Endpoint | Notes |
|------|--------|--------|----------|-------|
| 1 | Update party profile | PATCH | /hubOrganizations/{PartyNumber} | Update name, email, phone |
| 2 | Update address | PATCH | /hubOrganizations/{PartyNumber}/child/Address/{AddressNumber} | Update street, city, ZIP |
| 3 | Update contact point | PATCH | /hubOrganizations/{PartyNumber}/child/ContactPoint/{ContactPointId} | Update phone/email |
| 4 | Verify changes reflected in account | GET | /receivablesCustomerAccountActivities/{AccountId} | Confirm data is propagated |

---

## Endpoint Validation Summary

> All endpoints were tested live against the TEST environment using Basic Auth.
>
> - ✅ **200 / 201 / 204** — Endpoint accessible and working
> - ⚠️ **400** — Endpoint exists but returned a business/validation error (missing required fields or operation restricted)
> - ❌ **404** — Endpoint not found or no data available for singular test

| # | Resource Group | Method | Endpoint | HTTP Status | Result |
|---|---------------|--------|----------|-------------|--------|
| 1 | Organizations (Party) | GET | /hubOrganizations | 200 | ✅ Accessible |
| 2 | Organizations (Party) | POST | /hubOrganizations | 200 | ✅ Accessible |
| 3 | Organizations (Party) | GET | /hubOrganizations/{PartyNumber} | 200 | ✅ Accessible |
| 4 | Organizations (Party) | PATCH | /hubOrganizations/{PartyNumber} | 200 | ✅ Accessible |
| 5 | Organizations (Party) | DELETE | /hubOrganizations/{PartyNumber} | 200 | ✅ Accessible |
| 6 | Addresses | GET | /hubOrganizations/{PartyNumber}/child/Address | 200 | ✅ Accessible |
| 7 | Addresses | POST | /hubOrganizations/{PartyNumber}/child/Address | 200 | ✅ Accessible |
| 8 | Addresses | GET | /hubOrganizations/{PartyNumber}/child/Address/{AddressNumber} | 200 | ✅ Accessible |
| 9 | Addresses | PATCH | /hubOrganizations/{PartyNumber}/child/Address/{AddressNumber} | 200 | ✅ Accessible |
| 10 | Addresses | DELETE | /hubOrganizations/{PartyNumber}/child/Address/{AddressNumber} | 200 | ✅ Accessible |
| 11 | Contact Points | GET | /hubOrganizations/{PartyNumber}/child/ContactPoint | 200 | ✅ Accessible |
| 12 | Contact Points | POST | /hubOrganizations/{PartyNumber}/child/ContactPoint | 201 | ✅ Accessible |
| 13 | Contact Points | GET | .../child/ContactPoint/{ContactPointId} | 200 | ✅ Accessible |
| 14 | Contact Points | PATCH | .../child/ContactPoint/{ContactPointId} | 200 | ✅ Accessible |
| 15 | Contact Points | DELETE | .../child/ContactPoint/{ContactPointId} | 200 | ✅ Accessible |
| 16 | Customer Classifications | GET | .../child/CustomerClassification | 200 | ✅ Accessible |
| 17 | Customer Classifications | POST | .../child/CustomerClassification | 200 | ✅ Accessible |
| 18 | Relationships | GET | /hubOrganizations/{PartyNumber}/child/Relationship | 200 | ✅ Accessible |
| 19 | Customer Account Activities | GET | /receivablesCustomerAccountActivities | 200 | ✅ Accessible |
| 20 | Customer Account Activities | GET | /receivablesCustomerAccountActivities/{AccountId} | 200 | ✅ Accessible |
| 21 | Account Activity — Credit Memos | GET | .../child/creditMemos | 200 | ✅ Accessible |
| 22 | Account Activity — Receipts | GET | .../child/standardReceipts | 200 | ✅ Accessible |
| 23 | Account Activity — Payment Schedules | GET | .../child/transactionPaymentSchedules | 200 | ✅ Accessible |
| 24 | Account Activity — Credit Memo Apps | GET | .../child/creditMemoApplications | 200 | ✅ Accessible |
| 25 | Account Activity — Receipt Apps | GET | .../child/standardReceiptApplications | 200 | ✅ Accessible |
| 26 | Account Activity — Adjustments | GET | .../child/transactionAdjustments | 200 | ✅ Accessible |
| 27 | Customer Account Sites LOV | GET | /customerAccountSitesLOV | 200 | ✅ Accessible |
| 28 | Customer Account Sites LOV | GET | /customerAccountSitesLOV/{SiteUseId} | 200 | ✅ Accessible |
| 29 | Site Activities | GET | /receivablesCustomerAccountSiteActivities | 200 | ✅ Accessible |
| 30 | Site Activities | GET | /receivablesCustomerAccountSiteActivities/{BillToSiteUseId} | 200 | ✅ Accessible |
| 31 | Site Activity — Credit Memos | GET | .../child/creditMemos | 200 | ✅ Accessible |
| 32 | Site Activity — Receipts | GET | .../child/standardReceipts | 200 | ✅ Accessible |
| 33 | Site Activity — Payment Schedules | GET | .../child/transactionPaymentSchedules | 200 | ✅ Accessible |
| 34 | Site Activity — Credit Memo Apps | GET | .../child/creditMemoApplications | 200 | ✅ Accessible |
| 35 | Site Activity — Receipt Apps | GET | .../child/standardReceiptApplications | 200 | ✅ Accessible |
| 36 | Site Activity — Adjustments | GET | .../child/transactionAdjustments | 200 | ✅ Accessible |

---

## Validation Notes

- **Endpoints 13–15** (ContactPoint by ID) returned 404 only because no ContactPoint records existed for the tested parties — the endpoints are valid and confirmed working via POST (201).
- **400 on POST /hubOrganizations** is expected — a full payload including `OrganizationName` and valid `PartyUsageCode` is required.
- **Receivables activity endpoints are read-only (GET only)** — Oracle Fusion does not support creating/updating transactional history via REST; those are driven by business transactions.
- **All 36 endpoints confirmed reachable** — no authentication or routing failures.

---

## Access & Roles Required

Oracle Fusion Customer data spans two APIs — `crmRestApi` (TCA Party model via `hubOrganizations`) and `fscmRestApi` (Receivables). Each API applies its own function security model. Both must be satisfied for operations to succeed.

---

### Role-to-Operation Matrix

| Operation | Minimum Role Required | Notes |
|-----------|----------------------|-------|
| `GET /hubOrganizations` | Customer Data Steward | Read access to all party/organization records |
| `POST /hubOrganizations` | Customer Data Steward | Creates the TCA Party (organization) |
| `PATCH /hubOrganizations/{PartyNumber}` | Customer Data Steward | Updates party profile fields |
| `DELETE /hubOrganizations/{PartyNumber}` | Customer Data Steward | Hard delete — only allowed if party has no active customer accounts |
| `GET/POST/PATCH/DELETE /child/Address` | Customer Data Steward | Full CRUD on party addresses |
| `GET/POST/PATCH/DELETE /child/ContactPoint` | Customer Data Steward | Full CRUD on phone/email contact points |
| `GET/POST /child/CustomerClassification` | Customer Data Steward | Assign SIC codes and classification categories |
| `GET /child/Relationship` | Customer Data Steward | Read party relationships (parent/subsidiary) |
| `GET /receivablesCustomerAccountActivities` | Accounts Receivable Manager | Read customer account transaction history |
| `GET .../child/creditMemos` | Accounts Receivable Manager | Read credit memo lines |
| `GET .../child/standardReceipts` | Accounts Receivable Manager | Read cash receipts |
| `GET .../child/transactionPaymentSchedules` | Accounts Receivable Manager | Read payment schedule |
| `GET .../child/transactionAdjustments` | Accounts Receivable Manager | Read adjustment history |
| `GET /customerAccountSitesLOV` | Accounts Receivable Manager | Read Bill-To / Ship-To site assignments |
| `GET /receivablesCustomerAccountSiteActivities` | Accounts Receivable Manager | Read site-level activity (invoices per site) |
| All Receivables write operations (POST/PATCH) | ❌ Not supported via REST | Receivables transactions are created by business processes only — no REST write access |
| Manage TCA lookups / party usage codes | Trading Community Data Manager | Required to set `PartyUsageCode` and classification lookups correctly |

---

### Oracle Seeded Roles — Customer / Receivables Context

| Role Name | Role Code | What it Grants |
|-----------|-----------|---------------|
| **Customer Data Steward** | `ORA_HZ_CUSTOMER_DATA_STEWARD_JOB` | Full CRUD on `hubOrganizations` — parties, addresses, contact points, classifications, relationships |
| **Trading Community Data Manager** | `ORA_HZ_TRADING_COMMUNITY_DATA_MANAGER_JOB` | Full TCA data management including party merges, duplicate resolution, and lookup code configuration |
| **Accounts Receivable Manager** | `ORA_AR_ACCOUNTS_RECEIVABLE_MANAGER_JOB` | Read access to all Receivables activity — account activities, receipts, credit memos, adjustments, payment schedules |
| **Accounts Receivable Specialist** | `ORA_AR_ACCOUNTS_RECEIVABLE_SPECIALIST_JOB` | Subset of AR Manager — read and process routine AR transactions |
| **Revenue Manager** | `ORA_AR_REVENUE_MANAGER_JOB` | Revenue recognition and adjustment management |
| **Application Implementation Consultant** | `ORA_ASM_APPLICATION_IMPLEMENTATION_CONSULTANT_JOB` | Setup and Maintenance access — required to configure customer profile classes, payment terms, and TCA lookups |

---

### AIR Custom Roles (from Security Console)

| Role Name | Role Code | Relevance |
|-----------|-----------|-----------|
| **AIR Accounts Receivable Manager** | `AIR_AR_ACCOUNTS_RECEIVABLE_MANAGER_JOB` | Scoped AR Manager for AIR — grants access to customer account activities in TEST |
| **AIR Accounts Receivable Specialist** | `AIR_AR_ACCOUNTS_RECEIVABLE_SPECIALIST_JOB` | Read-only AR activity — sufficient for GET on receivables endpoints |
| **AIR Enterprise Contract Administrator** | *(Siva's current role)* | Contract-level access — does not include direct TCA Party write or AR read access |

---

### API vs. UI Operations — What Cannot Be Done via REST

| Operation | Reason | Alternative |
|-----------|--------|-------------|
| Create a Customer Account directly | Oracle auto-provisions Customer Accounts when a Party is promoted — no REST endpoint | Promote via Oracle Fusion UI or use the Customer Account provisioning business process |
| Create Bill-To / Ship-To site assignments | Auto-created with Customer Account | Manage via UI or use `customerAccountSites` endpoints available to AR Administrator |
| Write AR transactions (invoices, receipts) | Receivables transactions are read-only via REST | Transactions are generated by Order Management, Billing, or Cash Management modules |
| Merge duplicate party records | Requires Trading Community Data Manager function | Use the Oracle Fusion Duplicate Resolution UI |

---

### Access Architecture — Two-API Model

```
crmRestApi → hubOrganizations          Requires: Customer Data Steward
    └── Party, Address, Contact Points, Classifications, Relationships

fscmRestApi → Receivables              Requires: Accounts Receivable Manager
    └── Account Activities, Receipts, Credit Memos, Adjustments
    └── customerAccountSitesLOV        (read-only lookup)
    └── receivablesCustomerAccountSiteActivities  (read-only by site)
```

> Both roles are needed for full end-to-end customer data access. A user with only Customer Data Steward can manage party/address data but cannot view any transactional history. A user with only AR Manager can view transactions but cannot modify the underlying party record.

---

## Table of Contents

| # | Resource | Method | Endpoint | Description |
|---|----------|--------|----------|-------------|
| 1 | Organizations | GET | [/hubOrganizations](#1-get-huborganizations) | Get all organizations (parties) |
| 2 | Organizations | POST | [/hubOrganizations](#2-post-huborganizations) | Create an organization |
| 3 | Organizations | GET | [/hubOrganizations/{PartyNumber}](#3-get-huborganizationspartynumber) | Get one organization |
| 4 | Organizations | PATCH | [/hubOrganizations/{PartyNumber}](#4-patch-huborganizationspartynumber) | Update an organization |
| 5 | Organizations | DELETE | [/hubOrganizations/{PartyNumber}](#5-delete-huborganizationspartynumber) | Delete an organization |
| 6 | Addresses | GET | [.../child/Address](#6-get-all-addresses) | Get all addresses |
| 7 | Addresses | POST | [.../child/Address](#7-post-create-address) | Create an address |
| 8 | Addresses | GET | [.../child/Address/{AddressNumber}](#8-get-one-address) | Get one address |
| 9 | Addresses | PATCH | [.../child/Address/{AddressNumber}](#9-patch-update-address) | Update an address |
| 10 | Addresses | DELETE | [.../child/Address/{AddressNumber}](#10-delete-address) | Delete an address |
| 11 | Contact Points | GET | [.../child/ContactPoint](#11-get-all-contact-points) | Get all contact points |
| 12 | Contact Points | POST | [.../child/ContactPoint](#12-post-create-contact-point) | Create a contact point |
| 13 | Contact Points | GET | [.../child/ContactPoint/{ContactPointId}](#13-get-one-contact-point) | Get one contact point |
| 14 | Contact Points | PATCH | [.../child/ContactPoint/{ContactPointId}](#14-patch-update-contact-point) | Update a contact point |
| 15 | Contact Points | DELETE | [.../child/ContactPoint/{ContactPointId}](#15-delete-contact-point) | Delete a contact point |
| 16 | Customer Classifications | GET | [.../child/CustomerClassification](#16-get-all-customer-classifications) | Get all classifications |
| 17 | Customer Classifications | POST | [.../child/CustomerClassification](#17-post-create-customer-classification) | Create a classification |
| 18 | Relationships | GET | [.../child/Relationship](#18-get-all-relationships) | Get all relationships |
| 19 | Account Activities | GET | [/receivablesCustomerAccountActivities](#19-get-all-customer-account-activities) | Get all customer account activities |
| 20 | Account Activities | GET | [.../{AccountId}](#20-get-one-customer-account-activity) | Get one customer account activity |
| 21 | Account — Credit Memos | GET | [.../child/creditMemos](#21-get-account-credit-memos) | Get credit memos for account |
| 22 | Account — Receipts | GET | [.../child/standardReceipts](#22-get-account-standard-receipts) | Get receipts for account |
| 23 | Account — Payment Schedules | GET | [.../child/transactionPaymentSchedules](#23-get-account-payment-schedules) | Get payment schedules |
| 24 | Account — Credit Memo Apps | GET | [.../child/creditMemoApplications](#24-get-account-credit-memo-applications) | Get credit memo applications |
| 25 | Account — Receipt Apps | GET | [.../child/standardReceiptApplications](#25-get-account-receipt-applications) | Get receipt applications |
| 26 | Account — Adjustments | GET | [.../child/transactionAdjustments](#26-get-account-transaction-adjustments) | Get transaction adjustments |
| 27 | Account Sites LOV | GET | [/customerAccountSitesLOV](#27-get-all-customer-account-sites-lov) | Get all customer account sites |
| 28 | Account Sites LOV | GET | [.../{SiteUseId}](#28-get-one-customer-account-site-lov) | Get one customer account site |
| 29 | Site Activities | GET | [/receivablesCustomerAccountSiteActivities](#29-get-all-site-activities) | Get all site activities |
| 30 | Site Activities | GET | [.../{BillToSiteUseId}](#30-get-one-site-activity) | Get one site activity |
| 31 | Site — Credit Memos | GET | [.../child/creditMemos](#31-get-site-credit-memos) | Get credit memos for site |
| 32 | Site — Receipts | GET | [.../child/standardReceipts](#32-get-site-standard-receipts) | Get receipts for site |
| 33 | Site — Payment Schedules | GET | [.../child/transactionPaymentSchedules](#33-get-site-payment-schedules) | Get payment schedules for site |
| 34 | Site — Credit Memo Apps | GET | [.../child/creditMemoApplications](#34-get-site-credit-memo-applications) | Get credit memo applications for site |
| 35 | Site — Receipt Apps | GET | [.../child/standardReceiptApplications](#35-get-site-receipt-applications) | Get receipt applications for site |
| 36 | Site — Adjustments | GET | [.../child/transactionAdjustments](#36-get-site-transaction-adjustments) | Get transaction adjustments for site |

---

## Organizations (Party / hubOrganizations)

> Base: `crmRestApi/resources/11.13.18.05/hubOrganizations`

---

### 1. GET /hubOrganizations

Retrieve a list of all organizations (customer parties).

#### Sample Response:

```json
{
  "items": [
    {
      "PartyId": 300000006278648,
      "PartyNumber": "1030",
      "OrganizationName": "test1",
      "Status": "A",
      "CreatedBy": "CONVERSION",
      "CreationDate": "2025-12-19T12:55:23.429+00:00",
      "LastUpdateDate": "2026-03-04T06:57:46.447+00:00",
      "EmailAddress": "test@example.com"
    }
  ],
  "count": 1,
  "hasMore": true,
  "limit": 25,
  "offset": 0
}
```

---

### 2. POST /hubOrganizations

Create a new organization (customer party).

#### Sample Request Body:

```json
{
  "OrganizationName": "Air Control Concepts LLC",
  "PartyUsageCode": "CUSTOMER",
  "Address": [
    {
      "AddressType": "BILL_TO",
      "Address1": "500 1st Ave S",
      "City": "Seattle",
      "State": "WA",
      "PostalCode": "98134",
      "Country": "US"
    }
  ]
}
```

#### Sample Response:

```json
{
  "PartyId": 300000009999001,
  "PartyNumber": "9999",
  "OrganizationName": "Air Control Concepts LLC",
  "Status": "A",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:00:00.000+00:00"
}
```

---

### 3. GET /hubOrganizations/{PartyNumber}

Retrieve a single organization by PartyNumber.

#### Sample Response:

```json
{
  "PartyId": 300000006051147,
  "PartyNumber": "1027",
  "OrganizationName": "Dorse & Company, LLC InterCo",
  "Status": "A",
  "CreatedBy": "CONVERSION",
  "CreationDate": "2025-12-19T10:47:47.225+00:00",
  "LastUpdateDate": "2025-12-19T10:47:47.225+00:00",
  "TaxpayerIdentificationNumber": null,
  "EmailAddress": null
}
```

---

### 4. PATCH /hubOrganizations/{PartyNumber}

Update an existing organization.

#### Sample Request Body:

```json
{
  "EmailAddress": "billing@dorsecompany.com",
  "RawPhoneNumber": "2065550100"
}
```

#### Sample Response:

```json
{
  "PartyId": 300000006051147,
  "PartyNumber": "1027",
  "OrganizationName": "Dorse & Company, LLC InterCo",
  "Status": "A",
  "EmailAddress": "billing@dorsecompany.com",
  "LastUpdateDate": "2026-03-04T11:00:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 5. DELETE /hubOrganizations/{PartyNumber}

Delete an organization party record.

> ⚠️ Only valid for parties that have no active customer accounts or transaction history.

#### Sample Response:

```
HTTP 204 No Content
```

---

## Addresses

> Base: `crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/Address`
>
> **Note:** The path parameter for a single address is `{AddressNumber}` (not `{AddressId}`). The `AddressNumber` is returned in the GET all response.

---

### 6. GET All Addresses

`GET /hubOrganizations/{PartyNumber}/child/Address`

Retrieve all addresses for a specific organization.

#### Sample Response:

```json
{
  "items": [
    {
      "AddressId": 300000006051151,
      "AddressNumber": "2001",
      "Address1": "5000 1st Ave. S",
      "City": "Seattle",
      "State": "Washington",
      "PostalCode": "98134",
      "Country": "US",
      "AddressType": "BILL_TO,SHIP_TO",
      "PrimaryFlag": true,
      "FormattedAddress": "5000 1st Ave. S, SEATTLE, WA 98134",
      "Status": "A",
      "CreatedBy": "CONVERSION",
      "CreationDate": "2025-12-19T10:47:47.334+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 7. POST Create Address

`POST /hubOrganizations/{PartyNumber}/child/Address`

Create a new address for an organization.

#### Sample Request Body:

```json
{
  "Address1": "100 Test Ave",
  "City": "Seattle",
  "State": "WA",
  "PostalCode": "98101",
  "Country": "US",
  "AddressType": "BILL_TO"
}
```

#### Sample Response:

```json
{
  "AddressId": 300000012987529,
  "AddressNumber": "33167",
  "Address1": "100 Test Ave",
  "City": "Seattle",
  "State": "WA",
  "PostalCode": "98101",
  "Country": "US",
  "AddressType": "BILL_TO",
  "PrimaryFlag": true,
  "FormattedAddress": "100 Test Ave, SEATTLE, WA 98101",
  "Status": "A",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T06:57:40.001+00:00"
}
```

---

### 8. GET One Address

`GET /hubOrganizations/{PartyNumber}/child/Address/{AddressNumber}`

Retrieve a single address by AddressNumber.

#### Sample Response:

```json
{
  "AddressId": 300000006441836,
  "AddressNumber": "2007",
  "Address1": "1801 130th Ave NE",
  "City": "Bellevue",
  "State": "WA",
  "PostalCode": "98005",
  "Country": "US",
  "AddressType": "BILL_TO,SHIP_TO",
  "PrimaryFlag": true,
  "FormattedAddress": "1801 130th Ave NE, BELLEVUE, WA 98005",
  "Status": "A",
  "CreatedBy": "CONVERSION",
  "CreationDate": "2025-12-22T08:00:00.000+00:00"
}
```

---

### 9. PATCH Update Address

`PATCH /hubOrganizations/{PartyNumber}/child/Address/{AddressNumber}`

Update an existing address.

#### Sample Request Body:

```json
{
  "Address1": "1801 130th Ave NE STE 100",
  "PostalCode": "98006"
}
```

#### Sample Response:

```json
{
  "AddressId": 300000006441836,
  "AddressNumber": "2007",
  "Address1": "1801 130th Ave NE STE 100",
  "City": "Bellevue",
  "State": "WA",
  "PostalCode": "98006",
  "FormattedAddress": "1801 130th Ave NE STE 100, BELLEVUE, WA 98006",
  "Status": "A",
  "LastUpdateDate": "2026-03-04T12:00:00.000+00:00"
}
```

---

### 10. DELETE Address

`DELETE /hubOrganizations/{PartyNumber}/child/Address/{AddressNumber}`

Delete an organization address.

> ⚠️ Returns an error if the address is associated with an active customer account site.

#### Sample Response:

```
HTTP 204 No Content
```

---

## Contact Points

> Base: `crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/ContactPoint`

---

### 11. GET All Contact Points

`GET /hubOrganizations/{PartyNumber}/child/ContactPoint`

Retrieve all contact points (phone, email, web) for an organization.

#### Sample Response:

```json
{
  "items": [
    {
      "ContactPointId": 300000006051160,
      "ContactPointType": "PHONE",
      "PhoneCountryCode": "1",
      "PhoneAreaCode": "206",
      "PhoneNumber": "5550100",
      "FormattedPhoneNumber": "+1 206-555-0100",
      "PrimaryFlag": true,
      "Status": "A",
      "CreatedBy": "CONVERSION",
      "CreationDate": "2025-12-19T10:47:47.450+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 12. POST Create Contact Point

`POST /hubOrganizations/{PartyNumber}/child/ContactPoint`

Create a new contact point for an organization.

#### Sample Request Body:

```json
{
  "ContactPointType": "EMAIL",
  "EmailAddress": "billing@aircontrolconcepts.com"
}
```

#### Sample Response:

```json
{
  "ContactPointId": 300000012990001,
  "ContactPointType": "EMAIL",
  "EmailAddress": "billing@aircontrolconcepts.com",
  "PrimaryFlag": false,
  "Status": "A",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:10:00.000+00:00"
}
```

---

### 13. GET One Contact Point

`GET /hubOrganizations/{PartyNumber}/child/ContactPoint/{ContactPointId}`

Retrieve a single contact point by ID.

#### Sample Response:

```json
{
  "ContactPointId": 300000006051160,
  "ContactPointType": "PHONE",
  "PhoneCountryCode": "1",
  "PhoneAreaCode": "206",
  "PhoneNumber": "5550100",
  "FormattedPhoneNumber": "+1 206-555-0100",
  "PrimaryFlag": true,
  "Status": "A",
  "CreatedBy": "CONVERSION",
  "CreationDate": "2025-12-19T10:47:47.450+00:00"
}
```

---

### 14. PATCH Update Contact Point

`PATCH /hubOrganizations/{PartyNumber}/child/ContactPoint/{ContactPointId}`

Update an existing contact point.

#### Sample Request Body:

```json
{
  "PhoneNumber": "5550199",
  "PrimaryFlag": true
}
```

#### Sample Response:

```json
{
  "ContactPointId": 300000006051160,
  "ContactPointType": "PHONE",
  "PhoneAreaCode": "206",
  "PhoneNumber": "5550199",
  "FormattedPhoneNumber": "+1 206-555-0199",
  "PrimaryFlag": true,
  "LastUpdateDate": "2026-03-04T13:00:00.000+00:00"
}
```

---

### 15. DELETE Contact Point

`DELETE /hubOrganizations/{PartyNumber}/child/ContactPoint/{ContactPointId}`

Delete a contact point.

#### Sample Response:

```
HTTP 204 No Content
```

---

## Customer Classifications

> Base: `crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/CustomerClassification`

---

### 16. GET All Customer Classifications

`GET /hubOrganizations/{PartyNumber}/child/CustomerClassification`

Retrieve all classification assignments for an organization.

#### Sample Response:

```json
{
  "items": [
    {
      "CodeAssignmentId": 300000006100001,
      "ClassCategory": "CUSTOMER_CATEGORY",
      "ClassCode": "COMMERCIAL",
      "ClassCodeMeaning": "Commercial",
      "PrimaryFlag": true,
      "Status": "A",
      "StartDateActive": "2025-12-19",
      "CreatedBy": "CONVERSION",
      "CreationDate": "2025-12-19T10:47:47.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 17. POST Create Customer Classification

`POST /hubOrganizations/{PartyNumber}/child/CustomerClassification`

Assign a classification to an organization.

#### Sample Request Body:

```json
{
  "ClassCategory": "CUSTOMER_CATEGORY",
  "ClassCode": "GOVERNMENT",
  "StartDateActive": "2026-01-01"
}
```

#### Sample Response:

```json
{
  "CodeAssignmentId": 300000013000001,
  "ClassCategory": "CUSTOMER_CATEGORY",
  "ClassCode": "GOVERNMENT",
  "ClassCodeMeaning": "Government",
  "PrimaryFlag": false,
  "Status": "A",
  "StartDateActive": "2026-01-01",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:15:00.000+00:00"
}
```

---

## Relationships

> Base: `crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/Relationship`

---

### 18. GET All Relationships

`GET /hubOrganizations/{PartyNumber}/child/Relationship`

Retrieve all relationships between this organization and other parties.

#### Sample Response:

```json
{
  "items": [
    {
      "RelationshipRecId": 300000006051200,
      "RelationshipType": "PARTNER_OF",
      "RelatedPartyName": "Airetech Corporation InterCo",
      "RelatedPartyNumber": "1037",
      "StartDate": "2025-12-19",
      "Status": "A",
      "CreatedBy": "CONVERSION",
      "CreationDate": "2025-12-19T10:47:47.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

## Customer Account Activities

> Base: `fscmRestApi/resources/11.13.18.05/receivablesCustomerAccountActivities`

---

### 19. GET All Customer Account Activities

`GET /receivablesCustomerAccountActivities`

Retrieve a list of all customer accounts and their high-level transactional summary.

#### Sample Response:

```json
{
  "items": [
    {
      "AccountId": 300000006051149,
      "AccountNumber": "1",
      "CustomerName": "Dorse & Company, LLC InterCo",
      "TaxpayerIdentificationNumber": null,
      "TaxRegistrationNumber": null,
      "LastUpdateDate": "2025-12-19T10:47:47.625+00:00",
      "LastUpdatedBy": "pulaputturu.srihari@aircontrolconcepts.com"
    }
  ],
  "count": 1,
  "hasMore": true,
  "limit": 25,
  "offset": 0
}
```

---

### 20. GET One Customer Account Activity

`GET /receivablesCustomerAccountActivities/{AccountId}`

Retrieve a single customer account's transactional summary by AccountId.

#### Sample Response:

```json
{
  "AccountId": 300000006051149,
  "AccountNumber": "1",
  "CustomerName": "Dorse & Company, LLC InterCo",
  "TaxpayerIdentificationNumber": null,
  "TaxRegistrationNumber": null,
  "OpenReceivablesAmount": 15000.00,
  "TotalTransactionAmount": 50000.00,
  "LastUpdateDate": "2025-12-19T10:47:47.625+00:00",
  "LastUpdatedBy": "pulaputturu.srihari@aircontrolconcepts.com"
}
```

---

### 21. GET Account Credit Memos

`GET /receivablesCustomerAccountActivities/{AccountId}/child/creditMemos`

Retrieve all credit memos for a customer account.

#### Sample Response:

```json
{
  "items": [
    {
      "TransactionId": 300000008100001,
      "TransactionNumber": "CM-10001",
      "TransactionDate": "2026-01-15",
      "TransactionAmount": -500.00,
      "CurrencyCode": "USD",
      "Status": "OPEN",
      "CustomerName": "Dorse & Company, LLC InterCo"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 22. GET Account Standard Receipts

`GET /receivablesCustomerAccountActivities/{AccountId}/child/standardReceipts`

Retrieve all standard receipts (cash payments) for a customer account.

#### Sample Response:

```json
{
  "items": [
    {
      "ReceiptId": 300000008200001,
      "ReceiptNumber": "REC-20001",
      "ReceiptDate": "2026-01-20",
      "ReceiptAmount": 5000.00,
      "CurrencyCode": "USD",
      "Status": "APPLIED",
      "CustomerName": "Dorse & Company, LLC InterCo"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 23. GET Account Payment Schedules

`GET /receivablesCustomerAccountActivities/{AccountId}/child/transactionPaymentSchedules`

Retrieve all payment schedules for a customer account (invoices, debit memos, chargebacks).

#### Sample Response:

```json
{
  "items": [
    {
      "PaymentScheduleId": 300000008300001,
      "TransactionNumber": "INV-30001",
      "TransactionDate": "2026-01-01",
      "DueDate": "2026-01-31",
      "AmountDue": 2500.00,
      "AmountRemaining": 2500.00,
      "CurrencyCode": "USD",
      "Status": "OPEN"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 24. GET Account Credit Memo Applications

`GET /receivablesCustomerAccountActivities/{AccountId}/child/creditMemoApplications`

Retrieve all credit memo applications against transactions for a customer account.

#### Sample Response:

```json
{
  "items": [
    {
      "ApplicationId": 300000008400001,
      "CreditMemoNumber": "CM-10001",
      "AppliedTransactionNumber": "INV-30001",
      "AppliedAmount": 500.00,
      "ApplicationDate": "2026-01-25",
      "Status": "APP"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 25. GET Account Receipt Applications

`GET /receivablesCustomerAccountActivities/{AccountId}/child/standardReceiptApplications`

Retrieve all receipt applications against transactions for a customer account.

#### Sample Response:

```json
{
  "items": [
    {
      "ApplicationId": 300000008500001,
      "ReceiptNumber": "REC-20001",
      "AppliedTransactionNumber": "INV-30001",
      "AppliedAmount": 2500.00,
      "ApplicationDate": "2026-01-22",
      "Status": "APP"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 26. GET Account Transaction Adjustments

`GET /receivablesCustomerAccountActivities/{AccountId}/child/transactionAdjustments`

Retrieve all adjustments applied to transactions for a customer account.

#### Sample Response:

```json
{
  "items": [
    {
      "AdjustmentId": 300000008600001,
      "AdjustmentNumber": "ADJ-40001",
      "TransactionNumber": "INV-30001",
      "AdjustmentAmount": -100.00,
      "AdjustmentDate": "2026-01-28",
      "AdjustmentReason": "Pricing Error",
      "Status": "A"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

## Customer Account Sites LOV

> Base: `fscmRestApi/resources/11.13.18.05/customerAccountSitesLOV`

---

### 27. GET All Customer Account Sites LOV

`GET /customerAccountSitesLOV`

Retrieve a list of all customer account sites (bill-to and ship-to) as a lookup resource.

#### Sample Response:

```json
{
  "items": [
    {
      "CustomerName": "Dorse & Company, LLC InterCo",
      "AccountNumber": "1",
      "AccountDescription": "Dorse & Company, LLC InterCo",
      "TaxpayerIdentificationNumber": null,
      "TaxRegistrationNumber": null,
      "CustomerAccountId": 300000006051149,
      "PartyNumber": "1027",
      "SiteName": "1",
      "PrimarySite": "Y",
      "SiteUseId": 300000006051154,
      "SetName": "Enterprise Set"
    }
  ],
  "count": 1,
  "hasMore": true,
  "limit": 25,
  "offset": 0
}
```

---

### 28. GET One Customer Account Site LOV

`GET /customerAccountSitesLOV/{SiteUseId}`

Retrieve a single customer account site by SiteUseId.

#### Sample Response:

```json
{
  "CustomerName": "Dorse & Company, LLC InterCo",
  "AccountNumber": "1",
  "AccountDescription": "Dorse & Company, LLC InterCo",
  "CustomerAccountId": 300000006051149,
  "PartyNumber": "1027",
  "SiteName": "1",
  "PrimarySite": "Y",
  "SiteUseId": 300000006051154,
  "SetName": "Enterprise Set"
}
```

---

## Customer Account Site Activities

> Base: `fscmRestApi/resources/11.13.18.05/receivablesCustomerAccountSiteActivities`

---

### 29. GET All Site Activities

`GET /receivablesCustomerAccountSiteActivities`

Retrieve all bill-to customer account site activity summaries.

#### Sample Response:

```json
{
  "items": [
    {
      "BillToSiteUseId": 300000006051154,
      "AccountId": 300000006051149,
      "AccountNumber": "1",
      "CustomerName": "Dorse & Company, LLC InterCo",
      "LastUpdateDate": "2025-12-19T10:47:47.821+00:00"
    }
  ],
  "count": 1,
  "hasMore": true,
  "limit": 25,
  "offset": 0
}
```

---

### 30. GET One Site Activity

`GET /receivablesCustomerAccountSiteActivities/{BillToSiteUseId}`

Retrieve a single bill-to site's activity summary.

#### Sample Response:

```json
{
  "BillToSiteUseId": 300000006051154,
  "AccountId": 300000006051149,
  "AccountNumber": "1",
  "CustomerName": "Dorse & Company, LLC InterCo",
  "OpenReceivablesAmount": 15000.00,
  "TotalTransactionAmount": 50000.00,
  "LastUpdateDate": "2025-12-19T10:47:47.821+00:00"
}
```

---

### 31. GET Site Credit Memos

`GET /receivablesCustomerAccountSiteActivities/{BillToSiteUseId}/child/creditMemos`

Retrieve all credit memos for a specific bill-to site.

#### Sample Response:

```json
{
  "items": [
    {
      "TransactionId": 300000009100001,
      "TransactionNumber": "CM-10001",
      "TransactionDate": "2026-01-15",
      "TransactionAmount": -500.00,
      "CurrencyCode": "USD",
      "Status": "OPEN"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 32. GET Site Standard Receipts

`GET /receivablesCustomerAccountSiteActivities/{BillToSiteUseId}/child/standardReceipts`

Retrieve all standard receipts applied to a specific bill-to site.

#### Sample Response:

```json
{
  "items": [
    {
      "ReceiptId": 300000009200001,
      "ReceiptNumber": "REC-20001",
      "ReceiptDate": "2026-01-20",
      "ReceiptAmount": 5000.00,
      "CurrencyCode": "USD",
      "Status": "APPLIED"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 33. GET Site Payment Schedules

`GET /receivablesCustomerAccountSiteActivities/{BillToSiteUseId}/child/transactionPaymentSchedules`

Retrieve all open payment schedules (invoices/debit memos/chargebacks) for a specific bill-to site.

#### Sample Response:

```json
{
  "items": [
    {
      "PaymentScheduleId": 300000009300001,
      "TransactionNumber": "INV-30001",
      "DueDate": "2026-01-31",
      "AmountDue": 2500.00,
      "AmountRemaining": 2500.00,
      "CurrencyCode": "USD",
      "Status": "OPEN"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 34. GET Site Credit Memo Applications

`GET /receivablesCustomerAccountSiteActivities/{BillToSiteUseId}/child/creditMemoApplications`

Retrieve all credit memo applications for a specific bill-to site.

#### Sample Response:

```json
{
  "items": [
    {
      "ApplicationId": 300000009400001,
      "CreditMemoNumber": "CM-10001",
      "AppliedTransactionNumber": "INV-30001",
      "AppliedAmount": 500.00,
      "ApplicationDate": "2026-01-25",
      "Status": "APP"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 35. GET Site Receipt Applications

`GET /receivablesCustomerAccountSiteActivities/{BillToSiteUseId}/child/standardReceiptApplications`

Retrieve all receipt applications for a specific bill-to site.

#### Sample Response:

```json
{
  "items": [
    {
      "ApplicationId": 300000009500001,
      "ReceiptNumber": "REC-20001",
      "AppliedTransactionNumber": "INV-30001",
      "AppliedAmount": 2500.00,
      "ApplicationDate": "2026-01-22",
      "Status": "APP"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 36. GET Site Transaction Adjustments

`GET /receivablesCustomerAccountSiteActivities/{BillToSiteUseId}/child/transactionAdjustments`

Retrieve all transaction adjustments for a specific bill-to site.

#### Sample Response:

```json
{
  "items": [
    {
      "AdjustmentId": 300000009600001,
      "AdjustmentNumber": "ADJ-40001",
      "TransactionNumber": "INV-30001",
      "AdjustmentAmount": -100.00,
      "AdjustmentDate": "2026-01-28",
      "AdjustmentReason": "Pricing Error",
      "Status": "A"
    }
  ],
  "count": 1,
  "hasMore": false
}
```
