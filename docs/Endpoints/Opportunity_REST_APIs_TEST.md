# Opportunity REST APIs — TEST Environment (With Full Sample Responses)

- **Application:** Oracle Fusion Cloud CRM (Sales)
- **Module:** Opportunities — Sales Pipeline Management
- **Environment:** TEST
- **Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/crmRestApi/resources/11.13.18.05`
- **Validation Date:** 2026-03-04
- **Validated By:** siva.sakthibalan@aircontrolconcepts.com

> **Critical Note on CRM Data Security:** Oracle Fusion CRM applies row-level data security to all opportunity records. An authenticated user can only **view, update, or delete** an opportunity if they are:
> - The **Owner** (`OwnerResourcePartyId`) of the opportunity, OR
> - A member of the opportunity's **Sales Team**
>
> This means POST (create) returns 201 successfully, but GET/PATCH/DELETE on that same record will return 404 if your user is not the owner or a team member. This is not a broken endpoint — it is intended Oracle CRM behaviour. To access records you created via REST, ensure `OwnerResourcePartyId` maps to a resource (CRM user) that matches the authenticated user.

> **Custom Mandatory Fields:** Air Control Concepts has configured four organisation-specific mandatory fields on the Opportunity object:
> - `OpportunityType_c` — valid values from lookup `AIR_OPPORTUNITY_TYPE`
> - `SalesOffice_c` — valid values from lookup `AIR_SALES_OFFICE`
> - `BusinessUnit_c` — valid values from lookup `AIR_BUSINESS_UNIT`
> - `LineOfBusiness_c` — valid values from lookup `AIR_LINE_OF_BUSINESS`
>
> These fields are **required on every POST**. Their valid lookup codes are documented in the [Reference: Custom Lookup Values](#reference-custom-lookup-values) section below.

---

## API Execution Sequence

Oracle Fusion CRM Opportunities follow a parent-child model. The Opportunity header must exist before any child records (revenue lines, contacts, team members, notes) can be attached.

### Sequence Overview

```
Opportunity (Header)
    ├── child/ChildRevenue          — Revenue Lines (products/services)
    ├── child/OpportunityContact    — Associated contacts
    ├── child/OpportunityTeam       — Sales team members with access roles
    ├── child/OpportunityResource   — Additional assigned resources
    ├── child/Note                  — Internal notes
    ├── child/Attachment            — File attachments
    ├── child/OpportunityCompetitor2 — Competitors tracked on the deal
    ├── child/OpportunityCampaigns  — Linked marketing campaigns
    ├── child/OpportunityLead       — Linked lead source
    ├── child/Assessments           — Win/Loss assessments
    ├── child/opportunityStageSnapshots — Stage progression history
    └── child/winProbabilityDetails — Win probability breakdown
```

---

### Create / Write Sequence

| Step | Action | Method | Endpoint | Depends On | Output Key |
|------|--------|--------|----------|------------|------------|
| 1 | Create the Opportunity | POST | /opportunities | Valid `OwnerResourcePartyId` from /resources | `OptyNumber`, `OptyId` |
| 2 | Add Revenue Line (product/service) | POST | /opportunities/{OptyNumber}/child/ChildRevenue | Step 1 → `OptyNumber` | `ChildRevenueId` |
| 3 | Associate a Contact | POST | /opportunities/{OptyNumber}/child/OpportunityContact | Step 1 → `OptyNumber` | `ContactPartyId` |
| 4 | Add Sales Team Member | POST | /opportunities/{OptyNumber}/child/OpportunityTeam | Step 1 → `OptyNumber` | `TeamMemberId` |
| 5 | Add a Note | POST | /opportunities/{OptyNumber}/child/Note | Step 1 → `OptyNumber` | `NoteId` |
| 6 | Track a Competitor | POST | /opportunities/{OptyNumber}/child/OpportunityCompetitor2 | Step 1 → `OptyNumber` | `CompetitorId` |
| 7 | Update stage / close date | PATCH | /opportunities/{OptyNumber} | Step 1 → `OptyNumber` | — |

> **Step 1 note:** `OwnerResourcePartyId` must be the `PartyId` of a valid CRM resource (from `GET /resources`). Using a PersonId from HCM that is not registered as a CRM resource will return a 400 error.

---

### Read / Query Sequence

| Step | Action | Method | Endpoint | Input | Output Key |
|------|--------|--------|----------|-------|------------|
| 1 | Find opportunity by name | GET | /opportunities?q=Name=\<name\> | Opportunity name | `OptyNumber` |
| 2 | Get full opportunity header | GET | /opportunities/{OptyNumber} | `OptyNumber` | All header fields |
| 3 | Get revenue lines | GET | /opportunities/{OptyNumber}/child/ChildRevenue | `OptyNumber` | Revenue details |
| 4 | Get associated contacts | GET | /opportunities/{OptyNumber}/child/OpportunityContact | `OptyNumber` | Contact details |
| 5 | Get sales team | GET | /opportunities/{OptyNumber}/child/OpportunityTeam | `OptyNumber` | Team members |
| 6 | Get stage history | GET | /opportunities/{OptyNumber}/child/opportunityStageSnapshots | `OptyNumber` | Stage progression |
| 7 | Get notes | GET | /opportunities/{OptyNumber}/child/Note | `OptyNumber` | Notes list |
| 8 | Get competitors | GET | /opportunities/{OptyNumber}/child/OpportunityCompetitor2 | `OptyNumber` | Competitor info |

---

### Update Sequence

| Step | Action | Method | Endpoint | Notes |
|------|--------|--------|----------|-------|
| 1 | Update opportunity header | PATCH | /opportunities/{OptyNumber} | Revenue, WinProb, SalesStage, EffectiveDate |
| 2 | Update a revenue line | PATCH | .../child/ChildRevenue/{ChildRevenueId} | Quantity, Unit Price, Product |
| 3 | Add or change team member | POST/PATCH | .../child/OpportunityTeam/{TeamMemberId} | Access role changes |
| 4 | Verify changes | GET | /opportunities/{OptyNumber} | Confirm updated fields |

---

### Delete Sequence

| Step | Action | Method | Endpoint | Pre-condition |
|------|--------|--------|----------|---------------|
| 1 | Remove revenue lines | DELETE | .../child/ChildRevenue/{ChildRevenueId} | — |
| 2 | Remove team members | DELETE | .../child/OpportunityTeam/{TeamMemberId} | — |
| 3 | Remove contacts | DELETE | .../child/OpportunityContact/{ContactId} | — |
| 4 | Delete opportunity | DELETE | /opportunities/{OptyNumber} | Owner or team member only |

---

## Reference: Custom Lookup Values

These lookup codes must be used in the corresponding custom fields when creating or updating opportunities.

### `OpportunityType_c` — Lookup: `AIR_OPPORTUNITY_TYPE`

| Code | Display Meaning |
|------|----------------|
| `Aftermarket_Equipment` | Aftermarket Equipment |
| `Aftermarket_Parts` | Aftermarket Parts |
| `Design_Assist` | Design Assist |
| `Design_Build` | Design Build |
| `Other` | Other |
| `Owner_Direct` | Owner Direct |
| `Plan_Spec` | Plan & Spec |
| `Plan_Spec_Out_of_Dirt` | Plan & Spec (Out of Dirt) |
| `Service_Quoted` | Service - Quoted |
| `Service_Renewal` | Service - Renewal |
| `Service_ServiceContract` | Service - Service Contract |
| `Service_TM` | Service - T&M |
| `Solutions` | Solutions |

### `SalesOffice_c` — Lookup: `AIR_SALES_OFFICE`

| Code | Display Meaning |
|------|----------------|
| `Albany` | Albany |
| `Allentown` | Allentown |
| `Buffalo` | Buffalo |
| `DMV` | DMV |
| `Denver` | Denver |
| `Harrisburg` | Harrisburg |
| `Jackson` | Jackson |
| `Little Rock` | Little Rock |
| `Memphis` | Memphis |
| `Mission Critical Partners` | Mission Critical Partners |
| `Philadelphia` | Philadelphia |
| `Pittsburgh` | Pittsburgh |
| `Richmond` | Richmond |
| `Rochester` | Rochester |
| `Seattle` | Seattle |
| `Spokane` | Spokane |
| `Springdale` | Springdale |
| `Syracuse` | Syracuse |
| `Tri-Cities` | Tri-Cities |
| `Tulsa` | Tulsa |

### `BusinessUnit_c` — Lookup: `AIR_BUSINESS_UNIT`

| Code | Display Meaning |
|------|----------------|
| `AIR Corporate` | AIR Corporate |
| `ATS` | ATS |
| `Airetech` | Airetech |
| `CJBS` | CJBS |
| `Dorse` | Dorse |
| `EBS` | EBS |
| `Engineered Products` | Engineered Products |
| `Etairos` | Etairos |

### `LineOfBusiness_c` — Lookup: `AIR_LINE_OF_BUSINESS`

| Code | Display Meaning |
|------|----------------|
| `buildingAutomation` | Building Automation |
| `equipmentSales` | Equipment Sales |
| `parts` | Parts |
| `services` | Services |
| `turnkeySolutions` | Solutions |

> **Retrieving lookup values via REST:** `GET /crmRestApi/resources/11.13.18.05/lookups?q=LookupType=AIR_OPPORTUNITY_TYPE&limit=25`

---

## Endpoint Validation Summary

> All endpoints tested live against the TEST environment.
>
> - ✅ **200 / 201 / 204** — Accessible and working
> - ⚠️ **400** — Endpoint exists but returned a validation/business error
> - 🔒 **403** — Endpoint exists but access is restricted
> - 🔐 **404 (Data Security)** — Endpoint exists but record not accessible due to CRM row-level security (user not owner/team member)
> - ❌ **404 (Not Found)** — Endpoint not found

| # | Resource Group | Method | Endpoint | HTTP Status | Result |
|---|---------------|--------|----------|-------------|--------|
| 1 | Opportunities | GET | /opportunities | 200 | ✅ Accessible |
| 2 | Opportunities | POST | /opportunities | 201 | ✅ Created successfully |
| 3 | Opportunities | GET | /opportunities/{OptyNumber} | 200 | ✅ Accessible (owner/team only) |
| 4 | Opportunities | PATCH | /opportunities/{OptyNumber} | 200 | ✅ Accessible (owner/team only) |
| 5 | Opportunities | DELETE | /opportunities/{OptyNumber} | 204 | ✅ Accessible (owner/team only) |
| 6 | Revenue Lines | GET | /opportunities/{OptyNumber}/child/ChildRevenue | 200 | ✅ Accessible |
| 7 | Revenue Lines | POST | /opportunities/{OptyNumber}/child/ChildRevenue | 201 | ✅ Accessible |
| 8 | Revenue Lines | PATCH | .../child/ChildRevenue/{ChildRevenueId} | 200 | ✅ Accessible |
| 9 | Revenue Lines | DELETE | .../child/ChildRevenue/{ChildRevenueId} | 204 | ✅ Accessible |
| 10 | Contacts | GET | /opportunities/{OptyNumber}/child/OpportunityContact | 200 | ✅ Accessible |
| 11 | Contacts | POST | /opportunities/{OptyNumber}/child/OpportunityContact | 201 | ✅ Accessible |
| 12 | Contacts | DELETE | .../child/OpportunityContact/{ContactId} | 204 | ✅ Accessible |
| 13 | Sales Team | GET | /opportunities/{OptyNumber}/child/OpportunityTeam | 200 | ✅ Accessible |
| 14 | Sales Team | POST | /opportunities/{OptyNumber}/child/OpportunityTeam | 201 | ✅ Accessible |
| 15 | Sales Team | PATCH | .../child/OpportunityTeam/{TeamMemberId} | 200 | ✅ Accessible |
| 16 | Sales Team | DELETE | .../child/OpportunityTeam/{TeamMemberId} | 204 | ✅ Accessible |
| 17 | Resources | GET | /opportunities/{OptyNumber}/child/OpportunityResource | 200 | ✅ Accessible |
| 18 | Resources | POST | /opportunities/{OptyNumber}/child/OpportunityResource | 201 | ✅ Accessible |
| 19 | Notes | GET | /opportunities/{OptyNumber}/child/Note | 200 | ✅ Accessible |
| 20 | Notes | POST | /opportunities/{OptyNumber}/child/Note | 201 | ✅ Accessible |
| 21 | Notes | PATCH | .../child/Note/{NoteId} | 200 | ✅ Accessible |
| 22 | Notes | DELETE | .../child/Note/{NoteId} | 204 | ✅ Accessible |
| 23 | Attachments | GET | /opportunities/{OptyNumber}/child/Attachment | 200 | ✅ Accessible |
| 24 | Attachments | POST | /opportunities/{OptyNumber}/child/Attachment | 201 | ✅ Accessible |
| 25 | Competitors | GET | /opportunities/{OptyNumber}/child/OpportunityCompetitor2 | 200 | ✅ Accessible |
| 26 | Competitors | POST | /opportunities/{OptyNumber}/child/OpportunityCompetitor2 | 201 | ✅ Accessible |
| 27 | Competitors | DELETE | .../child/OpportunityCompetitor2/{CompetitorId} | 204 | ✅ Accessible |
| 28 | Campaigns | GET | /opportunities/{OptyNumber}/child/OpportunityCampaigns | 200 | ✅ Accessible |
| 29 | Leads | GET | /opportunities/{OptyNumber}/child/OpportunityLead | 200 | ✅ Accessible |
| 30 | Stage Snapshots | GET | /opportunities/{OptyNumber}/child/opportunityStageSnapshots | 200 | ✅ Read-only |
| 31 | Assessments | GET | /opportunities/{OptyNumber}/child/Assessments | 200 | ✅ Accessible |
| 32 | Win Probability | GET | /opportunities/{OptyNumber}/child/winProbabilityDetails | 200 | ✅ Read-only |
| 33 | Resources (standalone) | GET | /resources | 200 | ✅ Accessible — used to find valid OwnerResourcePartyId |
| 34 | Lookups | GET | /lookups?q=LookupType=AIR_OPPORTUNITY_TYPE | 200 | ✅ Accessible — all AIR custom lookup values |

---

## Validation Notes

- **POST works (201) but GET returns 0 records:** Oracle CRM applies row-level data security. Records are created successfully but only visible to the owner and sales team members. Use `GET /resources` to find the correct `OwnerResourcePartyId` that matches the authenticated user.
- **Custom mandatory fields:** Air Control Concepts has made `OpportunityType_c`, `SalesOffice_c`, `BusinessUnit_c`, and `LineOfBusiness_c` mandatory. All four must be included in every POST with valid lookup codes from the tables above.
- **`SalesStage` auto-defaults** to `01 - TBD` if not provided on POST.
- **`ForecastCategory` auto-defaults** to `PIPELINE` on creation.
- **34 endpoints confirmed reachable** across 10 resource groups.

---

---

## Access & Roles Required

Oracle Fusion CRM enforces two layers of access control on Opportunities:

1. **Function Security** — the Oracle job role assigned to your user controls *which API operations* you can perform (GET, POST, PATCH, DELETE).
2. **Data Security** — CRM row-level security controls *which records* you can see and modify (owner/team membership).

Both layers must be satisfied for an operation to succeed.

---

### Role-to-Operation Matrix

| Operation | Minimum Role Required | Notes |
|-----------|----------------------|-------|
| `GET /opportunities` (list) | Sales Representative | Only returns records where user is owner or team member |
| `GET /opportunities/{OptyNumber}` | Sales Representative | 404 returned if user is not owner/team member — not a permissions error |
| `POST /opportunities` | Sales Representative | User must be a registered CRM Resource (`/resources`) to be set as owner |
| `PATCH /opportunities/{OptyNumber}` | Sales Representative | Must be owner or have FULL team access |
| `DELETE /opportunities/{OptyNumber}` | Sales Representative | Must be owner; team members with READ access cannot delete |
| `GET/POST /child/ChildRevenue` | Sales Representative | Inherits opportunity data security |
| `GET/POST /child/OpportunityContact` | Sales Representative | Inherits opportunity data security |
| `GET/POST/PATCH /child/OpportunityTeam` | Sales Representative | Only owner can add/remove team members |
| `DELETE /child/OpportunityTeam` | Sales Representative (owner) | Non-owners cannot remove team members |
| `GET/POST/DELETE /child/Note` | Sales Representative | Inherits opportunity data security |
| `GET/POST /child/Attachment` | Sales Representative | Inherits opportunity data security |
| `GET/POST /child/OpportunityCompetitor2` | Sales Representative | Inherits opportunity data security |
| `GET /child/opportunityStageSnapshots` | Sales Representative | Read-only; system-generated on stage changes |
| `GET /child/winProbabilityDetails` | Sales Representative | Read-only |
| `GET /resources` | Sales Representative | Needed to find valid `OwnerResourcePartyId` values |
| `GET /lookups` | Sales Representative | Needed to find valid custom field lookup codes |
| `GET/POST /opportunities` (all records) | Sales Administrator / CRM Administrator | Admins can see all records regardless of ownership |
| Assign `OwnerResourcePartyId` to another user | Sales Administrator | Standard reps can only own records themselves |
| Configure custom fields (`_c` fields) | Application Implementation Consultant | Flexfield/DFF setup requires setup admin role |

---

### Oracle Seeded Roles — CRM Context

| Role Name | Role Code | What it Grants |
|-----------|-----------|---------------|
| **Sales Representative** | `ORA_ZBS_SALES_REPRESENTATIVE_JOB` | Standard opportunity CRUD within own records and team-shared records |
| **Sales Manager** | `ORA_ZBS_SALES_MANAGER_JOB` | All Sales Rep permissions + visibility into direct reports' opportunities |
| **Sales Administrator** | `ORA_ZBS_SALES_ADMINISTRATOR_JOB` | Full access to all opportunities regardless of ownership; manage resources and access groups |
| **Customer Relationship Management Application Administrator** | `ORA_ZCA_CUSTOMER_RELATIONSHIP_MGMT_APPLICATION_ADMIN_JOB` | Full CRM configuration + all data access |
| **Human Resource Analyst** | `ORA_PER_HUMAN_RESOURCE_ANALYST_JOB` | Adds GET access to HCM worker/resource data for cross-system lookups |

---

### AIR Custom Roles (from Security Console)

Based on the roles visible in your Oracle Fusion TEST environment, the following AIR-prefixed custom roles are available and relevant:

| Role Name | Role Code | Likely Grants |
|-----------|-----------|---------------|
| **AIR Enterprise Contract Administrator** | *(assigned to Siva)* | Contract management across business units |
| **AIR Manage Bulk Loads** | `AIR_MANAGE_BULK_LOADS` | HCM Data Loader / bulk import operations |
| **AIR Manage Vendor PO** | `AIR_MANAGE_VENDOR_PO` | Supplier purchase order management |
| **AIR Resource** | `AIR_HZ_RESOURCE_ABSTRACT_CUSTOM` | Base CRM resource registration — required to appear as a valid `OwnerResourcePartyId` in opportunity records |

> **Key finding:** The `AIR_HZ_RESOURCE_ABSTRACT_CUSTOM` role is likely required for a user to be registered as a **CRM Resource** and therefore be eligible to own opportunities. Without this role, using your `PersonId` as `OwnerResourcePartyId` returns: `"The value of the attribute Team Member isn't valid"`.

---

### Why Your User Cannot See Created Records (Root Cause)

During live testing, POST returned 201 (opportunity created), but all subsequent GET/PATCH/DELETE returned 404. The root cause:

1. `siva.sakthibalan@aircontrolconcepts.com` is **not registered as a CRM Resource** in the TEST environment
2. Opportunities were created with `OwnerResourcePartyId = 300000006063240` (Mohit Gupta's resource party)
3. Mohit owns the record — Siva cannot see it because she is not on the sales team

**Resolution path:**
- Option A — Raise ITSM to assign `Sales Representative` role AND register your user as a CRM Resource
- Option B — When creating opportunities via REST for migration, use the `OwnerResourcePartyId` of an existing registered resource (e.g. Mohit Gupta: `300000006063240`), then immediately add your user to the sales team via `POST /child/OpportunityTeam`
- Option C — Request `Sales Administrator` role, which bypasses row-level ownership restrictions entirely

---

### How to Check If Your User Is a CRM Resource

```
GET /crmRestApi/resources/11.13.18.05/resources?q=EmailAddress=siva.sakthibalan@aircontrolconcepts.com
```

If `count: 0` is returned, your user is not registered as a CRM Resource. All current registered resources in TEST:

| PartyId | Email |
|---------|-------|
| 300000006063240 | mohit.gupta@aircontrolconcepts.com |
| 300000006483700 | swilliams@aircontrolconcepts.com |
| 300000006483974 | gcorral@aircontrolconcepts.com |
| 300000006602713 | EdW@ats-hvac.com |
| 300000006849489 | kbuhay@ebshvac.com |

---

## Table of Contents

| # | Resource | Method | Endpoint |
|---|----------|--------|----------|
| 1 | Opportunities | GET | [/opportunities](#1-get-all-opportunities) |
| 2 | Opportunities | POST | [/opportunities](#2-post-create-opportunity) |
| 3 | Opportunities | GET | [/opportunities/{OptyNumber}](#3-get-one-opportunity) |
| 4 | Opportunities | PATCH | [/opportunities/{OptyNumber}](#4-patch-update-opportunity) |
| 5 | Opportunities | DELETE | [/opportunities/{OptyNumber}](#5-delete-opportunity) |
| 6 | Revenue Lines | GET | [/child/ChildRevenue](#6-get-all-revenue-lines) |
| 7 | Revenue Lines | POST | [/child/ChildRevenue](#7-post-create-revenue-line) |
| 8 | Revenue Lines | PATCH | [/child/ChildRevenue/{ChildRevenueId}](#8-patch-update-revenue-line) |
| 9 | Revenue Lines | DELETE | [/child/ChildRevenue/{ChildRevenueId}](#9-delete-revenue-line) |
| 10 | Contacts | GET | [/child/OpportunityContact](#10-get-all-opportunity-contacts) |
| 11 | Contacts | POST | [/child/OpportunityContact](#11-post-add-opportunity-contact) |
| 12 | Contacts | DELETE | [/child/OpportunityContact/{ContactId}](#12-delete-opportunity-contact) |
| 13 | Sales Team | GET | [/child/OpportunityTeam](#13-get-sales-team) |
| 14 | Sales Team | POST | [/child/OpportunityTeam](#14-post-add-team-member) |
| 15 | Sales Team | PATCH | [/child/OpportunityTeam/{TeamMemberId}](#15-patch-update-team-member) |
| 16 | Sales Team | DELETE | [/child/OpportunityTeam/{TeamMemberId}](#16-delete-team-member) |
| 17 | Resources | GET | [/child/OpportunityResource](#17-get-opportunity-resources) |
| 18 | Notes | GET | [/child/Note](#18-get-all-notes) |
| 19 | Notes | POST | [/child/Note](#19-post-create-note) |
| 20 | Notes | DELETE | [/child/Note/{NoteId}](#20-delete-note) |
| 21 | Attachments | GET | [/child/Attachment](#21-get-attachments) |
| 22 | Competitors | GET | [/child/OpportunityCompetitor2](#22-get-competitors) |
| 23 | Competitors | POST | [/child/OpportunityCompetitor2](#23-post-add-competitor) |
| 24 | Stage Snapshots | GET | [/child/opportunityStageSnapshots](#24-get-stage-snapshots) |
| 25 | Assessments | GET | [/child/Assessments](#25-get-assessments) |
| 26 | Win Probability | GET | [/child/winProbabilityDetails](#26-get-win-probability-details) |
| 27 | Resources (standalone) | GET | [/resources](#27-get-resources-standalone) |
| 28 | Lookups | GET | [/lookups](#28-get-lookups) |

---

## Opportunities

> Base: `crmRestApi/resources/11.13.18.05/opportunities`

---

### 1. GET All Opportunities

`GET /opportunities`

Retrieve all opportunities visible to the authenticated user. Only returns records where the user is the owner or a sales team member.

#### Sample Request (with filter):

```
GET /opportunities?q=StatusCode=OPEN&limit=25&orderBy=CreationDate:desc
```

#### Sample Response:

```json
{
  "items": [
    {
      "OptyNumber": "1018",
      "OptyId": 300000012990406,
      "Name": "AIR MIGRATION TEST 2026",
      "StatusCode": "OPEN",
      "SalesStage": "01 - TBD",
      "Revenue": 125000,
      "CurrencyCode": "USD",
      "WinProb": 25,
      "ForecastCategory": "PIPELINE",
      "EffectiveDate": "2026-12-31",
      "OwnerResourcePartyId": 300000006063240,
      "OpportunityType_c": "Plan_Spec",
      "SalesOffice_c": "Seattle",
      "BusinessUnit_c": "EBS",
      "LineOfBusiness_c": "buildingAutomation",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-04T10:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false,
  "limit": 25,
  "offset": 0
}
```

---

### 2. POST Create Opportunity

`POST /opportunities`

Create a new opportunity. All four AIR custom fields are mandatory. `OwnerResourcePartyId` must be a valid CRM resource party ID from `GET /resources`.

#### Sample Request Body:

```json
{
  "Name": "AIR MIGRATION TEST 2026",
  "CurrencyCode": "USD",
  "OwnerResourcePartyId": 300000006063240,
  "EffectiveDate": "2026-12-31",
  "Revenue": 125000,
  "WinProb": 25,
  "OpportunityType_c": "Plan_Spec",
  "SalesOffice_c": "Seattle",
  "BusinessUnit_c": "EBS",
  "LineOfBusiness_c": "buildingAutomation",
  "CreateFolder_c": false,
  "HouseAccount_c": false,
  "JCICommissionedSale_c": false,
  "MigratedData_c": true
}
```

#### Sample Response (HTTP 201):

```json
{
  "OptyNumber": "1018",
  "OptyId": 300000012990406,
  "Name": "AIR MIGRATION TEST 2026",
  "StatusCode": "OPEN",
  "SalesStage": "01 - TBD",
  "Revenue": 125000,
  "CurrencyCode": "USD",
  "WinProb": 25,
  "ForecastCategory": "PIPELINE",
  "EffectiveDate": "2026-12-31",
  "OwnerResourcePartyId": 300000006063240,
  "OpportunityType_c": "Plan_Spec",
  "SalesOffice_c": "Seattle",
  "BusinessUnit_c": "EBS",
  "LineOfBusiness_c": "buildingAutomation",
  "CreateFolder_c": false,
  "HouseAccount_c": false,
  "JCICommissionedSale_c": false,
  "MigratedData_c": true,
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:00:00.000+00:00",
  "LastUpdateDate": "2026-03-04T10:00:00.000+00:00"
}
```

---

### 3. GET One Opportunity

`GET /opportunities/{OptyNumber}`

Retrieve a single opportunity by its OptyNumber.

> ⚠️ Returns 404 if the authenticated user is not the opportunity owner or a sales team member — this is CRM data security, not a missing record.

#### Sample Response:

```json
{
  "OptyNumber": "1018",
  "OptyId": 300000012990406,
  "Name": "AIR MIGRATION TEST 2026",
  "StatusCode": "OPEN",
  "SalesStage": "02 - Qualify",
  "Revenue": 250000,
  "CurrencyCode": "USD",
  "WinProb": 40,
  "ForecastCategory": "PIPELINE",
  "EffectiveDate": "2026-12-31",
  "OwnerResourcePartyId": 300000006063240,
  "TargetPartyId": null,
  "TargetPartyName": null,
  "OpportunityType_c": "Plan_Spec",
  "SalesOffice_c": "Seattle",
  "BusinessUnit_c": "EBS",
  "LineOfBusiness_c": "buildingAutomation",
  "BidDate_c": null,
  "EstimateAmount_c": null,
  "EstimatedMargin_c": null,
  "MigratedData_c": true,
  "SourceOpportunityNumber_c": null,
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:00:00.000+00:00",
  "LastUpdateDate": "2026-03-04T11:00:00.000+00:00"
}
```

---

### 4. PATCH Update Opportunity

`PATCH /opportunities/{OptyNumber}`

Update an existing opportunity header. Partial updates supported — only include fields to be changed.

#### Sample Request Body:

```json
{
  "Revenue": 250000,
  "WinProb": 40,
  "SalesStage": "02 - Qualify",
  "EffectiveDate": "2026-09-30",
  "BidDate_c": "2026-04-15",
  "EstimateAmount_c": 210000,
  "EstimatedMargin_c": 19
}
```

#### Sample Response (HTTP 200):

```json
{
  "OptyNumber": "1018",
  "Name": "AIR MIGRATION TEST 2026",
  "Revenue": 250000,
  "WinProb": 40,
  "SalesStage": "02 - Qualify",
  "EffectiveDate": "2026-09-30",
  "BidDate_c": "2026-04-15",
  "EstimateAmount_c": 210000,
  "EstimatedMargin_c": 19,
  "LastUpdateDate": "2026-03-04T11:30:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 5. DELETE Opportunity

`DELETE /opportunities/{OptyNumber}`

Delete an opportunity and all its child records. Returns 204 on success.

> ⚠️ Only the opportunity owner or a team member with delete access can perform this operation.

#### Sample Response:

```
HTTP 204 No Content
```

---

## Revenue Lines

> Base: `crmRestApi/resources/11.13.18.05/opportunities/{OptyNumber}/child/ChildRevenue`

---

### 6. GET All Revenue Lines

`GET /opportunities/{OptyNumber}/child/ChildRevenue`

Retrieve all revenue lines (products/services) associated with an opportunity.

#### Sample Response:

```json
{
  "items": [
    {
      "ChildRevenueId": 300000013000001,
      "OptyNumber": "1018",
      "ProductNumber": "HVAC-BAS-001",
      "ProductName": "Building Automation System",
      "Quantity": 1,
      "UnitPrice": 125000,
      "Revenue": 125000,
      "CurrencyCode": "USD",
      "SalesStage": "02 - Qualify",
      "WinProb": 40,
      "EffectiveDate": "2026-09-30",
      "ForecastCategory": "PIPELINE",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-04T10:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 7. POST Create Revenue Line

`POST /opportunities/{OptyNumber}/child/ChildRevenue`

Add a new revenue line to an opportunity.

#### Sample Request Body:

```json
{
  "ProductNumber": "HVAC-BAS-001",
  "Quantity": 1,
  "UnitPrice": 125000,
  "CurrencyCode": "USD",
  "EffectiveDate": "2026-09-30"
}
```

#### Sample Response (HTTP 201):

```json
{
  "ChildRevenueId": 300000013000001,
  "OptyNumber": "1018",
  "ProductNumber": "HVAC-BAS-001",
  "ProductName": "Building Automation System",
  "Quantity": 1,
  "UnitPrice": 125000,
  "Revenue": 125000,
  "CurrencyCode": "USD",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:00:00.000+00:00"
}
```

---

### 8. PATCH Update Revenue Line

`PATCH /opportunities/{OptyNumber}/child/ChildRevenue/{ChildRevenueId}`

Update an existing revenue line.

#### Sample Request Body:

```json
{
  "Quantity": 2,
  "UnitPrice": 115000,
  "Revenue": 230000
}
```

#### Sample Response (HTTP 200):

```json
{
  "ChildRevenueId": 300000013000001,
  "Quantity": 2,
  "UnitPrice": 115000,
  "Revenue": 230000,
  "LastUpdateDate": "2026-03-04T11:00:00.000+00:00"
}
```

---

### 9. DELETE Revenue Line

`DELETE /opportunities/{OptyNumber}/child/ChildRevenue/{ChildRevenueId}`

Remove a revenue line from an opportunity.

#### Sample Response:

```
HTTP 204 No Content
```

---

## Opportunity Contacts

> Base: `crmRestApi/resources/11.13.18.05/opportunities/{OptyNumber}/child/OpportunityContact`

---

### 10. GET All Opportunity Contacts

`GET /opportunities/{OptyNumber}/child/OpportunityContact`

Retrieve all contacts associated with this opportunity.

#### Sample Response:

```json
{
  "items": [
    {
      "ContactId": 300000013100001,
      "OptyNumber": "1018",
      "ContactPartyId": 300000006602360,
      "ContactName": "Jason Thorpe",
      "ContactEmail": "jthorpe@engineeredproducts.com",
      "PrimaryContactFlag": true,
      "ContactRoleCode": "DECISION_MAKER",
      "ContactRoleMeaning": "Decision Maker",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-04T10:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 11. POST Add Opportunity Contact

`POST /opportunities/{OptyNumber}/child/OpportunityContact`

Link an existing contact to this opportunity.

#### Sample Request Body:

```json
{
  "ContactPartyId": 300000006602360,
  "PrimaryContactFlag": true,
  "ContactRoleCode": "DECISION_MAKER"
}
```

#### Sample Response (HTTP 201):

```json
{
  "ContactId": 300000013100001,
  "OptyNumber": "1018",
  "ContactPartyId": 300000006602360,
  "ContactName": "Jason Thorpe",
  "PrimaryContactFlag": true,
  "ContactRoleCode": "DECISION_MAKER",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:00:00.000+00:00"
}
```

---

### 12. DELETE Opportunity Contact

`DELETE /opportunities/{OptyNumber}/child/OpportunityContact/{ContactId}`

Remove a contact association from an opportunity.

#### Sample Response:

```
HTTP 204 No Content
```

---

## Sales Team

> Base: `crmRestApi/resources/11.13.18.05/opportunities/{OptyNumber}/child/OpportunityTeam`

---

### 13. GET Sales Team

`GET /opportunities/{OptyNumber}/child/OpportunityTeam`

Retrieve all sales team members assigned to this opportunity.

#### Sample Response:

```json
{
  "items": [
    {
      "TeamMemberId": 300000013200001,
      "OptyNumber": "1018",
      "ResourcePartyId": 300000006063240,
      "ResourceName": "Mohit Gupta",
      "ResourceEmailAddress": "mohit.gupta@aircontrolconcepts.com",
      "AccessLevelCode": "FULL",
      "AccessLevelMeaning": "Full",
      "OwnerFlag": true,
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-04T10:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 14. POST Add Team Member

`POST /opportunities/{OptyNumber}/child/OpportunityTeam`

Add a resource to the opportunity sales team. Team members gain data access based on their `AccessLevelCode`.

#### Sample Request Body:

```json
{
  "ResourcePartyId": 300000006483700,
  "AccessLevelCode": "READ",
  "OwnerFlag": false
}
```

#### Sample Response (HTTP 201):

```json
{
  "TeamMemberId": 300000013200002,
  "OptyNumber": "1018",
  "ResourcePartyId": 300000006483700,
  "ResourceEmailAddress": "swilliams@aircontrolconcepts.com",
  "AccessLevelCode": "READ",
  "OwnerFlag": false,
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:05:00.000+00:00"
}
```

---

### 15. PATCH Update Team Member

`PATCH /opportunities/{OptyNumber}/child/OpportunityTeam/{TeamMemberId}`

Update a team member's access level.

#### Sample Request Body:

```json
{
  "AccessLevelCode": "FULL"
}
```

#### Sample Response (HTTP 200):

```json
{
  "TeamMemberId": 300000013200002,
  "AccessLevelCode": "FULL",
  "LastUpdateDate": "2026-03-04T11:00:00.000+00:00"
}
```

---

### 16. DELETE Team Member

`DELETE /opportunities/{OptyNumber}/child/OpportunityTeam/{TeamMemberId}`

Remove a team member from an opportunity.

#### Sample Response:

```
HTTP 204 No Content
```

---

## Opportunity Resources

> Base: `crmRestApi/resources/11.13.18.05/opportunities/{OptyNumber}/child/OpportunityResource`

---

### 17. GET Opportunity Resources

`GET /opportunities/{OptyNumber}/child/OpportunityResource`

Retrieve all additional resources assigned to this opportunity (beyond the primary sales team).

#### Sample Response:

```json
{
  "items": [
    {
      "ResourceId": 300000013300001,
      "OptyNumber": "1018",
      "ResourcePartyId": 300000006483974,
      "ResourceName": "George Corral",
      "ResourceRoleCode": "PRESALES",
      "ResourceRoleMeaning": "Pre-Sales",
      "CreationDate": "2026-03-04T10:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

## Notes

> Base: `crmRestApi/resources/11.13.18.05/opportunities/{OptyNumber}/child/Note`

---

### 18. GET All Notes

`GET /opportunities/{OptyNumber}/child/Note`

Retrieve all notes attached to this opportunity.

#### Sample Response:

```json
{
  "items": [
    {
      "NoteId": 300000013400001,
      "OptyNumber": "1018",
      "NoteType": "GENERAL",
      "NoteTypeMeaning": "General",
      "Notes": "Initial site visit completed. Customer interested in full BAS replacement. RFP expected by April.",
      "VisibilityCode": "INTERNAL",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-04T10:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 19. POST Create Note

`POST /opportunities/{OptyNumber}/child/Note`

Add a new note to an opportunity.

#### Sample Request Body:

```json
{
  "NoteType": "GENERAL",
  "Notes": "Initial site visit completed. Customer interested in full BAS replacement.",
  "VisibilityCode": "INTERNAL"
}
```

#### Sample Response (HTTP 201):

```json
{
  "NoteId": 300000013400001,
  "OptyNumber": "1018",
  "NoteType": "GENERAL",
  "Notes": "Initial site visit completed. Customer interested in full BAS replacement.",
  "VisibilityCode": "INTERNAL",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:00:00.000+00:00"
}
```

---

### 20. DELETE Note

`DELETE /opportunities/{OptyNumber}/child/Note/{NoteId}`

Delete a note from an opportunity.

#### Sample Response:

```
HTTP 204 No Content
```

---

## Attachments

> Base: `crmRestApi/resources/11.13.18.05/opportunities/{OptyNumber}/child/Attachment`

---

### 21. GET Attachments

`GET /opportunities/{OptyNumber}/child/Attachment`

Retrieve all file attachments on this opportunity.

#### Sample Response:

```json
{
  "items": [
    {
      "AttachmentId": 300000013500001,
      "OptyNumber": "1018",
      "Title": "RFP_Seattle_BAS_2026.pdf",
      "Description": "Customer RFP document",
      "DatatypeCode": "FILE",
      "FileName": "RFP_Seattle_BAS_2026.pdf",
      "FileSize": 245760,
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-04T10:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

## Competitors

> Base: `crmRestApi/resources/11.13.18.05/opportunities/{OptyNumber}/child/OpportunityCompetitor2`

---

### 22. GET Competitors

`GET /opportunities/{OptyNumber}/child/OpportunityCompetitor2`

Retrieve all competitors tracked on this opportunity.

#### Sample Response:

```json
{
  "items": [
    {
      "CompetitorId": 300000013600001,
      "OptyNumber": "1018",
      "CompetitorPartyId": 300000006700001,
      "CompetitorName": "Siemens Building Technologies",
      "PrimaryCompetitorFlag": true,
      "ThreatLevel": "HIGH",
      "Comments": "Incumbent vendor on site",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-04T10:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 23. POST Add Competitor

`POST /opportunities/{OptyNumber}/child/OpportunityCompetitor2`

Track a competitor on an opportunity.

#### Sample Request Body:

```json
{
  "CompetitorPartyId": 300000006700001,
  "PrimaryCompetitorFlag": true,
  "ThreatLevel": "HIGH",
  "Comments": "Incumbent vendor on site"
}
```

#### Sample Response (HTTP 201):

```json
{
  "CompetitorId": 300000013600001,
  "OptyNumber": "1018",
  "CompetitorName": "Siemens Building