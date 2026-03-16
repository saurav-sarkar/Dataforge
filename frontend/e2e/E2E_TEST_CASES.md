# DataForge AI — E2E Test Cases

> Playwright-based end-to-end tests covering the full DataForge AI frontend.
> Run with: `pnpm e2e` (headless) | `pnpm e2e:headed` (visible) | `pnpm e2e:ui` (interactive)

---

## Table of Contents

- [Test Environment](#test-environment)
- [Architecture](#architecture)
- [Phase 1: Governance Module](#phase-1-governance-module-63-tests)
- [Phase 2: Login + Dashboard + Projects](#phase-2-login--dashboard--projects)
- [Phase 3: Files + File Upload](#phase-3-files--file-upload)
- [Phase 4: Profiling + Cleansing + Mapping](#phase-4-profiling--cleansing--mapping)
- [Phase 5: Oracle + Discovery](#phase-5-oracle--discovery)
- [Phase 6: AI Gateway + Reports + Shoutouts](#phase-6-ai-gateway--reports--shoutouts)
- [Phase 7: Settings + Users + Remaining](#phase-7-settings--users--remaining)
- [Writing New Tests](#writing-new-tests)

---

## Test Environment

| Component       | URL / Port            | Notes                           |
|-----------------|-----------------------|---------------------------------|
| Frontend        | `http://localhost:3001` | Docker container or `pnpm dev` |
| API             | `http://localhost:8000` | FastAPI backend                |
| Platform DB     | `localhost:5432`       | PostgreSQL 17                  |
| Client Data DB  | `localhost:5433`       | PostgreSQL 17 (isolated)       |
| Redis           | `localhost:6379`       | Celery broker + cache          |
| MinIO           | `localhost:9000`       | File storage                   |

**Credentials:** `Admin` / `Admin` (case-sensitive)

**Prerequisites:**
```bash
docker compose up -d                     # Start all services
cd frontend && pnpm install              # Install deps
npx playwright install chromium          # Install browser
```

---

## Architecture

```
frontend/e2e/
├── playwright.config.ts                 # Config (base URL, auth, reporters)
├── global-setup.ts                      # Login once, create test project, save state
├── global-teardown.ts                   # Cleanup test project
├── fixtures/
│   ├── base.fixture.ts                  # Extended test with auth + POM fixtures
│   └── test-data.factory.ts             # API-based test data creation/cleanup
├── page-objects/
│   ├── app-shell.page.ts                # Sidebar navigation
│   └── governance/
│       ├── governance.page.ts           # Main governance POM
│       ├── create-issue-dialog.po.ts    # Issue creation dialog
│       ├── create-decision-dialog.po.ts # Decision creation dialog
│       └── create-task-dialog.po.ts     # Task creation dialog
├── helpers/
│   └── api-client.ts                    # Direct API calls for setup/teardown
└── tests/
    └── governance/                      # Phase 1 test specs
        ├── governance-navigation.spec.ts
        ├── issues-crud.spec.ts
        ├── issues-filters.spec.ts
        ├── issues-bulk.spec.ts
        ├── decisions-crud.spec.ts
        ├── decisions-workflow.spec.ts
        ├── tasks-crud.spec.ts
        ├── tasks-status.spec.ts
        ├── dashboard.spec.ts
        └── csv-export.spec.ts
```

### Key Design Decisions

| Decision                  | Choice                                      | Rationale                                                   |
|---------------------------|---------------------------------------------|-------------------------------------------------------------|
| Selector strategy         | `getByRole()`, `getByText()`, `getByPlaceholder()` | ARIA-based, resilient to CSS changes                 |
| Auth strategy             | `storageState` from global setup            | Login once, share session across all tests                  |
| Test data                 | API factory (create via REST, not UI)       | Fast, deterministic, independent of UI state                |
| Navigation                | Sidebar clicks via `AppShellPage`           | App uses `currentPage` state (no URL routing)               |
| Conditional assertions    | `if (await el.isVisible()) { ... }`         | Graceful when test data doesn't exist                       |
| Page Object Model         | One POM per page/dialog                     | Encapsulates selectors, reusable across specs               |

---

## Phase 1: Governance Module (63 tests)

**Status:** COMPLETE

### 1.1 Navigation & Layout (`governance-navigation.spec.ts`) — 7 tests

| # | Test Case | Type | Description |
|---|-----------|------|-------------|
| 1 | Page heading and subtitle visible | Smoke | Verify "Issues, Tasks & Decisions" heading renders |
| 2 | Project selector in header | Smoke | Project dropdown is visible and shows a project |
| 3 | All four tabs visible | Smoke | Dashboard, Issues, Decisions, Tasks tabs render |
| 4 | Dashboard is default tab | UI State | Dashboard tab has `data-state="active"` on load |
| 5 | Tab switching works | Navigation | Click each tab, verify `data-state="active"` toggles |
| 6 | Stat cards with metrics | Data Display | All 8 stat cards visible: Open Issues, Critical Open, Resolved, Total Issues, Pending Approvals, Decisions, Open Tasks, Blocked Tasks |
| 7 | Action buttons visible | Smoke | Raise Issue, Log Decision, New Task buttons render |

### 1.2 Issues CRUD (`issues-crud.spec.ts`) — 7 tests

| # | Test Case | Type | Description |
|---|-----------|------|-------------|
| 1 | Open Create Issue dialog | Dialog | Click "Raise Issue" → dialog with title, description, create button |
| 2 | Create button disabled without fields | Validation | Create Issue button is disabled when title/description are empty |
| 3 | Create issue with title + description | CRUD Create | Fill form → submit → dialog closes → issue appears in list |
| 4 | Cancel issue creation | Dialog | Fill form → cancel → dialog closes, no item created |
| 5 | Click issue to open detail panel | CRUD Read | Click issue card → detail panel/content appears |
| 6 | Detail panel tabs | UI Structure | Comments, History, Details tabs visible (conditional) |
| 7 | Quick action dropdown | UI State | Three-dot menu button is enabled on issue cards |

### 1.3 Issues Filters (`issues-filters.spec.ts`) — 6 tests

| # | Test Case | Type | Description |
|---|-----------|------|-------------|
| 1 | Search input visible | Smoke | "Search issues..." placeholder input renders |
| 2 | Filter dropdowns visible | Smoke | Status, Severity, Type comboboxes render |
| 3 | Search by text | Filter | Type text → input value updates |
| 4 | Export CSV button | Smoke | Export CSV button visible on Issues tab |
| 5 | Status filter options | Filter | Click Status → "Open", "In Progress" options visible |
| 6 | Severity filter options | Filter | Click Severity → "Critical", "Medium" options visible |

### 1.4 Issues Bulk Operations (`issues-bulk.spec.ts`) — 5 tests

| # | Test Case | Type | Description |
|---|-----------|------|-------------|
| 1 | Bulk action buttons appear | UI State | Selecting issues shows Bulk Status / Bulk Assign buttons |
| 2 | Selected count updates | UI State | Checking issues shows "(N) selected" count |
| 3 | Clear selection | Interaction | Clear button deselects all checked issues |
| 4 | Bulk Status dialog | Dialog | Bulk Status button opens status selector dialog |
| 5 | Bulk Assign dialog | Dialog | Bulk Assign button opens user selector dialog |

### 1.5 Decisions CRUD (`decisions-crud.spec.ts`) — 7 tests

| # | Test Case | Type | Description |
|---|-----------|------|-------------|
| 1 | Decisions tab with search/filter | Smoke | Search input and status filter visible |
| 2 | Open Create Decision dialog | Dialog | Click "Log Decision" → dialog with title, description, rationale |
| 3 | Log Decision button disabled | Validation | Button disabled when title/description empty |
| 4 | Create decision with title + description | CRUD Create | Fill form → submit → dialog closes → decision in list |
| 5 | Cancel decision creation | Dialog | Fill → cancel → dialog closes |
| 6 | Decision card structure | Data Display | Number badge, status badge, impact badge visible |
| 7 | Export CSV on Decisions tab | Smoke | Export CSV button visible |

### 1.6 Decisions Workflow (`decisions-workflow.spec.ts`) — 5 tests

| # | Test Case | Type | Description |
|---|-----------|------|-------------|
| 1 | Draft → Submit button | Workflow | Draft decision card shows "Submit" action |
| 2 | Pending Approval → Approve/Reject | Workflow | Pending Approval decision shows Approve and Reject buttons |
| 3 | Approved → Mark Implemented | Workflow | Approved decision shows "Mark Implemented" action |
| 4 | Delete via three-dot menu | CRUD Delete | Draft/rejected decisions show "Delete Decision" in menu |
| 5 | Delete confirmation dialog | Dialog | Delete shows confirmation with decision details |

### 1.7 Tasks CRUD (`tasks-crud.spec.ts`) — 8 tests

| # | Test Case | Type | Description |
|---|-----------|------|-------------|
| 1 | Tasks tab with search/filters | Smoke | Search input, Status and Type filter dropdowns visible |
| 2 | Open Create Task dialog | Dialog | Click "New Task" → dialog with title, description, create button |
| 3 | Create Task button disabled | Validation | Button disabled when title/description empty |
| 4 | Create task with title + description | CRUD Create | Fill form → submit → dialog closes → task in list |
| 5 | Cancel task creation | Dialog | Fill → cancel → dialog closes |
| 6 | Task card structure | Data Display | Number (e.g. TES-0001), status badge, type label |
| 7 | Three-dot menu actions | UI Structure | Start Progress, Mark Done, Delete Task visible in menu |
| 8 | Export CSV on Tasks tab | Smoke | Export CSV button visible |

### 1.8 Task Status Transitions (`tasks-status.spec.ts`) — 6 tests

| # | Test Case | Type | Description |
|---|-----------|------|-------------|
| 1 | All status transitions | Workflow | Menu shows Start Progress, Send to Review, Mark Done, Mark Blocked |
| 2 | Assign options | Workflow | Menu shows assign user options |
| 3 | Completion percentage | Data Display | Tasks with progress show percentage badge |
| 4 | Priority badge | Data Display | High-priority tasks show P1/P2 badge |
| 5 | Filter by status | Filter | Select "To Do" from status dropdown |
| 6 | Filter by type | Filter | Select first type from type dropdown |

### 1.9 Dashboard (`dashboard.spec.ts`) — 6 tests

| # | Test Case | Type | Description |
|---|-----------|------|-------------|
| 1 | Dashboard tab active by default | UI State | Dashboard tab has `data-state="active"` |
| 2 | Unified search input | Smoke | "Search across all..." placeholder renders |
| 3 | Search accepts input | Interaction | Type "test" → input value updates |
| 4 | Statistics cards | Data Display | "Total Open Items" and "SLA Breaches" cards visible |
| 5 | Aging summary section | Data Display | Aging/overdue section renders (conditional) |
| 6 | Assignee workload section | Data Display | Workload/assignee section renders (conditional) |

### 1.10 CSV Export (`csv-export.spec.ts`) — 6 tests

| # | Test Case | Type | Description |
|---|-----------|------|-------------|
| 1 | Export CSV visible on Issues tab | Smoke | Button renders on Issues tab |
| 2 | Export CSV visible on Decisions tab | Smoke | Button renders on Decisions tab |
| 3 | Export CSV visible on Tasks tab | Smoke | Button renders on Tasks tab |
| 4 | Issues CSV download | Integration | Click → download event fires, filename matches `issues*.csv` |
| 5 | Decisions CSV download | Integration | Click → download event fires, filename matches `decisions*.csv` |
| 6 | Tasks CSV download | Integration | Click → download event fires, filename matches `tasks*.csv` |

---

## Phase 2: Login + Dashboard + Projects

**Status:** PLANNED

### 2.1 Login (`login.spec.ts`)

| # | Test Case | Type |
|---|-----------|------|
| 1 | Login page renders with username/password fields | Smoke |
| 2 | Sign In button disabled when fields empty | Validation |
| 3 | Successful login redirects to dashboard | Auth |
| 4 | Invalid credentials shows error toast | Error Handling |
| 5 | Logout returns to login page | Auth |

### 2.2 Dashboard (`main-dashboard.spec.ts`)

| # | Test Case | Type |
|---|-----------|------|
| 1 | Dashboard page loads after login | Smoke |
| 2 | KPI cards render with numeric values | Data Display |
| 3 | Recent activity feed visible | Data Display |
| 4 | Global search bar functional | Interaction |

### 2.3 Projects & Waves (`projects.spec.ts`)

| # | Test Case | Type |
|---|-----------|------|
| 1 | Projects list renders | Smoke |
| 2 | Create project dialog opens | Dialog |
| 3 | Create project with required fields | CRUD Create |
| 4 | Project detail tabs (Waves, Entities, OpCos) | Navigation |
| 5 | Create wave under project | CRUD Create |
| 6 | Assign entities to wave | Workflow |
| 7 | Delete project with confirmation | CRUD Delete |

---

## Phase 3: Files + File Upload

**Status:** PLANNED

| # | Test Case | Type |
|---|-----------|------|
| 1 | File Management page loads | Smoke |
| 2 | File upload dialog opens | Dialog |
| 3 | Upload CSV file | Integration |
| 4 | File appears in catalog after upload | CRUD Create |
| 5 | Search files by name | Filter |
| 6 | Filter files by entity type | Filter |
| 7 | Download uploaded file | Integration |

---

## Phase 4: Profiling + Cleansing + Mapping

**Status:** PLANNED

| # | Test Case | Type |
|---|-----------|------|
| 1 | Data Profiling page loads | Smoke |
| 2 | Run profiling on uploaded file | Workflow |
| 3 | Profiling results show column stats | Data Display |
| 4 | Cleansing rules page loads | Smoke |
| 5 | Apply cleansing rule to dataset | Workflow |
| 6 | Schema Mapping page loads | Smoke |
| 7 | Map source column to target | Workflow |

---

## Phase 5: Oracle + Discovery

**Status:** PLANNED

| # | Test Case | Type |
|---|-----------|------|
| 1 | Oracle Fusion config page loads | Smoke |
| 2 | Create Oracle connection config | CRUD Create |
| 3 | Endpoint Discovery page loads | Smoke |
| 4 | Run discovery against config | Workflow |
| 5 | Discovery results table renders | Data Display |

---

## Phase 6: AI Gateway + Reports + Shoutouts

**Status:** PLANNED

| # | Test Case | Type |
|---|-----------|------|
| 1 | AI Gateway settings page loads | Smoke |
| 2 | Provider configuration CRUD | CRUD |
| 3 | Reports & Analytics page loads | Smoke |
| 4 | Shoutouts page loads | Smoke |
| 5 | Create shoutout | CRUD Create |

---

## Phase 7: Settings + Users + Remaining

**Status:** PLANNED

| # | Test Case | Type |
|---|-----------|------|
| 1 | Users & Roles page loads | Smoke |
| 2 | Create user | CRUD Create |
| 3 | Assign role to user | Workflow |
| 4 | Global Settings tabs (ERP Systems, Modules, Entity Types) | Navigation |
| 5 | Create ERP System | CRUD Create |
| 6 | Organizations page loads | Smoke |
| 7 | Audit Trail page loads | Smoke |

---

## Writing New Tests

### Step 1: Create a Page Object

```typescript
// frontend/e2e/page-objects/my-page.page.ts
import type { Page, Locator } from '@playwright/test';

export class MyPagePO {
  readonly page: Page;
  readonly heading: Locator;
  readonly createBtn: Locator;
  readonly searchInput: Locator;

  constructor(page: Page) {
    this.page = page;
    // Prefer ARIA selectors over CSS selectors
    this.heading = page.getByRole('heading', { name: /My Page Title/i });
    this.createBtn = page.getByRole('button', { name: /Create Item/i });
    this.searchInput = page.getByPlaceholder('Search items...');
  }

  async openCreateDialog() {
    await this.createBtn.click();
  }

  async search(query: string) {
    await this.searchInput.fill(query);
  }
}
```

### Step 2: Register in Base Fixture

```typescript
// frontend/e2e/fixtures/base.fixture.ts — add to the extend<> block
import { MyPagePO } from '../page-objects/my-page.page';

export const test = base.extend<{
  // ... existing fixtures
  myPage: MyPagePO;
}>({
  // ... existing fixtures
  myPage: async ({ page }, use) => {
    await use(new MyPagePO(page));
  },
});
```

### Step 3: Add Navigation to AppShell

```typescript
// frontend/e2e/page-objects/app-shell.page.ts
async goToMyPage() {
  await this.navigateTo('My Page', 'Section Name');
}
```

### Step 4: Write the Spec

```typescript
// frontend/e2e/tests/my-feature/my-page.spec.ts
import { test, expect } from '../../fixtures/base.fixture';

test.describe('My Page — Feature Name', () => {
  test.beforeEach(async ({ appShell }) => {
    await appShell.goToMyPage();
  });

  test('page heading is visible', async ({ myPage }) => {
    await expect(myPage.heading).toBeVisible();
  });

  test('can create an item', async ({ myPage }) => {
    const name = `E2E Item ${Date.now()}`;
    await myPage.openCreateDialog();

    // Fill the dialog ...
    await myPage.page.getByPlaceholder('Item name *').fill(name);
    await myPage.page.getByRole('button', { name: /Create/i }).click();

    // Verify dialog closes and item appears
    await expect(myPage.page.getByRole('dialog')).not.toBeVisible({ timeout: 10000 });
    await expect(myPage.page.getByText(name)).toBeVisible({ timeout: 10000 });
  });

  test('search filters results', async ({ myPage }) => {
    await myPage.search('nonexistent-xyz');
    await expect(myPage.searchInput).toHaveValue('nonexistent-xyz');
  });
});
```

### Step 5: Run

```bash
# Run just your new tests
pnpm e2e -- tests/my-feature/

# Run headed for debugging
pnpm e2e:headed -- tests/my-feature/

# Interactive UI mode
pnpm e2e:ui

# Generate code by recording clicks
pnpm e2e:codegen
```

---

## Conventions

| Convention | Rule |
|------------|------|
| Test names | Descriptive, starts with verb: "can create...", "shows...", "opens..." |
| Unique data | Use `Date.now()` suffix for created items to avoid collisions |
| Conditional tests | Guard with `if (await el.isVisible())` when test data may not exist |
| Timeouts | Default 5s for UI, 10s for API round-trips, 15s for login |
| Selectors | Prefer `getByRole` > `getByText` > `getByPlaceholder` > CSS locators |
| POM naming | `*.page.ts` for pages, `*.po.ts` for dialogs/components |
| Spec naming | `feature-crud.spec.ts`, `feature-filters.spec.ts`, `feature-workflow.spec.ts` |
| No hardcoded waits | Use Playwright auto-wait; only `waitForTimeout()` for animations |

---

## Reports

```bash
# Generate HTML report
pnpm e2e -- --reporter=html

# Open the report
npx playwright show-report frontend/e2e/playwright-report

# CI reporters (JUnit XML for pipelines)
pnpm e2e -- --reporter=junit --output-file=results.xml
```
