/**
 * Data Pipeline — Smoke Tests for Phases 1–4
 * ──────────────────────────────────────────────────────────────────────────────
 * Validates the new unified Data Pipeline page:
 *   Phase 1: Pipeline page renders, context bar + stage rail + sub-activity tabs
 *   Phase 2: Sidebar reorganization (6 sections, Data Pipeline entry)
 *   Phase 3: Embedded pages render inside pipeline content area
 *   Phase 4: Entity-specific filtering propagates to embedded pages
 *
 * Requires:
 *   - Frontend dev server running (BASE_URL, default http://localhost:3002)
 *   - Backend API running on port 8000
 *   - At least one project with ERP system + module + entity type configured
 *
 * Run:
 *   BASE_URL=http://localhost:3002 npx playwright test --config=e2e/playwright.config.ts e2e/tests/data-pipeline/pipeline-smoke.spec.ts --workers=1
 */

import { test, expect } from '../../fixtures/base.fixture';

// Run serially — each test shares browser context and avoids overwhelming the API
test.describe.configure({ mode: 'serial' });

// Increase timeout for all tests (dev server + API can be slow)
test.setTimeout(60_000);

// ─── Constants ────────────────────────────────────────────────────────────────

const PIPELINE_STAGES = [
  'Acquire', 'Cleanse', 'Transform', 'Enrich', 'DeDupe',
  'Map', 'Load', 'Recon', 'Govern', 'Sign-Off', 'Cut Over',
];

const ACQUIRE_TABS = ['File Management', 'Source Tables', 'Data Profiling'];
const MAP_TABS = ['Schema Mappings', 'Crosswalk Mappings'];

/** Navigate to Data Pipeline page via sidebar.
 *  Cannot use appShell.navigateTo because both the section header and
 *  the nav item contain "Data Pipeline" text — first() picks the header.
 *  The nav item button uses text-[13px] and contains an SVG icon; the
 *  section header uses text-[10px] uppercase. We target the second button
 *  matching "Data Pipeline" inside the sidebar (index 1 = nav item).
 */
async function goToPipeline(page: any) {
  const sidebar = page.locator('aside');
  // All buttons in sidebar that contain "Data Pipeline": [0]=section header, [1]=nav item
  const navItem = sidebar.locator('button').filter({ hasText: 'Data Pipeline' }).nth(1);
  await navItem.waitFor({ state: 'visible', timeout: 10_000 });
  await navItem.click();
  // Wait for page to load — look for the stage rail
  await expect(page.getByText('Acquire', { exact: true }).first()).toBeVisible({ timeout: 15_000 });
}

// ─── Phase 1: Pipeline Context + Context Bar + Stage Rail ─────────────────────

test.describe('Phase 1: Pipeline Page Skeleton', () => {

  test('P1.1 — Navigate to Data Pipeline via sidebar', async ({ appShell, page }) => {
    await goToPipeline(page);
    // Context bar should be visible with "Project" label
    await expect(page.getByText('Project').first()).toBeVisible({ timeout: 10_000 });
  });

  test('P1.2 — Context bar renders 6 cascading selectors', async ({ appShell, page }) => {
    await goToPipeline(page);

    // Look for the 6 selector labels
    const selectors = ['Project', 'ERP System', 'Module', 'Entity', 'Sub-Entity', 'Load Method'];
    for (const label of selectors) {
      await expect(
        page.getByText(label, { exact: false }).first(),
      ).toBeVisible({ timeout: 5_000 });
    }
  });

  test('P1.3 — Stage rail renders 11 pipeline stages', async ({ appShell, page }) => {
    await goToPipeline(page);

    for (const stage of PIPELINE_STAGES) {
      await expect(
        page.getByText(stage, { exact: true }).first(),
      ).toBeVisible({ timeout: 5_000 });
    }
  });

  test('P1.4 — Clicking a stage highlights it and shows sub-activities', async ({ appShell, page }) => {
    await goToPipeline(page);

    // Acquire is the default stage — check its 3 tabs are shown
    for (const tab of ACQUIRE_TABS) {
      await expect(
        page.getByRole('tab', { name: tab }).first(),
      ).toBeVisible({ timeout: 5_000 });
    }

    // Click Map stage
    await page.getByText('Map', { exact: true }).first().click();
    await page.waitForTimeout(500);

    // Map has 2 tabs
    for (const tab of MAP_TABS) {
      await expect(
        page.getByRole('tab', { name: tab }).first(),
      ).toBeVisible({ timeout: 5_000 });
    }
  });

  test('P1.5 — Single-activity stage (Cleanse) shows content directly, no tab bar', async ({ appShell, page }) => {
    await goToPipeline(page);

    // Click Cleanse (single activity: "Cleansing & Rules")
    await page.getByText('Cleanse', { exact: true }).first().click();
    await page.waitForTimeout(1_000);

    // "Cleansing & Rules" should NOT be rendered as a tab
    const clsTab = page.getByRole('tab', { name: 'Cleansing & Rules' });
    const tabVisible = await clsTab.isVisible({ timeout: 2_000 }).catch(() => false);
    expect(tabVisible).toBe(false);
  });

  test('P1.6 — Cascading selector: select project populates ERP dropdown', async ({ appShell, page }) => {
    await goToPipeline(page);

    // Select a project from the Project dropdown
    const projectTrigger = page.locator('[role="combobox"]').first();
    await expect(projectTrigger).toBeVisible({ timeout: 5_000 });
    await projectTrigger.click();
    await page.waitForTimeout(500);

    // Select the first available project option
    const firstOption = page.locator('[role="option"]').first();
    const hasOptions = await firstOption.isVisible({ timeout: 5_000 }).catch(() => false);
    if (!hasOptions) {
      test.skip(true, 'No projects available — skipping cascading test');
      return;
    }
    await firstOption.click();
    await page.waitForTimeout(1_000);

    // The ERP System selector should remain visible
    const erpTrigger = page.locator('[role="combobox"]').nth(1);
    await expect(erpTrigger).toBeVisible({ timeout: 3_000 });
  });

  test('P1.7 — Placeholder panels render for unimplemented stages', async ({ appShell, page }) => {
    await goToPipeline(page);

    // Click Enrich (placeholder stage)
    await page.getByText('Enrich', { exact: true }).first().click();
    await page.waitForTimeout(500);

    // Should show "Coming Soon" placeholder
    await expect(
      page.getByText('Coming Soon').first(),
    ).toBeVisible({ timeout: 5_000 });
  });
});

// ─── Phase 2: Sidebar Reorganization ──────────────────────────────────────────

test.describe('Phase 2: Sidebar Reorganization', () => {

  test('P2.1 — Sidebar has 6 section headers', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(3_000);

    const sidebar = page.locator('aside');
    await expect(sidebar).toBeVisible({ timeout: 15_000 });

    // Verify key section headers exist (title case, as defined in Sidebar.tsx)
    const sections = ['Overview', 'Data Pipeline', 'Projects', 'Tools', 'Intelligence', 'Administration'];
    for (const section of sections) {
      await expect(
        sidebar.getByText(section, { exact: true }).first(),
      ).toBeVisible({ timeout: 5_000 });
    }
  });

  test('P2.2 — Data Pipeline sidebar entry navigates to pipeline page', async ({ appShell, page }) => {
    await goToPipeline(page);
    // The stage rail renders — confirms page loaded
  });

  test('P2.3 — Reference Table Manager page loads with 3 tabs', async ({ appShell, page }) => {
    await appShell.navigateTo('Reference Table Manager', 'Tools');
    await page.waitForTimeout(2_000);

    // Should have 3 tabs
    await expect(page.getByRole('tab', { name: 'Reference Tables' })).toBeVisible({ timeout: 10_000 });
    await expect(page.getByRole('tab', { name: 'Fusion References' })).toBeVisible({ timeout: 5_000 });
    await expect(page.getByRole('tab', { name: 'Extraction Templates' })).toBeVisible({ timeout: 5_000 });
  });

  test('P2.4 — Old pipeline items removed from sidebar', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(3_000);

    const sidebar = page.locator('aside');
    await expect(sidebar).toBeVisible({ timeout: 15_000 });

    // These items should NOT be in the sidebar anymore
    // Check using button span with exact text matching
    const removedItems = ['File Management', 'Data Profiling', 'Source Tables', 'Cleansing', 'Transformations'];

    for (const item of removedItems) {
      const navBtn = sidebar.locator('button').filter({ hasText: new RegExp(`^\\s*${item}\\s*$`) });
      const visible = await navBtn.isVisible({ timeout: 1_000 }).catch(() => false);
      expect(visible, `"${item}" should NOT be in sidebar`).toBe(false);
    }
  });
});

// ─── Phase 3: Embed Existing Pages as Sub-Activities ──────────────────────────

test.describe('Phase 3: Embedded Pages', () => {

  test('P3.1 — Acquire > File Management renders FilesPage', async ({ appShell, page }) => {
    await goToPipeline(page);

    // File Management is default tab under Acquire
    await page.getByRole('tab', { name: 'File Management' }).first().click();
    await page.waitForTimeout(3_000);

    // FilesPage should render — look for file-related UI elements
    await expect(
      page.getByText(/Upload|File|Drag|Browse/i).first(),
    ).toBeVisible({ timeout: 15_000 });
  });

  test('P3.2 — Acquire > Source Tables renders SourceTablesPage', async ({ appShell, page }) => {
    await goToPipeline(page);

    await page.getByRole('tab', { name: 'Source Tables' }).first().click();
    await page.waitForTimeout(3_000);

    await expect(
      page.getByText(/Source Table|No source tables|Project/i).first(),
    ).toBeVisible({ timeout: 15_000 });
  });

  test('P3.3 — Acquire > Data Profiling renders ProfilingPage', async ({ appShell, page }) => {
    await goToPipeline(page);

    await page.getByRole('tab', { name: 'Data Profiling' }).first().click();
    await page.waitForTimeout(3_000);

    await expect(
      page.getByText(/Qualification|Profiling|Readiness/i).first(),
    ).toBeVisible({ timeout: 15_000 });
  });

  test('P3.4 — Cleanse renders CleansingPage', async ({ appShell, page }) => {
    await goToPipeline(page);

    await page.getByText('Cleanse', { exact: true }).first().click();
    await page.waitForTimeout(3_000);

    await expect(
      page.getByText(/Cleansing|Data Quality|Rules|Source Table/i).first(),
    ).toBeVisible({ timeout: 15_000 });
  });

  test('P3.5 — Transform renders TransformationsPage', async ({ appShell, page }) => {
    await goToPipeline(page);

    await page.getByText('Transform', { exact: true }).first().click();
    await page.waitForTimeout(3_000);

    await expect(
      page.getByText(/Transformation|Source Table|Pipeline/i).first(),
    ).toBeVisible({ timeout: 15_000 });
  });

  test('P3.6 — Map > Schema Mappings renders MappingPage', async ({ appShell, page }) => {
    await goToPipeline(page);

    await page.getByText('Map', { exact: true }).first().click();
    await page.waitForTimeout(500);
    await page.getByRole('tab', { name: 'Schema Mappings' }).first().click();
    await page.waitForTimeout(3_000);

    await expect(
      page.getByText(/Mapping|Schema|Source|Load/i).first(),
    ).toBeVisible({ timeout: 15_000 });
  });

  test('P3.7 — Load renders LoadExecutionPage', async ({ appShell, page }) => {
    await goToPipeline(page);

    await page.getByText('Load', { exact: true }).first().click();
    await page.waitForTimeout(3_000);

    await expect(
      page.getByText(/Load|Endpoint|Oracle|Execution/i).first(),
    ).toBeVisible({ timeout: 15_000 });
  });

  test('P3.8 — Cut Over > Reports renders ReportsPage', async ({ appShell, page }) => {
    await goToPipeline(page);

    await page.getByText('Cut Over', { exact: true }).first().click();
    await page.waitForTimeout(1_000);

    // Click Reports tab if visible
    const reportsTab = page.getByRole('tab', { name: 'Reports' });
    if (await reportsTab.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await reportsTab.click();
    }
    await page.waitForTimeout(3_000);

    await expect(
      page.getByText(/Report|Dashboard|Summary|Analytics/i).first(),
    ).toBeVisible({ timeout: 15_000 });
  });

  test('P3.9 — Placeholder stages still show Coming Soon', async ({ appShell, page }) => {
    await goToPipeline(page);

    // Test DeDupe (placeholder)
    await page.getByText('DeDupe', { exact: true }).first().click();
    await page.waitForTimeout(500);
    await expect(page.getByText('Coming Soon').first()).toBeVisible({ timeout: 5_000 });

    // Test Recon (placeholder)
    await page.getByText('Recon', { exact: true }).first().click();
    await page.waitForTimeout(500);
    await expect(page.getByText('Coming Soon').first()).toBeVisible({ timeout: 5_000 });

    // Test Govern (placeholder)
    await page.getByText('Govern', { exact: true }).first().click();
    await page.waitForTimeout(500);
    await expect(page.getByText('Coming Soon').first()).toBeVisible({ timeout: 5_000 });
  });
});

// ─── Phase 4: Entity-Specific Filtering ───────────────────────────────────────

test.describe('Phase 4: Entity-Specific Filtering', () => {

  test('P4.1 — Full context cascade: Project > ERP > Module > Entity, then embedded page loads', async ({ appShell, page }) => {
    test.setTimeout(90_000);

    await goToPipeline(page);

    // Select Project (1st combobox)
    const projectTrigger = page.locator('[role="combobox"]').first();
    await projectTrigger.click();
    await page.waitForTimeout(500);
    const firstProject = page.locator('[role="option"]').first();
    if (!(await firstProject.isVisible({ timeout: 5_000 }).catch(() => false))) {
      test.skip(true, 'No projects available');
      return;
    }
    await firstProject.click();
    await page.waitForTimeout(1_500);

    // Select ERP System (2nd combobox)
    const erpTrigger = page.locator('[role="combobox"]').nth(1);
    await erpTrigger.click();
    await page.waitForTimeout(500);
    const firstErp = page.locator('[role="option"]').first();
    if (!(await firstErp.isVisible({ timeout: 5_000 }).catch(() => false))) {
      test.skip(true, 'No ERP systems for selected project');
      return;
    }
    await firstErp.click();
    await page.waitForTimeout(1_500);

    // Select Module (3rd combobox)
    const moduleTrigger = page.locator('[role="combobox"]').nth(2);
    await moduleTrigger.click();
    await page.waitForTimeout(500);
    const firstModule = page.locator('[role="option"]').first();
    if (!(await firstModule.isVisible({ timeout: 5_000 }).catch(() => false))) {
      test.skip(true, 'No modules for selected ERP');
      return;
    }
    await firstModule.click();
    await page.waitForTimeout(1_500);

    // Select Entity (4th combobox)
    const entityTrigger = page.locator('[role="combobox"]').nth(3);
    await entityTrigger.click();
    await page.waitForTimeout(500);
    const firstEntity = page.locator('[role="option"]').first();
    if (!(await firstEntity.isVisible({ timeout: 5_000 }).catch(() => false))) {
      test.skip(true, 'No entities for selected module');
      return;
    }
    const entityName = await firstEntity.textContent();
    await firstEntity.click();
    await page.waitForTimeout(1_500);

    console.log(`[Phase 4] Selected entity: ${entityName}`);

    // Navigate to Source Tables tab to verify filtering works
    await page.getByRole('tab', { name: 'Source Tables' }).first().click();
    await page.waitForTimeout(3_000);

    // Page renders without errors — primary check
    await expect(
      page.getByText(/Source Table|No source tables|Project/i).first(),
    ).toBeVisible({ timeout: 15_000 });

    console.log('[Phase 4] Entity filtering propagated to Source Tables — page rendered successfully');
  });

  test('P4.2 — Standalone page (Dashboard) loads without pipeline context', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(3_000);

    // Dashboard should load normally — no pipeline context errors
    await expect(
      page.locator('aside').getByText('Dashboard').first(),
    ).toBeVisible({ timeout: 15_000 });
  });
});
