/**
 * Data Pipeline — Discovery + Qualification + Rule Execution Golden Path
 * ──────────────────────────────────────────────────────────────────────────────
 * Requires project setup to be complete (AIR Control DC with credential & file).
 * Runs AFTER air-control-setup.spec.ts.
 *
 *   1. Trigger Oracle Endpoint Discovery (long-running — up to 10 min)
 *   2. Verify Supplier endpoints discovered & ensure sub-entity types exist
 *   3. Verify & Configure Supplier Endpoints per Wave (project-level)
 *   4. Navigate to Data Profiling page and select context
 *   5. Qualify the uploaded Supplier file
 *   6. Verify qualification scores & decision
 *   7. Navigate to Source Tables & trigger rule execution
 *   8. Verify rule execution results & column health summary
 *
 * Run:
 *   pnpm e2e:data-pipeline
 *   pnpm e2e:data-pipeline --headed   (watch in browser)
 */

import { test, expect } from '../../fixtures/base.fixture';
import { ApiClient } from '../../helpers/api-client';

// ─── Test Data (matches project-setup golden path) ───────────────────────────

const PROJECT = { name: 'AIR Control DC' };

const WAVE = { code: 'WAVE-01', name: 'Wave 1' };

const ENTITY = { name: 'Supplier', code: 'SUPPLIER_MASTER' };

const UPLOAD = { fileName: 'SUPPLIER_Source_Data.xlsx' };

/**
 * Expected sub-entities under SUPPLIER_MASTER.
 * Based on the Oracle Fusion REST API reference (DEV2):
 *   /suppliers                          → SUPPLIER_MASTER (root)
 *   /suppliers/{id}/child/addresses     → SUPPLIER_ADDRESSES
 *   /suppliers/{id}/child/sites         → SUPPLIER_SITES
 *   /suppliers/{id}/child/contacts      → SUPPLIER_CONTACTS
 *
 * All are seeded in migrations/seed_data/01-seed-platformdb-erp-systems.sql.
 */
const EXPECTED_SUB_ENTITIES = [
  { code: 'SUPPLIER_SITES',     name: 'Supplier Sites',     erpObject: 'POZ_SUPPLIER_SITES',     childPath: 'sites' },
  { code: 'SUPPLIER_CONTACTS',  name: 'Supplier Contacts',  erpObject: 'POZ_SUPPLIER_CONTACTS',  childPath: 'contacts' },
  { code: 'SUPPLIER_ADDRESSES', name: 'Supplier Addresses', erpObject: 'POZ_SUPPLIER_ADDRESSES', childPath: 'addresses' },
];

/**
 * Expected Oracle Fusion REST endpoints for each Supplier entity.
 * Reference: docs/API_reference/Supplier_REST_API_Reference_DEV2.md
 *
 * Discovery may auto-configure some of these. Any that are missing
 * will be manually entered via the EndpointConfigDialog UI.
 */
const REST_API_VERSION = '11.13.18.05';
const BASE_REST_PATH = `/fscmRestApi/resources/${REST_API_VERSION}`;

const EXPECTED_ENDPOINTS = [
  {
    entityCode: 'SUPPLIER_MASTER',
    entityName: 'Supplier',
    endpointCode: 'SUPPLIER_MASTER_REST',
    endpointName: 'Suppliers REST API',
    restUrl: `${BASE_REST_PATH}/suppliers`,
    restMethod: 'GET',
    table: 'stg_suppliers',
  },
  {
    entityCode: 'SUPPLIER_ADDRESSES',
    entityName: 'Supplier Addresses',
    endpointCode: 'SUPPLIER_ADDR_REST',
    endpointName: 'Supplier Addresses REST API',
    restUrl: `${BASE_REST_PATH}/suppliers/{SupplierId}/child/addresses`,
    restMethod: 'GET',
    table: 'stg_supplier_addresses',
  },
  {
    entityCode: 'SUPPLIER_SITES',
    entityName: 'Supplier Sites',
    endpointCode: 'SUPPLIER_SITES_REST',
    endpointName: 'Supplier Sites REST API',
    restUrl: `${BASE_REST_PATH}/suppliers/{SupplierId}/child/sites`,
    restMethod: 'GET',
    table: 'stg_supplier_sites',
  },
  {
    entityCode: 'SUPPLIER_CONTACTS',
    entityName: 'Supplier Contacts',
    endpointCode: 'SUPPLIER_CONTACTS_REST',
    endpointName: 'Supplier Contacts REST API',
    restUrl: `${BASE_REST_PATH}/suppliers/{SupplierId}/child/contacts`,
    restMethod: 'GET',
    table: 'stg_supplier_contacts',
  },
];

// ─── Test Suite ──────────────────────────────────────────────────────────────

test.describe('Data Pipeline — Discovery + Qualification + Rule Execution', () => {
  // Sequential — each step depends on the previous
  test.describe.configure({ mode: 'serial' });

  // 15 min overall suite timeout
  test.setTimeout(900_000);

  // ── Cleanup: cancel any in-progress discovery runs ───────────────────────
  test.beforeAll(async () => {
    const api = new ApiClient();
    const user = process.env.TEST_USER ?? 'Admin';
    const pass = process.env.TEST_PASS ?? 'Admin';

    try {
      await api.loginViaUsers(user, pass);
    } catch {
      console.log('[Cleanup] Could not login — skipping cleanup');
      return;
    }

    const project = await api.findProjectByName(PROJECT.name);
    if (!project) {
      console.log('[Cleanup] No "AIR Control DC" project found — nothing to clean');
      return;
    }

    // Cancel any pending/in_progress discovery runs
    try {
      const runs = await api.listDiscoveryRuns({ project_id: project.id });
      let cancelled = 0;
      for (const run of runs) {
        if (run.status === 'pending' || run.status === 'in_progress') {
          await api.cancelDiscoveryRun(run.id);
          cancelled++;
        }
      }
      if (cancelled > 0) {
        console.log(`[Cleanup] Cancelled ${cancelled} in-progress discovery run(s)`);
      }
    } catch {
      /* no runs or endpoint not available */
    }
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 1: Trigger Oracle Endpoint Discovery
  // ────────────────────────────────────────────────────────────────────────
  test('Step 1: Trigger Oracle Endpoint Discovery', async ({ appShell, page }) => {
    // This step can take up to 10 minutes
    test.setTimeout(600_000);

    // Navigate to Projects & Waves → select project
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);
    await page.getByText(PROJECT.name).first().click();
    await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });

    // Go to Settings tab
    const settingsTab = page.locator('[role="tab"]').filter({ hasText: /settings/i });
    await settingsTab.click();
    await page.waitForTimeout(500);

    // Verify "Fetch Endpoints" button is visible and enabled
    const fetchEndpointsBtn = page.getByRole('button', { name: /fetch endpoints/i });
    await expect(fetchEndpointsBtn).toBeVisible({ timeout: 5_000 });
    await expect(fetchEndpointsBtn).toBeEnabled({ timeout: 15_000 });

    // Click "Fetch Endpoints" to open discovery dialog
    await fetchEndpointsBtn.click();

    // Verify the discovery dialog appears
    const dialog = page.locator('[role="dialog"]');
    await expect(dialog.getByText('Endpoint Discovery')).toBeVisible({ timeout: 5_000 });

    // Credential dropdown should be auto-populated with tested credentials
    const credentialTrigger = dialog.locator('button[role="combobox"]').first();
    await expect(credentialTrigger).toBeVisible();

    // Discovery Type defaults to "REST APIs only" — leave as-is
    // REST API Version defaults to "11.13.18.05" — leave as-is

    // Click "Start Discovery"
    const startBtn = dialog.getByRole('button', { name: /start discovery/i });
    await expect(startBtn).toBeEnabled();
    await startBtn.click();

    // Wait for discovery to complete (up to 10 min)
    // The dialog shows "Discovery Complete" when finished
    await expect(dialog.getByText('Discovery Complete')).toBeVisible({
      timeout: 600_000,
    });

    // "Discovery Complete" confirmed — detailed result verification is in Step 2 (API).
    // Wait a moment for the terminal-state UI (Close button) to settle.
    await page.waitForTimeout(1_000);

    // Click "Close" to dismiss the dialog (first match = primary Close button, not the X)
    const closeBtn = dialog.getByRole('button', { name: /^close$/i }).first();
    await closeBtn.click();

    // Verify dialog is dismissed
    await expect(dialog).not.toBeVisible({ timeout: 5_000 });
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 2: Verify Supplier Endpoints Discovered & Ensure Sub-Entities
  // ────────────────────────────────────────────────────────────────────────
  test('Step 2: Verify Supplier Endpoints Discovered & Ensure Sub-Entities', async () => {
    test.setTimeout(60_000);

    const api = new ApiClient();
    const user = process.env.TEST_USER ?? 'Admin';
    const pass = process.env.TEST_PASS ?? 'Admin';
    await api.loginViaUsers(user, pass);

    // ── 2a. Find the project ──────────────────────────────────────────────
    const project = await api.findProjectByName(PROJECT.name);
    expect(project, 'Project "AIR Control DC" must exist').toBeTruthy();

    // ── 2b. Find the latest completed discovery run ───────────────────────
    const runs = await api.listDiscoveryRuns({ project_id: project!.id });
    const completedRun = runs.find((r) => r.status === 'completed');
    expect(completedRun, 'A completed discovery run must exist').toBeTruthy();
    console.log(`[Discovery] Using completed run: ${completedRun!.id}`);

    // ── 2c. Get discovery results and verify supplier resources found ─────
    // API max limit is 500 per page — use paginated fetch to get all results
    const { items: results, total } = await api.getAllDiscoveryResults(completedRun!.id);
    console.log(`[Discovery] Total discovered resources: ${total}`);

    // Filter for supplier-related resources:
    //   - resource_name contains "supplier" (case-insensitive)
    //   - OR resource_url contains "/suppliers"
    const supplierResults = results.filter((r) => {
      const name = (r.resource_name || '').toLowerCase();
      const url = (r.resource_url || '').toLowerCase();
      return name.includes('supplier') || url.includes('/suppliers');
    });

    expect(
      supplierResults.length,
      'Discovery must find at least one supplier-related resource',
    ).toBeGreaterThan(0);

    console.log(`[Discovery] Supplier-related resources: ${supplierResults.length}`);
    for (const r of supplierResults) {
      console.log(
        `  - ${r.resource_name} | action=${r.action}` +
        `${r.suggested_entity_code ? ` | suggested=${r.suggested_entity_code}` : ''}` +
        `${r.matched_entity_type_id ? ` | matched_entity=${r.matched_entity_type_id}` : ''}`,
      );
    }

    // Check for child resources (addresses, sites, contacts)
    // They may appear as separate results or embedded in discovered_child_resources
    const childPaths = ['addresses', 'sites', 'contacts'];
    const foundChildren: string[] = [];

    for (const childPath of childPaths) {
      // Check top-level results for child endpoint URLs
      const hasTopLevel = results.some((r) => {
        const url = (r.resource_url || '').toLowerCase();
        return url.includes(`/suppliers/`) && url.includes(`/child/${childPath}`);
      });

      // Check embedded child resources within supplier results
      const hasEmbedded = supplierResults.some((r) => {
        const children = r.discovered_child_resources ?? [];
        return children.some((c) => {
          const childName = String(c.resource_name || c.name || '').toLowerCase();
          const childUrl = String(c.resource_url || c.url || '').toLowerCase();
          return childName.includes(childPath) || childUrl.includes(childPath);
        });
      });

      if (hasTopLevel || hasEmbedded) {
        foundChildren.push(childPath);
      }
    }

    console.log(`[Discovery] Supplier child resources found: ${foundChildren.join(', ') || 'none detected (may be embedded differently)'}`);

    // ── 2d. Verify SUPPLIER_MASTER entity type exists ─────────────────────
    const supplierMaster = await api.getEntityTypeByCode(ENTITY.code);
    expect(
      supplierMaster,
      `Entity type "${ENTITY.code}" must exist (from seed data)`,
    ).toBeTruthy();
    console.log(`[Entity] ${ENTITY.code} exists (id=${supplierMaster!.id})`);

    // ── 2e. Verify all expected sub-entities exist (from seed data) ──────
    const children = await api.getEntityTypeChildren(supplierMaster!.id);
    const existingCodes = new Set(children.map((c) => c.entity_code));
    console.log(`[Entity] Existing sub-entities: ${[...existingCodes].join(', ') || '(none)'}`);

    for (const sub of EXPECTED_SUB_ENTITIES) {
      expect(
        existingCodes.has(sub.code),
        `Sub-entity "${sub.code}" must exist under ${ENTITY.code} ` +
        `(check seed data: migrations/seed_data/01-seed-platformdb-erp-systems.sql)`,
      ).toBe(true);
      console.log(`[Entity] Sub-entity verified: ${sub.code}`);
    }

    console.log(
      `[Entity] Verified supplier hierarchy: ${ENTITY.code} → ` +
      `[${EXPECTED_SUB_ENTITIES.map((s) => s.code).join(', ')}]`,
    );
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 3: Verify & Configure Supplier Endpoints per Wave
  // ────────────────────────────────────────────────────────────────────────
  test('Step 3: Verify & Configure Supplier Endpoints per Wave', async ({ appShell, page }) => {
    test.setTimeout(180_000);

    // ── 3a. API: check which entities already have endpoints ────────────
    const api = new ApiClient();
    const user = process.env.TEST_USER ?? 'Admin';
    const pass = process.env.TEST_PASS ?? 'Admin';
    await api.loginViaUsers(user, pass);

    const project = await api.findProjectByName(PROJECT.name);
    expect(project, 'Project "AIR Control DC" must exist').toBeTruthy();

    // Resolve entity type IDs for all supplier entities
    const entityIds: Record<string, string> = {};
    for (const ep of EXPECTED_ENDPOINTS) {
      const et = await api.getEntityTypeByCode(ep.entityCode);
      expect(et, `Entity type "${ep.entityCode}" must exist`).toBeTruthy();
      entityIds[ep.entityCode] = et!.id;
    }

    // Check which entities already have endpoints (auto-configured by discovery)
    const existingEndpoints = await api.listEndpoints({ project_id: project!.id });
    const configuredEntityIds = new Set(
      existingEndpoints.filter((e) => e.entity_type_id).map((e) => e.entity_type_id),
    );

    const missingEndpoints = EXPECTED_ENDPOINTS.filter(
      (ep) => !configuredEntityIds.has(entityIds[ep.entityCode]),
    );

    console.log(
      `[Endpoints] Auto-configured by discovery: ` +
      `${EXPECTED_ENDPOINTS.length - missingEndpoints.length}/${EXPECTED_ENDPOINTS.length}`,
    );

    for (const ep of EXPECTED_ENDPOINTS) {
      const status = configuredEntityIds.has(entityIds[ep.entityCode]) ? 'configured' : 'MISSING';
      console.log(`  - ${ep.entityCode}: ${status}`);
    }

    // If all endpoints already configured, skip UI — just verify
    if (missingEndpoints.length === 0) {
      console.log('[Endpoints] All supplier endpoints already configured — skipping UI config');
      return;
    }

    console.log(
      `[Endpoints] Need manual config: ${missingEndpoints.map((e) => e.entityCode).join(', ')}`,
    );

    // ── 3b. Navigate to project Settings → Connections ──────────────────
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);
    await page.getByText(PROJECT.name).first().click();
    await expect(
      page.locator('h1').filter({ hasText: PROJECT.name }),
    ).toBeVisible({ timeout: 5_000 });

    // Go to Settings tab
    const settingsTab = page.locator('[role="tab"]').filter({ hasText: /settings/i });
    await settingsTab.click();
    await page.waitForTimeout(500);

    // Connections section is the default view — verify endpoints header
    await expect(page.getByText(/Endpoints$/).first()).toBeVisible({ timeout: 5_000 });

    // ── 3c. Select Wave to filter entities (avoid overwhelming the UI) ──
    const waveDropdown = page.locator('button').filter({ hasText: /All Waves/ }).first();
    if (await waveDropdown.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await waveDropdown.click();
      await page.getByRole('option', { name: WAVE.name }).click();
      await page.waitForTimeout(1_000);
      console.log(`[Endpoints] Wave filter applied: "${WAVE.name}"`);
    }

    // ── 3d. Expand all module accordions to reveal entities ─────────
    // Module names may vary by seed data — expand all to find Supplier entities.
    const moduleToggles = page.locator('button').filter({ hasText: /\d+ endpoint/ });
    const moduleCount = await moduleToggles.count();
    console.log(`[Endpoints] Found ${moduleCount} module accordion(s) — expanding all`);
    for (let i = 0; i < moduleCount; i++) {
      const name = await moduleToggles.nth(i).innerText();
      console.log(`  - Expanding: ${name.replace(/\n/g, ' ')}`);
      await moduleToggles.nth(i).click();
      await page.waitForTimeout(300);
    }

    // Verify Supplier Master entity is visible in one of the expanded modules
    await expect(page.getByText(ENTITY.name).first()).toBeVisible({ timeout: 3_000 });

    // ── 3e. Expand Supplier Master to reveal sub-entities ───────────────
    // Click the entity name to toggle expansion (shows child entities)
    await page.getByText(ENTITY.name).first().click();
    await page.waitForTimeout(500);

    // Verify at least one sub-entity is now visible
    await expect(
      page.getByText(EXPECTED_SUB_ENTITIES[0].name).first(),
    ).toBeVisible({ timeout: 3_000 });

    // ── 3f. Configure each missing endpoint via EndpointConfigDialog ────
    for (const ep of missingEndpoints) {
      console.log(`[Endpoints] Configuring ${ep.entityCode} → ${ep.endpointCode}...`);

      // Find the entity row by its unique code badge, then click Configure
      const codeBadge = page.getByText(ep.entityCode, { exact: true }).first();
      await expect(codeBadge).toBeVisible({ timeout: 5_000 });

      // Navigate from the code badge up to the parent flex row,
      // then find the "Configure" button within the same row
      const entityRow = codeBadge.locator('..');
      await entityRow.getByRole('button', { name: /configure/i }).click();

      // ── Fill the EndpointConfigDialog form ──────────────────────────
      const dialog = page.locator('[role="dialog"]');
      await expect(dialog.getByText('Configure Endpoint')).toBeVisible({ timeout: 5_000 });

      // Basic info
      await dialog.locator('#ep-code').fill(ep.endpointCode);
      await dialog.locator('#ep-name').fill(ep.endpointName);

      // Protocol defaults to REST — no change needed

      // REST endpoint URL
      await dialog.locator('#ep-rest-url').fill(ep.restUrl);

      // Change HTTP method from POST (default) to GET
      await dialog.locator('#ep-rest-method').click();
      await page.getByRole('option', { name: ep.restMethod }).click();

      // Client data table name
      await dialog.locator('#ep-table').fill(ep.table);

      // Schema defaults to "public" — no change needed
      // Field mappings defaults to {} — no change needed
      // Load config defaults are fine for now

      // Click "Create Endpoint"
      await dialog.getByRole('button', { name: /create endpoint/i }).click();

      // Wait for dialog to close (indicates success)
      await expect(dialog).not.toBeVisible({ timeout: 10_000 });

      console.log(`[Endpoints] Created ${ep.endpointCode} for ${ep.entityCode}`);
      await page.waitForTimeout(500);
    }

    // ── 3g. Verify all endpoints now exist via API ──────────────────────
    const updatedEndpoints = await api.listEndpoints({ project_id: project!.id });
    for (const ep of EXPECTED_ENDPOINTS) {
      const found = updatedEndpoints.some(
        (e) => e.entity_type_id === entityIds[ep.entityCode],
      );
      expect(
        found,
        `Endpoint for ${ep.entityCode} must be configured after Step 3`,
      ).toBe(true);
    }

    console.log(`[Endpoints] All ${EXPECTED_ENDPOINTS.length} supplier endpoints verified`);
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 4: Navigate to Data Profiling & select context
  // ────────────────────────────────────────────────────────────────────────
  test('Step 4: Navigate to Data Profiling and select context', async ({ appShell, page }) => {
    test.setTimeout(120_000);

    // Navigate to Data Profiling via sidebar
    await appShell.goToProfiling();

    // Verify page heading
    await expect(
      page.getByText('Data Profiling & Qualification'),
    ).toBeVisible({ timeout: 10_000 });

    // Select project from project dropdown
    const projectSelect = page.locator('button[role="combobox"]').first();
    await projectSelect.click();
    await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
    await page.waitForTimeout(2_000);

    // Select entity type from filter dropdown
    const entitySelect = page.locator('button[role="combobox"]').nth(1);
    await entitySelect.click();
    await page.getByRole('option', { name: new RegExp(ENTITY.code, 'i') }).first().click();
    await page.waitForTimeout(1_000);

    // Load method defaults to "REST API" — leave as-is

    // Verify unscored files section shows the uploaded file
    await expect(page.getByText(UPLOAD.fileName).first()).toBeVisible({ timeout: 10_000 });
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 5: Qualify the uploaded Supplier file
  // ────────────────────────────────────────────────────────────────────────
  test('Step 5: Qualify the uploaded Supplier file', async ({ appShell, page }) => {
    test.setTimeout(120_000);

    // Re-navigate and re-select context (serial tests share browser but may lose state)
    await appShell.goToProfiling();
    await expect(
      page.getByText('Data Profiling & Qualification'),
    ).toBeVisible({ timeout: 10_000 });

    // Select project
    const projectSelect = page.locator('button[role="combobox"]').first();
    await projectSelect.click();
    await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
    await page.waitForTimeout(2_000);

    // Select entity type
    const entitySelect = page.locator('button[role="combobox"]').nth(1);
    await entitySelect.click();
    await page.getByRole('option', { name: new RegExp(ENTITY.code, 'i') }).first().click();
    await page.waitForTimeout(1_000);

    // Click "Qualify All" (or individual "Qualify" on the file)
    const qualifyAllBtn = page.getByRole('button', { name: /qualify all/i });
    const qualifyBtn = page.getByRole('button', { name: /^qualify$/i }).first();

    if (await qualifyAllBtn.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await qualifyAllBtn.click();
    } else {
      // Fall back to individual qualify button
      await qualifyBtn.click();
    }

    // Wait for qualification task to complete
    // When done, scores appear in the table below
    await expect(
      page.locator('table').last().getByText(UPLOAD.fileName),
    ).toBeVisible({ timeout: 120_000 });
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 6: Verify qualification results
  // ────────────────────────────────────────────────────────────────────────
  test('Step 6: Verify qualification results', async ({ appShell, page }) => {
    test.setTimeout(120_000);

    // Re-navigate and re-select context
    await appShell.goToProfiling();
    await expect(
      page.getByText('Data Profiling & Qualification'),
    ).toBeVisible({ timeout: 10_000 });

    // Select project
    const projectSelect = page.locator('button[role="combobox"]').first();
    await projectSelect.click();
    await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
    await page.waitForTimeout(2_000);

    // Select entity type
    const entitySelect = page.locator('button[role="combobox"]').nth(1);
    await entitySelect.click();
    await page.getByRole('option', { name: new RegExp(ENTITY.code, 'i') }).first().click();
    await page.waitForTimeout(2_000);

    // Verify the scores table contains the file
    const scoresTable = page.locator('table').last();
    await expect(scoresTable.getByText(UPLOAD.fileName)).toBeVisible({ timeout: 10_000 });

    // Verify readiness score is visible (progress bar element)
    const fileRow = scoresTable.locator('tr').filter({ hasText: UPLOAD.fileName }).first();
    const progressBar = fileRow.locator('[role="progressbar"]');
    await expect(progressBar).toBeVisible({ timeout: 5_000 });

    // Verify decision badge is visible — one of the known decision types
    const decisionBadge = fileRow.getByText(
      /Blocked|Ready|Fixes Needed|Review|Exception|Pending/,
    );
    await expect(decisionBadge.first()).toBeVisible({ timeout: 5_000 });

    // Verify confidence score is visible (font-mono percentage text)
    const confidenceCell = fileRow.locator('td').nth(4); // 0-indexed: expand, file, entity, readiness, confidence
    await expect(confidenceCell).toContainText(/%/, { timeout: 5_000 });

    // Expand the row by clicking the chevron to verify QualificationReport renders
    const expandChevron = fileRow.locator('td').first();
    await expandChevron.click();
    await page.waitForTimeout(1_000);

    // The expanded detail should show the Readiness Score summary card
    // (search page-wide — the expanded content is inside the table DOM
    //  but Playwright table scoping can be unreliable for nested content)
    await expect(
      page.getByText('Readiness Score').first(),
    ).toBeVisible({ timeout: 5_000 });

    // Verify the Override Decision button is also rendered
    await expect(
      page.getByText('Override Decision').first(),
    ).toBeVisible({ timeout: 3_000 });
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 7: Navigate to Source Tables & trigger rule execution
  // ────────────────────────────────────────────────────────────────────────
  test('Step 7: Navigate to Source Tables & trigger rule execution', async ({ appShell, page }) => {
    test.setTimeout(180_000);

    // ── 7a. Navigate to Source Tables page ──────────────────────────────
    await appShell.goToSourceTables();
    await expect(
      page.getByText('Source Tables').first(),
    ).toBeVisible({ timeout: 10_000 });

    // ── 7b. Select the project (native <select> element) ──────────────
    const projectSelect = page.locator('select').first();
    await expect(projectSelect).toBeVisible({ timeout: 5_000 });
    const matchingOption = projectSelect.locator('option', { hasText: PROJECT.name }).first();
    const optionValue = await matchingOption.getAttribute('value');
    expect(optionValue, `Option containing "${PROJECT.name}" must exist`).toBeTruthy();
    await projectSelect.selectOption(optionValue!);
    await page.waitForTimeout(2_000);

    // ── 7c. Verify the promoted source table is visible ─────────────────
    // The table list renders table_name (e.g. "src_..._supplier_v1") in a font-mono td
    const sourceTableRow = page.locator('table tbody tr').filter({
      hasText: /supplier/i,
    }).first();
    await expect(sourceTableRow).toBeVisible({ timeout: 10_000 });

    // Click the Eye icon (View Data) button — rows don't have onClick
    const viewDataBtn = sourceTableRow.locator('button[title="View Data"]');
    await expect(viewDataBtn).toBeVisible({ timeout: 3_000 });
    await viewDataBtn.click();
    await page.waitForTimeout(3_000);

    // ── 7d. Verify data grid is loaded ──────────────────────────────────
    // The data view should show column headers and row data
    await expect(
      page.getByText('Data Quality Rules').first(),
    ).toBeVisible({ timeout: 10_000 });

    // ── 7e. Click "Run Rules" to trigger execution ──────────────────────
    const runRulesBtn = page.getByRole('button', { name: /run rules/i });
    await expect(runRulesBtn).toBeVisible({ timeout: 5_000 });
    await runRulesBtn.click();

    // ── 7f. Confirm execution in the confirmation dialog ────────────────
    const executeAllBtn = page.getByRole('button', { name: /execute all rules/i });
    await expect(executeAllBtn).toBeVisible({ timeout: 5_000 });
    await executeAllBtn.click();

    // ── 7g. Wait for execution progress bar ─────────────────────────────
    // The executing state shows a progress bar with "% complete"
    await expect(
      page.getByText(/\d+% complete/).first(),
    ).toBeVisible({ timeout: 15_000 });

    // ── 7h. Wait for execution to complete ──────────────────────────────
    // Success state shows "Rule execution completed successfully"
    await expect(
      page.getByText(/completed successfully|View History/).first(),
    ).toBeVisible({ timeout: 120_000 });

    console.log('[Rule Execution] Execution completed via UI');
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 8: Verify rule execution results & column health summary
  // ────────────────────────────────────────────────────────────────────────
  test('Step 8: Verify rule execution results & column health summary', async () => {
    test.setTimeout(60_000);

    const api = new ApiClient();
    const user = process.env.TEST_USER ?? 'Admin';
    const pass = process.env.TEST_PASS ?? 'Admin';
    await api.loginViaUsers(user, pass);

    // ── 8a. Find the project and its promoted source table ──────────────
    const project = await api.findProjectByName(PROJECT.name);
    expect(project, 'Project must exist').toBeTruthy();

    const promotions = await api.listPromotions({ project_id: project!.id });
    const completedPromo = promotions.find(
      (p) => p.promotion_status === 'completed' && p.source_table_id,
    );
    expect(
      completedPromo,
      'A completed promotion with source_table_id must exist',
    ).toBeTruthy();

    const sourceTableId = completedPromo!.source_table_id!;
    console.log(`[Rule Results] Source table: ${sourceTableId}`);

    // ── 8b. Verify at least one completed execution run exists ──────────
    const runsData = await api.getRuleExecutionRuns(sourceTableId);
    expect(runsData.total, 'At least one execution run must exist').toBeGreaterThan(0);

    const completedRun = runsData.runs.find((r) => r.status === 'COMPLETED');
    expect(
      completedRun,
      'At least one COMPLETED execution run must exist',
    ).toBeTruthy();

    const runId = completedRun!.id;
    console.log(`[Rule Results] Completed run: ${runId}`);
    console.log(`[Rule Results]   Entity: ${completedRun!.entity_type}`);
    console.log(`[Rule Results]   Rules: ${completedRun!.total_rules}`);
    console.log(`[Rule Results]   Rows: ${completedRun!.total_rows}`);
    console.log(`[Rule Results]   Groups: ${completedRun!.groups_completed}/${completedRun!.total_groups}`);
    console.log(`[Rule Results]   Duration: ${completedRun!.duration_ms}ms`);

    // ── 8c. Verify column summary ───────────────────────────────────────
    const colSummary = await api.getColumnSummary(runId);
    console.log(`[Rule Results] Columns with rules: ${colSummary.total_columns_with_rules}`);

    expect(
      colSummary.total_columns_with_rules,
      'At least one column should have rule results',
    ).toBeGreaterThan(0);

    // Log column health
    let healthyCols = 0;
    let warningCols = 0;
    let criticalCols = 0;

    for (const col of colSummary.columns) {
      const health = col.pass_rate >= 95 ? 'OK' : col.pass_rate >= 80 ? 'WARN' : 'FAIL';
      console.log(
        `[Rule Results]   ${health} ${col.field_name}: ` +
        `${col.pass_rate.toFixed(1)}% pass (${col.passed_count} passed, ${col.failed_count} failed, ${col.rules_applied} rules)`,
      );

      if (col.pass_rate >= 95) healthyCols++;
      else if (col.pass_rate >= 80) warningCols++;
      else criticalCols++;
    }

    console.log(
      `[Rule Results] Health: ${healthyCols} healthy, ${warningCols} warning, ${criticalCols} critical`,
    );

    // ── 8d. Verify per-column rule details for at least one column ──────
    const targetCol = colSummary.columns.find((c) => c.failed_count > 0)
      ?? colSummary.columns[0];

    const colRules = await api.getColumnRules(runId, targetCol.field_name);
    expect(
      colRules.total_rules,
      `Column "${targetCol.field_name}" should have at least one rule`,
    ).toBeGreaterThan(0);

    console.log(`[Rule Results] Column "${targetCol.field_name}" rule detail:`);
    for (const rule of colRules.rules) {
      console.log(
        `[Rule Results]   ${rule.rule_code}: ${rule.rule_name} — ` +
        `passed=${rule.records_passed}, failed=${rule.records_failed}, modified=${rule.records_modified}`,
      );
    }

    // ── 8e. Verify execution produced meaningful results ────────────────
    expect(
      completedRun!.total_rules,
      'Execution should have processed at least one rule',
    ).toBeGreaterThan(0);

    expect(
      completedRun!.total_rows,
      'Execution should have processed at least one row',
    ).toBeGreaterThan(0);

    console.log('[Rule Results] Rule execution golden path PASSED');
  });
});
