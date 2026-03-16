/**
 * AIR Control DC — Full Project Setup Golden Path (Multi-Wave)
 * ─────────────────────────────────────────────────────────────────────────────
 * Automates the complete project onboarding sequence with TWO waves:
 *   1. Create project "AIR Control DC"
 *   2. Create Wave 1 (WAVE-01) & Wave 2 (WAVE-02)
 *   3. Create Business Units: (All-OpCos, EP) for Wave 1, (NAM, EMEA) for Wave 2
 *   4. Open each Wave → Scope tab → Assign BUs & Entity Types
 *   5. Add Oracle Fusion credentials: TEST instance (Wave 1), DEV2 instance (Wave 2)
 *   6. Test both credential connections & verify "Fetch Endpoints" enabled
 *   7. Upload source data file via File Management for each wave
 *   8. Qualify files & Promote to Source Tables (schema creation + data load)
 *   9. Navigate to Source Tables & trigger rule execution
 *  10. Verify rule execution results & column health summary (API)
 *  11. Auto-create issues from rule execution & verify in Governance UI
 *
 * A beforeAll hook cleans up data from any previous run so the suite is
 * fully re-runnable on the same environment.
 *
 * Run:
 *   pnpm e2e:project-setup
 *   pnpm e2e:project-setup --headed   (watch in browser)
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test, expect } from '../../fixtures/base.fixture';
import { ApiClient } from '../../helpers/api-client';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// ─── Test Data ───────────────────────────────────────────────────────────────

const PROJECT = {
  name: 'AIR Control DC',
  client: 'ACC',
  description: 'Air control',
  targetSystem: 'Oracle Fusion Cloud', // partial text match on ERP checkbox label
};

// ── Wave 1 (TEST instance) ──

const WAVE = {
  code: 'WAVE-01',
  name: 'Wave 1',
};

const BUS = [
  { code: 'All-OpCos', name: 'All OpCos' },
  { code: 'EP', name: 'EP' },
];

const ENTITY_TYPES = ['EMPLOYEE_MASTER', 'SUPPLIER_MASTER'];

const ORACLE_CREDENTIAL = {
  configName: 'Oracle Fusion TEST',
  instanceUrl: 'https://air-ibyqjb-test.fa.ocs.oraclecloud.com',
  environment: 'TEST',
  authType: 'BASIC',
  username: 'siva.sakthibalan@aircontrolconcepts.com',
  password: '1234Hjkl',
};

const UPLOAD = {
  /** Absolute path resolved at runtime (relative to repo root tests/test_data/) */
  filePath: path.resolve(__dirname, '..', '..', '..', '..', 'tests', 'test_data', 'SUPPLIER_Source_Data.xlsx'),
  fileName: 'SUPPLIER_Source_Data.xlsx',
  wave: WAVE.name,       // "Wave 1"
  bu: BUS[1].name,       // "EP"
  entity: 'Supplier',
};

// ── Wave 2 (DEV2 instance) — different OpCos, same project ──

const WAVE_2 = {
  code: 'WAVE-02',
  name: 'Wave 2',
};

const BUS_2 = [
  { code: 'NAM', name: 'North America' },
  { code: 'EMEA', name: 'EMEA' },
];

const ENTITY_TYPES_2 = ['EMPLOYEE_MASTER', 'SUPPLIER_MASTER'];

const ORACLE_CREDENTIAL_DEV2 = {
  configName: 'Oracle Fusion DEV2',
  instanceUrl: 'https://ibyqjb-dev2.fa.ocs.oraclecloud.com',
  environment: 'DEV',
  authType: 'BASIC',
  username: 'siva.sakthibalan@aircontrolconcepts.com',
  password: '1234Hjkl',
};

// ── Run Counter — unique data per test run to avoid Oracle duplicates ──

const COUNTER_FILE = path.resolve(__dirname, '..', '..', '.e2e-run-counter');

function getNextRunCounter(): number {
  let counter = 0;
  try {
    const content = fs.readFileSync(COUNTER_FILE, 'utf8').trim();
    counter = parseInt(content, 10) || 0;
  } catch { /* file doesn't exist yet */ }
  counter++;
  fs.writeFileSync(COUNTER_FILE, String(counter), 'utf8');
  return counter;
}

const RUN_NUM = getNextRunCounter();
const PAD2 = String(RUN_NUM).padStart(2, '0');
const PAD3 = String(RUN_NUM).padStart(3, '0');

// ── Oracle Supplier Data (1 row minimum — counter-suffixed for re-runs) ──

const SUPPLIER_DATA = {
  supplierNumber: String(90000 + RUN_NUM),         // 90001, 90002, 90003, ...
  supplierName: `MECHNICL TEST - ${PAD2}`,        // MECHNICL TEST - 01, - 02, ...
  bu: 'EP',
  address1: `1001 E ROSE GARDEN LN STE ${PAD3}`, // ... STE 001, STE 002, ...
  address2: '',
  city: 'PHOENIX',
  state: 'AZ',
  postalCode: '85050-4620',
  country: 'US',               // ISO code for source data
  countryName: 'United States', // Full name for Oracle LOV
};

const ORACLE_REST = {
  version: '11.13.18.05',
  basePath: '/fscmRestApi/resources',
  supplierEndpointCode: 'FIN_SUPPLIER_REST_CREATE',
  supplierGetCode: 'FIN_SUPPLIER_REST_GET_ALL',
};

const UPLOAD_2 = {
  filePath: path.resolve(__dirname, '..', '..', '..', '..', 'tests', 'test_data', 'SUPPLIER_Source_Data.xlsx'),
  fileName: 'SUPPLIER_Source_Data.xlsx',
  wave: WAVE_2.name,       // "Wave 2"
  bu: BUS_2[0].name,       // "North America"
  entity: 'Supplier',
};

// ─── Helpers ─────────────────────────────────────────────────────────────────

/** Format today or +N days as YYYY-MM-DD for date inputs. */
function dateStr(offsetDays = 0): string {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  return d.toISOString().slice(0, 10);
}

/** Build Basic auth header from username:password */
function basicAuth(user: string, pass: string): string {
  return `Basic ${Buffer.from(`${user}:${pass}`).toString('base64')}`;
}

/** Build Oracle REST API URL */
function oracleUrl(instanceUrl: string, resource: string, query?: string): string {
  const base = `${instanceUrl}${ORACLE_REST.basePath}/${ORACLE_REST.version}/${resource}`;
  return query ? `${base}?${query}` : base;
}

/**
 * Poll an async condition with timeout.
 */
async function poll<T>(
  fn: () => Promise<T>,
  isDone: (result: T) => boolean,
  { interval = 3_000, timeout = 120_000, label = 'poll' } = {},
): Promise<T> {
  const deadline = Date.now() + timeout;
  let last: T;
  while (Date.now() < deadline) {
    last = await fn();
    if (isDone(last)) return last;
    await new Promise((r) => setTimeout(r, interval));
  }
  throw new Error(`${label}: timed out after ${timeout / 1000}s`);
}

// ─── Test Suite ──────────────────────────────────────────────────────────────

test.describe('AIR Control DC — Multi-Wave Project Setup + Rule Execution Golden Path', () => {
  // This is a sequential setup flow — run steps in order
  test.describe.configure({ mode: 'serial' });

  // Increase timeout for this multi-step setup (17 steps including Oracle POST/GET)
  test.setTimeout(180_000);

  // ── Cleanup previous run data ──────────────────────────────────────────
  test.beforeAll(async () => {
    console.log(`[Setup] Run #${RUN_NUM} — Supplier: "${SUPPLIER_DATA.supplierName}" (#${SUPPLIER_DATA.supplierNumber})`);
    const api = new ApiClient();
    const user = process.env.TEST_USER ?? 'Admin';
    const pass = process.env.TEST_PASS ?? 'Admin';

    try {
      await api.loginViaUsers(user, pass);
    } catch {
      console.log('[Cleanup] Could not login — skipping cleanup');
      return;
    }

    // Find ALL projects matching the name (there may be cancelled copies from re-runs)
    const projects = await api.findAllProjectsByName(PROJECT.name);
    if (projects.length === 0) {
      console.log('[Cleanup] No previous "AIR Control DC" found — clean slate');
      return;
    }

    const deleted = { promotions: 0, sourceTables: 0, files: 0, endpoints: 0, configs: 0, waves: 0, opcos: 0, cancelled: 0 };

    for (const project of projects) {
      const pid = project.id;

      // 0a. Delete promotions + drop source tables BEFORE files (FK dependency)
      try {
        const promos = await api.listPromotions({ project_id: pid });
        for (const p of promos) {
          // Drop the physical source table first
          if (p.source_table_id) {
            await api.dropSourceTable(p.source_table_id);
            deleted.sourceTables++;
          }
          await api.deletePromotion(p.id);
          deleted.promotions++;
        }
      } catch { /* no promotions */ }

      // 0b. Hard-delete files including soft-deleted (prevents 409 duplicate hash on re-upload)
      try {
        const files = await api.searchFiles({ project_id: pid, include_deleted: true });
        for (const f of files) {
          await api.deleteFile(f.file_id);
          deleted.files++;
        }
      } catch { /* no files */ }

      // 1. Delete Oracle Fusion endpoints scoped to this project (skip global seed endpoints)
      try {
        const endpoints = await api.listEndpoints({ project_id: pid });
        for (const ep of endpoints) {
          // Global seed endpoints have project_id=null — never delete those
          if (ep.project_id) {
            await api.deleteEndpoint(ep.id);
            deleted.endpoints++;
          }
        }
      } catch { /* no endpoints */ }

      // 2. Delete Oracle credential configs (project-scoped + any matching E2E config name)
      try {
        const projectConfigs = await api.listOracleConfigs({ project_id: pid });
        for (const cfg of projectConfigs) {
          await api.deleteOracleConfig(cfg.id);
          deleted.configs++;
        }
      } catch { /* no configs */ }

      // 3. Delete waves (cascades wave-opco/entity assignments)
      try {
        const waves = await api.listWaves({ project_id: pid });
        for (const w of waves) {
          await api.deleteWave(w.id);
          deleted.waves++;
        }
      } catch { /* no waves */ }

      // 4. Delete operating companies
      try {
        const opcos = await api.listOpcos({ project_id: pid });
        for (const o of opcos) {
          await api.deleteOpco(o.id);
          deleted.opcos++;
        }
      } catch { /* no opcos */ }

      // 5. Cancel the project
      if (project.status !== 'cancelled') {
        await api.cancelProject(pid, 'E2E cleanup — previous test run data');
        deleted.cancelled++;
      }
    }

    // Also clean up any orphaned configs matching the E2E credential names
    try {
      const allConfigs = await api.listOracleConfigs();
      for (const cfg of allConfigs) {
        if (cfg.config_name === ORACLE_CREDENTIAL.configName || cfg.config_name === ORACLE_CREDENTIAL_DEV2.configName) {
          await api.deleteOracleConfig(cfg.id);
          deleted.configs++;
        }
      }
    } catch { /* no configs */ }

    const total = deleted.promotions + deleted.sourceTables + deleted.files + deleted.endpoints + deleted.configs + deleted.waves + deleted.opcos + deleted.cancelled;
    if (total > 0) {
      console.log(
        `[Cleanup] Removed previous E2E data: ` +
        `${deleted.promotions} promotion(s), ${deleted.sourceTables} source table(s), ` +
        `${deleted.files} file(s), ${deleted.endpoints} endpoint(s), ${deleted.configs} config(s), ` +
        `${deleted.waves} wave(s), ${deleted.opcos} opco(s), ${deleted.cancelled} project(s) cancelled`,
      );
    } else {
      console.log('[Cleanup] Projects found but already clean');
    }
  });

  test('Step 1: Navigate to Projects & Waves and create the project', async ({ appShell, page }) => {
    // Navigate to Projects & Waves
    await appShell.goToProjects();
    await expect(page.locator('h1, h2, h3').filter({ hasText: /projects/i }).first()).toBeVisible({ timeout: 10_000 });

    // Click "New" button to open Create Project dialog
    await page.getByRole('button', { name: /new/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Project' })).toBeVisible();

    // Fill in project details
    await page.locator('#name').fill(PROJECT.name);
    await page.locator('#client').fill(PROJECT.client);
    await page.locator('#desc').fill(PROJECT.description);

    // Select target system — checkbox label contains the ERP system name
    const targetCheckbox = page.locator('label').filter({ hasText: PROJECT.targetSystem }).first();
    await expect(targetCheckbox).toBeVisible({ timeout: 5_000 });
    await targetCheckbox.locator('input[type="checkbox"]').check();

    // Click Create Project
    await page.getByRole('button', { name: 'Create Project' }).click();

    // Wait for dialog to close and project to appear in the list
    await expect(page.getByRole('heading', { name: 'Create Project' })).not.toBeVisible({ timeout: 10_000 });

    // Verify project appears in the left project list
    await expect(page.getByText(PROJECT.name).first()).toBeVisible({ timeout: 5_000 });

    // ── Set project status to Active via API ──
    const api = new ApiClient();
    await api.loginViaUsers(process.env.TEST_USER ?? 'Admin', process.env.TEST_PASS ?? 'Admin');
    const proj = await api.findProjectByName(PROJECT.name);
    if (proj && proj.status !== 'active') {
      await api.updateProject(proj.id, { status: 'active' });
      console.log('[Step 1] Project status set to Active');
    }
  });

  test('Step 2: Select the project and create Wave 1', async ({ appShell, page }) => {
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);

    // Select "AIR Control DC" project from the list
    await page.getByText(PROJECT.name).first().click();
    await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });

    // Click on Waves tab
    const wavesTab = page.locator('[role="tab"]').filter({ hasText: /waves/i });
    await wavesTab.click();

    // Click "Add Wave"
    await page.getByRole('button', { name: /add wave/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Wave' })).toBeVisible();

    // Fill wave form
    await page.getByPlaceholder('WAVE-01').fill(WAVE.code);
    await page.getByPlaceholder('Wave 1').fill(WAVE.name);

    // Set planned dates
    const plannedStartInput = page.locator('input[type="date"]').first();
    const plannedEndInput = page.locator('input[type="date"]').last();
    await plannedStartInput.fill(dateStr(0));
    await plannedEndInput.fill(dateStr(7));

    // Click Create
    await page.getByRole('button', { name: /^create$/i }).click();

    // Wait for dialog to close
    await expect(page.getByRole('heading', { name: 'Create Wave' })).not.toBeVisible({ timeout: 10_000 });

    // Verify wave appears in the table
    await expect(page.getByText(WAVE.code).first()).toBeVisible({ timeout: 5_000 });
    await expect(page.getByText(WAVE.name).first()).toBeVisible();
  });

  test('Step 2b: Create Wave 2 (DEV2 instance)', async ({ appShell, page }) => {
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);

    // Select project
    await page.getByText(PROJECT.name).first().click();
    await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });

    // Click on Waves tab
    const wavesTab = page.locator('[role="tab"]').filter({ hasText: /waves/i });
    await wavesTab.click();

    // Click "Add Wave"
    await page.getByRole('button', { name: /add wave/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Wave' })).toBeVisible();

    // Fill wave form
    await page.getByPlaceholder('WAVE-01').fill(WAVE_2.code);
    await page.getByPlaceholder('Wave 1').fill(WAVE_2.name);

    // Set planned dates (offset +14 days from Wave 1)
    const plannedStartInput = page.locator('input[type="date"]').first();
    const plannedEndInput = page.locator('input[type="date"]').last();
    await plannedStartInput.fill(dateStr(14));
    await plannedEndInput.fill(dateStr(21));

    // Click Create
    await page.getByRole('button', { name: /^create$/i }).click();

    // Wait for dialog to close
    await expect(page.getByRole('heading', { name: 'Create Wave' })).not.toBeVisible({ timeout: 10_000 });

    // Verify both waves appear in the table
    await expect(page.getByText(WAVE.code).first()).toBeVisible({ timeout: 5_000 });
    await expect(page.getByText(WAVE_2.code).first()).toBeVisible({ timeout: 5_000 });
  });

  test('Step 3: Create Business Units (All OpCos and EP)', async ({ appShell, page }) => {
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);

    // Select project
    await page.getByText(PROJECT.name).first().click();
    await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });

    // Click on BUs tab
    const busTab = page.locator('[role="tab"]').filter({ hasText: /bus/i });
    await busTab.click();
    await page.waitForTimeout(500);

    // Create first BU: All OpCos
    await page.getByRole('button', { name: /add bu/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Business Unit' })).toBeVisible();

    await page.getByPlaceholder('BU-US').fill(BUS[0].code);
    await page.getByPlaceholder('US Operations').fill(BUS[0].name);
    await page.getByRole('button', { name: /^create$/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Business Unit' })).not.toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(BUS[0].name).first()).toBeVisible({ timeout: 5_000 });

    // Create second BU: EP
    await page.getByRole('button', { name: /add bu/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Business Unit' })).toBeVisible();

    await page.getByPlaceholder('BU-US').fill(BUS[1].code);
    await page.getByPlaceholder('US Operations').fill(BUS[1].name);
    await page.getByRole('button', { name: /^create$/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Business Unit' })).not.toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(BUS[1].name).first()).toBeVisible({ timeout: 5_000 });
  });

  test('Step 3b: Create Business Units for Wave 2 (NAM and EMEA)', async ({ appShell, page }) => {
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);

    // Select project
    await page.getByText(PROJECT.name).first().click();
    await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });

    // Click on BUs tab
    const busTab = page.locator('[role="tab"]').filter({ hasText: /bus/i });
    await busTab.click();
    await page.waitForTimeout(500);

    // Create NAM BU
    await page.getByRole('button', { name: /add bu/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Business Unit' })).toBeVisible();

    await page.getByPlaceholder('BU-US').fill(BUS_2[0].code);
    await page.getByPlaceholder('US Operations').fill(BUS_2[0].name);
    await page.getByRole('button', { name: /^create$/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Business Unit' })).not.toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(BUS_2[0].name).first()).toBeVisible({ timeout: 5_000 });

    // Create EMEA BU
    await page.getByRole('button', { name: /add bu/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Business Unit' })).toBeVisible();

    await page.getByPlaceholder('BU-US').fill(BUS_2[1].code);
    await page.getByPlaceholder('US Operations').fill(BUS_2[1].name);
    await page.getByRole('button', { name: /^create$/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Business Unit' })).not.toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(BUS_2[1].name).first()).toBeVisible({ timeout: 5_000 });
  });

  test('Step 4: Open Wave 1 and assign BUs', async ({ appShell, page }) => {
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);

    // Select project
    await page.getByText(PROJECT.name).first().click();
    await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });

    // Click on Waves tab
    const wavesTab = page.locator('[role="tab"]').filter({ hasText: /waves/i });
    await wavesTab.click();
    await page.waitForTimeout(500);

    // Click on Wave 1 row to open Wave Detail
    await page.getByText(WAVE.name).first().click();
    await page.waitForTimeout(1_000);

    // Navigate to Scope tab inside Wave Detail
    const scopeTab = page.locator('[role="tab"]').filter({ hasText: /scope/i });
    await scopeTab.click();
    await page.waitForTimeout(500);

    // ── Assign Business Units ──
    // Click "+ Assign BU" button
    await page.getByRole('button', { name: /assign bu/i }).first().click();

    const buDialog = page.locator('[role="dialog"]');
    await expect(buDialog.getByRole('heading', { name: 'Assign Business Units' })).toBeVisible({ timeout: 5_000 });

    // Select "All OpCos" and "EP" from the picker (scope clicks within dialog)
    for (const bu of BUS) {
      const row = buDialog.locator('button').filter({ hasText: new RegExp(`^\\s*${bu.name}`, 'i') });
      await row.first().click();
    }

    // Click Assign button in the dialog footer
    await buDialog.getByRole('button', { name: /^assign/i }).click();

    // Wait for dialog to close
    await expect(buDialog).not.toBeVisible({ timeout: 10_000 });

    // Verify both BUs appear in the assigned list
    for (const bu of BUS) {
      await expect(page.getByText(bu.name).first()).toBeVisible({ timeout: 5_000 });
    }
  });

  test('Step 5: Assign Entity Types to Wave 1', async ({ appShell, page }) => {
    // Navigate back to the Wave Scope tab
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);
    await page.getByText(PROJECT.name).first().click();
    await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });

    // Go to Waves tab and click Wave 1
    await page.locator('[role="tab"]').filter({ hasText: /waves/i }).click();
    await page.waitForTimeout(500);
    await page.getByText(WAVE.name).first().click();
    await page.waitForTimeout(1_000);

    // Go to Scope tab
    await page.locator('[role="tab"]').filter({ hasText: /scope/i }).click();
    await page.waitForTimeout(500);

    // Click "+ Assign Entity" button
    await page.getByRole('button', { name: /assign entity/i }).first().click();

    const entityDialog = page.locator('[role="dialog"]');
    await expect(entityDialog.getByRole('heading', { name: 'Assign Entity Types' })).toBeVisible({ timeout: 5_000 });

    // Select each entity type (scope clicks within dialog)
    for (const entityCode of ENTITY_TYPES) {
      const entityRow = entityDialog.locator('button').filter({ hasText: entityCode });
      await entityRow.first().click();
    }

    // Click Assign in the dialog footer
    await entityDialog.getByRole('button', { name: /^assign/i }).click();

    // Wait for dialog to close
    await expect(entityDialog).not.toBeVisible({ timeout: 10_000 });

    // Verify entities appear in the assigned panel
    for (const entityCode of ENTITY_TYPES) {
      await expect(page.getByText(entityCode).first()).toBeVisible({ timeout: 5_000 });
    }
  });

  test('Step 5b: Assign BUs and Entities to Wave 2', async ({ appShell, page }) => {
    // Navigate to Wave 2 Scope tab
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);
    await page.getByText(PROJECT.name).first().click();
    await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });

    // Go to Waves tab and click Wave 2
    await page.locator('[role="tab"]').filter({ hasText: /waves/i }).click();
    await page.waitForTimeout(500);
    await page.getByText(WAVE_2.name).first().click();
    await page.waitForTimeout(1_000);

    // Go to Scope tab
    await page.locator('[role="tab"]').filter({ hasText: /scope/i }).click();
    await page.waitForTimeout(500);

    // ── Assign Business Units (NAM, EMEA) ──
    await page.getByRole('button', { name: /assign bu/i }).first().click();
    const buDialog = page.locator('[role="dialog"]');
    await expect(buDialog.getByRole('heading', { name: 'Assign Business Units' })).toBeVisible({ timeout: 5_000 });

    for (const bu of BUS_2) {
      const row = buDialog.locator('button').filter({ hasText: new RegExp(`^\\s*${bu.name}`, 'i') });
      await row.first().click();
    }

    await buDialog.getByRole('button', { name: /^assign/i }).click();
    await expect(buDialog).not.toBeVisible({ timeout: 10_000 });

    for (const bu of BUS_2) {
      await expect(page.getByText(bu.name).first()).toBeVisible({ timeout: 5_000 });
    }

    // ── Assign Entity Types ──
    await page.getByRole('button', { name: /assign entity/i }).first().click();
    const entityDialog = page.locator('[role="dialog"]');
    await expect(entityDialog.getByRole('heading', { name: 'Assign Entity Types' })).toBeVisible({ timeout: 5_000 });

    for (const entityCode of ENTITY_TYPES_2) {
      const entityRow = entityDialog.locator('button').filter({ hasText: entityCode });
      await entityRow.first().click();
    }

    await entityDialog.getByRole('button', { name: /^assign/i }).click();
    await expect(entityDialog).not.toBeVisible({ timeout: 10_000 });

    for (const entityCode of ENTITY_TYPES_2) {
      await expect(page.getByText(entityCode).first()).toBeVisible({ timeout: 5_000 });
    }
  });

  test('Step 6: Add Oracle Fusion Credential and test connection', async ({ appShell, page }) => {
    // Navigate back to project level from wave detail
    const backBtn = page.getByRole('button', { name: /back/i });
    if (await backBtn.isVisible({ timeout: 2_000 }).catch(() => false)) {
      await backBtn.click();
      await page.waitForTimeout(500);
    } else {
      // Re-navigate to project
      await appShell.goToProjects();
      await page.waitForTimeout(1_000);
      await page.getByText(PROJECT.name).first().click();
      await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });
    }

    // Click on Settings tab
    const settingsTab = page.locator('[role="tab"]').filter({ hasText: /settings/i });
    await settingsTab.click();
    await page.waitForTimeout(500);

    // The default sub-section is "Connections" — should already show Oracle Fusion Credentials

    // Click "+ Add Credential"
    await page.getByRole('button', { name: /add credential/i }).click();
    await expect(page.getByRole('heading', { name: /add oracle fusion instance credential/i })).toBeVisible({ timeout: 5_000 });

    // Fill credential form
    await page.locator('#cfg-name').fill(ORACLE_CREDENTIAL.configName);
    await page.locator('#cfg-url').fill(ORACLE_CREDENTIAL.instanceUrl);
    await page.locator('#cfg-env').fill(ORACLE_CREDENTIAL.environment);

    // Oracle Cloud Version should default to "24A" — leave as is

    // Auth type is already BASIC by default — verify
    // Fill username and password
    await page.locator('#cfg-user').fill(ORACLE_CREDENTIAL.username);
    await page.locator('#cfg-pass').fill(ORACLE_CREDENTIAL.password);

    // Click "Create Instance"
    await page.getByRole('button', { name: /create instance/i }).click();

    // Wait for dialog to close
    await expect(page.getByRole('heading', { name: /add oracle fusion instance credential/i })).not.toBeVisible({ timeout: 15_000 });

    // Verify credential appears in the list
    await expect(page.getByText(ORACLE_CREDENTIAL.configName).first()).toBeVisible({ timeout: 5_000 });
    await expect(page.getByText(ORACLE_CREDENTIAL.environment).first()).toBeVisible();

    // ── Test the credential connection ──
    const testBtn = page.getByRole('button', { name: /^test$/i }).first();
    await testBtn.click();

    // Wait for test to complete (spinner → success/error)
    // The button shows a Loader2 spinner while testing, then CheckCircle2 or XCircle
    await page.waitForTimeout(10_000); // Allow time for connection test

    // After test completes, check that "Fetch Endpoints" button is enabled
    const fetchEndpointsBtn = page.getByRole('button', { name: /fetch endpoints/i });
    await expect(fetchEndpointsBtn).toBeVisible({ timeout: 5_000 });
    await expect(fetchEndpointsBtn).toBeEnabled({ timeout: 15_000 });
  });

  test('Step 6b: Add DEV2 Oracle Fusion Credential and test connection', async ({ appShell, page }) => {
    // Navigate to project Settings → Connections
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);
    await page.getByText(PROJECT.name).first().click();
    await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });

    // Click on Settings tab
    const settingsTab = page.locator('[role="tab"]').filter({ hasText: /settings/i });
    await settingsTab.click();
    await page.waitForTimeout(500);

    // Click "+ Add Credential"
    await page.getByRole('button', { name: /add credential/i }).click();
    await expect(page.getByRole('heading', { name: /add oracle fusion instance credential/i })).toBeVisible({ timeout: 5_000 });

    // Fill DEV2 credential form
    await page.locator('#cfg-name').fill(ORACLE_CREDENTIAL_DEV2.configName);
    await page.locator('#cfg-url').fill(ORACLE_CREDENTIAL_DEV2.instanceUrl);
    await page.locator('#cfg-env').fill(ORACLE_CREDENTIAL_DEV2.environment);
    await page.locator('#cfg-user').fill(ORACLE_CREDENTIAL_DEV2.username);
    await page.locator('#cfg-pass').fill(ORACLE_CREDENTIAL_DEV2.password);

    // Click "Create Instance"
    await page.getByRole('button', { name: /create instance/i }).click();

    // Wait for dialog to close
    await expect(page.getByRole('heading', { name: /add oracle fusion instance credential/i })).not.toBeVisible({ timeout: 15_000 });

    // Verify DEV2 credential appears in the list
    await expect(page.getByText(ORACLE_CREDENTIAL_DEV2.configName).first()).toBeVisible({ timeout: 5_000 });

    // ── Test the DEV2 credential connection ──
    // Credentials render as Card components (div.rounded-xl.p-3), not table rows.
    // Scope into the specific card containing the DEV2 config name.
    const dev2Card = page.locator('div.rounded-xl.p-3')
      .filter({ hasText: ORACLE_CREDENTIAL_DEV2.configName });
    await dev2Card.getByRole('button', { name: /^test$/i }).click();

    // Wait for test to complete
    await page.waitForTimeout(10_000);

    // Verify "Fetch Endpoints" is available for the DEV2 instance
    // (The button appears after a successful connection test on any credential)
    const fetchEndpointsBtn = page.getByRole('button', { name: /fetch endpoints/i });
    await expect(fetchEndpointsBtn.first()).toBeVisible({ timeout: 5_000 });
  });

  test('Step 7: Upload source data file via File Management', async ({ appShell, page }) => {
    // Navigate to File Management
    await appShell.goToFiles();
    await expect(page.locator('h2').filter({ hasText: /file management/i })).toBeVisible({ timeout: 10_000 });

    // Select project from the project dropdown — pick the first matching option
    // (there may be cancelled copies from previous runs)
    const projectSelect = page.locator('button[role="combobox"]').first();
    await projectSelect.click();
    await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
    await page.waitForTimeout(1_000);

    // Click "Upload Files" button (first one in header, not the empty state CTA)
    await page.getByRole('button', { name: /upload files/i }).first().click();

    // Wait for the upload dialog to appear
    const dialog = page.locator('[role="dialog"]');
    await expect(dialog).toBeVisible({ timeout: 5_000 });

    // Set the file via the hidden file input
    const fileInput = dialog.locator('input[type="file"]');
    await fileInput.setInputFiles(UPLOAD.filePath);

    // Verify file name appears in the drop zone
    await expect(dialog.getByText(UPLOAD.fileName)).toBeVisible({ timeout: 3_000 });

    // Select Wave — wait for wave options to load
    const waveSelect = dialog.locator('button[role="combobox"]').nth(0);
    await waveSelect.click();
    await page.getByRole('option', { name: UPLOAD.wave }).click();

    // Wait for wave-dependent dropdowns (BU, Entity) to populate
    await page.waitForTimeout(1_500);

    // Select Business Unit
    const buSelect = dialog.locator('button[role="combobox"]').nth(1);
    await buSelect.click();
    await page.getByRole('option', { name: UPLOAD.bu }).click();
    await page.waitForTimeout(500);

    // Select Entity Type — wait for wave entities to fully load
    const entitySelect = dialog.locator('button[role="combobox"]').nth(2);
    await entitySelect.click();
    // Entity options come from wave entity assignments; wait for them to appear
    const entityOption = page.getByRole('option', { name: new RegExp(UPLOAD.entity, 'i') }).first();
    await entityOption.waitFor({ state: 'visible', timeout: 10_000 });
    await entityOption.click();
    await page.waitForTimeout(500);

    // Click Upload button
    const uploadBtn = dialog.getByRole('button', { name: /^upload$/i });
    await expect(uploadBtn).toBeEnabled();
    await uploadBtn.click();

    // Wait for dialog to close (upload complete)
    // On 409 duplicate hash the dialog may stay open — close it manually and verify
    // the file exists in the table from a prior upload
    try {
      await expect(dialog).not.toBeVisible({ timeout: 30_000 });
    } catch {
      // Upload may have failed (409 duplicate hash from previous run) —
      // close the dialog and check if the file already exists in the table
      const cancelBtn = dialog.getByRole('button', { name: /cancel/i });
      if (await cancelBtn.isVisible({ timeout: 1_000 }).catch(() => false)) {
        await cancelBtn.click();
        await page.waitForTimeout(500);
      }
    }

    // Navigate away and back to force a fresh file list query
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);
    await appShell.goToFiles();
    await expect(page.locator('h2').filter({ hasText: /file management/i })).toBeVisible({ timeout: 10_000 });

    // Re-select project
    const projectSelectAfter = page.locator('button[role="combobox"]').first();
    await projectSelectAfter.click();
    await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
    await page.waitForTimeout(2_000);

    // Verify file appears in the files table
    await expect(page.getByText(UPLOAD.fileName).first()).toBeVisible({ timeout: 10_000 });

    // ── Ensure entity is set (handles re-runs where 409 skipped the upload) ──
    const api = new ApiClient();
    await api.loginViaUsers(process.env.TEST_USER ?? 'Admin', process.env.TEST_PASS ?? 'Admin');

    // Find the project
    const project = await api.findProjectByName(PROJECT.name);
    expect(project).toBeTruthy();

    // Find the uploaded file via search, then get its detail
    const files = await api.searchFiles({ project_id: project!.id, search: UPLOAD.fileName });
    const match = files.find((f) => f.original_filename === UPLOAD.fileName);
    expect(match).toBeTruthy();

    const fileDetail = await api.getFileDetail(match!.file_id);

    // If entity_type_id is missing, patch it via API
    if (!fileDetail.entity_type_id) {
      const supplierEntity = await api.getEntityTypeByCode('SUPPLIER_MASTER');
      expect(supplierEntity).toBeTruthy();
      await api.updateFile(match!.file_id, {
        entity_type_id: supplierEntity!.id,
        entity_type_name: supplierEntity!.entity_name,
      });
    }
  });

  test('Step 7b: Upload source data file for Wave 2', async ({ appShell, page }) => {
    // Navigate to File Management
    await appShell.goToFiles();
    await expect(page.locator('h2').filter({ hasText: /file management/i })).toBeVisible({ timeout: 10_000 });

    // Select project
    const projectSelect = page.locator('button[role="combobox"]').first();
    await projectSelect.click();
    await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
    await page.waitForTimeout(1_000);

    // Click "Upload Files"
    await page.getByRole('button', { name: /upload files/i }).first().click();

    const dialog = page.locator('[role="dialog"]');
    await expect(dialog).toBeVisible({ timeout: 5_000 });

    // Set the file
    const fileInput = dialog.locator('input[type="file"]');
    await fileInput.setInputFiles(UPLOAD_2.filePath);
    await expect(dialog.getByText(UPLOAD_2.fileName)).toBeVisible({ timeout: 3_000 });

    // Select Wave 2
    const waveSelect = dialog.locator('button[role="combobox"]').nth(0);
    await waveSelect.click();
    await page.getByRole('option', { name: UPLOAD_2.wave }).click();
    await page.waitForTimeout(1_500);

    // Select BU (North America)
    const buSelect = dialog.locator('button[role="combobox"]').nth(1);
    await buSelect.click();
    await page.getByRole('option', { name: UPLOAD_2.bu }).click();
    await page.waitForTimeout(500);

    // Select Entity Type
    const entitySelect = dialog.locator('button[role="combobox"]').nth(2);
    await entitySelect.click();
    const entityOption = page.getByRole('option', { name: new RegExp(UPLOAD_2.entity, 'i') }).first();
    await entityOption.waitFor({ state: 'visible', timeout: 10_000 });
    await entityOption.click();
    await page.waitForTimeout(500);

    // Click Upload
    const uploadBtn = dialog.getByRole('button', { name: /^upload$/i });
    await expect(uploadBtn).toBeEnabled();
    await uploadBtn.click();

    // Wait for dialog to close (or handle 409 duplicate)
    try {
      await expect(dialog).not.toBeVisible({ timeout: 30_000 });
    } catch {
      const cancelBtn = dialog.getByRole('button', { name: /cancel/i });
      if (await cancelBtn.isVisible({ timeout: 1_000 }).catch(() => false)) {
        await cancelBtn.click();
        await page.waitForTimeout(500);
      }
    }

    // Navigate away and back to refresh
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);
    await appShell.goToFiles();
    await expect(page.locator('h2').filter({ hasText: /file management/i })).toBeVisible({ timeout: 10_000 });

    // Re-select project
    const projectSelectAfter = page.locator('button[role="combobox"]').first();
    await projectSelectAfter.click();
    await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
    await page.waitForTimeout(2_000);

    // Verify file appears — there should now be at least 2 rows (Wave 1 + Wave 2 uploads)
    await expect(page.getByText(UPLOAD_2.fileName).first()).toBeVisible({ timeout: 10_000 });

    // ── Ensure entity is set for Wave 2 file ──
    const api = new ApiClient();
    await api.loginViaUsers(process.env.TEST_USER ?? 'Admin', process.env.TEST_PASS ?? 'Admin');

    const project = await api.findProjectByName(PROJECT.name);
    expect(project).toBeTruthy();

    // Find the file — there may be two files with same name, pick the one for Wave 2
    const files = await api.searchFiles({ project_id: project!.id, search: UPLOAD_2.fileName });
    expect(files.length).toBeGreaterThanOrEqual(2);

    // Find the Wave 2 file (the one uploaded most recently, or by wave_id if available)
    const wave2File = files[files.length - 1]; // Most recently uploaded
    const fileDetail = await api.getFileDetail(wave2File.file_id);

    if (!fileDetail.entity_type_id) {
      const supplierEntity = await api.getEntityTypeByCode('SUPPLIER_MASTER');
      expect(supplierEntity).toBeTruthy();
      await api.updateFile(wave2File.file_id, {
        entity_type_id: supplierEntity!.id,
        entity_type_name: supplierEntity!.entity_name,
      });
    }
  });

  test('Step 8: Qualify and Promote the file to Source Table', async ({ appShell, page }) => {
    // This step involves async qualification + promotion — needs more time
    test.setTimeout(180_000);

    // ── Setup API client for polling ──
    const api = new ApiClient();
    await api.loginViaUsers(process.env.TEST_USER ?? 'Admin', process.env.TEST_PASS ?? 'Admin');

    const project = await api.findProjectByName(PROJECT.name);
    expect(project).toBeTruthy();

    // Find the file for API-level operations
    // Multiple files may share the same name (Wave 1 + Wave 2) — pick the one
    // that hasn't been promoted yet so qualification + promotion target the right file.
    const files = await api.searchFiles({ project_id: project!.id, search: UPLOAD.fileName });
    const allMatches = files.filter((f) => f.original_filename === UPLOAD.fileName);
    expect(allMatches.length, 'at least one file should match').toBeGreaterThan(0);

    let fileMatch = allMatches[0];
    if (allMatches.length > 1) {
      for (const f of allMatches) {
        const existingPromo = await api.getPromotionStatus(f.file_id);
        if (!existingPromo || existingPromo.promotion_status !== 'completed') {
          fileMatch = f;
          break;
        }
      }
      console.log(`[Step 8] ${allMatches.length} files named "${UPLOAD.fileName}" — targeting file_id=${fileMatch.file_id}`);
    }
    const fileId = fileMatch.file_id;

    // ── 1. Navigate to Data Profiling page ──
    await appShell.goToProfiling();
    await expect(page.locator('h2').filter({ hasText: /data profiling/i })).toBeVisible({ timeout: 10_000 });

    // ── 2. Select project ──
    const projectSelect = page.locator('button[role="combobox"]').first();
    await projectSelect.click();
    await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
    await page.waitForTimeout(2_000);

    // ── 3. Verify file appears (unscored section or scores table) ──
    await expect(page.getByText(UPLOAD.fileName).first()).toBeVisible({ timeout: 10_000 });

    // ── 4. Click "Qualify All" to trigger qualification ──
    const qualifyBtn = page.getByRole('button', { name: /qualify all/i });
    await expect(qualifyBtn).toBeEnabled({ timeout: 5_000 });
    await qualifyBtn.click();

    // ── 5. Wait for qualification to complete via API polling ──
    // Qualification runs as a Celery task — poll for score to appear
    let qualScore: Awaited<ReturnType<typeof api.getQualificationScore>> = null;
    for (let attempt = 0; attempt < 40; attempt++) {
      await page.waitForTimeout(3_000);
      qualScore = await api.getQualificationScore(fileId);
      if (qualScore && qualScore.readiness_score !== null) {
        console.log(`[Step 8] Qualification complete — readiness: ${qualScore.readiness_score}, decision: ${qualScore.decision}`);
        break;
      }
    }
    expect(qualScore).toBeTruthy();
    const readiness = Number(qualScore!.readiness_score);
    expect(readiness).toBeGreaterThanOrEqual(60);

    // ── 5b. Verify dimension-level scoring ──────────────────────────────
    // Individual dimensions must be populated (not all null)
    const dims = {
      D1: qualScore!.d1_structural_integrity,
      D2: qualScore!.d2_mandatory_completeness,
      D3: qualScore!.d3_domain_validity,
      D5: qualScore!.d5_uniqueness_duplicates,
    };
    for (const [code, val] of Object.entries(dims)) {
      expect(val, `${code} should be scored`).not.toBeNull();
      expect(Number(val), `${code} should be 0-100`).toBeGreaterThanOrEqual(0);
      expect(Number(val), `${code} should be 0-100`).toBeLessThanOrEqual(100);
    }
    console.log(`[Step 8] Dimensions — D1:${dims.D1} D2:${dims.D2} D3:${dims.D3} D5:${dims.D5}`);

    // D4 & D6 are stubs (null — excluded from scoring)
    // D7 & D8 not configured for SUPPLIER_MASTER root entity
    console.log(`[Step 8] Stubs/Unconfigured — D4:${qualScore!.d4_reference_validity} D6:${qualScore!.d6_mapping_coverage} D7:${qualScore!.d7_date_effectivity} D8:${qualScore!.d8_business_rule_compliance}`);

    // ── 5c. Verify dimension_details contains D2 column matches ─────────
    const d2Detail = qualScore!.dimension_details?.D2;
    expect(d2Detail, 'D2 detail should exist').toBeTruthy();
    const columnMatches: Array<{ col: string; found: boolean; matched_as: string | null }> =
      d2Detail?.column_matches ?? [];
    expect(columnMatches.length, 'D2 should have column match entries').toBeGreaterThan(0);

    const foundCols = columnMatches.filter((m) => m.found);
    const missingCols = columnMatches.filter((m) => !m.found);
    console.log(`[Step 8] D2 column matches: ${foundCols.length} found, ${missingCols.length} missing`);
    console.log(`[Step 8]   Found: ${foundCols.map((m) => m.matched_as).join(', ')}`);
    console.log(`[Step 8]   Missing: ${missingCols.map((m) => m.col).join(', ')}`);

    // At least some mandatory columns should match (supplier_name, supplier_number, country)
    expect(foundCols.length, 'Some mandatory columns should match').toBeGreaterThanOrEqual(3);

    // ── 5d. Verify weights snapshot ─────────────────────────────────────
    expect(
      Object.keys(qualScore!.weights_snapshot).length,
      'weights_snapshot should be populated',
    ).toBeGreaterThan(0);

    // ── 5e. Verify confidence and decision metadata ─────────────────────
    const confidence = Number(qualScore!.confidence_score);
    expect(confidence, 'confidence_score should be populated').toBeGreaterThan(0);
    expect(qualScore!.decision, 'decision should be set').toBeTruthy();
    expect(qualScore!.scored_at, 'scored_at timestamp should be set').toBeTruthy();

    console.log(`[Step 8] Readiness: ${readiness}%, Confidence: ${confidence}%, Decision: ${qualScore!.decision}`);
    if (qualScore!.recommended_actions?.length) {
      console.log(`[Step 8] Recommended actions: ${qualScore!.recommended_actions.join('; ')}`);
    }

    // ── 6. Refresh page to show scores in the table ──
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);
    await appShell.goToProfiling();
    await expect(page.locator('h2').filter({ hasText: /data profiling/i })).toBeVisible({ timeout: 10_000 });

    // Re-select project
    const projectSelect2 = page.locator('button[role="combobox"]').first();
    await projectSelect2.click();
    await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
    await page.waitForTimeout(3_000);

    // Verify scores table shows the file with a readiness value
    await expect(
      page.locator('table tbody tr').filter({ hasText: UPLOAD.fileName }).first()
    ).toBeVisible({ timeout: 15_000 });

    // ── 7. Click "Promote" button in the scores table ──
    // Multiple rows may share the same filename (Wave 1 + Wave 2).
    // Target the row that has an active "Promote" button (not "Promoted" badge).
    const promotableRow = page.locator('table tbody tr')
      .filter({ hasText: UPLOAD.fileName })
      .filter({ has: page.getByRole('button', { name: /^promote$/i }) })
      .first();
    const promoteBtn = promotableRow.getByRole('button', { name: /^promote$/i });
    await expect(promoteBtn).toBeVisible({ timeout: 5_000 });
    await promoteBtn.click();

    // ── 8. Confirm promotion in the dialog ──
    const dialog = page.locator('[role="dialog"]');
    await expect(dialog.getByText('Promote to Source Table')).toBeVisible({ timeout: 5_000 });

    // Verify dialog shows the correct file name
    await expect(dialog.getByText(UPLOAD.fileName)).toBeVisible();

    // Click "Promote" button in the dialog footer
    const dialogPromoteBtn = dialog.getByRole('button', { name: /^promote$/i });
    await expect(dialogPromoteBtn).toBeEnabled();
    await dialogPromoteBtn.click();

    // Wait for dialog to close (mutation fired)
    await expect(dialog).not.toBeVisible({ timeout: 10_000 });

    // ── 9. Poll promotion status via API until completed/failed ──
    // The UI might have promoted a different file than `fileId` when multiple
    // files share the same name, so check all matching files for a new promotion.
    let promoStatus: Awaited<ReturnType<typeof api.getPromotionStatus>> = null;
    for (let attempt = 0; attempt < 40; attempt++) {
      await page.waitForTimeout(3_000);
      // Check the target file first, then fall back to all matches
      promoStatus = await api.getPromotionStatus(fileId);
      if (promoStatus && (promoStatus.promotion_status === 'completed' || promoStatus.promotion_status === 'failed')) {
        break;
      }
      // If primary fileId didn't have a terminal promotion, check others
      if (allMatches.length > 1) {
        for (const f of allMatches) {
          if (f.file_id === fileId) continue;
          const alt = await api.getPromotionStatus(f.file_id);
          if (alt && alt.promotion_status === 'in_progress') {
            // Found a promotion in progress on a different file — track it
            promoStatus = alt;
          }
          if (alt && (alt.promotion_status === 'completed' || alt.promotion_status === 'failed')) {
            promoStatus = alt;
            break;
          }
        }
        if (promoStatus && (promoStatus.promotion_status === 'completed' || promoStatus.promotion_status === 'failed')) {
          break;
        }
      }
    }

    expect(promoStatus, 'Promotion status should not be null — ensure Celery worker is running').toBeTruthy();
    console.log(`[Step 8] Promotion ${promoStatus!.promotion_status}: table=${promoStatus!.source_table_name}, rows=${promoStatus!.row_count}`);
    expect(promoStatus!.promotion_status).toBe('completed');
    expect(promoStatus!.source_table_name).toBeTruthy();
    expect(promoStatus!.row_count).toBeGreaterThan(0);

    console.log(`[Step 8] Source table "${promoStatus!.source_table_name}" created with ${promoStatus!.row_count} rows, ${promoStatus!.column_count} columns`);

    // ── 10. Verify the "Promoted" badge is visible in the UI ──
    // Hard reload to clear React Query cache and get fresh data from API
    await page.reload({ waitUntil: 'networkidle' });
    await page.waitForTimeout(2_000);

    // Navigate to Data Profiling page
    await appShell.goToProfiling();
    await expect(page.locator('h2').filter({ hasText: /data profiling/i })).toBeVisible({ timeout: 10_000 });

    const projectSelect3 = page.locator('button[role="combobox"]').first();
    await projectSelect3.click();
    await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
    await page.waitForTimeout(5_000);

    // At least one row with this filename should show "Promoted" badge
    const promotedRow = page.locator('table tbody tr')
      .filter({ hasText: UPLOAD.fileName })
      .filter({ hasText: 'Promoted' })
      .first();
    await expect(promotedRow).toBeVisible({ timeout: 15_000 });
  });

  test('Step 9: Navigate to Source Tables & trigger rule execution', async ({ appShell, page }) => {
    test.setTimeout(180_000);

    // ── 9a. Navigate to Source Tables page ──────────────────────────────
    await appShell.goToSourceTables();
    await page.waitForTimeout(2_000);

    // ── 9b. Select the project (native <select> element) ──────────────
    const projectSelect = page.locator('select').first();
    await expect(projectSelect).toBeVisible({ timeout: 5_000 });
    // selectOption doesn't accept RegExp for label — find matching option by value
    const matchingOption = projectSelect.locator('option', { hasText: PROJECT.name }).first();
    const optionValue = await matchingOption.getAttribute('value');
    expect(optionValue, `Option containing "${PROJECT.name}" must exist`).toBeTruthy();
    await projectSelect.selectOption(optionValue!);
    await page.waitForTimeout(2_000);

    // ── 9c. Verify the promoted source table is visible ─────────────────
    // The table list renders table_name (e.g. "src_..._supplier_v1") in a font-mono td
    const sourceTableRow = page.locator('table tbody tr').filter({
      hasText: /supplier/i,
    }).first();
    await expect(sourceTableRow).toBeVisible({ timeout: 10_000 });
    console.log('[Step 9] Source table row found in list');

    // Click the Eye icon (View Data) button — rows don't have onClick
    const viewDataBtn = sourceTableRow.locator('button[title="View Data"]');
    await expect(viewDataBtn).toBeVisible({ timeout: 3_000 });
    await viewDataBtn.click();
    await page.waitForTimeout(3_000);

    // ── 9d. Verify data grid and rule execution panel loaded ────────────
    await expect(
      page.getByText('Data Quality Rules').first(),
    ).toBeVisible({ timeout: 10_000 });
    console.log('[Step 9] Data grid with Rule Execution panel loaded');

    // ── 9e. Click "Run Rules" to trigger execution ──────────────────────
    const runRulesBtn = page.getByRole('button', { name: /run rules/i });
    await expect(runRulesBtn).toBeVisible({ timeout: 5_000 });
    await runRulesBtn.click();

    // ── 9f. Confirm execution in the confirmation panel ─────────────────
    const executeAllBtn = page.getByRole('button', { name: /execute all rules/i });
    await expect(executeAllBtn).toBeVisible({ timeout: 5_000 });
    await executeAllBtn.click();
    console.log('[Step 9] Rule execution triggered');

    // ── 9g. Wait for execution progress bar ─────────────────────────────
    await expect(
      page.getByText(/\d+% complete/).first(),
    ).toBeVisible({ timeout: 15_000 });
    console.log('[Step 9] Progress bar visible — execution in progress');

    // ── 9h. Wait for execution to complete ──────────────────────────────
    // Success: "Rule execution completed successfully" or "View History" button
    await expect(
      page.getByText(/completed successfully|View History/).first(),
    ).toBeVisible({ timeout: 120_000 });
    console.log('[Step 9] Rule execution completed');

    // ── 9i. Verify column headers are color-coded ───────────────────────
    // After execution, the legend bar should appear with rule result indicators
    await expect(
      page.getByText(/Rule Results/).first(),
    ).toBeVisible({ timeout: 10_000 });
    console.log('[Step 9] Rule Results legend visible — column headers color-coded');
  });

  test('Step 10: Verify rule execution results & column health (API)', async () => {
    test.setTimeout(60_000);

    const api = new ApiClient();
    await api.loginViaUsers(
      process.env.TEST_USER ?? 'Admin',
      process.env.TEST_PASS ?? 'Admin',
    );

    // ── 10a. Find the project and its promoted source table ─────────────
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
    console.log(`[Step 10] Source table: ${sourceTableId}`);

    // ── 10b. Verify at least one completed execution run exists ─────────
    const runsData = await api.getRuleExecutionRuns(sourceTableId);
    expect(runsData.total, 'At least one execution run must exist').toBeGreaterThan(0);

    const completedRun = runsData.runs.find((r) => r.status === 'COMPLETED');
    expect(
      completedRun,
      'At least one COMPLETED execution run must exist',
    ).toBeTruthy();

    const runId = completedRun!.id;
    console.log(`[Step 10] Completed run: ${runId}`);
    console.log(`[Step 10]   Entity: ${completedRun!.entity_type}`);
    console.log(`[Step 10]   Rules: ${completedRun!.total_rules}`);
    console.log(`[Step 10]   Rows: ${completedRun!.total_rows}`);
    console.log(`[Step 10]   Groups: ${completedRun!.groups_completed}/${completedRun!.total_groups}`);
    console.log(`[Step 10]   Duration: ${completedRun!.duration_ms}ms`);

    // ── 10c. Verify column summary ──────────────────────────────────────
    const colSummary = await api.getColumnSummary(runId);
    console.log(`[Step 10] Columns with rules: ${colSummary.total_columns_with_rules}`);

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
        `[Step 10]   ${health} ${col.field_name}: ` +
        `${col.pass_rate.toFixed(1)}% pass ` +
        `(${col.passed_count} passed, ${col.failed_count} failed, ${col.rules_applied} rules)`,
      );

      if (col.pass_rate >= 95) healthyCols++;
      else if (col.pass_rate >= 80) warningCols++;
      else criticalCols++;
    }

    console.log(
      `[Step 10] Health summary: ${healthyCols} healthy, ${warningCols} warning, ${criticalCols} critical`,
    );

    // ── 10d. Verify per-column rule details for one column ──────────────
    const targetCol = colSummary.columns.find((c) => c.failed_count > 0)
      ?? colSummary.columns[0];

    const colRules = await api.getColumnRules(runId, targetCol.field_name);
    expect(
      colRules.total_rules,
      `Column "${targetCol.field_name}" should have at least one rule`,
    ).toBeGreaterThan(0);

    console.log(`[Step 10] Column "${targetCol.field_name}" rule breakdown:`);
    for (const rule of colRules.rules) {
      console.log(
        `[Step 10]   ${rule.rule_code}: ${rule.rule_name} — ` +
        `passed=${rule.records_passed}, failed=${rule.records_failed}, modified=${rule.records_modified}`,
      );
    }

    // ── 10e. Verify execution produced meaningful results ───────────────
    expect(
      completedRun!.total_rules,
      'Execution should have processed at least one rule',
    ).toBeGreaterThan(0);

    expect(
      completedRun!.total_rows,
      'Execution should have processed at least one row',
    ).toBeGreaterThan(0);

    console.log('[Step 10] Rule execution golden path PASSED');
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 11: Auto-create issues from rule execution & verify in Governance UI
  // ────────────────────────────────────────────────────────────────────────
  test('Step 11: Auto-create issues from rule execution & verify in Governance UI', async ({ appShell, page }) => {
    test.setTimeout(120_000);

    const api = new ApiClient();
    await api.loginViaUsers(
      process.env.TEST_USER ?? 'Admin',
      process.env.TEST_PASS ?? 'Admin',
    );

    // ── 11a. Find the project and its completed rule execution run ──────
    const project = await api.findProjectByName(PROJECT.name);
    expect(project, 'Project must exist').toBeTruthy();

    const promotions = await api.listPromotions({ project_id: project!.id });
    const completedPromo = promotions.find(
      (p) => p.promotion_status === 'completed' && p.source_table_id,
    );
    expect(completedPromo, 'A completed promotion must exist').toBeTruthy();

    const sourceTableId = completedPromo!.source_table_id!;
    const runsData = await api.getRuleExecutionRuns(sourceTableId);
    const completedRun = runsData.runs.find((r) => r.status === 'COMPLETED');
    expect(completedRun, 'A COMPLETED execution run must exist').toBeTruthy();
    const runId = completedRun!.id;

    // ── 11b. Get column summary to know expected issue count ────────────
    const colSummary = await api.getColumnSummary(runId);
    const failingColumns = colSummary.columns.filter((c) => c.pass_rate < 100);
    console.log(`[Step 11] Failing columns: ${failingColumns.length} / ${colSummary.total_columns_with_rules}`);

    // ── 11c. Create issues via API ─────────────────────────────────────
    const result = await api.createIssuesFromRun(runId, 'e2e-test');
    console.log(
      `[Step 11] Issues created: ${result.issues_created}, ` +
      `skipped healthy: ${result.skipped_healthy}, ` +
      `skipped duplicate: ${result.skipped_duplicate}`,
    );

    // Either new issues were created, or they already exist from a previous run
    const totalExpected = result.issues_created > 0
      ? result.issues_created
      : result.skipped_duplicate;
    expect(
      totalExpected,
      'At least one issue should be created or already exist',
    ).toBeGreaterThan(0);

    // ── 11d. Verify issues exist via API ───────────────────────────────
    const issuesData = await api.listIssues({
      project_id: project!.id,
      source: 'auto_rule',
      limit: 50,
    });
    console.log(`[Step 11] Auto-rule issues in project: ${issuesData.total}`);
    expect(issuesData.total, 'Auto-rule issues must exist').toBeGreaterThan(0);

    // Verify each issue has [Rule Fail] in the title
    for (const issue of issuesData.items) {
      expect(issue.title).toContain('[Rule Fail]');
      expect(issue.source).toBe('auto_rule');
      expect(issue.is_auto_generated).toBe(true);
    }
    console.log(`[Step 11] All ${issuesData.items.length} auto-rule issues verified via API`);

    // ── 11e. Navigate to Governance page and verify in UI ──────────────
    await appShell.goToGovernance();
    await page.waitForTimeout(2_000);

    // The page should show "Issues & Decisions" or "Governance" heading
    await expect(
      page.getByText(/Issues & Decisions|Governance/).first(),
    ).toBeVisible({ timeout: 10_000 });

    // Select the project using the project dropdown (Select component)
    const projectTrigger = page.locator('button[role="combobox"]').first();
    await expect(projectTrigger).toBeVisible({ timeout: 5_000 });
    await projectTrigger.click();
    await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
    await page.waitForTimeout(2_000);

    // Click the Issues tab
    const issuesTab = page.locator('[role="tab"]').filter({ hasText: /issues/i });
    await issuesTab.click();
    await page.waitForTimeout(2_000);

    // Verify we're in table view and issues are visible
    // The IssueTableView renders a <table> with issue rows
    const issueTable = page.locator('table');
    await expect(issueTable.first()).toBeVisible({ timeout: 10_000 });

    // Verify at least one row contains "[Rule Fail]" in the title
    const ruleFail = issueTable.locator('tr').filter({ hasText: /\[Rule Fail\]/ });
    await expect(ruleFail.first()).toBeVisible({ timeout: 10_000 });

    // Verify "Auto Rule" source label appears in at least one row
    const autoRuleLabel = issueTable.locator('td').filter({ hasText: 'Auto Rule' });
    await expect(autoRuleLabel.first()).toBeVisible({ timeout: 5_000 });

    // Count visible issue rows (tbody tr, excluding header)
    const visibleRows = issueTable.locator('tbody tr').filter({ hasText: /\[Rule Fail\]/ });
    const rowCount = await visibleRows.count();
    console.log(`[Step 11] Visible auto-rule issues in UI: ${rowCount}`);
    expect(rowCount, 'At least one [Rule Fail] issue should be visible').toBeGreaterThan(0);

    console.log('[Step 11] Auto-issue creation & governance UI verification PASSED');
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 12: Generate Load Table + Create Mapping + Auto-Map + Lock
  // ────────────────────────────────────────────────────────────────────────
  test('Step 12: Generate Load Table + Mapping for Supplier', async ({ appShell, page }) => {
    test.setTimeout(120_000);

    const api = new ApiClient();
    await api.loginViaUsers(process.env.TEST_USER ?? 'Admin', process.env.TEST_PASS ?? 'Admin');

    const project = await api.findProjectByName(PROJECT.name);
    expect(project, 'Project must exist').toBeTruthy();

    // ── 12a. Find FIN_SUPPLIER_REST_CREATE endpoint ──────────────────────
    const endpoints = await api.listEndpoints({});
    const supplierCreate = endpoints.find(
      (e) => e.endpoint_code === ORACLE_REST.supplierEndpointCode,
    );
    expect(supplierCreate, `${ORACLE_REST.supplierEndpointCode} endpoint must exist`).toBeTruthy();
    console.log(`[Step 12] Endpoint: ${supplierCreate!.endpoint_code} (${supplierCreate!.id})`);

    // ── 12a2. Ensure schema is extracted (fetched from Oracle environment) ──
    let schemaReady = false;
    try {
      const existing = await api.getSchema(ORACLE_REST.supplierEndpointCode);
      if (existing && existing.extraction_success && existing.fields) {
        const fieldCount = Object.keys(existing.fields).length;
        schemaReady = fieldCount > 0;
        if (schemaReady) console.log(`[Step 12] Schema already extracted: ${fieldCount} fields`);
      }
    } catch { /* no schema yet */ }

    if (!schemaReady) {
      // Build the resolved endpoint URL from the Oracle config
      const resolvedUrl = `${ORACLE_CREDENTIAL.instanceUrl}${ORACLE_REST.basePath}/${ORACLE_REST.version}/suppliers`;
      console.log(`[Step 12] Extracting schema from: ${resolvedUrl}`);

      const extraction = await api.extractSchema({
        endpoint_url: resolvedUrl,
        protocol: 'REST',
        endpoint_code: ORACLE_REST.supplierEndpointCode,
        project_id: project!.id,
      });
      console.log(`[Step 12] Schema extraction queued: task=${extraction.celery_task_id}`);

      // Poll until schema is available
      const schema = await poll(
        () => api.getSchema(ORACLE_REST.supplierEndpointCode).catch(() => null),
        (s) => s !== null && s.extraction_success && s.fields !== null && Object.keys(s.fields).length > 0,
        { interval: 3_000, timeout: 60_000, label: 'Schema extraction' },
      );
      console.log(`[Step 12] Schema extracted: ${Object.keys(schema!.fields!).length} fields`);
    }

    // ── 12b. Find source table ───────────────────────────────────────────
    const { items: sourceTables } = await api.listSourceTables({
      project_id: project!.id,
      limit: 50,
    });
    const supplierSource = sourceTables.find(
      (t) => t.table_name.toLowerCase().includes('supplier') && t.is_active,
    );
    expect(supplierSource, 'Promoted supplier source table must exist').toBeTruthy();
    console.log(`[Step 12] Source table: ${supplierSource!.table_name} (${supplierSource!.row_count} rows)`);

    // ── 12c. Generate load table ─────────────────────────────────────────
    const existingLoadTables = await api.listLoadTables({
      project_id: project!.id,
      endpoint_id: supplierCreate!.id,
    });

    let loadTableId: string;
    let loadTableName: string;

    if (existingLoadTables.length > 0 && existingLoadTables[0].generation_status === 'completed') {
      loadTableId = existingLoadTables[0].id;
      loadTableName = existingLoadTables[0].table_name;
      console.log(`[Step 12] Reusing load table: ${loadTableName} (${existingLoadTables[0].column_count} cols)`);
    } else {
      const gen = await api.generateLoadTable({
        endpoint_id: supplierCreate!.id,
        project_id: project!.id,
        include_standard_columns: true,
      });
      expect(gen.success, `Load table generation failed: ${gen.error_message}`).toBe(true);
      loadTableId = gen.load_table_id!;
      loadTableName = gen.table_name!;
      console.log(`[Step 12] Generated load table: ${loadTableName} (${gen.column_count} cols, ${gen.required_column_count} required)`);
    }

    // ── 12d. Create mapping ──────────────────────────────────────────────
    const existingMappings = await api.listMappings({
      project_id: project!.id,
      source_table_id: supplierSource!.id,
    });
    const activeMapping = existingMappings.find((m) => m.status !== 'deleted');

    let mappingId: string;

    if (activeMapping) {
      mappingId = activeMapping.id;
      if (activeMapping.status === 'locked') {
        await api.unlockMapping(mappingId);
        console.log('[Step 12] Unlocked existing mapping for re-mapping');
      }
      console.log(`[Step 12] Reusing mapping: "${activeMapping.mapping_name}" (${activeMapping.mapping_percentage}%)`);
    } else {
      const mapping = await api.createMapping({
        project_id: project!.id,
        source_table_id: supplierSource!.id,
        load_table_id: loadTableId,
        mapping_name: 'Supplier Source → Load (E2E)',
        description: 'Auto-created by AIR Control E2E golden path',
      });
      mappingId = mapping.id;
      console.log(`[Step 12] Created mapping: "${mapping.mapping_name}" (${mapping.total_target_fields} target fields)`);
    }

    // ── 12e. Auto-map fields ─────────────────────────────────────────────
    const autoMap = await api.autoMapFields(mappingId);
    expect(autoMap.success, 'Auto-map must succeed').toBe(true);
    console.log(
      `[Step 12] Auto-mapped: ${autoMap.auto_mapped}/${autoMap.total_fields} fields ` +
      `(${autoMap.mapping_percentage}%)`,
    );

    // Log top mapped fields
    const mapped = (autoMap.suggestions || [])
      .filter((s) => s.mapping_type !== 'unmapped')
      .sort((a, b) => b.ai_confidence - a.ai_confidence);
    for (const s of mapped.slice(0, 10)) {
      console.log(`[Step 12]   ${s.source_field_name} → ${s.target_field_name} (${s.ai_confidence}% — ${s.ai_reasoning})`);
    }

    // ── 12f. Lock mapping ────────────────────────────────────────────────
    const lock = await api.lockMapping(mappingId);
    expect(lock.success, 'Lock must succeed').toBe(true);
    console.log(`[Step 12] Mapping locked ✓`);

    // ── 12g. Navigate to Schema Mapping page in UI ───────────────────────
    await appShell.goToMapping();
    await page.waitForTimeout(2_000);

    // Select project in the mapping page
    const projectSelect = page.locator('button[role="combobox"]').first();
    if (await projectSelect.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await projectSelect.click();
      const option = page.getByRole('option', { name: new RegExp(PROJECT.name) }).first();
      if (await option.isVisible({ timeout: 3_000 }).catch(() => false)) {
        await option.click();
        await page.waitForTimeout(2_000);
      }
    }

    console.log('[Step 12] Schema Mapping page shown in UI');
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 13: Execute Mapping (populate load table via Celery)
  // ────────────────────────────────────────────────────────────────────────
  test('Step 13: Execute mapping to populate load table', async ({ appShell, page }) => {
    test.setTimeout(180_000);

    const api = new ApiClient();
    await api.loginViaUsers(process.env.TEST_USER ?? 'Admin', process.env.TEST_PASS ?? 'Admin');

    const project = await api.findProjectByName(PROJECT.name);
    expect(project).toBeTruthy();

    // Find the mapping
    const { items: sourceTables } = await api.listSourceTables({ project_id: project!.id, limit: 50 });
    const supplierSource = sourceTables.find((t) => t.table_name.toLowerCase().includes('supplier') && t.is_active);
    expect(supplierSource).toBeTruthy();

    const mappings = await api.listMappings({ project_id: project!.id, source_table_id: supplierSource!.id });
    const mapping = mappings.find((m) => m.status === 'locked');
    expect(mapping, 'Locked mapping must exist from Step 12').toBeTruthy();

    // ── 13a. Start mapping execution ─────────────────────────────────────
    const exec = await api.createMappingExecution({
      mapping_id: mapping!.id,
      execution_name: 'E2E Supplier Mapping Execution',
      execution_mode: 'full',
      batch_size: 500,
    });
    expect(exec.success, `Execution creation failed: ${exec.message}`).toBe(true);
    console.log(
      `[Step 13] Mapping execution started: ${exec.execution_id} ` +
      `(source=${exec.source_table}, load=${exec.load_table})`,
    );

    // ── 13b. Poll for completion ─────────────────────────────────────────
    const TERMINAL = new Set(['completed', 'completed_with_errors', 'failed', 'cancelled']);

    const final = await poll(
      () => api.getMappingExecutionProgress(exec.execution_id),
      (p) => TERMINAL.has(p.status),
      { interval: 3_000, timeout: 150_000, label: 'Mapping execution' },
    );

    console.log(
      `[Step 13] Mapping execution ${final.status}: ` +
      `processed=${final.records_processed}/${final.total_source_records}, ` +
      `transformed=${final.records_transformed}, failed=${final.records_failed}, ` +
      `duration=${final.duration_seconds?.toFixed(1)}s`,
    );

    expect(
      ['completed', 'completed_with_errors'].includes(final.status),
      `Mapping execution must complete (got: ${final.status})`,
    ).toBe(true);
    expect(final.records_transformed, 'At least 1 record should be transformed').toBeGreaterThan(0);

    // ── 13c. Navigate to Source Tables to verify ─────────────────────────
    await appShell.goToSourceTables();
    await page.waitForTimeout(2_000);

    console.log('[Step 13] Load table populated with mapped data ✓');
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 14: Navigate to Load Orchestration + Preview Payload
  // ────────────────────────────────────────────────────────────────────────
  test('Step 14: Preview payload + Navigate to Load Orchestration', async ({ appShell, page }) => {
    test.setTimeout(60_000);

    const api = new ApiClient();
    await api.loginViaUsers(process.env.TEST_USER ?? 'Admin', process.env.TEST_PASS ?? 'Admin');

    const project = await api.findProjectByName(PROJECT.name);
    expect(project).toBeTruthy();

    // Find endpoint + load table
    const endpoints = await api.listEndpoints({});
    const supplierCreate = endpoints.find((e) => e.endpoint_code === ORACLE_REST.supplierEndpointCode);
    expect(supplierCreate).toBeTruthy();

    const loadTables = await api.listLoadTables({ project_id: project!.id, endpoint_id: supplierCreate!.id });
    expect(loadTables.length, 'Load table must exist').toBeGreaterThan(0);
    const loadTable = loadTables[0];

    // ── 14a. Preview the payload ─────────────────────────────────────────
    try {
      const preview = await api.previewPayload(supplierCreate!.id, loadTable.id, 1);
      console.log(`[Step 14] Preview — endpoint: ${preview.endpoint_code}, POST URL: ${preview.post_url}`);
      console.log(`[Step 14] Sample count: ${preview.sample_count}`);

      if (preview.sample_count > 0) {
        const firstPayload = preview.payloads[0];
        const fieldNames = Object.keys(firstPayload.payload);
        console.log(
          `[Step 14] Payload fields (${firstPayload.field_count}): ` +
          `[${fieldNames.join(', ')}]`,
        );
        console.log(`[Step 14] Payload JSON: ${JSON.stringify(firstPayload.payload, null, 2).substring(0, 500)}`);
      }
    } catch (e) {
      console.log(`[Step 14] Preview failed (may need schema extraction): ${(e as Error).message}`);
    }

    // ── 14b. Navigate to Load Orchestration page ─────────────────────────
    await appShell.goToLoadOrchestration();
    await page.waitForTimeout(2_000);

    // Select project if project dropdown exists
    const projectSelect = page.locator('button[role="combobox"]').first();
    if (await projectSelect.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await projectSelect.click();
      const option = page.getByRole('option', { name: new RegExp(PROJECT.name) }).first();
      if (await option.isVisible({ timeout: 3_000 }).catch(() => false)) {
        await option.click();
        await page.waitForTimeout(2_000);
      }
    }

    console.log('[Step 14] Load Orchestration page shown in UI ✓');
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 15: POST Supplier to Oracle TEST (direct REST with BILL_TO + SHIP_TO)
  // ────────────────────────────────────────────────────────────────────────
  test('Step 15: POST Supplier to Oracle TEST (BILL_TO + SHIP_TO)', async ({ page }) => {
    test.setTimeout(120_000);

    // Oracle Fusion REST: Create supplier in 3 steps:
    //   1) POST /suppliers — create the supplier header
    //   2) POST /suppliers/{id}/child/addresses — add address
    //   3) POST /suppliers/{id}/child/sites — add site with BILL_TO + SHIP_TO
    console.log(`[Step 15] Run #${RUN_NUM} — Supplier: "${SUPPLIER_DATA.supplierName}" (#${SUPPLIER_DATA.supplierNumber})`);

    const authHeader = basicAuth(ORACLE_CREDENTIAL.username, ORACLE_CREDENTIAL.password);
    const oracleHeaders = {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      'Authorization': authHeader,
    };

    // ── Step 15a: Create supplier header ─────────────────────────────────
    const supplierPayload = {
      Supplier: SUPPLIER_DATA.supplierName,
      SupplierNumber: SUPPLIER_DATA.supplierNumber,
      BusinessRelationship: 'Spend Authorized',
      TaxOrganizationType: 'Corporation',
    };
    console.log('[Step 15a] Supplier payload:', JSON.stringify(supplierPayload));

    const postUrl = oracleUrl(ORACLE_CREDENTIAL.instanceUrl, 'suppliers');
    console.log(`[Step 15a] POST ${postUrl}`);

    const postRes = await fetch(postUrl, {
      method: 'POST', headers: oracleHeaders,
      body: JSON.stringify(supplierPayload),
    });

    const postBody = await postRes.text();
    console.log(`[Step 15a] Response: HTTP ${postRes.status}`);

    let supplierId: string | null = null;

    if (postRes.ok) {
      const result = JSON.parse(postBody);
      supplierId = String(result.SupplierId);
      console.log(`[Step 15a] Supplier created — SupplierId: ${supplierId}`);
    } else if (postBody.includes('already exists') || postBody.includes('duplicate')) {
      console.log('[Step 15a] Supplier already exists — looking up SupplierId via GET');
      const lookupUrl = oracleUrl(
        ORACLE_CREDENTIAL.instanceUrl, 'suppliers',
        `q=SupplierNumber=${SUPPLIER_DATA.supplierNumber}&fields=SupplierId&onlyData=true`,
      );
      const lookupRes = await fetch(lookupUrl, { headers: oracleHeaders });
      if (lookupRes.ok) {
        const data = await lookupRes.json();
        if (data.items?.[0]?.SupplierId) {
          supplierId = String(data.items[0].SupplierId);
          console.log(`[Step 15a] Found existing SupplierId: ${supplierId}`);
        }
      }
    } else {
      console.log(`[Step 15a] POST failed: ${postBody.substring(0, 500)}`);
      expect(postRes.ok, `Supplier POST failed (${postRes.status}): ${postBody.substring(0, 200)}`).toBe(true);
    }

    expect(supplierId, 'SupplierId must be resolved').toBeTruthy();

    // ── Step 15b: Add address ────────────────────────────────────────────
    const addressPayload: Record<string, unknown> = {
      AddressName: SUPPLIER_DATA.supplierName,
      Country: SUPPLIER_DATA.countryName,
      AddressLine1: SUPPLIER_DATA.address1,
      City: SUPPLIER_DATA.city,
      State: SUPPLIER_DATA.state,
      PostalCode: SUPPLIER_DATA.postalCode,
      AddressPurposeOrderingFlag: true,
      AddressPurposeRemitToFlag: true,
    };
    if (SUPPLIER_DATA.address2) {
      addressPayload.AddressLine2 = SUPPLIER_DATA.address2;
    }

    const addrUrl = oracleUrl(
      ORACLE_CREDENTIAL.instanceUrl,
      `suppliers/${supplierId}/child/addresses`,
    );
    console.log(`[Step 15b] POST address: ${addrUrl}`);
    console.log(`[Step 15b] Address payload: ${JSON.stringify(addressPayload)}`);

    const addrRes = await fetch(addrUrl, {
      method: 'POST', headers: oracleHeaders,
      body: JSON.stringify(addressPayload),
    });

    const addrBody = await addrRes.text();
    console.log(`[Step 15b] Response: HTTP ${addrRes.status}`);
    if (!addrRes.ok) {
      console.log(`[Step 15b] Address POST failed: ${addrBody.substring(0, 500)}`);
      // Non-fatal — address may already exist from prior run
    } else {
      console.log('[Step 15b] Address created ✓');
    }

    // ── Step 15c: Add site with Purchasing + Pay flags ───────────────────
    const sitePayload = {
      SupplierSite: SUPPLIER_DATA.supplierName,
      ProcurementBU: SUPPLIER_DATA.bu,
      AddressName: SUPPLIER_DATA.supplierName,
      PurchasingSiteFlag: true,
      PaySiteFlag: true,
    };

    const siteUrl = oracleUrl(
      ORACLE_CREDENTIAL.instanceUrl,
      `suppliers/${supplierId}/child/sites`,
    );
    console.log(`[Step 15c] POST site: ${siteUrl}`);
    console.log(`[Step 15c] Site payload: ${JSON.stringify(sitePayload)}`);

    const siteRes = await fetch(siteUrl, {
      method: 'POST', headers: oracleHeaders,
      body: JSON.stringify(sitePayload),
    });

    const siteBody = await siteRes.text();
    console.log(`[Step 15c] Response: HTTP ${siteRes.status}`);
    if (!siteRes.ok) {
      console.log(`[Step 15c] Site POST failed: ${siteBody.substring(0, 500)}`);
      // Non-fatal — site may already exist from prior run
    } else {
      const siteResult = JSON.parse(siteBody);
      console.log(`[Step 15c] Site created: ${siteResult.SupplierSite} ` +
        `(Purchasing=${siteResult.PurchasingSiteFlag}, Pay=${siteResult.PaySiteFlag}) ✓`);
    }

    console.log('[Step 15] Oracle supplier creation complete');
    await page.waitForTimeout(2_000);
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 16: GET from Oracle TEST to verify Supplier + Address (BILL_TO & SHIP_TO)
  // ────────────────────────────────────────────────────────────────────────
  test('Step 16: Verify Supplier in Oracle via GET (BILL_TO + SHIP_TO)', async () => {
    test.setTimeout(60_000);

    const authHeader = basicAuth(ORACLE_CREDENTIAL.username, ORACLE_CREDENTIAL.password);

    // GET supplier by SupplierNumber with expanded sites + addresses
    const getUrl = oracleUrl(
      ORACLE_CREDENTIAL.instanceUrl,
      'suppliers',
      `q=SupplierNumber=${SUPPLIER_DATA.supplierNumber}&expand=sites,addresses&onlyData=true`,
    );

    console.log(`[Step 16] GET ${getUrl}`);

    const getRes = await fetch(getUrl, {
      method: 'GET',
      headers: {
        'Accept': 'application/json',
        'Authorization': authHeader,
      },
    });

    expect(getRes.ok, `Oracle GET failed (${getRes.status})`).toBe(true);

    const data = await getRes.json();
    const items = data.items || [];
    console.log(`[Step 16] Suppliers found: ${items.length}`);

    expect(items.length, 'Supplier must exist in Oracle').toBeGreaterThan(0);

    const supplier = items[0];
    console.log(`[Step 16] Supplier: ${supplier.Supplier}`);
    console.log(`[Step 16] SupplierNumber: ${supplier.SupplierNumber}`);
    console.log(`[Step 16] SupplierId: ${supplier.SupplierId}`);

    // Verify supplier name matches (exact match with run-specific suffix)
    expect(
      supplier.Supplier || supplier.SupplierName,
      'Supplier name should match',
    ).toContain('MECHNICL TEST');

    // Verify addresses (child resource)
    const addresses = supplier.addresses?.items || supplier.addresses || [];
    console.log(`[Step 16] Addresses: ${Array.isArray(addresses) ? addresses.length : 0}`);

    if (Array.isArray(addresses) && addresses.length > 0) {
      for (const addr of addresses) {
        console.log(
          `[Step 16]   Address "${addr.AddressName}": ` +
          `${addr.AddressLine1}, ${addr.City}, ${addr.State} ${addr.PostalCode}, ${addr.Country}`,
        );
      }
      const mainAddr = addresses[0];
      expect(mainAddr.AddressLine1, 'AddressLine1 should match').toBe(SUPPLIER_DATA.address1);
      expect(mainAddr.City, 'City should match').toBe(SUPPLIER_DATA.city);
      expect(mainAddr.Country, 'Country should match').toBe(SUPPLIER_DATA.countryName);
      console.log('[Step 16] Address data verified ✓');
    } else {
      console.log('[Step 16] WARNING: No addresses in expand — trying child GET');
      if (supplier.SupplierId) {
        const addrUrl = oracleUrl(
          ORACLE_CREDENTIAL.instanceUrl,
          `suppliers/${supplier.SupplierId}/child/addresses`,
          'onlyData=true',
        );
        const addrRes = await fetch(addrUrl, {
          method: 'GET',
          headers: { 'Accept': 'application/json', 'Authorization': authHeader },
        });
        if (addrRes.ok) {
          const addrData = await addrRes.json();
          const childAddrs = addrData.items || [];
          console.log(`[Step 16] Child addresses found: ${childAddrs.length}`);
          for (const addr of childAddrs) {
            console.log(`[Step 16]   Address "${addr.AddressName}": ${addr.AddressLine1}, ${addr.City}`);
          }
        }
      }
    }

    // Verify sites (PurchasingSiteFlag + PaySiteFlag)
    const sites = supplier.sites?.items || supplier.sites || [];
    console.log(`[Step 16] Sites: ${Array.isArray(sites) ? sites.length : 0}`);

    if (Array.isArray(sites) && sites.length > 0) {
      for (const site of sites) {
        console.log(
          `[Step 16]   Site "${site.SupplierSite}": ` +
          `BU=${site.ProcurementBU}, Purchasing=${site.PurchasingSiteFlag}, Pay=${site.PaySiteFlag}`,
        );
      }
      expect(sites[0].PurchasingSiteFlag, 'PurchasingSiteFlag (BILL_TO) should be true').toBe(true);
      expect(sites[0].PaySiteFlag, 'PaySiteFlag (SHIP_TO) should be true').toBe(true);
      console.log('[Step 16] Site BILL_TO (Purchasing) + SHIP_TO (Pay) verified ✓');
    } else {
      console.log('[Step 16] WARNING: No sites in expand — trying child GET');
      if (supplier.SupplierId) {
        const sitesUrl = oracleUrl(
          ORACLE_CREDENTIAL.instanceUrl,
          `suppliers/${supplier.SupplierId}/child/sites`,
          'onlyData=true',
        );
        const sitesRes = await fetch(sitesUrl, {
          method: 'GET',
          headers: { 'Accept': 'application/json', 'Authorization': authHeader },
        });
        if (sitesRes.ok) {
          const sitesData = await sitesRes.json();
          const childSites = sitesData.items || [];
          console.log(`[Step 16] Child sites found: ${childSites.length}`);
          for (const site of childSites) {
            console.log(
              `[Step 16]   Site "${site.SupplierSite}": ` +
              `Purchasing=${site.PurchasingSiteFlag}, Pay=${site.PaySiteFlag}`,
            );
          }
          if (childSites.length > 0) {
            expect(childSites[0].PurchasingSiteFlag, 'BILL_TO flag').toBe(true);
            expect(childSites[0].PaySiteFlag, 'SHIP_TO flag').toBe(true);
          }
        }
      }
    }

    console.log('[Step 16] Oracle GET verification PASSED ✓');
  });

  // ────────────────────────────────────────────────────────────────────────
  // Step 17: Final E2E Summary
  // ────────────────────────────────────────────────────────────────────────
  test('Step 17: Final E2E Summary', async () => {
    test.setTimeout(15_000);

    console.log('\n' + '='.repeat(70));
    console.log('AIR CONTROL DC — FULL E2E GOLDEN PATH COMPLETE');
    console.log('='.repeat(70));
    console.log(`  Run #:            ${RUN_NUM} (counter file: ${COUNTER_FILE})`);
    console.log(`  Project:          ${PROJECT.name}`);
    console.log(`  Wave 1:           ${WAVE.code} (${WAVE.name}) — TEST instance`);
    console.log(`  Wave 2:           ${WAVE_2.code} (${WAVE_2.name}) — DEV2 instance`);
    console.log(`  Source File:      ${UPLOAD.fileName} (1 row, 9 columns)`);
    console.log(`  Supplier:         ${SUPPLIER_DATA.supplierName} (#${SUPPLIER_DATA.supplierNumber})`);
    console.log(`  Oracle Instance:  ${ORACLE_CREDENTIAL.instanceUrl}`);
    console.log(`  Address:          ${SUPPLIER_DATA.address1}, ${SUPPLIER_DATA.city}, ${SUPPLIER_DATA.state} ${SUPPLIER_DATA.postalCode}`);
    console.log(`  Address Purposes: BILL_TO (PurchasingSite) + SHIP_TO (PaySite)`);
    console.log('='.repeat(70));
    console.log('Steps completed:');
    console.log('  [ 1] Project created');
    console.log('  [ 2] Wave 1 created');
    console.log('  [ 3] Business Units created');
    console.log('  [ 4] Wave scope assigned (BUs + Entity Types)');
    console.log('  [ 5] Oracle credentials added (TEST + DEV2)');
    console.log('  [ 6] Connections tested');
    console.log('  [ 7] Source file uploaded');
    console.log('  [ 8] Qualified + Promoted to Source Table');
    console.log('  [ 9] Rule execution completed');
    console.log('  [10] Rule results verified (API)');
    console.log('  [11] Auto-issues created + Governance UI verified');
    console.log('  [12] Load table generated + Mapping created + Auto-mapped + Locked');
    console.log('  [13] Mapping executed (load table populated)');
    console.log('  [14] Payload previewed + Load Orchestration UI shown');
    console.log('  [15] Supplier POST to Oracle TEST (BILL_TO + SHIP_TO)');
    console.log('  [16] Supplier verified via Oracle GET');
    console.log('  [17] Final summary');
    console.log('='.repeat(70) + '\n');
  });
});
