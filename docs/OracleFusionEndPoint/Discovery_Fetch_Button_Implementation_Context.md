# Discovery "Fetch Endpoints" Button — Implementation Context

> **Saved:** 2026-02-09 | **Purpose:** Context for Claude Code to implement the Fetch mechanism

---

## What the User Wants

Add a **"Fetch Endpoints"** button to the **Project > Settings > Connections** page (ERPEndpointsPane component) that triggers Oracle Fusion endpoint discovery. When clicked, it opens a dialog where the user selects an Oracle credential, starts discovery, sees progress, and gets results committed to the endpoint repository.

---

## What Already Exists (100% Complete — DO NOT Recreate)

### Backend (All 10 files exist, fully implemented)

| File | Lines | Purpose |
|------|-------|---------|
| `src/models/discovery_models.py` | 198 | DiscoveryRun + DiscoveryRunResult SQLAlchemy models |
| `schemas/oracle_discovery_schemas.py` | 210 | Pydantic schemas (StartDiscoveryRequest, responses, etc.) |
| `services/oracle_discovery_service.py` | 649 | Orchestrator: start/execute/review/commit |
| `services/oracle_rest_discoverer.py` | 327 | REST /describe 3-pass discovery |
| `services/oracle_soap_discoverer.py` | 279 | SOAP ServiceCatalog discovery |
| `services/oracle_classifier.py` | 232 | Resource → module/entity classification |
| `services/oracle_diff_engine.py` | 272 | Diff against existing endpoint repo |
| `src/workers/oracle_discovery_worker.py` | 104 | Celery async task |
| `api/v1/endpoints/oracle_discovery.py` | 361 | 11 FastAPI endpoints under /api/v1/oracle-discovery/ |
| `migrations/versions/20260209_0033_*` | 400 | Migration for discovery_runs + discovery_run_results tables |

**Backend API Endpoints (all working):**
```
POST   /api/v1/oracle-discovery/runs                          — Start discovery
GET    /api/v1/oracle-discovery/runs                          — List runs
GET    /api/v1/oracle-discovery/runs/{run_id}                 — Get run detail
POST   /api/v1/oracle-discovery/runs/{run_id}/cancel          — Cancel
GET    /api/v1/oracle-discovery/runs/{run_id}/results         — Get results
GET    /api/v1/oracle-discovery/runs/{run_id}/results/summary — Summary stats
PATCH  /api/v1/oracle-discovery/runs/{run_id}/results/{id}    — Review single
POST   /api/v1/oracle-discovery/runs/{run_id}/results/bulk-review — Bulk review
POST   /api/v1/oracle-discovery/runs/{run_id}/commit          — Commit approved
GET    /api/v1/oracle-discovery/runs/{run_id}/diff-report     — Diff report
POST   /api/v1/oracle-discovery/preview                       — Preview/dry-run
```

### Frontend API + Hooks (All exist, fully implemented)

| File | Lines | Purpose |
|------|-------|---------|
| `frontend/src/lib/oracle-discovery-api.ts` | 235 | Axios-based API client with all types |
| `frontend/src/hooks/useOracleDiscovery.ts` | 191 | React Query hooks for all discovery operations |

**Available Hooks (import from `@/hooks/useOracleDiscovery`):**
- `useStartDiscovery()` — mutation, calls `discoveryApi.startRun(data)`
- `useDiscoveryRunPolling(runId, isActive)` — query, polls every 3s
- `useDiscoveryRuns(params)` — query, list runs
- `useDiscoveryRun(runId)` — query, single run
- `useCancelDiscovery()` — mutation
- `useDiscoveryResults(runId, params)` — query
- `useDiscoverySummary(runId)` — query
- `useReviewResult()` — mutation
- `useBulkReview()` — mutation
- `useCommitDiscovery()` — mutation
- `useDiscoveryDiffReport(runId)` — query
- `useDiscoveryPreview()` — mutation

**Key Types (from `@/lib/oracle-discovery-api`):**
```typescript
StartDiscoveryRequest {
  project_id: string;
  pod_base_url: string;          // from config.instance_url
  discovery_type?: string;       // "rest" | "soap" | "both"
  rest_version?: string;
  auth_type?: string;            // "BASIC" | "OAUTH" | "TOKEN"
  username?: string;
  password?: string;
  oracle_config_id?: string;     // UUID of saved credential
  erp_system_id?: string;
  throttle?: Partial<ThrottleConfig>;
  initiated_by?: string;
}

DiscoveryRun {
  id: string;
  status: string;                // "pending"|"in_progress"|"completed"|"failed"|"cancelled"
  status_message: string | null;
  progress_pct: number;          // 0-100
  total_resources_found: number;
  new_resources: number;
  updated_resources: number;
  unchanged_resources: number;
  deprecated_resources: number;
  errors_count: number;
  started_at: string | null;
  completed_at: string | null;
  duration_seconds: number | null;
  // ... more fields
}
```

---

## What Needs to Be Built (Frontend Only)

### 1. NEW FILE: `frontend/src/components/project-settings/DiscoveryDialog.tsx`

A dialog component (~200 lines) with this flow:

**Step 1 — Configure:**
- Dropdown to select Oracle credential (from `configs` prop, type `OracleAPIConfigResponse[]`)
- Auto-select if only 1 credential
- Discovery type: REST / SOAP / Both (default: REST)
- Optional REST API version override input
- "Start Discovery" button

**Step 2 — Progress (after start):**
- Progress bar showing `progress_pct` (0-100)
- Status message from `status_message`
- Current status badge (e.g., "Discovering REST...", "Classifying...")
- Cancel button
- Uses `useDiscoveryRunPolling(runId, true)` for 3s auto-refresh

**Step 3 — Complete:**
- Summary: X new, Y updated, Z unchanged endpoints found
- Duration display
- "Close" button (invalidates oracleEndpoints query to refresh list)

**Step 4 — Error:**
- Error message display
- "Retry" button

**Props:**
```typescript
interface DiscoveryDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectId: string;
  configs: OracleAPIConfigResponse[];
}
```

**Key imports needed:**
```typescript
import { useStartDiscovery, useDiscoveryRunPolling, useCancelDiscovery } from '@/hooks/useOracleDiscovery';
import type { StartDiscoveryRequest, DiscoveryRun } from '@/lib/oracle-discovery-api';
```

### 2. MODIFY: `frontend/src/pages/ProjectsPage.tsx`

**Location:** `ERPEndpointsPane` component (lines 1152-1469)

**Changes:**

a) **Add imports** (top of file):
```typescript
import { DiscoveryDialog } from '@/components/project-settings/DiscoveryDialog';
import { Radar } from 'lucide-react';  // or Download icon for "Fetch"
```

b) **Add state** (in ERPEndpointsPane, ~line 1173):
```typescript
const [discoveryOpen, setDiscoveryOpen] = useState(false);
```

c) **Add "Fetch Endpoints" button** next to the Endpoints heading (~lines 1328-1333).

**IMPORTANT:** The button should only be enabled if at least one Oracle Fusion Credential has `last_test_status === 'SUCCESS'`. A credential that hasn't been tested or failed testing should NOT enable the button.

```tsx
// Compute whether any credential has passed testing
const hasTestedConfig = configs.some(c => c.last_test_status === 'SUCCESS');
```

Currently:
```tsx
<div className="flex items-center gap-2">
  <Plug className="w-4 h-4 text-blue-500" />
  <h4 className="text-sm font-semibold">{erpName} Endpoints</h4>
  <Badge variant="outline" className="text-[10px]">{summary?.total_endpoints ?? endpointsList.length} configured</Badge>
</div>
```
Change to wrap in flex justify-between with a button:
```tsx
<div className="flex items-center justify-between">
  <div className="flex items-center gap-2">
    <Plug className="w-4 h-4 text-blue-500" />
    <h4 className="text-sm font-semibold">{erpName} Endpoints</h4>
    <Badge variant="outline" ...>{count} configured</Badge>
  </div>
  <Button variant="outline" size="sm" className="h-7 text-xs gap-1"
    onClick={() => setDiscoveryOpen(true)}
    disabled={!hasTestedConfig}>
    <Radar className="w-3 h-3" /> Fetch Endpoints
  </Button>
</div>
```

The DiscoveryDialog should also pre-filter configs to only show credentials where `last_test_status === 'SUCCESS'`.

d) **Render dialog** (after other dialogs, ~line 1466):
```tsx
<DiscoveryDialog
  open={discoveryOpen}
  onOpenChange={setDiscoveryOpen}
  projectId={projectId}
  configs={configs}
/>
```

---

## Existing UI Patterns to Follow

- `CredentialDialog.tsx` (325 lines) — Best reference for dialog structure, form layout, shadcn Dialog usage
- `EndpointConfigDialog.tsx` (397 lines) — Reference for Select dropdowns, form sections
- ERPEndpointsPane uses: `Button`, `Badge`, `Card`, `Loader2`, `CheckCircle2`, `XCircle`, `Plug` icons
- Progress bars: Use shadcn `Progress` component (`@/components/ui/progress`) if available, or a simple div-based bar

---

## Verification Steps

1. `docker compose build --no-cache frontend && docker compose up -d frontend`
2. Navigate to Project > Settings > Connections
3. "Fetch Endpoints" button appears in the Endpoints heading row
4. Button disabled if no credentials configured
5. Click → DiscoveryDialog opens with credential dropdown
6. Select credential → Start Discovery → Progress bar appears
7. Completion → Summary shows counts
8. Close → Endpoint list auto-refreshes

---

## Recent Fixes Applied in This Session (for context)

1. **`services/oracle_config_service.py`** — Fixed `client_secret`/`password` → `client_secret_encrypted`/`password_encrypted` field mapping in `create_config()`
2. **`schemas/oracle_config_schemas.py`** — Changed `project_id` from `Optional[str]` to `Optional[UUID]` in both Base and Update schemas
3. **`services/oracle_config_service.py`** — Fixed `NoneType.strip()` crash in `test_connection()` and `compute_full_api_url()` when `rest_api_version` is None
4. **`services/oracle_config_service.py`** — Rewrote `test_connection()` to use raw requests (not HTTP client) and treat any HTTP response as connectivity success (only 401/403 = auth failure)
5. **`services/oracle_http_client.py`** — Fixed `_build_api_url()` same `None.strip()` bug
6. **`frontend/src/pages/ProjectsPage.tsx`** — Changed "API Credentials" heading to "Oracle Fusion Credentials"
