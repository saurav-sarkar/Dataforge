# DataForge AI — Oracle Fusion Endpoints Build Playbook
# Project Settings > Connections > Target ERP Endpoints

---

## 1. Overview

### What We're Building
The **Connections** sub-section of Project Settings needs to dynamically display endpoint configuration pages based on the project's assigned Target ERP Systems. When a project has "Oracle Fusion" as its target system, a page titled **"Oracle Fusion Endpoints"** appears. If a project targets SAP S/4HANA, that system's endpoint page appears instead. If a project has **multiple** target systems, each gets its own page/tab.

For each Target ERP system, the page shows:
1. **Module → Entity → Sub-Entity hierarchy** with endpoint counts per node
2. **CRUD for endpoint configurations** per entity/sub-entity
3. **API Credentials** scoped to this project + ERP system
4. **Connection testing** for both endpoints and credentials

### What Already Exists

| Layer | Component | Status | Notes |
|-------|-----------|--------|-------|
| **Backend Model** | `OracleFusionEndpoint` (8 tables) | Complete | `src/models/oracle_fusion_models.py` — Full endpoint, schema, load, test, validation, reference data |
| **Backend Model** | `OracleAPIConfig` | Complete | `src/models/oracle_models.py` — Credentials with encrypted secrets |
| **Backend Model** | `ProjectERPSystem` | Complete | `src/models/platform_models.py` — Junction: project ↔ ERP system (multi-select) |
| **Backend Model** | `ERPSystem / ERPModule / EntityType` | Complete | `src/models/organization_models.py` — Global catalog with hierarchy |
| **Backend API** | `oracle_fusion_endpoints.py` | Complete | Full CRUD + schema extraction + load orchestration + validation + reference data |
| **Backend API** | `oracle_configs.py` | Complete | CRUD + test-connection + authenticate + metadata |
| **Backend Service** | `OracleFusionService` | Complete | Business logic for endpoints |
| **Backend Service** | `OracleConfigService` | Complete | Business logic for configs with credential encryption |
| **Frontend** | `ConnectionsSection` | Partial | Hardcoded "Oracle Fusion Endpoints" — no dynamic ERP detection |
| **Frontend** | `oracleFusionApi` | Complete | `project-api.ts` — API client for endpoints |
| **Frontend** | `oracleConfigsApi` | Partial | API client for configs — **CORS issue** with trailing slash |
| **Frontend Hooks** | `useOracleEndpoints`, `useOracleConfigs` | Complete | `useProjectData.ts` |
| **Frontend Hooks** | `useProjectERPSystems` | Complete | Queries project's assigned ERP systems |

### Console Errors (from `frontend-console.log`)

| # | Error | Root Cause | Fix Required |
|---|-------|-----------|-------------|
| 1 | **CORS on `oracle-configs/?project_id=...`** | Trailing slash before query string → 307 redirect → CORS block | Fix URL in `oracleConfigsApi.list()` or backend `redirect_slashes` |
| 2 | **500 on `decisions/decisions?decision_type=project_deletion`** | Double prefix in decisions router + possible enum mismatch | Fix decisions router prefix OR fix frontend URL |
| 3 | **`DialogContent` missing `aria-describedby`** | Radix Dialog requires description for accessibility | Add `DialogDescription` or `aria-describedby={undefined}` |
| 4 | **Select controlled/uncontrolled switch** | Value prop switching between defined and undefined | Ensure `value` is always `""` not `undefined` |
| 5 | **Message channel errors** | Browser extension (not our code) | Ignore |

---

## 2. Architecture Design

### 2.1 Data Model Relationships

```
Project (projects)
  │
  ├──▸ ProjectERPSystem (project_erp_systems)  ← junction: which ERPs this project targets
  │       │
  │       └──▸ ERPSystem (erp_systems)  ← e.g. "Oracle Fusion", "SAP S/4HANA"
  │               │
  │               └──▸ ERPModule (erp_modules)  ← e.g. "Financials", "HCM", "SCM"
  │                       │
  │                       └──▸ EntityType (entity_types)  ← e.g. "Suppliers", "Employees"
  │                               │
  │                               └──▸ EntityType (children)  ← e.g. "Supplier Sites", "Supplier Contacts"
  │
  ├──▸ OracleFusionEndpoint (oracle_fusion_endpoints)
  │       ├── erp_system_id  ← FK to erp_systems
  │       ├── erp_module_id  ← FK to erp_modules
  │       ├── entity_type_id ← FK to entity_types
  │       └── project_id     ← ⚠️ MISSING — needs to be added
  │
  └──▸ OracleAPIConfig (oracle_api_configs)
          ├── entity_type    ← string (not FK)
          └── project_id     ← ⚠️ NOT A COLUMN YET — frontend passes it but backend doesn't filter by it
```

### 2.2 Key Gap: `project_id` on Endpoints

The `OracleFusionEndpoint` model has `erp_system_id`, `erp_module_id`, `entity_type_id` — but **NO `project_id`**. This means endpoints are currently **global** (shared across all projects).

**Design Decision Required:**

| Option | Approach | Pros | Cons |
|--------|----------|------|------|
| **A: Add `project_id` to `OracleFusionEndpoint`** | Each project gets its own endpoint configs | Clean isolation, per-project customization | Data duplication if endpoints are shared |
| **B: Junction table `project_oracle_endpoints`** | Many-to-many: projects share endpoint templates | No duplication, template reuse | Complex queries, harder to customize per-project |
| **C: Project-scoped endpoint overrides** | Global endpoints + per-project override table | Template + customization | Most complex, two-table lookups |

**Recommended: Option A** — Add `project_id` to `OracleFusionEndpoint`. Each project owns its endpoint configurations. This matches the real-world pattern where each Oracle Fusion project has unique endpoint URLs, credentials, and field mappings. Endpoint templates can be seeded from the global catalog.

### 2.3 UI Architecture

```
ProjectSettingsPanel
├── Left Sub-nav
│   ├── Connections     ← currently hardcoded, needs to be dynamic
│   ├── Rules
│   ├── Team
│   └── Quality
│
└── Right Content (when Connections is selected)
    │
    ├── [Dynamic Sub-tabs based on project's target ERP systems]
    │   ├── "Oracle Fusion Endpoints"     ← if Oracle Fusion is a target
    │   ├── "SAP S/4HANA Endpoints"       ← if SAP is a target (future)
    │   └── (one tab per target ERP system)
    │
    └── Tab Content (for Oracle Fusion):
        │
        ├── API Credentials Section
        │   ├── List of OracleAPIConfig entries for this project
        │   ├── [+ Add Credential] button
        │   ├── Each credential: name, environment, base_url, auth_type, test button
        │   └── CRUD dialog for adding/editing credentials
        │
        └── Endpoint Configuration by Module
            │
            ├── Accordion: Module "Financials (FIN)"
            │   ├── Header: module name + total endpoint count badge
            │   ├── Entity: "Suppliers" — 3 endpoints configured
            │   │   ├── Sub-Entity: "Supplier Sites" — 1 endpoint
            │   │   ├── Sub-Entity: "Supplier Contacts" — 1 endpoint
            │   │   └── Sub-Entity: "Supplier Bank Accounts" — 1 endpoint
            │   ├── Entity: "Customers" — 2 endpoints configured
            │   │   ├── Sub-Entity: "Customer Sites" — 1 endpoint
            │   │   └── Sub-Entity: "Customer Contacts" — 1 endpoint
            │   └── [+ Add Endpoint] per entity/sub-entity
            │
            ├── Accordion: Module "HCM"
            │   ├── Entity: "Workers" — 1 endpoint
            │   └── Entity: "Assignments" — 0 endpoints
            │
            └── Accordion: Module "SCM / FSCM"
                ├── Entity: "Purchase Orders" — 1 endpoint
                └── Entity: "Items" — 0 endpoints
```

### 2.4 Dynamic ERP Tab Detection Logic

```
1. Fetch project's target ERP systems:  useProjectERPSystems(projectId)
2. For each ERP system returned:
   a. Create a sub-tab: "{system_name} Endpoints"
   b. Fetch that ERP system's modules:  useERPModules({ erp_system_id })
   c. For each module, fetch entity types:  useEntityTypes({ erp_module_id })
   d. For each entity type, count endpoints:  filter OracleFusionEndpoints by entity_type_id + project_id
3. If no target ERP systems assigned → show "No target systems configured" message
```

---

## 3. Database Changes

### 3.1 Add `project_id` to `oracle_fusion_endpoints`

```sql
-- Migration: YYYYMMDD_0031_add_project_id_to_oracle_fusion_endpoints.py

ALTER TABLE oracle_fusion_endpoints
    ADD COLUMN project_id UUID REFERENCES projects(id) ON DELETE SET NULL;

CREATE INDEX ix_oracle_fusion_endpoints_project_id
    ON oracle_fusion_endpoints(project_id);

-- Composite index for project + entity lookups
CREATE INDEX ix_oracle_fusion_endpoints_project_entity
    ON oracle_fusion_endpoints(project_id, entity_type_id);
```

### 3.2 Add `project_id` to `oracle_api_configs` (if not already present)

Check if `oracle_api_configs` already has a `project_id` column. From the model inspection, it does NOT. The frontend sends `project_id` as a query param but the backend doesn't filter by it.

```sql
ALTER TABLE oracle_api_configs
    ADD COLUMN project_id UUID REFERENCES projects(id) ON DELETE SET NULL;

CREATE INDEX ix_oracle_api_configs_project_id
    ON oracle_api_configs(project_id);
```

### 3.3 Migration Chain

Current: `_0028 → _0029 → _0030`
New: `_0030 → _0031` (add project_id to both endpoint and config tables)

---

## 4. Backend Changes

### 4.1 Model Updates

**`src/models/oracle_fusion_models.py` — OracleFusionEndpoint:**
```python
# Add project_id field
project_id: Mapped[Optional[UUID]] = mapped_column(
    PGUUID(as_uuid=True),
    ForeignKey("projects.id", ondelete="SET NULL"),
    nullable=True,
    index=True
)

# Add relationship
project: Mapped[Optional["Project"]] = relationship(
    "Project", foreign_keys=[project_id], lazy="joined"
)
```

**`src/models/oracle_models.py` — OracleAPIConfig:**
```python
# Add project_id column
project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
```

### 4.2 Schema Updates

**`schemas/oracle_fusion_schemas.py`:**
- Add `project_id: Optional[str] = None` to `OracleFusionEndpointCreate`
- Add `project_id: Optional[str] = None` to `OracleFusionEndpointResponse`
- Add `project_id: Optional[str] = None` to filter params

**`schemas/oracle_config_schemas.py`:**
- Add `project_id: Optional[str] = None` to `OracleAPIConfigCreate`
- Add `project_id: Optional[str] = None` to `OracleAPIConfigResponse`
- Add `project_id` query parameter to list endpoint

### 4.3 Service Updates

**`services/oracle_fusion_service.py` — `list_endpoints()`:**
- Add `project_id` filter parameter
- Apply `WHERE project_id = :project_id` when provided

**`services/oracle_config_service.py` — `list_configs()`:**
- Add `project_id` filter parameter
- Apply `WHERE project_id = :project_id` when provided

### 4.4 Endpoint Updates

**`api/v1/endpoints/oracle_fusion_endpoints.py`:**
- Add `project_id: Optional[str] = Query(None)` to list endpoint
- Pass through to service layer

**`api/v1/endpoints/oracle_configs.py`:**
- Add `project_id: Optional[str] = Query(None)` to list endpoint
- Pass through to service layer

### 4.5 New Endpoint: Endpoint Summary by Module/Entity (convenience API)

```python
# GET /api/v1/oracle-fusion/endpoints/summary?project_id={id}
# Returns endpoint counts grouped by module → entity → sub-entity

@router.get("/endpoints/summary")
async def get_endpoint_summary(
    project_id: str = Query(...),
    db: AsyncSession = Depends(get_platform_db)
):
    """
    Returns a hierarchical summary of configured endpoints:
    {
        "project_id": "...",
        "erp_system": { "id": "...", "name": "Oracle Fusion" },
        "modules": [
            {
                "module_id": "...",
                "module_name": "Financials",
                "module_code": "FIN",
                "total_endpoints": 5,
                "entities": [
                    {
                        "entity_type_id": "...",
                        "entity_name": "Suppliers",
                        "entity_code": "SUPPLIERS",
                        "endpoint_count": 3,
                        "sub_entities": [
                            {
                                "entity_type_id": "...",
                                "entity_name": "Supplier Sites",
                                "endpoint_count": 1
                            }
                        ]
                    }
                ]
            }
        ]
    }
    """
```

---

## 5. Frontend Changes

### 5.1 ConnectionsSection Refactor

**Current (hardcoded):**
```tsx
function ConnectionsSection({ projectId }: { projectId: string }) {
  // Always shows "Oracle Fusion Endpoints" regardless of target system
}
```

**New (dynamic ERP tabs):**
```tsx
function ConnectionsSection({ projectId }: { projectId: string }) {
  const { data: projectErpSystems, isLoading } = useProjectERPSystems(projectId);

  if (isLoading) return <Skeleton />;

  const erpSystems = projectErpSystems ?? [];

  if (erpSystems.length === 0) {
    return <EmptyState message="No target ERP systems configured for this project." />;
  }

  // Single ERP system → no sub-tabs needed, show directly
  // Multiple ERP systems → show sub-tabs (one per target system)
  return (
    <div>
      {erpSystems.length > 1 && <ERPSystemTabs systems={erpSystems} />}
      {/* Render the active ERP system's endpoint page */}
      <ERPEndpointsPage projectId={projectId} erpSystem={activeSystem} />
    </div>
  );
}
```

### 5.2 New Component: `ERPEndpointsPage`

Renders the full endpoint page for a single target ERP system:

```tsx
function ERPEndpointsPage({ projectId, erpSystem }) {
  return (
    <div className="space-y-6">
      {/* Section 1: API Credentials */}
      <APICredentialsSection projectId={projectId} erpSystemId={erpSystem.id} />

      {/* Section 2: Endpoint Configuration by Module */}
      <EndpointsByModuleSection projectId={projectId} erpSystemId={erpSystem.id} />
    </div>
  );
}
```

### 5.3 New Component: `APICredentialsSection`

Replaces the current hardcoded credentials display with a full CRUD experience:

```tsx
function APICredentialsSection({ projectId, erpSystemId }) {
  // List credentials for this project
  // [+ Add Credential] button opens dialog
  // Each credential card: name, env, url, auth_type, test button, edit/delete actions
  // Add/Edit dialog with form fields:
  //   - config_name, environment (DEV/UAT/PROD), base_url
  //   - auth_type (OAUTH/BASIC/TOKEN)
  //   - Conditional fields based on auth_type:
  //     BASIC: username, password
  //     OAUTH: client_id, client_secret, auth_url, scope
  //     TOKEN: token
  //   - Test connection button in dialog
}
```

### 5.4 New Component: `EndpointsByModuleSection`

Shows the module → entity → sub-entity accordion with endpoint counts:

```tsx
function EndpointsByModuleSection({ projectId, erpSystemId }) {
  // Fetch modules for this ERP system
  // Fetch endpoint summary for this project
  // Render accordion per module
  //   Each module expands to show entities
  //   Each entity shows endpoint count + expand to see sub-entities
  //   [+ Configure Endpoint] button per entity/sub-entity
  //   Clicking an entity opens endpoint detail/editor
}
```

### 5.5 New Component: `EndpointConfigDialog`

Dialog for creating/editing an endpoint configuration:

```tsx
function EndpointConfigDialog({ projectId, entityTypeId, endpoint? }) {
  // Form fields:
  //   - endpoint_code (auto-generated from entity), endpoint_name
  //   - protocol: REST / SOAP
  //   - REST: rest_endpoint_url, rest_method (GET/POST/PUT/PATCH)
  //   - SOAP: soap_service_url, soap_operation, soap_namespace
  //   - clientdata_table_name, clientdata_schema_name
  //   - field_mappings (JSON editor or key-value pairs)
  //   - batch_size, timeout_seconds
  //   - load_sequence
  //   - is_active, is_test_mode toggles
  //   - Test button
}
```

### 5.6 New Types

```typescript
// project-types.ts additions

export interface EndpointSummaryResponse {
  project_id: string;
  erp_system: { id: string; name: string; system_code: string };
  modules: EndpointModuleSummary[];
}

export interface EndpointModuleSummary {
  module_id: string;
  module_name: string;
  module_code: string;
  total_endpoints: number;
  entities: EndpointEntitySummary[];
}

export interface EndpointEntitySummary {
  entity_type_id: string;
  entity_name: string;
  entity_code: string;
  endpoint_count: number;
  endpoints: OracleFusionEndpointResponse[];
  sub_entities: EndpointEntitySummary[];
}
```

### 5.7 New/Updated Hooks

```typescript
// useProjectData.ts additions

export function useEndpointSummary(projectId: string, erpSystemId?: string) {
  return useQuery({
    queryKey: ['endpointSummary', projectId, erpSystemId],
    queryFn: () => oracleFusionApi.getEndpointSummary(projectId, erpSystemId),
    enabled: !!projectId,
  });
}

// CRUD mutations for oracle configs
export function useCreateOracleConfig() { ... }
export function useUpdateOracleConfig() { ... }
export function useDeleteOracleConfig() { ... }

// CRUD mutations for oracle fusion endpoints
export function useCreateOracleEndpoint() { ... }
export function useUpdateOracleEndpoint() { ... }
export function useDeleteOracleEndpoint() { ... }
```

### 5.8 Updated API Client

```typescript
// project-api.ts additions

export const oracleFusionApi = {
  // ... existing methods ...

  /** GET /api/v1/oracle-fusion/endpoints/summary?project_id={id} */
  getEndpointSummary: (projectId: string, erpSystemId?: string) =>
    request<EndpointSummaryResponse>(
      `/api/v1/oracle-fusion/endpoints/summary${qs({ project_id: projectId, erp_system_id: erpSystemId })}`
    ),

  /** POST /api/v1/oracle-fusion/endpoints — Create new endpoint */
  createEndpoint: (data: OracleFusionEndpointCreate) =>
    request<OracleFusionEndpointResponse>('/api/v1/oracle-fusion/endpoints', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** PUT /api/v1/oracle-fusion/endpoints/{id} — Update endpoint */
  updateEndpoint: (id: string, data: Partial<OracleFusionEndpointCreate>) =>
    request<OracleFusionEndpointResponse>(`/api/v1/oracle-fusion/endpoints/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/oracle-fusion/endpoints/{id} */
  deleteEndpoint: (id: string) =>
    request<void>(`/api/v1/oracle-fusion/endpoints/${id}`, { method: 'DELETE' }),
};

export const oracleConfigsApi = {
  // ... existing methods ...

  /** POST /api/v1/oracle-configs — Create new config */
  create: (data: OracleAPIConfigCreate) =>
    request<OracleAPIConfigResponse>('/api/v1/oracle-configs', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** PUT /api/v1/oracle-configs/{id} — Update config */
  update: (id: string, data: Partial<OracleAPIConfigCreate>) =>
    request<OracleAPIConfigResponse>(`/api/v1/oracle-configs/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
};
```

---

## 6. Console Error Fixes

### 6.1 CORS on `oracle-configs` (Trailing Slash)

**File:** `frontend/src/lib/project-api.ts`
**Issue:** The `oracleConfigsApi.list()` call generates `/api/v1/oracle-configs?project_id=...` which is correct in the code, but the Vite proxy or browser may be adding a trailing slash. Check the Vite config for `rewrite` rules.

**Alternative fix:** Configure FastAPI to not redirect slashes:
```python
# In main.py or app creation
app = FastAPI(redirect_slashes=False)
```

Or ensure the frontend `qs()` helper never produces a trailing slash:
```typescript
// Already correct in code: `/api/v1/oracle-configs${qs(params)}`
// If still seeing slash, check Vite proxy config
```

### 6.2 Decisions 500 Error

**Root cause:** Double prefix in decisions router.
- `api/v1/endpoints/decisions.py` line 27: `router = APIRouter(prefix="/decisions")`
- `api/v1/router.py` line 295-299: `api_router.include_router(decisions.router, prefix="/decisions")`
- Result: `/api/v1/decisions/decisions` (double prefix)

**Fix option A:** Remove prefix from `decisions.py`:
```python
router = APIRouter(tags=["Decisions"])  # No prefix
```

**Fix option B:** Remove prefix from `router.py`:
```python
api_router.include_router(decisions.router, tags=["Governance - Decisions"])  # No extra prefix
```

**Note:** Frontend currently matches the double prefix, so both sides need to change together, OR leave it as-is and only fix the 500 (likely a missing DecisionType enum value `project_deletion`).

### 6.3 DialogContent Missing Description

**Fix:** Add `DialogDescription` to all `DialogContent` components:
```tsx
<DialogContent>
  <DialogHeader>
    <DialogTitle>Title</DialogTitle>
    <DialogDescription>Description text</DialogDescription>
  </DialogHeader>
  ...
</DialogContent>
```

Or use the `aria-describedby={undefined}` approach if no description is needed:
```tsx
<DialogContent aria-describedby={undefined}>
```

### 6.4 Select Controlled/Uncontrolled

**Fix:** Ensure all `<Select>` components always have a defined `value` prop:
```tsx
// Bad: value can be undefined
<Select value={someState}>

// Good: always provide a string
<Select value={someState ?? ""}>
```

---

## 7. Implementation Plan (Step-by-Step)

### Phase 0: Fix Console Errors (Quick Wins)
1. Fix CORS trailing slash issue in `oracle-configs` URL
2. Fix decisions 500 error (add `project_deletion` to DecisionType enum OR fix double prefix)
3. Add `DialogDescription` to all Dialogs
4. Fix controlled/uncontrolled Select components

### Phase 1: Database + Backend Foundation
1. Create Alembic migration `_0031`: Add `project_id` to `oracle_fusion_endpoints` and `oracle_api_configs`
2. Update `OracleFusionEndpoint` model with `project_id` field + relationship
3. Update `OracleAPIConfig` model with `project_id` field
4. Update Pydantic schemas for both (create, response, filters)
5. Update `OracleFusionService.list_endpoints()` to filter by `project_id`
6. Update `OracleConfigService.list_configs()` to filter by `project_id`
7. Add `project_id` query param to both list API endpoints
8. Create new endpoint: `GET /api/v1/oracle-fusion/endpoints/summary`
9. Test: verify filtering works via curl/Swagger

### Phase 2: Frontend — Dynamic ERP Tab Detection
1. Refactor `ConnectionsSection` to use `useProjectERPSystems()`
2. Show dynamic sub-tabs based on assigned ERP systems
3. Handle empty state (no target systems)
4. Handle single vs. multiple target systems (skip sub-tabs for single)

### Phase 3: Frontend — API Credentials CRUD
1. Add `useCreateOracleConfig`, `useUpdateOracleConfig`, `useDeleteOracleConfig` hooks
2. Build `APICredentialsSection` component with list + add/edit/delete
3. Build `CredentialDialog` component (form for config fields)
4. Auth-type conditional fields (BASIC → username/password, OAUTH → client_id/secret/auth_url)
5. Test connection button in dialog
6. Wire up to `ConnectionsSection`

### Phase 4: Frontend — Module/Entity Endpoint Hierarchy
1. Add `useEndpointSummary` hook
2. Build `EndpointsByModuleSection` with accordion per module
3. Show entity → sub-entity hierarchy with endpoint counts
4. Add endpoint count badges
5. Add [+ Configure Endpoint] buttons per entity/sub-entity

### Phase 5: Frontend — Endpoint CRUD Dialog
1. Build `EndpointConfigDialog` component
2. Add `useCreateOracleEndpoint`, `useUpdateOracleEndpoint`, `useDeleteOracleEndpoint` hooks
3. Protocol toggle (REST/SOAP) with conditional fields
4. Field mapping editor (JSON or key-value UI)
5. Batch/timeout configuration
6. Test endpoint button
7. Wire up to module/entity section

### Phase 6: Integration Testing & Polish
1. Full E2E flow: create project → assign target ERP → configure credentials → add endpoints → test
2. Verify dynamic tab switching with multiple ERP systems
3. Ensure endpoint counts update in real-time after CRUD
4. Error handling for all API calls
5. Loading states and skeleton screens
6. TypeScript strict mode compliance (`tsc -b`)
7. Remove any unused imports

---

## 8. File Change Map

### New Files
| File | Purpose |
|------|---------|
| `migrations/versions/YYYYMMDD_0031_add_project_id_to_endpoints.py` | Migration: add project_id to endpoints + configs |
| `frontend/src/components/project-settings/ERPEndpointsPage.tsx` | Main endpoint page per ERP system |
| `frontend/src/components/project-settings/APICredentialsSection.tsx` | Credentials list + CRUD |
| `frontend/src/components/project-settings/EndpointsByModuleSection.tsx` | Module → Entity accordion |
| `frontend/src/components/project-settings/EndpointConfigDialog.tsx` | Endpoint create/edit dialog |
| `frontend/src/components/project-settings/CredentialDialog.tsx` | Credential create/edit dialog |

### Modified Files
| File | Changes |
|------|---------|
| `src/models/oracle_fusion_models.py` | Add `project_id` column + relationship to `OracleFusionEndpoint` |
| `src/models/oracle_models.py` | Add `project_id` column to `OracleAPIConfig` |
| `schemas/oracle_fusion_schemas.py` | Add `project_id` to Create/Response schemas |
| `schemas/oracle_config_schemas.py` | Add `project_id` to Create/Response schemas |
| `services/oracle_fusion_service.py` | Add `project_id` filter to `list_endpoints()`, add `get_endpoint_summary()` |
| `services/oracle_config_service.py` | Add `project_id` filter to `list_configs()` |
| `api/v1/endpoints/oracle_fusion_endpoints.py` | Add `project_id` query param, add summary endpoint |
| `api/v1/endpoints/oracle_configs.py` | Add `project_id` query param |
| `frontend/src/pages/ProjectsPage.tsx` | Refactor `ConnectionsSection` to dynamic ERP detection |
| `frontend/src/lib/project-api.ts` | Add CRUD methods to `oracleFusionApi` and `oracleConfigsApi`, fix URLs |
| `frontend/src/lib/project-types.ts` | Add `EndpointSummaryResponse` and related types |
| `frontend/src/hooks/useProjectData.ts` | Add CRUD mutation hooks, endpoint summary hook |

### Console Error Fixes
| File | Fix |
|------|-----|
| `frontend/src/lib/project-api.ts` | Fix CORS trailing slash (if applicable) |
| `api/v1/endpoints/decisions.py` OR `api/v1/router.py` | Fix double prefix |
| Various `Dialog` components | Add `DialogDescription` |
| Various `Select` components | Fix controlled/uncontrolled |

---

## 9. Key Design Decisions

### Q: Should endpoints be project-scoped or global?
**A: Project-scoped.** Each Oracle Fusion project typically has unique endpoint URLs (different Oracle Cloud instances), unique field mappings (different source data), and unique credentials. Making endpoints project-scoped with `project_id` is the cleanest approach.

### Q: How do we handle the tab naming?
**A: Dynamic from `project_erp_systems` data.** The tab label is `{system_name} Endpoints`. This automatically adapts if the ERP system is renamed or if additional systems are added.

### Q: What if an entity has no endpoints yet?
**A: Show it with count 0 and a "Configure" button.** The hierarchy comes from the global `entity_types` catalog (filtered by the ERP system's modules). Even unconfigured entities appear in the tree so the user can configure them.

### Q: Where do credentials belong — per project or per project + ERP system?
**A: Per project for now.** Most projects target a single Oracle Fusion instance. If needed later, we can add `erp_system_id` to `oracle_api_configs` for multi-system credential isolation. For now, `project_id` is sufficient.

### Q: Do we need real-time endpoint count updates?
**A: Yes — use React Query cache invalidation.** After any endpoint CRUD operation, invalidate the endpoint summary query to refresh counts in the module accordion.

---

## 10. Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| Migration affects existing endpoint data | `project_id` is nullable, existing rows keep NULL |
| Breaking the existing `ConnectionsSection` | Feature-flag: fall back to old UI if no ERP systems assigned |
| CORS issues with new API calls | Verify all URLs have no trailing slashes before query strings |
| `tsc -b` build failures | Run `tsc -b` after every file change, check unused imports |
| Docker build failures | Test Docker build before committing |
| Git Commit Comments | Do Not Include Co-Authored-by comments |
