# Projects REST APIs — TEST Environment (With Full Sample Responses)

- **Application:** Oracle Fusion Cloud Project Management (PPM)
- **Module:** Project Management — Projects, Tasks, Financial Plans
- **Environment:** TEST
- **Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`
- **Validation Date:** 2026-03-04
- **Validated By:** siva.sakthibalan@aircontrolconcepts.com

> **Note on Data Security:** Oracle Fusion PPM applies row-level security to all project records. `GET /projects` returns only projects where the authenticated user is the Project Manager or an assigned Team Member. A user who has never been assigned to any project will see `count: 0` even though projects exist. This is expected Oracle behavior — it is **not** a broken endpoint. Read-only reporting access requires the `Project Viewer` or `Project Analyst` role with a matching data security policy.

> **Note on Project Templates:** Air Control Concepts has configured 3 project templates. When a project is created with `SourceTemplateId`, Oracle automatically provisions the template's standard tasks (Material, Labor, Subcontractor, Admin or Overhead) and inherits all template settings (Business Unit, Legal Entity, Project Type, financial plan type, etc.) with no additional payload required.

> **Note on Hash-based IDs for Tasks:** Project Tasks use Java-serialized hash keys for REST path parameters — the same pattern as `itemsV2` and HCM departments. Always retrieve the task hash from the `self` link in the Tasks collection response. Do not use the integer `TaskId` as a REST path segment.

> **Note on DELETE:** Direct DELETE on `/projects/{ProjectId}` returns `400 — The action "delete" is not enabled.` Projects must be closed via status change, then deleted through the Oracle Fusion UI if needed. Task DELETE (204) is fully functional via the REST API.

---

## API Execution Sequence

### AIR Project Templates

| Template ID | Template Number | Template Name | Business Unit | Project Type |
|-------------|----------------|---------------|---------------|--------------|
| 300000006296619 | PT - Etairos - 01 | AIR_Project Template - Etairos | Etairos | AIR_Billable Project Type |
| 300000006296670 | PT - C&J BAS - 01 | AIR_Project Template - CJBS | CJBS | AIR_Billable Project Type |
| 300000006296695 | AIR_Indirect Project | AIR_Indirect Project Template | AIR Corporate | AIR_Indirect Project Type |

### Standard Tasks Per Template (Auto-created on project creation)

| Task Number | Task Name | Billable | Chargeable |
|-------------|-----------|----------|------------|
| Material | Material | Yes | Yes |
| Labor | Labor | Yes | Yes |
| Subcontractor | Subcontractor | Yes | Yes |
| Admin or Overhead | Admin or Overhead | Yes | Yes |

> The Indirect Project Template has a single task: **Project Expenses Task** (Billable: No).

---

### Create / Write Sequence

| Step | Action | Method | Endpoint | Depends On | Output Key |
|------|--------|--------|----------|------------|------------|
| 1 | Select a project template | GET | /projectTemplates | — | `ProjectTemplateId` |
| 2 | Create project | POST | /projects | Step 1 → `SourceTemplateId` | `ProjectId` |
| 3 | Verify project & tasks | GET | /projects/{ProjectId} | Step 2 → `ProjectId` | Full project record |
| 4 | Verify auto-created tasks | GET | /projects/{ProjectId}/child/Tasks | Step 2 → `ProjectId` | Tasks + hash IDs |
| 5 | Add additional task | POST | /projects/{ProjectId}/child/Tasks | Step 2 → `ProjectId` | `TaskId`, task hash |
| 6 | Update project DFF fields | PATCH | /projects/{ProjectId}/child/ProjectDFF/{ProjectId} | Step 2 → `ProjectId` | Updated DFF |
| 7 | Update project attributes | PATCH | /projects/{ProjectId} | Step 2 → `ProjectId` | Updated project |
| 8 | Verify financial plan | GET | /financialProjectPlans?q=ProjectNumber=\<num\> | Step 2 complete | `PlanVersionId` |

> **Step 5 note:** POST to `/projects/{ProjectId}/child/Tasks` requires `ExternalTaskId` (unique task identifier within the project) and `ElementType=FINANCIAL`. Both are mandatory or the request returns 400.

---

### Read / Query Sequence

| Step | Action | Method | Endpoint | Input | Notes |
|------|--------|--------|----------|-------|-------|
| 1 | Get accessible projects | GET | /projects | — | Returns only user-owned / team-member projects |
| 2 | Get project LOV (all projects) | GET | /projectsLOV | — | Use for broader lookup if `projects` returns 0 |
| 3 | Get one project | GET | /projects/{ProjectId} | `ProjectId` | Full attributes |
| 4 | Get project tasks | GET | /projects/{ProjectId}/child/Tasks | `ProjectId` | Extract hash from `self` link for subsequent ops |
| 5 | Get one task | GET | /projects/{ProjectId}/child/Tasks/{taskHash} | `ProjectId` + task hash | Full task record |
| 6 | Get project DFF | GET | /projects/{ProjectId}/child/ProjectDFF | `ProjectId` | AIR custom fields |
| 7 | Get financial plan | GET | /financialProjectPlans?q=ProjectNumber=\<num\> | Project number | Plan versions + `PlanVersionId` |
| 8 | Get templates | GET | /projectTemplates | — | All template configurations |
| 9 | Get project roles | GET | /projectRolesLOV | — | 18 AIR project roles |

---

### Update Sequence

| Step | Action | Method | Endpoint | Notes |
|------|--------|--------|----------|-------|
| 1 | Update project header | PATCH | /projects/{ProjectId} | Description, priority, status (ACTIVE only — other status changes go via UI) |
| 2 | Update DFF custom fields | PATCH | /projects/{ProjectId}/child/ProjectDFF/{ProjectId} | Use valid LOV values for `contractType`, `certifiedPayroll` |
| 3 | Update a task | PATCH | /projects/{ProjectId}/child/Tasks/{taskHash} | Use hash from `self` link — NOT integer TaskId |
| 4 | Verify updates | GET | /projects/{ProjectId} | Confirm all fields updated |

---

### Delete Sequence

> Direct DELETE on projects is blocked. Tasks can be deleted via REST. Projects must be managed through the Oracle Fusion UI.

| Step | Action | Method | Endpoint | Notes |
|------|--------|--------|----------|-------|
| 1 | Delete a task | DELETE | /projects/{ProjectId}/child/Tasks/{taskHash} | Returns 204 — confirmed working |
| 2 | Close a project | PATCH | /projects/{ProjectId} | Set `ProjectStatusCode` to a valid terminal status via UI |
| 3 | Delete project (UI only) | Via UI | Oracle Fusion → Projects → Actions → Delete | Only allowed when project has no transactions |

---

## AIR Custom DFF Fields (ProjectDFF)

Air Control Concepts has configured the following Descriptive Flexfield (DFF) attributes on the Project object. These are populated via `PATCH /projects/{ProjectId}/child/ProjectDFF/{ProjectId}`.

| DFF Field | API Attribute | Type | Valid Values |
|-----------|--------------|------|-------------|
| Quote Number | `quoteNumber` | Free text | Any string |
| Contract Type | `contractType` | Lookup | New Construction, Renovation, Service Call - T&M, Service Contract, Service Quoted |
| Product Estimated | `productEstimated` | Free text | Any string |
| Certified Payroll | `certifiedPayroll` | Lookup | YES, NO |
| Distribution To | `distributionTo` | Free text | Any string |

> Retrieve valid LOV values at runtime: `GET /projects/{ProjectId}/child/ProjectDFF/{ProjectId}/lov/LVVO_contractType`

---

## Endpoint Validation Summary

> All endpoints were tested live against the TEST environment using Basic Auth.
>
> - ✅ **200 / 201 / 204** — Accessible and working
> - ⚠️ **400** — Endpoint reachable but validation or business rule error on test payload
> - 🔒 **Data Security** — Endpoint works but returns 0 records due to PPM row-level security
> - ❌ **404** — Endpoint not found or not available in this version

| # | Resource Group | Method | Endpoint | HTTP Status | Result |
|---|----------------|--------|----------|-------------|--------|
| 1 | Projects | GET | /projects | 200 | 🔒 Data Security — returns 0; user must own or be team member |
| 2 | Projects | POST | /projects | 201 | ✅ Created ProjectId: 300000012903362 |
| 3 | Projects | GET | /projects/{ProjectId} | 200 | ✅ Accessible — full project record confirmed |
| 4 | Projects | PATCH | /projects/{ProjectId} | 200 | ✅ Description, status, DFF all updatable |
| 5 | Projects | DELETE | /projects/{ProjectId} | 400 | ⚠️ Not enabled — use status change + UI deletion |
| 6 | Project Tasks | GET | /projects/{ProjectId}/child/Tasks | 200 | ✅ 4 template tasks auto-created — confirmed |
| 7 | Project Tasks | POST | /projects/{ProjectId}/child/Tasks | 201 | ✅ Requires ExternalTaskId + ElementType=FINANCIAL |
| 8 | Project Tasks | GET | /projects/{ProjectId}/child/Tasks/{taskHash} | 200 | ✅ Uses hash from `self` link |
| 9 | Project Tasks | PATCH | /projects/{ProjectId}/child/Tasks/{taskHash} | 200 | ✅ Task description updated successfully |
| 10 | Project Tasks | DELETE | /projects/{ProjectId}/child/Tasks/{taskHash} | 204 | ✅ Task deleted successfully |
| 11 | Project Attachments | GET | /projects/{ProjectId}/child/Attachments | 200 | ✅ Accessible — returns 0 by default |
| 12 | Project Attachments | POST | /projects/{ProjectId}/child/Attachments | 201 | ✅ Works with DatatypeCode=FILE |
| 13 | Project DFF | GET | /projects/{ProjectId}/child/ProjectDFF | 200 | ✅ AIR custom DFF fields confirmed |
| 14 | Project DFF | PATCH | /projects/{ProjectId}/child/ProjectDFF/{ProjectId} | 200 | ✅ Works with valid LOV values |
| 15 | Project DFF LOV | GET | /projects/{pid}/child/ProjectDFF/{pid}/lov/LVVO_contractType | 200 | ✅ 5 valid contract type values |
| 16 | Project DFF LOV | GET | /projects/{pid}/child/ProjectDFF/{pid}/lov/LVVO_certifiedPayroll | 200 | ✅ YES / NO values |
| 17 | Project Templates | GET | /projectTemplates | 200 | ✅ 3 templates confirmed |
| 18 | Project Templates | GET | /projectTemplates/{TemplateId} | 200 | ✅ Full template record |
| 19 | Template Tasks | GET | /projectTemplates/{TemplateId}/child/Tasks | 200 | ✅ 4 standard tasks per billable template |
| 20 | Template Classifications | GET | /projectTemplates/{TemplateId}/child/ProjectClassifications | 200 | ✅ Accessible — 0 records in TEST |
| 21 | Financial Project Plans | GET | /financialProjectPlans | 200 | ✅ 3 plan versions (template projects) |
| 22 | Financial Project Plans | GET | /financialProjectPlans/{PlanVersionId} | 200 | ✅ Full plan version record |
| 23 | Projects LOV | GET | /projectsLOV | 200 | ✅ Returns accessible project list |
| 24 | Project Roles LOV | GET | /projectRolesLOV | 200 | ✅ 18 AIR project roles confirmed |
| 25 | Project Budgets | GET | /projectBudgets | 200 | ✅ Accessible — 0 budgets in TEST |
| 26 | Project Billing Events | GET | /projectBillingEvents | 200 | ✅ Accessible — 0 events in TEST |
| 27 | Project Costs | GET | /projectCosts | 200 | ✅ Accessible — 0 cost records in TEST |
| 28 | Project Resource Requests | GET | /projectResourceRequests | 200 | ✅ Accessible — 0 requests in TEST |

---

## Validation Notes

- **`GET /projects` returns 0 (Data Security):** Oracle PPM applies project-level data security. Only projects where the user is the Project Manager or a named team member are returned. This is not a misconfiguration — it is Oracle's intended PPM security model. Assign the user as Project Manager or Team Member to gain access, or request the `Project Viewer` role with a data security policy covering all Business Units.
- **POST /projects confirmed (201):** Minimum required fields are `ProjectName`, `ProjectNumber`, `ProjectStartDate`, and `SourceTemplateId`. All other attributes (Business Unit, Legal Entity, Project Type, tasks) are inherited from the template automatically.
- **Task hash-based IDs:** Project Tasks use Java-serialized hashes as REST path parameters — identical pattern to `itemsV2` items. Retrieve the hash from the `self` link in the `/child/Tasks` collection response. Using the integer `TaskId` directly in the path returns 404.
- **POST Tasks requires ExternalTaskId + ElementType:** Both are mandatory for `POST /projects/{ProjectId}/child/Tasks`. `ExternalTaskId` is the unique task identifier within the project scope. `ElementType` must be `FINANCIAL` for standard project tasks.
- **DELETE /projects (400):** Direct REST DELETE is blocked on projects. Close via status change + delete through the Oracle Fusion UI.
- **DELETE /projects/{pid}/child/Tasks/{hash} confirmed (204):** Task-level DELETE is fully functional via REST.
- **Attachments:** `DatatypeCode=FILE` is the only confirmed working type. TEXT, SHORT_TEXT, LONG_TEXT, and WEB_PAGE all return 400 in this environment configuration.
- **DFF PATCH:** Requires valid LOV values — free-text entry for lookup-type fields returns 400. Use the `/lov/LVVO_{fieldName}` child endpoint to retrieve valid values before PATCH.
- **projectsLOV vs projects:** `projectsLOV` returns a lightweight list (ProjectId, ProjectNumber, ProjectName, dates) without data security filtering based on team membership. Use this when `projects` returns 0 records.
- **financialProjectPlans child resources** (Tasks, Resources) return 404 — these are read via the parent `projects` resource, not the financial plan version directly.
- **3 templates confirmed** in TEST: Etairos (billable), CJBS (billable), Indirect (non-billable overhead).

---

## Access & Roles Required

Oracle Fusion PPM uses a dual security model: Function Security (what operations you can perform) and Data Security (which project records you can access). Both must be satisfied for REST operations to return data.

---

### Role-to-Operation Matrix

| Operation | Minimum Role Required | Actual Result in TEST | Notes |
|-----------|----------------------|-----------------------|-------|
| `GET /projects` | Project Manager / Team Member (Data Security) | 🔒 200 (count: 0) | Returns 0 — user not assigned to any project as owner/member |
| `POST /projects` | Project Manager | ✅ 201 | Created successfully using SourceTemplateId |
| `GET /projects/{ProjectId}` | Project Manager (for owned projects) | ✅ 200 | Works for projects the user created |
| `PATCH /projects/{ProjectId}` | Project Manager | ✅ 200 | Full project attribute update |
| `DELETE /projects/{ProjectId}` | Project Administrator | ⚠️ 400 (not enabled) | REST DELETE blocked — use UI |
| `GET /projects/{pid}/child/Tasks` | Project Manager / Team Member | ✅ 200 | 4 template tasks auto-returned |
| `POST /projects/{pid}/child/Tasks` | Project Manager | ✅ 201 | Add tasks to project |
| `PATCH /projects/{pid}/child/Tasks/{hash}` | Project Manager | ✅ 200 | Update task attributes |
| `DELETE /projects/{pid}/child/Tasks/{hash}` | Project Manager | ✅ 204 | Delete task — confirmed |
| `GET /projects/{pid}/child/Attachments` | Project Manager / Team Member | ✅ 200 | Read attachments |
| `POST /projects/{pid}/child/Attachments` | Project Manager | ✅ 201 | Add FILE-type attachments |
| `GET /projects/{pid}/child/ProjectDFF` | Project Manager / Team Member | ✅ 200 | Read AIR custom DFF fields |
| `PATCH /projects/{pid}/child/ProjectDFF/{pid}` | Project Manager | ✅ 200 | Update DFF — valid LOV values required |
| `GET /projectTemplates` | Project Manager | ✅ 200 | Read all templates |
| `POST /projectTemplates` | Project Administrator | 🔒 Not tested | Template creation requires Admin role |
| `GET /financialProjectPlans` | Project Manager / Financial Analyst | ✅ 200 | 3 plan versions visible |
| `GET /projectRolesLOV` | Any PPM role | ✅ 200 | 18 roles, no restriction |
| `GET /projectsLOV` | Any PPM role | ✅ 200 | Accessible project LOV |
| `GET /projectBudgets` | Project Manager / Budget Analyst | ✅ 200 (0 records) | Budget data not set up in TEST |
| `GET /projectBillingEvents` | Project Billing Manager | ✅ 200 (0 records) | No billing events in TEST |
| `GET /projectCosts` | Project Cost Manager | ✅ 200 (0 records) | No cost records in TEST |
| `GET /projectResourceRequests` | Resource Manager | ✅ 200 (0 records) | No resource requests in TEST |
| Create project from template | Project Manager | ✅ 201 | `SourceTemplateId` required |
| Assign team members | Project Manager | Via UI or POST /child/TeamMembers | Team assignment grants data access to project |
| Delete project (permanent) | Project Administrator | Via UI only | REST DELETE blocked |

---

### Oracle Seeded Roles — PPM Context

| Role Name | Role Code | What it Grants |
|-----------|-----------|----------------|
| **Project Manager** | `ORA_PJF_PROJECT_MANAGER_JOB` | Full CRUD on own projects and tasks — the primary role for REST API project operations; grants POST, PATCH, and DELETE on Tasks |
| **Project Team Member** | `ORA_PJF_PROJECT_TEAM_MEMBER_ABSTRACT` | Read-only access to projects where the user is a named team member — needed for GET `/projects` to return records |
| **Project Administrator** | `ORA_PJF_PROJECTS_ADMINISTRATION_JOB` | All Project Manager access plus project template management, project deletion, and cross-project administration |
| **Project Analyst** | `ORA_PJF_PROJECT_ANALYST_JOB` | Read-only access to all projects within the data security scope — no write access; sufficient for migration data extraction |
| **Project Application Administrator** | `ORA_PJF_APPLICATION_ADMINISTRATOR_JOB` | Full setup and configuration — creates project types, plan types, roles, and templates |
| **Financial Project Manager** | `ORA_PJF_FINANCIAL_PROJECT_MANAGER_JOB` | All Project Manager access plus financial plan management — budget versions, resource assignments, billing events |
| **Project Billing Manager** | `ORA_PJB_PROJECT_BILLING_MANAGER_JOB` | Manage billing events, invoice generation, and revenue recognition |
| **Project Costing Manager** | `ORA_PJC_PROJECT_COST_MANAGER_JOB` | Manage project cost transactions — required to see data in `/projectCosts` |
| **Resource Manager** | `ORA_PJS_RESOURCE_MANAGER_JOB` | Manage resource requests and staffing — required for `/projectResourceRequests` |

---

### AIR Custom Roles (from Security Console)

No AIR-prefixed custom PPM roles were identified in the TEST environment. The following Oracle seeded roles should be requested via ITSM for migration work:

| Role to Request | Role Code | Purpose |
|----------------|-----------|---------|
| **Project Manager** | `ORA_PJF_PROJECT_MANAGER_JOB` | Full project CRUD — required to create, update, and manage tasks via REST |
| **Project Analyst** | `ORA_PJF_PROJECT_ANALYST_JOB` | Read-only access to all projects — sufficient for data extraction and migration validation |
| **Financial Project Manager** | `ORA_PJF_FINANCIAL_PROJECT_MANAGER_JOB` | Required for financial plan and budget endpoint access |

> **Data Security Policy Note:** Role assignment alone is not sufficient if no Data Security Policy is configured. The policy defines which Business Units or project types the role covers. For migration work covering all BUs (Etairos, CJBS, EBS, Dorse, etc.), request a policy scoped to **All Business Units** or enumerate each BU explicitly.

---

### Data Security — Why `GET /projects` Returns 0

Oracle PPM uses a **project membership** model for data access. Unlike other Oracle Cloud modules where roles grant access to all records, PPM restricts each project record to:

1. The assigned **Project Manager** (`ProjectManagerResourceId`)
2. Named **Team Members** (added via project team assignment)
3. Users with **Project Analyst** role + a matching **Data Security Policy**

```
PPM Data Security Model:
─────────────────────────────────────
Role: Project Manager
  + Data Security Policy: "All Projects" or specific BU
  = Can see ALL projects in scope

Role: Project Team Member
  + Named in Team Members list of specific project
  = Can see ONLY that project

No data security policy configured:
  GET /projects → count: 0 (even with correct role)
─────────────────────────────────────
```

> **Resolution for migration work:** Request an ITSM ticket to assign `Project Analyst` role with a Data Security Policy covering all Business Units. This grants read-only access to all projects across all BUs without requiring team membership on each individual project.

---

### Access Architecture — Project Endpoints

```
fscmRestApi → projects                     Requires: Project Manager (write) / Project Analyst (read)
    └── child/Tasks                        Requires: Project Manager (CRUD confirmed)
    └── child/Attachments                  GET: Team Member | POST: Project Manager
    └── child/ProjectDFF                   GET: Team Member | PATCH: Project Manager

fscmRestApi → projectTemplates             GET: Project Manager | POST: Project Administrator
    └── child/Tasks                        GET: Project Manager (read-only)
    └── child/ProjectClassifications       GET: Project Manager (read-only)

fscmRestApi → financialProjectPlans        GET: Financial Project Manager / Project Manager
fscmRestApi → projectRolesLOV             GET: Any PPM role (no data security restriction)
fscmRestApi → projectsLOV                 GET: Any PPM role
fscmRestApi → projectBudgets              GET/POST: Financial Project Manager
fscmRestApi → projectBillingEvents        GET/POST: Project Billing Manager
fscmRestApi → projectCosts                GET: Project Costing Manager
fscmRestApi → projectResourceRequests     GET/POST: Resource Manager
```

---

### Operations Blocked via REST

| Operation | Reason | Alternative |
|-----------|--------|-------------|
| DELETE `/projects/{ProjectId}` | REST DELETE not enabled on projects | Change project status to terminal state, then delete via Oracle Fusion UI → Projects → Actions → Delete |
| Change project status (non-ACTIVE) | Status change workflows require approval steps | Use Oracle Fusion PPM UI → Project Status Controls |
| Assign team members | `/child/TeamMembers` returns 404 — not accessible with current role | Use Oracle Fusion UI → Project Team page, or include `ProjectTeamMembers` in POST payload at project creation |
| Create project templates | POST /projectTemplates not permitted without Project Administrator | Use Oracle Fusion Setup and Maintenance → Manage Project Templates |
| Bulk project creation | No REST batch endpoint | Use FBDI (File-Based Data Import) via Project Import template |

---

## Table of Contents

| # | Resource | Method | Endpoint |
|---|----------|--------|----------|
| 1 | Projects | GET | [/projects](#1-get-all-projects) |
| 2 | Projects | POST | [/projects](#2-post-create-project) |
| 3 | Projects | GET | [/projects/{ProjectId}](#3-get-one-project) |
| 4 | Projects | PATCH | [/projects/{ProjectId}](#4-patch-update-project) |
| 5 | Projects | DELETE | [/projects/{ProjectId}](#5-delete-project) |
| 6 | Project Tasks | GET | [/projects/{pid}/child/Tasks](#6-get-all-project-tasks) |
| 7 | Project Tasks | POST | [/projects/{pid}/child/Tasks](#7-post-add-task) |
| 8 | Project Tasks | GET | [/projects/{pid}/child/Tasks/{hash}](#8-get-one-task) |
| 9 | Project Tasks | PATCH | [/projects/{pid}/child/Tasks/{hash}](#9-patch-update-task) |
| 10 | Project Tasks | DELETE | [/projects/{pid}/child/Tasks/{hash}](#10-delete-task) |
| 11 | Project Attachments | GET | [/projects/{pid}/child/Attachments](#11-get-project-attachments) |
| 12 | Project Attachments | POST | [/projects/{pid}/child/Attachments](#12-post-add-attachment) |
| 13 | Project DFF | GET | [/projects/{pid}/child/ProjectDFF](#13-get-project-dff) |
| 14 | Project DFF | PATCH | [/projects/{pid}/child/ProjectDFF/{pid}](#14-patch-update-project-dff) |
| 15 | Project DFF LOV | GET | [/projects/{pid}/child/ProjectDFF/{pid}/lov/LVVO_contractType](#15-get-dff-lov-contract-type) |
| 16 | Project Templates | GET | [/projectTemplates](#16-get-project-templates) |
| 17 | Project Templates | GET | [/projectTemplates/{TemplateId}](#17-get-one-project-template) |
| 18 | Template Tasks | GET | [/projectTemplates/{TemplateId}/child/Tasks](#18-get-template-tasks) |
| 19 | Financial Project Plans | GET | [/financialProjectPlans](#19-get-financial-project-plans) |
| 20 | Financial Project Plans | GET | [/financialProjectPlans/{PlanVersionId}](#20-get-one-financial-plan) |
| 21 | Projects LOV | GET | [/projectsLOV](#21-get-projects-lov) |
| 22 | Project Roles LOV | GET | [/projectRolesLOV](#22-get-project-roles-lov) |
| 23 | Project Budgets | GET | [/projectBudgets](#23-get-project-budgets) |
| 24 | Project Billing Events | GET | [/projectBillingEvents](#24-get-project-billing-events) |
| 25 | Project Costs | GET | [/projectCosts](#25-get-project-costs) |
| 26 | Project Resource Requests | GET | [/projectResourceRequests](#26-get-project-resource-requests) |

---

## Projects

> Base: `fscmRestApi/resources/11.13.18.05/projects`

---

### 1. GET All Projects

`GET /projects`

Returns projects where the authenticated user is either the Project Manager or a named Team Member. Returns `count: 0` if the user has no project assignments — this is data security, not an error.

#### Sample Request (with filter):

```
GET /projects?q=ProjectNumber LIKE *AIR*&limit=10&fields=ProjectId,ProjectName,ProjectNumber,ProjectStatusName,BusinessUnitName,ProjectManagerName
```

#### Sample Response (when user owns a project):

```json
{
  "items": [
    {
      "ProjectId": 300000012903362,
      "ProjectName": "AIR TEST",
      "ProjectNumber": "AIR-TEST-001",
      "ProjectStartDate": "2026-03-01",
      "ProjectFinishDate": "2056-02-28",
      "BusinessUnitId": 300000006041156,
      "BusinessUnitName": "Etairos",
      "LegalEntityId": 300000005849073,
      "LegalEntityName": "Etairos HVAC JV, LLC",
      "ProjectTypeName": "AIR_Billable Project Type",
      "ProjectUnitName": "AIR Project Unit",
      "OwningOrganizationName": "Madison-Etairos-Turnkey",
      "ProjectCurrencyCode": "USD",
      "PlanningProjectFlag": true,
      "EnableBudgetaryControlFlag": true,
      "SourceTemplateName": "AIR_Project Template - Etairos",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-04T09:00:00.000+00:00"
    }
  ],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

> **When count is 0:** Use `GET /projectsLOV` for a broader lookup, or request Project Analyst role with an All Business Units data security policy.

---

### 2. POST Create Project

`POST /projects`

Create a new project using an AIR project template. All settings (Business Unit, Legal Entity, Project Type, financial plan type, standard tasks) are inherited from the template automatically.

#### Mandatory Fields

| Field | Required Value / Notes |
|-------|------------------------|
| `ProjectName` | Project display name |
| `ProjectNumber` | Unique project number — AIR convention: use the job/contract number |
| `ProjectStartDate` | Date format: `YYYY-MM-DD` |
| `SourceTemplateId` | One of: 300000006296619 (Etairos), 300000006296670 (CJBS), 300000006296695 (Indirect) |

#### Sample Request Body:

```json
{
  "ProjectName": "Albany HVAC Replacement - Phase 1",
  "ProjectNumber": "2026-ALB-001",
  "ProjectStartDate": "2026-03-01",
  "SourceTemplateId": 300000006296619
}
```

#### Sample Response (HTTP 201):

```json
{
  "ProjectId": 300000012903362,
  "ProjectName": "Albany HVAC Replacement - Phase 1",
  "ProjectNumber": "2026-ALB-001",
  "ProjectStartDate": "2026-03-01",
  "ProjectFinishDate": "2056-02-28",
  "BusinessUnitId": 300000006041156,
  "BusinessUnitName": "Etairos",
  "LegalEntityId": 300000005849073,
  "LegalEntityName": "Etairos HVAC JV, LLC",
  "ProjectTypeName": "AIR_Billable Project Type",
  "ProjectTypeId": 300000006296595,
  "ProjectUnitName": "AIR Project Unit",
  "ProjectUnitId": 300000006050366,
  "OwningOrganizationName": "Madison-Etairos-Turnkey",
  "OwningOrganizationId": 300000005855913,
  "ProjectCurrencyCode": "USD",
  "ProjectLedgerCurrencyCode": "USD",
  "PlanningProjectFlag": true,
  "EnableBudgetaryControlFlag": true,
  "SourceTemplateId": 300000006296619,
  "SourceTemplateName": "AIR_Project Template - Etairos",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T09:00:00.000+00:00",
  "LastUpdateDate": "2026-03-04T09:00:00.000+00:00"
}
```

> After creation, `GET /projects/{ProjectId}/child/Tasks` will immediately return the 4 standard tasks (Material, Labor, Subcontractor, Admin or Overhead) auto-created from the template.

---

### 3. GET One Project

`GET /projects/{ProjectId}`

Retrieve full details for a single project. Returns 404 if the user does not own the project and has no data security policy granting access.

#### Key Fields in Response

| Field | Description |
|-------|-------------|
| `ProjectId` | Unique project identifier (integer) — use for all child endpoint paths |
| `ProjectNumber` | Business key — AIR convention: job/contract number |
| `ProjectName` | Project display name |
| `BusinessUnitName` | Etairos / CJBS / EBS / Dorse / Engineered Products / Airetech |
| `ProjectTypeName` | AIR_Billable Project Type / AIR_Indirect Project Type |
| `ProjectStatusCode` | ACTIVE / CLOSED / etc. |
| `OwningOrganizationName` | The owning inventory/project org |
| `ProjectManagerName` | Assigned project manager |
| `TextAttr01–20` | User-defined text attributes (DFF context) |
| `ProjectCode01–40` | Project code segments for reporting |

#### Sample Response:

```json
{
  "ProjectId": 300000012903362,
  "ProjectName": "Albany HVAC Replacement - Phase 1",
  "ProjectNumber": "2026-ALB-001",
  "ProjectDescription": "REST API validation test project - AIR migration 2026",
  "ProjectStartDate": "2026-03-01",
  "ProjectFinishDate": "2056-02-28",
  "BusinessUnitId": 300000006041156,
  "BusinessUnitName": "Etairos",
  "LegalEntityName": "Etairos HVAC JV, LLC",
  "ProjectTypeName": "AIR_Billable Project Type",
  "ProjectUnitName": "AIR Project Unit",
  "OwningOrganizationName": "Madison-Etairos-Turnkey",
  "ProjectManagerName": null,
  "ProjectManagerEmail": null,
  "ProjectCurrencyCode": "USD",
  "ProjectStatusCode": "ACTIVE",
  "PlanningProjectFlag": true,
  "EnableBudgetaryControlFlag": true,
  "BillingFlag": true,
  "BurdeningFlag": true,
  "CapitalizableFlag": false,
  "SourceTemplateName": "AIR_Project Template - Etairos",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T09:00:00.000+00:00",
  "LastUpdateDate": "2026-03-04T09:30:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 4. PATCH Update Project

`PATCH /projects/{ProjectId}`

Update project header attributes. Confirmed working (HTTP 200) in live testing.

#### Sample Request Body:

```json
{
  "ProjectDescription": "Albany HVAC full replacement including AHUs, ductwork, and controls - Phase 1",
  "ProjectPriorityCode": "HIGH",
  "ProjectManagerResourceId": 300000006063240
}
```

#### Sample Response (HTTP 200):

```json
{
  "ProjectId": 300000012903362,
  "ProjectName": "Albany HVAC Replacement - Phase 1",
  "ProjectDescription": "Albany HVAC full replacement including AHUs, ductwork, and controls - Phase 1",
  "ProjectPriorityCode": "HIGH",
  "ProjectManagerResourceId": 300000006063240,
  "ProjectManagerName": "Mohit Gupta",
  "LastUpdateDate": "2026-03-04T10:00:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 5. DELETE Project

`DELETE /projects/{ProjectId}`

Direct REST DELETE is not enabled on projects.

#### Response (HTTP 400):

```json
{
  "title": "Bad Request",
  "detail": "The action \"delete\" is not enabled."
}
```

#### Correct Approach:

1. Change project status to a terminal state via Oracle Fusion UI → Projects → Actions → Change Status
2. If no transactions exist, delete via UI → Projects → Actions → Delete

---

## Project Tasks

> Base: `fscmRestApi/resources/11.13.18.05/projects/{ProjectId}/child/Tasks`

> ⚠️ **Path parameter is the task hash, not the integer TaskId.** Extract the hash from the `self` link in the GET Tasks collection response: `href.split('/Tasks/')[-1]`

---

### 6. GET All Project Tasks

`GET /projects/{ProjectId}/child/Tasks`

Returns all tasks for the project. For projects created from an AIR template, 4 standard tasks are automatically present.

#### Sample Response:

```json
{
  "items": [
    {
      "TaskId": 100000053088713,
      "TaskName": "Material",
      "TaskNumber": "Material",
      "TaskStartDate": "2026-03-01",
      "TaskFinishDate": "2056-02-28",
      "CurrentStartDate": "2026-03-01",
      "CurrentFinishDate": "2056-02-28",
      "TransactionStartDate": "2026-03-01",
      "TransactionCompletionDate": "2056-02-28",
      "BillableFlag": true,
      "ChargeableFlag": true,
      "CapitalizableFlag": false,
      "MilestoneFlag": false,
      "CriticalFlag": false,
      "LowestLevelTask": "Y",
      "TaskLevel": 1,
      "TaskSequence": 12500,
      "ElementType": "FINANCIAL",
      "ProgressStatusCode": "NOT_STARTED",
      "TaskPercentComplete": 0,
      "TaskPhysicalPercentComplete": 0,
      "ActualQuantity": 0,
      "TaskOrganizationName": "Madison-Etairos-Turnkey",
      "ExternalParentTaskId": "AIR-TEST-001",
      "ExternalTaskId": "Material",
      "TopTaskId": 100000053088713,
      "ParentTaskId": 300000012903364,
      "ManualSchedule": "N",
      "TransactionControlFlag": false,
      "AllowCrossChargeTransactionsFlag": false,
      "links": [
        {
          "rel": "self",
          "href": "https://air-ibyqjb-test.fa.ocs.oraclecloud.com:443/fscmRestApi/resources/11.13.18.05/projects/300000012903362/child/Tasks/00040000000EACED0005770800005AF313A451C90000000EACED0005770800005AF313A451CD0000000EACED0005770800005AF313A451D1FFFFFFFF"
        }
      ]
    },
    {
      "TaskId": 100000053088712,
      "TaskName": "Labor",
      "TaskNumber": "Labor",
      "BillableFlag": true,
      "ChargeableFlag": true,
      "ElementType": "FINANCIAL",
      "TaskSequence": 25000
    },
    {
      "TaskId": 100000053088711,
      "TaskName": "Subcontractor",
      "TaskNumber": "Subcontractor",
      "BillableFlag": true,
      "ChargeableFlag": true,
      "ElementType": "FINANCIAL",
      "TaskSequence": 50000
    },
    {
      "TaskId": 100000053088710,
      "TaskName": "Admin or Overhead",
      "TaskNumber": "Admin or Overhead",
      "BillableFlag": true,
      "ChargeableFlag": true,
      "ElementType": "FINANCIAL",
      "TaskSequence": 100000
    }
  ],
  "count": 4,
  "hasMore": false
}
```

> **Extracting the task hash:** `task_hash = item['links'][0]['href'].split('/Tasks/')[-1]`

---

### 7. POST Add Task

`POST /projects/{ProjectId}/child/Tasks`

Add a new task to an existing project. Both `ExternalTaskId` and `ElementType` are mandatory.

#### Sample Request Body:

```json
{
  "ExternalTaskId": "Equipment",
  "TaskName": "Equipment",
  "TaskNumber": "Equipment",
  "TaskStartDate": "2026-03-01",
  "TaskFinishDate": "2026-12-31",
  "BillableFlag": true,
  "ChargeableFlag": true,
  "ElementType": "FINANCIAL"
}
```

#### Sample Response (HTTP 201):

```json
{
  "TaskId": 300000012901399,
  "TaskName": "Equipment",
  "TaskNumber": "Equipment",
  "TaskStartDate": "2026-03-01",
  "TaskFinishDate": "2026-12-31",
  "BillableFlag": true,
  "ChargeableFlag": true,
  "ElementType": "FINANCIAL",
  "LowestLevelTask": "Y",
  "ProgressStatusCode": "NOT_STARTED",
  "TaskPercentComplete": 0,
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:00:00.000+00:00",
  "links": [
    {
      "rel": "self",
      "href": "https://air-ibyqjb-test.fa.ocs.oraclecloud.com:443/fscmRestApi/resources/11.13.18.05/projects/300000012903362/child/Tasks/00040000000EACED00057708000110D932339C170000000EACED00057708000110D932339C160000000EACED00057708000110D932339C18FFFFFFFF"
    }
  ]
}
```

---

### 8. GET One Task

`GET /projects/{ProjectId}/child/Tasks/{taskHash}`

Retrieve a single task using the hash from the `self` link.

#### Sample Response:

```json
{
  "TaskId": 100000053088713,
  "TaskName": "Material",
  "TaskNumber": "Material",
  "TaskDescription": "Material costs - REST API validated",
  "TaskStartDate": "2026-03-01",
  "TaskFinishDate": "2056-02-28",
  "BillableFlag": true,
  "ChargeableFlag": true,
  "CapitalizableFlag": false,
  "ElementType": "FINANCIAL",
  "ProgressStatusCode": "NOT_STARTED",
  "TaskPercentComplete": 0,
  "TaskOrganizationName": "Madison-Etairos-Turnkey",
  "ExternalTaskId": "Material",
  "LowestLevelTask": "Y"
}
```

---

### 9. PATCH Update Task

`PATCH /projects/{ProjectId}/child/Tasks/{taskHash}`

Update task attributes. Must use the hash from the `self` link — NOT the integer `TaskId`. Confirmed working (HTTP 200) in live testing.

#### Sample Request Body:

```json
{
  "TaskDescription": "Material procurement, delivery, and site staging",
  "TaskStartDate": "2026-04-01",
  "TaskFinishDate": "2026-09-30"
}
```

#### Sample Response (HTTP 200):

```json
{
  "TaskId": 100000053088713,
  "TaskName": "Material",
  "TaskDescription": "Material procurement, delivery, and site staging",
  "TaskStartDate": "2026-04-01",
  "TaskFinishDate": "2026-09-30",
  "LastUpdateDate": "2026-03-04T11:00:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 10. DELETE Task

`DELETE /projects/{ProjectId}/child/Tasks/{taskHash}`

Delete a task from the project. Confirmed working (HTTP 204) in live testing. Use the hash from the `self` link.

#### Sample Response:

```
HTTP 204 No Content
```

> Cannot delete tasks that have associated cost transactions or billing events.

---

## Project Attachments

> Base: `fscmRestApi/resources/11.13.18.05/projects/{ProjectId}/child/Attachments`

---

### 11. GET Project Attachments

`GET /projects/{ProjectId}/child/Attachments`

Retrieve all attachments on a project.

#### Sample Response (with attachment):

```json
{
  "items": [
    {
      "AttachedDocumentId": 300000012903375,
      "Title": "Project Contract",
      "DatatypeCode": "FILE",
      "FileName": "Contract_2026-ALB-001.pdf",
      "FileSize": 204800,
      "CategoryName": "Miscellaneous",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "CreationDate": "2026-03-04T10:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 12. POST Add Attachment

`POST /projects/{ProjectId}/child/Attachments`

Add a file attachment to a project. Only `DatatypeCode=FILE` is confirmed functional in this environment.

#### Sample Request Body:

```json
{
  "Title": "Project Contract",
  "DatatypeCode": "FILE",
  "FileName": "Contract_2026-ALB-001.pdf",
  "CategoryName": "Miscellaneous"
}
```

#### Sample Response (HTTP 201):

```json
{
  "AttachedDocumentId": 300000012903375,
  "Title": "Project Contract",
  "DatatypeCode": "FILE",
  "FileName": "Contract_2026-ALB-001.pdf",
  "CategoryName": "Miscellaneous",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:00:00.000+00:00"
}
```

---

## Project DFF (Descriptive Flexfields)

> Base: `fscmRestApi/resources/11.13.18.05/projects/{ProjectId}/child/ProjectDFF`

---

### 13. GET Project DFF

`GET /projects/{ProjectId}/child/ProjectDFF`

Retrieve AIR's custom project attributes. The DFF ID in the path is the same as the `ProjectId`.

#### Sample Response:

```json
{
  "items": [
    {
      "ProjectId": 300000012903362,
      "quoteNumber": "Q-2026-ALB-001",
      "contractType": "New Construction",
      "productEstimated": "1250000",
      "certifiedPayroll": "NO",
      "distributionTo": "Albany Branch"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 14. PATCH Update Project DFF

`PATCH /projects/{ProjectId}/child/ProjectDFF/{ProjectId}`

Update AIR's custom DFF attributes. Lookup-type fields (`contractType`, `certifiedPayroll`) require exact valid values from their LOV.

#### Sample Request Body:

```json
{
  "quoteNumber": "Q-2026-ALB-001",
  "contractType": "New Construction",
  "productEstimated": "1250000",
  "certifiedPayroll": "NO",
  "distributionTo": "Albany Branch"
}
```

#### Sample Response (HTTP 200):

```json
{
  "ProjectId": 300000012903362,
  "quoteNumber": "Q-2026-ALB-001",
  "contractType": "New Construction",
  "productEstimated": "1250000",
  "certifiedPayroll": "NO",
  "distributionTo": "Albany Branch"
}
```

---

### 15. GET DFF LOV — Contract Type

`GET /projects/{ProjectId}/child/ProjectDFF/{ProjectId}/lov/LVVO_contractType`

Retrieve valid values for the `contractType` DFF field. **Always query this before PATCHing — free-text values return 400.**

#### Sample Response:

```json
{
  "items": [
    { "Value": "New Construction", "Description": "New Construction", "EnabledFlag": "Y" },
    { "Value": "Renovation",       "Description": "Renovation",       "EnabledFlag": "Y" },
    { "Value": "Service Call - T&M", "Description": "Service Call - T&M", "EnabledFlag": "Y" },
    { "Value": "Service Contract", "Description": "Service Contract", "EnabledFlag": "Y" },
    { "Value": "Service Quoted",   "Description": "Service Quoted",   "EnabledFlag": "Y" }
  ],
  "count": 5,
  "hasMore": false
}
```

> For `certifiedPayroll`: `GET /projects/{ProjectId}/child/ProjectDFF/{ProjectId}/lov/LVVO_certifiedPayroll`
> Returns: `YES` / `NO`

---

## Project Templates

> Base: `fscmRestApi/resources/11.13.18.05/projectTemplates`

---

### 16. GET Project Templates

`GET /projectTemplates`

Retrieve all AIR project templates. 3 templates confirmed in TEST.

#### Sample Response:

```json
{
  "items": [
    {
      "ProjectTemplateId": 300000006296619,
      "ProjectTemplateName": "AIR_Project Template - Etairos",
      "ProjectTemplateNumber": "PT - Etairos - 01",
      "ProjectTemplateStartDate": "2001-01-01",
      "ProjectTemplateEndDate": null,
      "BusinessUnitName": "Etairos",
      "BusinessUnitId": 300000006041156,
      "LegalEntityName": "Etairos HVAC JV, LLC",
      "LegalEntityId": 300000005849073,
      "OwningOrganizationName": "Madison-Etairos-Turnkey",
      "ProjectTypeName": "AIR_Billable Project Type",
      "ProjectTypeId": 300000006296595,
      "ProjectUnitName": "AIR Project Unit",
      "ProjectPlanType": "AIR_Project Plan Type",
      "ProjectCurrencyCode": "USD",
      "InitialProjectStatus": "Active",
      "InitialProjectStatusCode": "ACTIVE",
      "PlanningProjectFlag": true,
      "EnableBudgetaryControlFlag": true,
      "KPINotificationEnabledFlag": true,
      "CreatedBy": "harshit.kabra@aircontrolconcepts.com",
      "CreationDate": "2025-12-19T08:04:29.001+00:00",
      "LastUpdateDate": "2026-01-07T07:05:43+00:00"
    },
    {
      "ProjectTemplateId": 300000006296670,
      "ProjectTemplateName": "AIR_Project Template - CJBS",
      "ProjectTemplateNumber": "PT - C&J BAS - 01",
      "BusinessUnitName": "CJBS",
      "LegalEntityName": "C&J Building Solutions, LLC",
      "ProjectTypeName": "AIR_Billable Project Type",
      "EnableBudgetaryControlFlag": true,
      "PlanningProjectFlag": true
    },
    {
      "ProjectTemplateId": 300000006296695,
      "ProjectTemplateName": "AIR_Indirect Project Template",
      "ProjectTemplateNumber": "AIR_Indirect Project",
      "BusinessUnitName": "AIR Corporate",
      "LegalEntityName": "Air Control Concepts LLC",
      "ProjectTypeName": "AIR_Indirect Project Type",
      "EnableBudgetaryControlFlag": false,
      "PlanningProjectFlag": false
    }
  ],
  "count": 3,
  "hasMore": false
}
```

---

### 17. GET One Project Template

`GET /projectTemplates/{TemplateId}`

#### Sample Response:

Full record with all financial plan settings, currency configuration, burden schedule, and all project flags. See `/projectTemplates` collection for representative field list.

---

### 18. GET Template Tasks

`GET /projectTemplates/{TemplateId}/child/Tasks`

Retrieve the standard tasks defined in a template. These tasks are automatically created on every project that uses this template.

#### Sample Response (Etairos Template):

```json
{
  "items": [
    {
      "TaskId": 300000006296666,
      "TaskName": "Material",
      "TaskNumber": "Material",
      "TaskStartDate": "2001-01-01",
      "TaskFinishDate": "2030-12-31",
      "TransactionStartDate": "2001-01-01",
      "TransactionCompletionDate": "2030-12-31",
      "BillableFlag": true,
      "ChargeableFlag": true,
      "CapitalizableFlag": false,
      "LowestLevelTask": "Y",
      "TaskLevel": 1,
      "TaskSequence": 12500,
      "TaskOrganizationName": "Madison-Etairos-Turnkey",
      "ExternalTaskId": "Material",
      "ExternalParentTaskId": "PT - Etairos - 01"
    },
    {
      "TaskId": 300000006296663,
      "TaskName": "Labor",
      "TaskNumber": "Labor",
      "BillableFlag": true,
      "TaskSequence": 25000
    },
    {
      "TaskId": 300000006296660,
      "TaskName": "Subcontractor",
      "TaskNumber": "Subcontractor",
      "BillableFlag": true,
      "TaskSequence": 50000
    },
    {
      "TaskId": 300000006296639,
      "TaskName": "Admin or Overhead",
      "TaskNumber": "Admin or Overhead",
      "BillableFlag": true,
      "TaskSequence": 100000
    }
  ],
  "count": 4,
  "hasMore": false
}
```

---

## Financial Project Plans

> Base: `fscmRestApi/resources/11.13.18.05/financialProjectPlans`

---

### 19. GET Financial Project Plans

`GET /financialProjectPlans`

Retrieve all financial project plan versions. In TEST, 3 plan versions exist for the 3 template projects.

#### Sample Response:

```json
{
  "items": [
    {
      "PlanVersionId": 300000006296707,
      "ProjectPlanType": "AIR_Project Plan Type",
      "ProjectId": 300000006296695,
      "ProjectNumber": "AIR_Indirect Project",
      "ProjectName": "AIR_Indirect Project Template",
      "PlanVersionStatus": "Current Working",
      "RevenueInProjectCurrency": 0,
      "RevenueInProjectLedgerCurrency": 0
    },
    {
      "PlanVersionId": 300000006296634,
      "ProjectPlanType": "AIR_Project Plan Type",
      "ProjectId": 300000006296619,
      "ProjectNumber": "PT - Etairos - 01",
      "ProjectName": "AIR_Project Template - Etairos",
      "PlanVersionStatus": "Current Working",
      "RevenueInProjectCurrency": 0
    },
    {
      "PlanVersionId": 300000006296682,
      "ProjectPlanType": "AIR_Project Plan Type",
      "ProjectId": 300000006296670,
      "ProjectNumber": "PT - C&J BAS - 01",
      "ProjectName": "AIR_Project Template - CJBS",
      "PlanVersionStatus": "Current Working",
      "RevenueInProjectCurrency": 0
    }
  ],
  "count": 3,
  "hasMore": false
}
```

---

### 20. GET One Financial Plan

`GET /financialProjectPlans/{PlanVersionId}`

Retrieve a specific financial plan version by its `PlanVersionId`.

#### Sample Response:

```json
{
  "PlanVersionId": 300000006296707,
  "ProjectId": 300000006296695,
  "ProjectNumber": "AIR_Indirect Project",
  "ProjectName": "AIR_Indirect Project Template",
  "ProjectPlanType": "AIR_Project Plan Type",
  "ProjectPlanTypeId": 300000006296608,
  "PlanVersionStatus": "Current Working",
  "RevenueInProjectCurrency": 0,
  "RevenueInProjectLedgerCurrency": 0
}
```

---

## Supporting / Reference Endpoints

---

### 21. GET Projects LOV

`GET /projectsLOV`

A lightweight read-only endpoint returning a list of all accessible projects. Unlike `GET /projects`, this LOV may return records even when the user is not a Project Manager or Team Member, making it useful for quick project number lookups.

#### Sample Response:

```json
{
  "items": [
    {
      "ProjectId": 300000012903362,
      "ProjectNumber": "AIR-TEST-001",
      "ProjectName": "AIR TEST",
      "ProjectStartDate": "2026-03-01",
      "ProjectFinishDate": "2056-02-28"
    }
  ],
  "count": 1,
  "hasMore": false,
  "totalResults": 1
}
```

---

### 22. GET Project Roles LOV

`GET /projectRolesLOV`

Retrieve all project roles defined in Oracle Fusion. 18 AIR roles confirmed in TEST. These are the roles that can be assigned to project team members.

#### Sample Response (all 18 roles):

```json
{
  "items": [
    { "ProjectRoleId": 300000006272909, "ProjectRoleName": "Apprentice" },
    { "ProjectRoleId": 3,               "ProjectRoleName": "Award Participant" },
    { "ProjectRoleId": 300000006272900, "ProjectRoleName": "Electrician" },
    { "ProjectRoleId": 300000006272905, "ProjectRoleName": "Engineer" },
    { "ProjectRoleId": 300000006272902, "ProjectRoleName": "Estimator" },
    { "ProjectRoleId": 300000006272906, "ProjectRoleName": "Foreman" },
    { "ProjectRoleId": 4,               "ProjectRoleName": "Grants Administrator" },
    { "ProjectRoleId": 300000006272908, "ProjectRoleName": "Installer" },
    { "ProjectRoleId": 2,               "ProjectRoleName": "Principal Investigator" },
    { "ProjectRoleId": 11,              "ProjectRoleName": "Project Administrator" },
    { "ProjectRoleId": 300000006272904, "ProjectRoleName": "Project Coordinator" },
    { "ProjectRoleId": 1,               "ProjectRoleName": "Project Manager" },
    { "ProjectRoleId": 10,              "ProjectRoleName": "Project Participant" },
    { "ProjectRoleId": 300000006272903, "ProjectRoleName": "Sales Lead" },
    { "ProjectRoleId": 12,              "ProjectRoleName": "Staffing Owner" },
    { "ProjectRoleId": 300000006272907, "ProjectRoleName": "Supritendent" },
    { "ProjectRoleId": 13,              "ProjectRoleName": "Team Member" },
    { "ProjectRoleId": 300000006272901, "ProjectRoleName": "Technician" }
  ],
  "count": 18,
  "hasMore": false
}
```

---

### 23. GET Project Budgets

`GET /projectBudgets`

Retrieve project budget versions. Returns 0 records in TEST as no budgets have been entered.

#### Sample Response:

```json
{
  "items": [],
  "count": 0,
  "hasMore": false
}
```

---

### 24. GET Project Billing Events

`GET /projectBillingEvents`

Retrieve project billing events. Returns 0 records in TEST as no billing has been configured.

#### Sample Response:

```json
{
  "items": [],
  "count": 0,
  "hasMore": false
}
```

---

### 25. GET Project Costs

`GET /projectCosts`

Retrieve project cost transactions. Returns 0 records in TEST as no cost transactions have been entered.

#### Sample Request (filtered):

```
GET /projectCosts?q=ProjectNumber=2026-ALB-001&limit=10
```

#### Sample Response:

```json
{
  "items": [],
  "count": 0,
  "hasMore": false
}
```

---

### 26. GET Project Resource Requests

`GET /projectResourceRequests`

Retrieve open resource requests for staffing. Returns 0 records in TEST as no resource requests have been created.

#### Sample Response:

```json
{
  "items": [],
  "count": 0,
  "hasMore": false
}
```
