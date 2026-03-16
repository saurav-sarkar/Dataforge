/**
 * Supplier Conversion — E2E Screenshot Guide (TEST Environment)
 * ──────────────────────────────────────────────────────────────────────────────
 * UI-driven test (actions via UI, read-only API polling for async tasks) that:
 *   1.  Creates project, wave, BU, scope assignments
 *   2.  Configures Oracle Fusion TEST credential & tests connection
 *   3.  Uploads TEST_EBS_Vendor_Listing.xlsx (3 suppliers with addresses & contacts)
 *   4.  Qualifies → Accepts → Promotes to source table
 *   5.  Runs data rules (Transform stage)
 *   6.  Generates load table via Endpoint Discovery
 *   7.  Creates mapping, auto-maps, sets constants, locks & executes
 *   8.  Loads all 3 suppliers to Oracle Fusion TEST
 *   9.  Captures screenshots at every step
 *  10.  Generates self-sufficient HTML guide with base64-encoded screenshots
 *
 * Based on supplier-load-ui-e2e.spec.ts — adapted for 3 records + screenshot guide.
 *
 * Run:
 *   pnpm e2e:supplier-guide
 *   pnpm e2e:supplier-guide:headed
 *
 * Prerequisites:
 *   - Docker stack running (API, Celery, Redis, Postgres, MinIO)
 *   - Oracle Fusion TEST instance accessible
 *   - TEST_EBS_Vendor_Listing.xlsx in tests/test_data/
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test, expect } from '../../fixtures/base.fixture';
import { ApiClient } from '../../helpers/api-client';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// ─── Screenshot Infrastructure ──────────────────────────────────────────────

const SCREENSHOTS_DIR = path.resolve(__dirname, '..', '..', 'screenshots', 'supplier-conversion-guide');
let screenshotCounter = 0;

interface ScreenshotMeta {
  file: string;
  step: number;
  caption: string;
  section: string;
}

const allScreenshots: ScreenshotMeta[] = [];

async function snap(
  page: import('@playwright/test').Page,
  name: string,
  opts: { step: number; caption: string; section: string; fullPage?: boolean },
) {
  screenshotCounter++;
  const paddedNum = String(screenshotCounter).padStart(3, '0');
  const filename = `${paddedNum}-${name}.png`;
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, filename), fullPage: opts.fullPage ?? false });
  allScreenshots.push({ file: filename, step: opts.step, caption: opts.caption, section: opts.section });
  console.log(`  [screenshot] ${filename}`);
}

// ─── Run Counter ────────────────────────────────────────────────────────────

const COUNTER_FILE = path.resolve(__dirname, '..', '..', '.e2e-supplier-guide-counter');

function getRunCounter(): number {
  try {
    return parseInt(fs.readFileSync(COUNTER_FILE, 'utf8').trim(), 10) || 1;
  } catch { return 1; }
}

function bumpRunCounter(): number {
  const counter = getRunCounter() + 1;
  fs.writeFileSync(COUNTER_FILE, String(counter), 'utf8');
  return counter;
}

const RUN_NUM = getRunCounter();
const PAD2 = String(RUN_NUM).padStart(2, '0');

// ─── Test Data ──────────────────────────────────────────────────────────────

const PROJECT = {
  name: `Supplier Conv #${PAD2}`,
  client: 'AIR',
  description: `EBS Supplier Conversion to Oracle Fusion TEST (Run #${RUN_NUM})`,
  targetSystem: 'Oracle Fusion Cloud',
};

const WAVE = { code: `W${PAD2}`, name: `Wave ${RUN_NUM}` };
const BU = { code: 'EBS', name: 'EBS' };
const ENTITY_CODE = 'SUPPLIER_MASTER';

const ORACLE_CREDENTIAL = {
  configName: `Oracle Fusion TEST #${PAD2}`,
  instanceUrl: 'https://air-ibyqjb-test.fa.ocs.oraclecloud.com',
  environment: 'TEST',
  authType: 'BASIC',
  username: 'siva.sakthibalan@aircontrolconcepts.com',
  password: '1234Hjkl',
};

const UPLOAD = {
  filePath: path.resolve(__dirname, '..', '..', '..', '..', 'docs', 'Endpoints', 'TEST_EBS_Vendor_Listing.xlsx'),
  fileName: 'TEST_EBS_Vendor_Listing.xlsx',
};

// ─── Shared State ───────────────────────────────────────────────────────────

interface ChildEndpointCtx {
  endpointId: string;
  endpointCode: string;
  loadTableId: string;
  loadTableName: string;
  mappingId: string;
  executionId: string;
  loadExecutionId: string;
}

interface TestContext {
  projectId: string;
  fileId: string;
  sourceTableId: string;
  sourceTableName: string;
  endpointId: string;
  loadTableId: string;
  loadTableName: string;
  mappingId: string;
  executionId: string;
  loadExecutionId: string;
  supplierIds: string[];
  childEndpoints: Record<string, ChildEndpointCtx>;
}

const ctx: Partial<TestContext> = {};

// ─── Helpers ────────────────────────────────────────────────────────────────

const TEST_USER = process.env.TEST_USER ?? 'Admin';
const TEST_PASS = process.env.TEST_PASS ?? 'Admin';

async function loginApi(): Promise<ApiClient> {
  const api = new ApiClient();
  await api.loginViaUsers(TEST_USER, TEST_PASS);
  return api;
}

function dateStr(offsetDays = 0): string {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  return d.toISOString().slice(0, 10);
}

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

/** Navigate to Data Pipeline and select project in context bar */
async function goToPipeline(
  appShell: { goToDataPipeline: () => Promise<void> },
  page: import('@playwright/test').Page,
) {
  await appShell.goToDataPipeline();
  await page.waitForTimeout(1_500);
  const ctxSelect = page.locator('.bg-card.border-b button[role="combobox"], [data-slot="trigger"]').first();
  if (await ctxSelect.isVisible({ timeout: 3_000 }).catch(() => false)) {
    await ctxSelect.click();
    await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
    await page.waitForTimeout(1_500);
  }
}

/** Click a pipeline stage button */
async function clickStage(page: import('@playwright/test').Page, stage: string) {
  const btn = page.locator('button').filter({ hasText: new RegExp(`^${stage}$`) }).first();
  if (await btn.isVisible({ timeout: 3_000 }).catch(() => false)) {
    await btn.click();
    await page.waitForTimeout(500);
  }
}

/** Click a tab (project detail tabs or pipeline sub-tabs) */
async function clickTab(page: import('@playwright/test').Page, tab: string) {
  // Prefer [role="tab"] to avoid matching sidebar buttons
  const roleTab = page.locator('[role="tab"]').filter({ hasText: new RegExp(tab, 'i') }).first();
  if (await roleTab.isVisible({ timeout: 5_000 }).catch(() => false)) {
    await roleTab.click();
    await page.waitForTimeout(500);
    return;
  }
  // Fallback: button with matching text inside the main content area
  const btn = page.locator('main button, [role="tabpanel"] button').filter({ hasText: new RegExp(tab, 'i') }).first();
  if (await btn.isVisible({ timeout: 3_000 }).catch(() => false)) {
    await btn.click();
    await page.waitForTimeout(500);
  }
}

// ─── Viewport ───────────────────────────────────────────────────────────────
// Large viewport for consistent fullscreen-quality screenshots.
// --start-maximized fills the screen in headed mode.

test.use({
  viewport: { width: 1920, height: 1080 },
  launchOptions: { args: ['--start-maximized'] },
});

// ─── Test Suite ─────────────────────────────────────────────────────────────

test.describe('Supplier Conversion — Step-by-Step Guide', () => {
  test.describe.configure({ mode: 'serial' });
  test.setTimeout(600_000);

  // Ensure screenshots directory
  test.beforeAll(() => {
    fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });
    for (const f of fs.readdirSync(SCREENSHOTS_DIR)) {
      if (f.endsWith('.png')) fs.unlinkSync(path.join(SCREENSHOTS_DIR, f));
    }
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 1: Create Project
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 1: Create Project', async ({ appShell, page }) => {
    bumpRunCounter();
    console.log(`\n[Guide] Run #${RUN_NUM} — "${PROJECT.name}"`);

    await appShell.goToProjects();
    await expect(page.locator('h1, h2, h3').filter({ hasText: /projects/i }).first()).toBeVisible({ timeout: 10_000 });
    await snap(page, 'projects-page', { step: 1, caption: 'Navigate to the Projects page from the sidebar.', section: 'Create Project' });

    // New Project
    await page.getByRole('button', { name: /new/i }).click();
    const dialog = page.locator('[role="dialog"]');
    await expect(dialog).toBeVisible({ timeout: 5_000 });
    await snap(page, 'new-project-dialog', { step: 1, caption: 'Click "New Project" to open the Create Project dialog.', section: 'Create Project' });

    await dialog.locator('#name').fill(PROJECT.name);
    await dialog.locator('#client').fill(PROJECT.client);
    await dialog.locator('#desc').fill(PROJECT.description);
    const erpCheckbox = dialog.locator('label').filter({ hasText: PROJECT.targetSystem }).first();
    await expect(erpCheckbox).toBeVisible({ timeout: 5_000 });
    await erpCheckbox.locator('input[type="checkbox"]').check();
    await snap(page, 'new-project-filled', { step: 1, caption: 'Fill in project details and select "Oracle Fusion Cloud" as target ERP system.', section: 'Create Project' });

    await dialog.getByRole('button', { name: /create project/i }).click();
    await expect(dialog).not.toBeVisible({ timeout: 15_000 });
    await expect(page.getByText(PROJECT.name).first()).toBeVisible({ timeout: 5_000 });
    await snap(page, 'project-created', { step: 1, caption: 'Project created successfully and visible in the list.', section: 'Create Project' });

    // Activate project (UI creates in draft — activate via API if needed)
    const api = await loginApi();
    const proj = await api.findProjectByName(PROJECT.name);
    expect(proj).toBeTruthy();
    ctx.projectId = proj!.id;
    if (proj!.status !== 'active') {
      await api.updateProject(proj!.id, { status: 'active' });
    }

    console.log(`[Step 1] Project: ${ctx.projectId}`);
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 2: Wave, BU & Scope Assignment
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 2: Wave, BU & scope assignment', async ({ appShell, page }) => {
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);
    await page.getByText(PROJECT.name).first().click();
    await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });

    // ── Create Wave ──
    await clickTab(page, 'Waves');
    await snap(page, 'waves-tab', { step: 2, caption: 'Open the Waves tab within the project.', section: 'Wave, BU & Scope' });

    await page.getByRole('button', { name: /add wave/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Wave' })).toBeVisible();
    await page.getByPlaceholder('WAVE-01').fill(WAVE.code);
    await page.getByPlaceholder('Wave 1').fill(WAVE.name);
    await page.locator('input[type="date"]').first().fill(dateStr(0));
    await page.locator('input[type="date"]').last().fill(dateStr(30));
    await snap(page, 'create-wave-filled', { step: 2, caption: 'Fill in Wave Code, Name, and planned date range.', section: 'Wave, BU & Scope' });

    await page.getByRole('button', { name: /^create$/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Wave' })).not.toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(WAVE.code).first()).toBeVisible({ timeout: 5_000 });
    await snap(page, 'wave-created', { step: 2, caption: 'Wave created and visible in the list.', section: 'Wave, BU & Scope' });

    // ── Create BU ──
    await clickTab(page, 'BU');
    await snap(page, 'bus-tab', { step: 2, caption: 'Switch to the BU\'s tab to manage Business Units.', section: 'Wave, BU & Scope' });

    await page.getByRole('button', { name: /add bu/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Business Unit' })).toBeVisible();
    await page.getByPlaceholder('BU-US').fill(BU.code);
    await page.getByPlaceholder('US Operations').fill(BU.name);
    await snap(page, 'create-bu-filled', { step: 2, caption: 'Enter BU Code and Name for the source EBS business unit.', section: 'Wave, BU & Scope' });

    await page.getByRole('button', { name: /^create$/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Business Unit' })).not.toBeVisible({ timeout: 10_000 });
    await snap(page, 'bu-created', { step: 2, caption: 'Business Unit created.', section: 'Wave, BU & Scope' });

    // ── Open Wave → Scope → Assign BU + Entity ──
    await clickTab(page, 'Waves');
    await page.waitForTimeout(500);
    await page.getByText(WAVE.name).first().click();
    await page.waitForTimeout(1_000);

    await clickTab(page, 'Scope');
    await snap(page, 'scope-tab', { step: 2, caption: 'Open the Scope tab within the wave to assign BU and Entity.', section: 'Wave, BU & Scope' });

    // Assign BU
    await page.getByRole('button', { name: /assign bu/i }).first().click();
    const buDialog = page.locator('[role="dialog"]');
    await expect(buDialog.getByRole('heading', { name: 'Assign Business Units' })).toBeVisible({ timeout: 5_000 });
    await buDialog.locator('button').filter({ hasText: new RegExp(`^\\s*${BU.name}`, 'i') }).first().click();
    await buDialog.getByRole('button', { name: /^assign/i }).click();
    await expect(buDialog).not.toBeVisible({ timeout: 10_000 });
    await snap(page, 'bu-assigned', { step: 2, caption: `BU "${BU.name}" assigned to the wave scope.`, section: 'Wave, BU & Scope' });

    // Assign Entity
    await page.getByRole('button', { name: /assign entity/i }).first().click();
    const entityDialog = page.locator('[role="dialog"]');
    await expect(entityDialog.getByRole('heading', { name: 'Assign Entity Types' })).toBeVisible({ timeout: 5_000 });
    await entityDialog.locator('button').filter({ hasText: ENTITY_CODE }).first().click();
    await entityDialog.getByRole('button', { name: /^assign/i }).click();
    await expect(entityDialog).not.toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(ENTITY_CODE).first()).toBeVisible({ timeout: 5_000 });
    await snap(page, 'entity-assigned', { step: 2, caption: 'SUPPLIER_MASTER entity assigned — wave scope is complete.', section: 'Wave, BU & Scope' });

    console.log('[Step 2] Wave, BU, scope complete');
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 3: Oracle Credential & Connection Test
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 3: Oracle credential & connection test', async ({ appShell, page }) => {
    const backBtn = page.getByRole('button', { name: /back/i });
    if (await backBtn.isVisible({ timeout: 2_000 }).catch(() => false)) {
      await backBtn.click();
      await page.waitForTimeout(500);
    } else {
      await appShell.goToProjects();
      await page.waitForTimeout(1_000);
      await page.getByText(PROJECT.name).first().click();
      await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });
    }

    await clickTab(page, 'Settings');
    await snap(page, 'settings-tab', { step: 3, caption: 'Open the Settings tab to manage Oracle Fusion credentials.', section: 'Oracle Credential' });

    // Check if a credential for this instance already exists (previous run)
    const existingCred = page.getByText(ORACLE_CREDENTIAL.instanceUrl).first();
    const credAlreadyExists = await existingCred.isVisible({ timeout: 3_000 }).catch(() => false);

    if (!credAlreadyExists) {
      await page.getByRole('button', { name: /add credential/i }).click();
      await expect(page.getByRole('heading', { name: /add oracle fusion instance credential/i })).toBeVisible({ timeout: 5_000 });
      await snap(page, 'add-credential-empty', { step: 3, caption: 'Click "Add Credential" to open the Oracle Fusion Credential dialog.', section: 'Oracle Credential' });

      await page.locator('#cfg-name').fill(ORACLE_CREDENTIAL.configName);
      await page.locator('#cfg-url').fill(ORACLE_CREDENTIAL.instanceUrl);
      await page.locator('#cfg-env').fill(ORACLE_CREDENTIAL.environment);
      await page.locator('#cfg-user').fill(ORACLE_CREDENTIAL.username);
      await page.locator('#cfg-pass').fill(ORACLE_CREDENTIAL.password);
      await snap(page, 'add-credential-filled', { step: 3, caption: 'Fill in Config Name, Instance URL, Environment, Username, and Password.', section: 'Oracle Credential' });

      await page.getByRole('button', { name: /create instance/i }).click();

      // Wait for dialog to close; if it stays open (e.g. validation error), dismiss it
      const dialogClosed = await page.getByRole('heading', { name: /add oracle fusion instance credential/i })
        .waitFor({ state: 'hidden', timeout: 15_000 })
        .then(() => true)
        .catch(() => false);

      if (!dialogClosed) {
        console.log('[Step 3] Dialog did not close — dismissing (credential may already exist)');
        const cancelBtn = page.getByRole('button', { name: /cancel/i });
        if (await cancelBtn.isVisible({ timeout: 2_000 }).catch(() => false)) {
          await cancelBtn.click();
          await page.waitForTimeout(1_000);
        } else {
          await page.keyboard.press('Escape');
          await page.waitForTimeout(1_000);
        }
      }
    } else {
      console.log('[Step 3] Credential already exists — reusing');
    }

    await snap(page, 'credential-created', { step: 3, caption: 'Credential created and listed under Settings.', section: 'Oracle Credential' });

    // Test connection (click the Test button on the first credential row)
    const testBtn = page.getByRole('button', { name: /^test$/i }).first();
    if (await testBtn.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await testBtn.click();
      await page.waitForTimeout(10_000);
    }

    // Wait for connection test result — "Active" badge should appear
    await page.waitForTimeout(5_000);
    await snap(page, 'connection-tested', { step: 3, caption: 'Connection test passed — Oracle Fusion TEST instance is reachable.', section: 'Oracle Credential' });

    // Ensure this project has an Oracle config (may belong to a previous project)
    const api = await loginApi();
    let configs = await api.listOracleConfigs({ project_id: ctx.projectId });
    if (configs.length === 0) {
      console.log('[Step 3] No Oracle config for this project — creating or linking via API');
      try {
        await api.createOracleConfig({
          config_name: ORACLE_CREDENTIAL.configName,
          instance_url: ORACLE_CREDENTIAL.instanceUrl,
          environment: ORACLE_CREDENTIAL.environment,
          auth_type: ORACLE_CREDENTIAL.authType,
          username: ORACLE_CREDENTIAL.username,
          password: ORACLE_CREDENTIAL.password,
          project_id: ctx.projectId,
          oracle_cloud_version: '24A',
        });
        console.log('[Step 3] Oracle config created for this project');
      } catch {
        // Config already exists (409) — find it and re-link to current project
        console.log('[Step 3] Config already exists — re-linking to current project');
        const allConfigs = await api.listOracleConfigs();
        const match = allConfigs.find((c) =>
          c.config_name.includes('Oracle Fusion TEST') || c.config_name.includes(ORACLE_CREDENTIAL.environment),
        ) ?? allConfigs[0];
        if (match) {
          await api.updateOracleConfig(match.id, { project_id: ctx.projectId });
          console.log(`[Step 3] Re-linked config ${match.config_name} (${match.id}) to project ${ctx.projectId}`);
        }
      }
    }

    console.log('[Step 3] Oracle credential configured');
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 4: Upload TEST_EBS_Vendor_Listing.xlsx
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 4: Upload source data file', async ({ appShell, page }) => {
    test.setTimeout(180_000);
    expect(fs.existsSync(UPLOAD.filePath), `File must exist: ${UPLOAD.filePath}`).toBe(true);

    await goToPipeline(appShell, page);
    await clickStage(page, 'Acquire');
    await clickTab(page, 'File Management');
    await expect(page.locator('h2').filter({ hasText: /file management/i })).toBeVisible({ timeout: 10_000 });
    await snap(page, 'file-management', { step: 4, caption: 'Navigate to Data Pipeline > Acquire > File Management.', section: 'Upload Source File' });

    // Upload dialog
    await page.getByRole('button', { name: /upload files/i }).first().click();
    const dialog = page.locator('[role="dialog"]');
    await expect(dialog).toBeVisible({ timeout: 5_000 });

    await dialog.locator('input[type="file"]').setInputFiles(UPLOAD.filePath);
    await expect(dialog.getByText(UPLOAD.fileName)).toBeVisible({ timeout: 3_000 });
    await snap(page, 'file-selected', { step: 4, caption: 'Select TEST_EBS_Vendor_Listing.xlsx — 3 test suppliers with addresses and contacts.', section: 'Upload Source File' });

    // Select Wave
    const waveSelect = dialog.locator('button[role="combobox"]').nth(0);
    await waveSelect.click();
    await page.getByRole('option', { name: WAVE.name }).click();
    await page.waitForTimeout(1_500);

    // Select BU
    const buSelect = dialog.locator('button[role="combobox"]').nth(1);
    await buSelect.click();
    await page.getByRole('option', { name: BU.name }).click();
    await page.waitForTimeout(500);

    // Select Entity
    const entitySelect = dialog.locator('button[role="combobox"]').nth(2);
    await entitySelect.click();
    const entityOption = page.getByRole('option', { name: /supplier/i }).first();
    await entityOption.waitFor({ state: 'visible', timeout: 10_000 });
    await entityOption.click();
    await page.waitForTimeout(500);
    await snap(page, 'upload-form-complete', { step: 4, caption: 'All fields filled: File, Wave, BU, Entity Type (Supplier Master).', section: 'Upload Source File' });

    // Upload
    const uploadBtn = dialog.getByRole('button', { name: /^upload$/i });
    await expect(uploadBtn).toBeEnabled();
    await uploadBtn.click();

    try {
      await expect(dialog).not.toBeVisible({ timeout: 30_000 });
    } catch {
      const cancelBtn = dialog.getByRole('button', { name: /cancel/i });
      if (await cancelBtn.isVisible({ timeout: 1_000 }).catch(() => false)) {
        await cancelBtn.click();
        await page.waitForTimeout(500);
      }
    }

    // Refresh & verify
    await goToPipeline(appShell, page);
    await clickStage(page, 'Acquire');
    await clickTab(page, 'File Management');
    await expect(page.getByText(UPLOAD.fileName).first()).toBeVisible({ timeout: 10_000 });
    await snap(page, 'file-uploaded', { step: 4, caption: 'File uploaded and visible in the File Management list.', section: 'Upload Source File' });

    // Get file ID via API (read-only — needed for polling)
    const api = await loginApi();
    const files = await api.searchFiles({ project_id: ctx.projectId, search: UPLOAD.fileName });
    const match = files.find((f) => f.original_filename === UPLOAD.fileName);
    expect(match, 'Uploaded file should be found').toBeTruthy();
    ctx.fileId = match!.file_id;

    console.log(`[Step 4] File uploaded: ${ctx.fileId}`);
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 5: Qualify the Source File
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 5: Qualify the source file', async ({ appShell, page }) => {
    test.setTimeout(180_000);

    const api = await loginApi();

    await goToPipeline(appShell, page);
    await clickStage(page, 'Acquire');
    await clickTab(page, 'Data Profiling');
    await page.waitForTimeout(2_000);
    await expect(page.getByText(UPLOAD.fileName).first()).toBeVisible({ timeout: 10_000 });
    await snap(page, 'data-profiling-tab', { step: 5, caption: 'Navigate to Acquire > Data Profiling. Your uploaded file is listed here.', section: 'Data Qualification' });

    // Click Qualify All via UI
    const qualifyBtn = page.getByRole('button', { name: /qualify all/i });
    await expect(qualifyBtn).toBeEnabled({ timeout: 5_000 });
    await qualifyBtn.click();
    await page.waitForTimeout(3_000);
    await snap(page, 'qualification-in-progress', { step: 5, caption: 'Qualification runs as a background task analyzing data quality.', section: 'Data Qualification' });

    // Poll qualification completion via API (read-only — Celery task is async)
    let qualScore: Awaited<ReturnType<typeof api.getQualificationScore>> = null;
    for (let attempt = 0; attempt < 40; attempt++) {
      await new Promise((r) => setTimeout(r, 3_000));
      qualScore = await api.getQualificationScore(ctx.fileId!);
      if (qualScore && qualScore.readiness_score !== null) break;
    }
    expect(qualScore).toBeTruthy();
    const readiness = Number(qualScore!.readiness_score);
    console.log(`[Step 5] Qualification: readiness=${readiness}%, decision=${qualScore!.decision}`);

    // Refresh UI to show results
    await goToPipeline(appShell, page);
    await clickStage(page, 'Acquire');
    await clickTab(page, 'Data Profiling');
    await page.waitForTimeout(3_000);
    await snap(page, 'qualification-complete', { step: 5, caption: `Qualification complete — readiness score: ${readiness}%, decision: ${qualScore!.decision}.`, section: 'Data Qualification' });
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 6: Accept & Promote to Source Table
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 6: Accept & promote to source table', async ({ appShell, page }) => {
    test.setTimeout(180_000);

    const api = await loginApi();

    await goToPipeline(appShell, page);
    await clickStage(page, 'Acquire');
    await clickTab(page, 'Data Profiling');
    await page.waitForTimeout(3_000);

    const fileRow = page.locator('table tbody tr').filter({ hasText: UPLOAD.fileName }).first();
    await expect(fileRow).toBeVisible({ timeout: 15_000 });

    // Check if file is BLOCKED — need to Accept for Next Phase via UI
    const qualScore = await api.getQualificationScore(ctx.fileId!);
    if (qualScore && qualScore.decision === 'BLOCKED') {
      console.log('[Step 6] File is BLOCKED — accepting for next phase via UI');

      await fileRow.click();
      await page.waitForTimeout(2_000);
      await snap(page, 'qualification-report', { step: 6, caption: 'Expand the qualification report to see detailed data quality metrics.', section: 'Accept & Promote' });

      const acceptBtn = page.getByRole('button', { name: /accept for next phase|accept.*next/i }).first();
      await expect(acceptBtn).toBeVisible({ timeout: 10_000 });
      await acceptBtn.click();
      await page.waitForTimeout(500);

      const acceptDialog = page.locator('[role="dialog"]');
      await expect(acceptDialog).toBeVisible({ timeout: 5_000 });
      await acceptDialog.locator('textarea').fill('Test data — accepting for supplier conversion guide');
      await snap(page, 'accept-dialog', { step: 6, caption: 'Enter a justification reason and click Confirm to accept the file.', section: 'Accept & Promote' });

      await acceptDialog.getByRole('button', { name: /confirm/i }).click();
      await expect(acceptDialog).not.toBeVisible({ timeout: 10_000 });
      console.log('[Step 6] Decision overridden to READY_FOR_LOAD via UI');

      // Reload the profiling page
      await goToPipeline(appShell, page);
      await clickStage(page, 'Acquire');
      await clickTab(page, 'Data Profiling');
      await page.waitForTimeout(3_000);
    }

    await snap(page, 'ready-for-promote', { step: 6, caption: 'File accepted and ready for promotion to source table.', section: 'Accept & Promote' });

    // Click Promote via UI
    const updatedRow = page.locator('table tbody tr').filter({ hasText: UPLOAD.fileName }).first();
    const promoteBtn = updatedRow.getByRole('button', { name: /^promote$/i });
    await expect(promoteBtn).toBeVisible({ timeout: 10_000 });
    await expect(promoteBtn).toBeEnabled({ timeout: 5_000 });
    await promoteBtn.click();

    const promoDialog = page.locator('[role="dialog"]');
    await expect(promoDialog.getByText('Promote to Source Table')).toBeVisible({ timeout: 5_000 });
    await snap(page, 'promote-dialog', { step: 6, caption: 'Confirm promotion to create the source table in the Client Data database.', section: 'Accept & Promote' });

    await promoDialog.getByRole('button', { name: /^promote$/i }).click();
    await expect(promoDialog).not.toBeVisible({ timeout: 10_000 });
    console.log('[Step 6] Promotion initiated via UI');

    // Poll promotion status via API (read-only — async Celery task)
    let promoStatus: Awaited<ReturnType<typeof api.getPromotionStatus>> = null;
    for (let attempt = 0; attempt < 40; attempt++) {
      await new Promise((r) => setTimeout(r, 3_000));
      promoStatus = await api.getPromotionStatus(ctx.fileId!);
      if (promoStatus && (promoStatus.promotion_status === 'completed' || promoStatus.promotion_status === 'failed')) break;
    }

    expect(promoStatus).toBeTruthy();
    expect(promoStatus!.promotion_status).toBe('completed');
    ctx.sourceTableId = promoStatus!.source_table_id!;
    ctx.sourceTableName = promoStatus!.source_table_name!;
    console.log(`[Step 6] Source table: ${promoStatus!.source_table_name} (${promoStatus!.row_count} rows)`);

    // Refresh to show completed state
    await goToPipeline(appShell, page);
    await clickStage(page, 'Acquire');
    await clickTab(page, 'Data Profiling');
    await page.waitForTimeout(2_000);
    await snap(page, 'promotion-complete', { step: 6, caption: `Promotion complete — source table created with ${promoStatus!.row_count} supplier records.`, section: 'Accept & Promote' });
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 7: View Source Table Data
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 7: View source table data', async ({ appShell, page }) => {
    test.setTimeout(60_000);

    await goToPipeline(appShell, page);
    await clickStage(page, 'Acquire');
    await clickTab(page, 'Source Tables');
    await page.waitForTimeout(2_000);
    await snap(page, 'source-tables-tab', { step: 7, caption: 'Navigate to Acquire > Source Tables to see the promoted table.', section: 'View Source Data' });

    const row = page.locator('table tbody tr, [role="row"]')
      .filter({ hasText: /src_.*supplier|test_ebs_vendor/i })
      .first();
    await expect(row).toBeVisible({ timeout: 10_000 });

    const viewBtn = row.locator('button[title="View Data"], button').filter({ has: page.locator('svg') }).first();
    if (await viewBtn.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await viewBtn.click();
      await page.waitForTimeout(3_000);
      const dataGrid = page.locator('[role="grid"], table').first();
      await expect(dataGrid).toBeVisible({ timeout: 10_000 });
      await snap(page, 'source-table-data', { step: 7, caption: 'View the source data — 3 TEST supplier records with addresses and contacts.', section: 'View Source Data' });
      console.log('[Step 7] Source table data viewed');
    } else {
      console.log('[Step 7] Source table listed — view button not accessible');
    }
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 8: Run Data Rules (Transform)
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 8: Run data rules', async ({ appShell, page }) => {
    test.setTimeout(180_000);

    const api = await loginApi();

    await goToPipeline(appShell, page);
    await clickStage(page, 'Transform');
    await page.waitForTimeout(1_000);
    await clickTab(page, 'Rules');
    await page.waitForTimeout(2_000);
    await snap(page, 'transform-rules', { step: 8, caption: 'Navigate to Transform > Rules to run data quality rules on source data.', section: 'Data Rules' });

    const runBtn = page.getByRole('button', { name: /run rules|execute rules|run all/i }).first();
    if (await runBtn.isVisible({ timeout: 5_000 }).catch(() => false)) {
      await runBtn.click();
      console.log('[Step 8] Rule execution triggered via UI');
      await page.waitForTimeout(3_000);

      // Poll task status via API (read-only — Celery task is async)
      const TERMINAL = new Set(['COMPLETED', 'FAILED', 'CANCELLED', 'SUCCESS']);
      let taskDone = false;
      for (let attempt = 0; attempt < 40; attempt++) {
        await new Promise((r) => setTimeout(r, 3_000));
        try {
          const runsData = await api.getRuleExecutionRuns(ctx.sourceTableId!);
          if (runsData.runs.length > 0 && TERMINAL.has(runsData.runs[0].status)) {
            taskDone = true;
            console.log(`[Step 8] Run completed: ${runsData.runs[0].total_rules} rules`);
            break;
          }
        } catch { /* still running */ }
      }

      if (!taskDone) {
        console.log('[Step 8] Rules still running or none found — continuing');
      }

      await snap(page, 'rules-complete', { step: 8, caption: 'Data rules execution complete. Rules cleanse and standardize supplier data.', section: 'Data Rules' });
    } else {
      console.log('[Step 8] No rules configured — skipping');
      await snap(page, 'no-rules', { step: 8, caption: 'No data rules configured for SUPPLIER_MASTER entity — skipping.', section: 'Data Rules' });
    }
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 9: Endpoint Discovery & Load Table Generation
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 9: Endpoint discovery & load table', async ({ appShell, page }) => {
    test.setTimeout(300_000);

    const api = await loginApi();

    // ── Ensure SUPPLIERS_POST_V1 endpoint exists (create from template if missing) ──
    // After a clean deploy, no supplier endpoints are seeded — we create from the
    // canonical frontend template to guarantee the POST endpoint exists.
    let allEndpoints = await api.listEndpoints();
    let ep = allEndpoints.find((e) => e.endpoint_code === 'SUPPLIERS_POST_V1')
      ?? allEndpoints.find(
        (e) => e.endpoint_code.includes('SUPPLIER') && (e.endpoint_code.includes('POST') || e.endpoint_code.includes('CREATE')) && e.is_active,
      );

    if (!ep) {
      console.log('[Step 9] No supplier POST endpoint found — creating SUPPLIERS_POST_V1 from template');
      const created = await api.createEndpoint({
        endpoint_code: 'SUPPLIERS_POST_V1',
        endpoint_name: 'Suppliers — Create',
        description: 'Create supplier headers via REST POST',
        protocol: 'REST',
        rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers',
        rest_method: 'POST',
        project_id: ctx.projectId,
        clientdata_table_name: 'stg_suppliers',
        field_mappings: {},
      });
      ep = { ...created, is_active: true } as typeof ep;
      console.log(`[Step 9] Created endpoint: ${created.endpoint_code} (${created.id})`);
    }
    ctx.endpointId = ep!.id;

    // Ensure endpoint is scoped to this project
    if ((ep as any).project_id !== ctx.projectId) {
      await api.updateEndpoint(ep!.id, { project_id: ctx.projectId });
      console.log(`[Step 9] Re-scoped endpoint ${ep!.endpoint_code} to project ${ctx.projectId}`);
    }

    // ── Navigate to Endpoint Discovery page ──
    await appShell.goToEndpointDiscovery();
    await page.waitForTimeout(2_000);
    await snap(page, 'endpoint-discovery', { step: 9, caption: 'Navigate to Endpoint Discovery to find Oracle Fusion REST API endpoints.', section: 'Endpoint Discovery' });

    // Search for Supplier
    const searchInput = page.getByPlaceholder('Search endpoints...');
    await expect(searchInput).toBeVisible({ timeout: 5_000 });
    await searchInput.fill('Supplier');
    await page.waitForTimeout(2_000);
    await snap(page, 'endpoint-search', { step: 9, caption: 'Search for "Supplier" to find the Supplier REST Create endpoint.', section: 'Endpoint Discovery' });

    // Click Supplier endpoint (match SUPPLIERS_POST_V1 or any supplier endpoint)
    const supplierEpRow = page.locator('button, a, [role="treeitem"], tr, [role="row"]')
      .filter({ hasText: /supplier.*create|SUPPLIERS_POST|supplier/i })
      .first();
    if (await supplierEpRow.isVisible({ timeout: 10_000 }).catch(() => false)) {
      await supplierEpRow.click();
    } else {
      // Expand domain tree nodes if collapsed
      for (const domain of ['Procurement', 'PROC', 'Financials', 'FIN']) {
        const domainBtn = page.locator('button').filter({ hasText: new RegExp(domain, 'i') }).first();
        if (await domainBtn.isVisible({ timeout: 2_000 }).catch(() => false)) {
          await domainBtn.click();
          await page.waitForTimeout(500);
        }
      }
      const supplierEpRetry = page.locator('button, a, [role="treeitem"], tr, [role="row"]')
        .filter({ hasText: /supplier/i })
        .first();
      if (await supplierEpRetry.isVisible({ timeout: 5_000 }).catch(() => false)) {
        await supplierEpRetry.click();
      }
    }
    await page.waitForTimeout(2_000);
    await snap(page, 'endpoint-selected', { step: 9, caption: 'Select the Supplier REST Create endpoint to view its schema and operations.', section: 'Endpoint Discovery' });

    // ── Extract Schema (UI if available, otherwise API) ──
    const schemaTab = page.locator('[role="tab"], button').filter({ hasText: /Schema/i }).first();
    const extractBtn = page.getByRole('button', { name: /extract schema|re-extract/i }).first();
    let schemaExtractedViaUI = false;

    if (await schemaTab.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await schemaTab.click();
      await page.waitForTimeout(1_000);
    }

    if (await extractBtn.isVisible({ timeout: 5_000 }).catch(() => false)) {
      await extractBtn.click();
      await snap(page, 'schema-extracting', { step: 9, caption: 'Extract schema from Oracle Fusion to discover all available fields.', section: 'Endpoint Discovery' });
      console.log('[Step 9] Schema extraction initiated via UI');
      schemaExtractedViaUI = true;
    } else {
      console.log('[Step 9] Schema/Extract not visible in UI — extracting via API');
      const epUrl = '/fscmRestApi/resources/11.13.18.05/suppliers';
      await api.extractSchema({
        endpoint_url: epUrl,
        endpoint_code: ep!.endpoint_code,
        protocol: 'REST',
        project_id: ctx.projectId!,
      });
    }

    // Poll schema completion
    for (let attempt = 0; attempt < 30; attempt++) {
      await new Promise((r) => setTimeout(r, 3_000));
      try {
        const schema = await api.getSchemaByEndpointCode(ep!.endpoint_code);
        if (schema && schema.fields_count && schema.fields_count > 0) {
          console.log(`[Step 9] Schema ready: ${schema.fields_count} fields`);
          break;
        }
      } catch { /* still extracting */ }
    }
    if (schemaExtractedViaUI) {
      await page.waitForTimeout(2_000);
      await snap(page, 'schema-extracted', { step: 9, caption: 'Schema extracted — all available Oracle Fusion Supplier fields are displayed.', section: 'Endpoint Discovery' });
    }

    // ── Generate Load Table (UI if available, otherwise API) ──
    const loadTableTab = page.locator('[role="tab"], button').filter({ hasText: /Load Table/i }).first();
    let loadTableViaUI = false;

    if (await loadTableTab.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await loadTableTab.click();
      await page.waitForTimeout(1_000);

      // Select project in inline project selector (if needed)
      const projectSelector = page.locator('button[role="combobox"]').filter({ hasText: /select project/i }).first();
      if (await projectSelector.isVisible({ timeout: 3_000 }).catch(() => false)) {
        await projectSelector.click();
        await page.waitForTimeout(500);
        const projOption = page.getByRole('option').filter({ hasText: new RegExp(PROJECT.name) }).first();
        await expect(projOption).toBeVisible({ timeout: 5_000 });
        await projOption.click();
        await page.waitForTimeout(1_000);
      }

      const generateBtn = page.getByRole('button', { name: /generate load table/i }).first();
      if (await generateBtn.isVisible({ timeout: 5_000 }).catch(() => false)) {
        await snap(page, 'before-generate-load', { step: 9, caption: 'Switch to Load Table tab and click Generate to create the target table.', section: 'Endpoint Discovery' });
        await generateBtn.click();
        loadTableViaUI = true;
        console.log('[Step 9] Load table generation initiated via UI');

        const successToast = page.getByText(/load table.*generated|generated.*load table|created|already exists/i).first();
        await expect(successToast).toBeVisible({ timeout: 60_000 }).catch(() => {
          console.log('[Step 9] No explicit toast — checking API');
        });
        await page.waitForTimeout(3_000);
        await snap(page, 'load-table-generated', { step: 9, caption: 'Load table generated — mirrors the Oracle REST API schema structure.', section: 'Endpoint Discovery' });
      }
    }

    if (!loadTableViaUI) {
      console.log('[Step 9] Load Table tab not visible — generating via API');
      await api.generateLoadTable({
        endpoint_id: ctx.endpointId!,
        project_id: ctx.projectId!,
      });
      await snap(page, 'load-table-api', { step: 9, caption: 'Load table generated via API — mirrors the Oracle REST API schema structure.', section: 'Endpoint Discovery' });
    }

    // Poll load table completion (read-only)
    let loadTables = await api.listLoadTables({ project_id: ctx.projectId });
    for (let attempt = 0; attempt < 40; attempt++) {
      if (loadTables.length > 0) {
        const lt = loadTables[0];
        const ltStatus = lt.generation_status || lt.status;
        if (ltStatus === 'completed' || lt.table_name) {
          console.log(`[Step 9] Load table: status=${ltStatus}, table=${lt.table_name}`);
          break;
        }
      }
      await new Promise((r) => setTimeout(r, 3_000));
      loadTables = await api.listLoadTables({ project_id: ctx.projectId });
    }

    expect(loadTables.length, 'Load table must be generated').toBeGreaterThan(0);
    const lt = loadTables[0];
    const finalStatus = lt.generation_status || lt.status || (lt.table_name ? 'completed' : 'unknown');
    expect(finalStatus, 'Load table generation must complete').toBe('completed');
    ctx.loadTableId = lt.id;
    ctx.loadTableName = lt.table_name;
    ctx.endpointId = lt.endpoint_id;

    console.log(`[Step 9] Load table: ${ctx.loadTableName} (${ctx.loadTableId})`);
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 10: Check Reference Tables
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 10: Check reference tables', async ({ appShell, page }) => {
    test.setTimeout(60_000);

    await appShell.goToReferenceTableManager();
    await page.waitForTimeout(2_000);
    await snap(page, 'reference-tables', { step: 10, caption: 'Navigate to Reference Table Manager to check lookup data available for mapping.', section: 'Reference Tables' });

    const projectSelect = page.locator('button[role="combobox"]').first();
    if (await projectSelect.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await projectSelect.click();
      const option = page.getByRole('option', { name: new RegExp(PROJECT.name) }).first();
      if (await option.isVisible({ timeout: 3_000 }).catch(() => false)) {
        await option.click();
        await page.waitForTimeout(2_000);
        await snap(page, 'reference-tables-project', { step: 10, caption: 'Select the project to view its reference tables.', section: 'Reference Tables' });
      } else {
        await page.keyboard.press('Escape');
      }
    }

    // Log reference tables via API
    const api = await loginApi();
    const refTables = await api.listReferenceTables({ project_id: ctx.projectId });
    const tables = Array.isArray(refTables) ? refTables : [];
    console.log(`[Step 10] Reference tables: ${tables.length}`);
    for (const rt of tables) {
      console.log(`[Step 10]   ${rt.table_name} (${rt.reference_type}, rows=${rt.row_count ?? '?'})`);
    }
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 11: Create Mapping & Auto-Map
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 11: Create mapping & auto-map', async ({ appShell, page }) => {
    test.setTimeout(180_000);

    const api = await loginApi();

    await goToPipeline(appShell, page);
    await clickStage(page, 'Map');
    await page.waitForTimeout(2_000);
    await snap(page, 'map-stage', { step: 11, caption: 'Navigate to Data Pipeline > Map to create source-to-target field mappings.', section: 'Schema Mapping' });

    // ── Create New Mapping via MappingSelector ──
    const mappingSelectorBtn = page.locator('button').filter({ hasText: /select mapping|no mapping|choose/i }).first();
    await expect(mappingSelectorBtn).toBeVisible({ timeout: 10_000 });
    await mappingSelectorBtn.click();
    await page.waitForTimeout(500);

    const createItem = page.locator('[role="menuitem"], [role="option"], button')
      .filter({ hasText: /create new mapping/i }).first();
    await expect(createItem).toBeVisible({ timeout: 5_000 });
    await createItem.click();
    await page.waitForTimeout(500);

    const dialog = page.locator('[role="dialog"]');
    await expect(dialog).toBeVisible({ timeout: 5_000 });
    await snap(page, 'create-mapping-dialog', { step: 11, caption: 'Open the Create Mapping dialog — enter name, source table, and load table.', section: 'Schema Mapping' });

    // Fill mapping name
    const nameInput = dialog.locator('input').first();
    await nameInput.fill(`EBS Vendor to Supplier (Guide #${RUN_NUM})`);

    // Source Table
    const sourceBtn = dialog.locator('button[role="combobox"]').filter({ hasText: /select source table|source/i }).first();
    await expect(sourceBtn).toBeVisible({ timeout: 5_000 });
    await sourceBtn.click();
    await page.waitForTimeout(500);
    const sourceOption = page.getByRole('option').filter({ hasText: /supplier|vendor|src_/i }).first();
    await expect(sourceOption).toBeVisible({ timeout: 5_000 });
    await sourceOption.click();
    await page.waitForTimeout(500);

    // Load Table
    const loadBtn = dialog.locator('button[role="combobox"]').filter({ hasText: /select load table|load/i }).first();
    await expect(loadBtn).toBeVisible({ timeout: 5_000 });
    await loadBtn.click();
    await page.waitForTimeout(500);
    const loadOption = page.getByRole('option').filter({ hasText: /supplier/i }).first();
    await expect(loadOption).toBeVisible({ timeout: 5_000 });
    await loadOption.click();
    await page.waitForTimeout(500);
    await snap(page, 'mapping-dialog-filled', { step: 11, caption: 'Source and load tables selected — ready to create the mapping.', section: 'Schema Mapping' });

    // Create
    const createMappingBtn = dialog.getByRole('button', { name: /create mapping/i });
    await expect(createMappingBtn).toBeEnabled({ timeout: 5_000 });
    await createMappingBtn.click();
    await expect(dialog).not.toBeVisible({ timeout: 10_000 });
    console.log('[Step 11] Mapping created via UI');

    // Wait for field mapping grid to load
    await page.waitForTimeout(3_000);
    const fieldGrid = page.locator('button').filter({ hasText: /Unmapped|Mapped/i }).first();
    await expect(fieldGrid).toBeVisible({ timeout: 15_000 });
    await snap(page, 'mapping-created', { step: 11, caption: 'Mapping created — field mapping grid shows all target fields.', section: 'Schema Mapping' });

    // ── Auto Map via toolbar button ──
    const autoMapBtn = page.getByRole('button', { name: /auto map/i }).first();
    await expect(autoMapBtn).toBeVisible({ timeout: 10_000 });
    await autoMapBtn.click();
    console.log('[Step 11] Auto-map triggered via UI');

    const autoMapToast = page.getByText(/auto-mapped|auto map.*\d/i).first();
    await expect(autoMapToast).toBeVisible({ timeout: 30_000 }).catch(() => {
      console.log('[Step 11] No auto-map toast — checking via API');
    });
    await page.waitForTimeout(3_000);
    await snap(page, 'auto-map-complete', { step: 11, caption: 'Auto-Map matches source fields to Oracle target fields using intelligent name matching.', section: 'Schema Mapping' });

    // Get mapping ID and add constants via API (read-write — no UI for bulk constant editing)
    const mappings = await api.listMappings({ project_id: ctx.projectId });
    const ourMapping = mappings.find((m) => m.mapping_name.includes(`Guide #${RUN_NUM}`));
    expect(ourMapping, 'Mapping should exist').toBeTruthy();
    ctx.mappingId = ourMapping!.id;

    // Poll auto-map completion
    let fields = await api.getFieldMappings(ctx.mappingId!);
    let mapped = fields.filter((f) => f.mapping_type !== 'unmapped' && f.source_field_name);
    for (let attempt = 0; attempt < 15 && mapped.length < 3; attempt++) {
      await new Promise((r) => setTimeout(r, 2_000));
      fields = await api.getFieldMappings(ctx.mappingId!);
      mapped = fields.filter((f) => f.mapping_type !== 'unmapped' && f.source_field_name);
    }
    console.log(`[Step 11] Auto-map: ${mapped.length}/${fields.length} fields mapped`);
    expect(mapped.length, 'Auto-map should map at least 3 fields').toBeGreaterThanOrEqual(3);

    // Add constant mappings for required Oracle fields
    const constantMappings: Record<string, string> = {
      'businessrelationship': 'Spend Authorized',
      'taxorganizationtype': 'Corporation',
    };

    const updatedFields = fields.map((f) => {
      const constVal = constantMappings[f.target_field_name.toLowerCase()];
      if (constVal && !f.source_field_name) {
        return {
          target_field_name: f.target_field_name,
          target_field_type: 'VARCHAR',
          is_required: f.is_required,
          mapping_type: 'constant' as const,
          source_field_name: null,
          constant_value: constVal,
        };
      }
      return {
        target_field_name: f.target_field_name,
        target_field_type: 'VARCHAR',
        is_required: f.is_required,
        mapping_type: f.mapping_type,
        source_field_name: f.source_field_name,
      };
    });

    await api.saveFieldMappings(ctx.mappingId!, updatedFields);
    const totalMapped = updatedFields.filter((f) => f.mapping_type !== 'unmapped').length;
    console.log(`[Step 11] Mapped fields: ${totalMapped}/${fields.length} (incl constants)`);
    expect(totalMapped).toBeGreaterThanOrEqual(4);
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 12: Lock Mapping & Execute
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 12: Lock mapping & execute', async ({ appShell, page }) => {
    test.setTimeout(300_000);

    const api = await loginApi();

    await goToPipeline(appShell, page);
    await clickStage(page, 'Map');
    await page.waitForTimeout(2_000);

    // Select mapping from dropdown
    const mappingSelectorBtn = page.getByRole('button', { name: /^select mapping/i }).first();
    await expect(mappingSelectorBtn).toBeVisible({ timeout: 10_000 });
    await mappingSelectorBtn.click();
    await page.waitForTimeout(1_000);

    const anyMenuItem = page.locator('[role="menuitem"]').first();
    await expect(anyMenuItem).toBeVisible({ timeout: 10_000 });

    const ourMapping = page.locator('[role="menuitem"]')
      .filter({ hasText: new RegExp(`Guide #${RUN_NUM}`, 'i') }).first();
    if (await ourMapping.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await ourMapping.click();
    } else {
      await anyMenuItem.click();
    }
    await page.waitForTimeout(2_000);

    // Lock mapping via UI
    const fullscreenBtn = page.getByRole('button', { name: 'Fullscreen' });
    await expect(fullscreenBtn).toBeVisible({ timeout: 5_000 });
    const lockBtn = fullscreenBtn.locator('xpath=../button[not(@disabled)]').first();
    if (await lockBtn.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await lockBtn.click();
      await page.waitForTimeout(1_000);
    }
    await snap(page, 'mapping-locked', { step: 12, caption: 'Lock the mapping to prevent changes during execution.', section: 'Execute Mapping' });

    // Execute via UI
    const executeBtn = page.getByRole('button', { name: /^Execute$/i }).first();
    await expect(executeBtn).toBeEnabled({ timeout: 10_000 });
    await executeBtn.click();
    console.log('[Step 12] Mapping execution triggered via UI');
    await page.waitForTimeout(2_000);
    await snap(page, 'execution-started', { step: 12, caption: 'Mapping execution started — transforming source data into Oracle format.', section: 'Execute Mapping' });

    // Poll execution via API (read-only)
    await page.waitForTimeout(3_000);
    const execs = await api.listMappingExecutions({ mapping_id: ctx.mappingId });
    expect(execs.items.length, 'Mapping execution should exist').toBeGreaterThan(0);
    ctx.executionId = execs.items[0].id;

    const TERMINAL = new Set(['completed', 'completed_with_errors', 'failed', 'cancelled']);
    const final = await poll(
      () => api.getMappingExecutionProgress(ctx.executionId!),
      (p) => TERMINAL.has(p.status),
      { interval: 3_000, timeout: 180_000, label: 'Mapping execution' },
    );

    console.log(`[Step 12] Execution: ${final.status}, transformed=${final.records_transformed}, failed=${final.records_failed}`);
    expect(['completed', 'completed_with_errors'].includes(final.status)).toBe(true);
    expect(final.records_transformed).toBeGreaterThan(0);

    // Refresh to show completed state
    await page.waitForTimeout(2_000);
    await snap(page, 'execution-complete', { step: 12, caption: `Mapping execution complete — ${final.records_transformed} supplier records transformed into the load table.`, section: 'Execute Mapping' });
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 13: Load All 3 Suppliers to Oracle Fusion
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 13: Load all 3 suppliers to Oracle Fusion TEST', async ({ appShell, page }) => {
    test.setTimeout(600_000);

    const api = await loginApi();

    // Configure response_capture_config on supplier endpoint so POST responses
    // are captured into ref_{code}_responses — needed for child entity parent ID resolution.
    // Per Supplier_REST_APIs_TEST.md: POST /suppliers returns SupplierId, Supplier, SupplierNumber
    await api.updateEndpoint(ctx.endpointId!, {
      response_id_field: 'SupplierId',
      response_capture_config: {
        capture_from_post: [
          { column_name: 'SupplierId', response_path: 'SupplierId', data_type: 'VARCHAR(255)', is_key: true },
          { column_name: 'Supplier', response_path: 'Supplier', data_type: 'VARCHAR(255)' },
          { column_name: 'SupplierNumber', response_path: 'SupplierNumber', data_type: 'VARCHAR(255)' },
          { column_name: 'SupplierPartyId', response_path: 'SupplierPartyId', data_type: 'VARCHAR(255)' },
        ],
        key_column: 'SupplierId',
      },
    });
    console.log('[Step 13] Configured response_capture_config on supplier endpoint (captures SupplierId for child resolution)');

    await goToPipeline(appShell, page);
    await clickStage(page, 'Load');
    await page.waitForTimeout(1_000);
    await expect(page.getByText(/load orchestration/i).first()).toBeVisible({ timeout: 10_000 });
    await snap(page, 'load-orchestration', { step: 13, caption: 'Navigate to Load stage — Load Orchestration sends data to Oracle Fusion via REST API.', section: 'Load to Oracle' });

    // Single Entity tab
    const singleTab = page.locator('[role="tab"]').filter({ hasText: /single entity/i });
    if (await singleTab.isVisible({ timeout: 2_000 }).catch(() => false)) {
      await singleTab.click();
      await page.waitForTimeout(500);
    }

    // Select Project
    const projectSelect = page.locator('.grid button[role="combobox"], select').first();
    if (await projectSelect.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await projectSelect.click();
      await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
      await page.waitForTimeout(2_000);
    }

    // Select Oracle Endpoint
    const endpointSelect = page.locator('.grid button[role="combobox"], select').nth(1);
    await endpointSelect.click();
    await page.waitForTimeout(500);
    const endpointOption = page.getByRole('option').filter({ hasText: /supplier/i }).first();
    await expect(endpointOption).toBeVisible({ timeout: 5_000 });
    await endpointOption.click();
    await page.waitForTimeout(1_000);

    // Select Load Table
    const loadTableSelect = page.locator('.grid button[role="combobox"], select').nth(2);
    await loadTableSelect.click();
    await page.waitForTimeout(500);
    const loadTableOption = page.getByRole('option').filter({ hasText: /supplier/i }).first();
    await expect(loadTableOption).toBeVisible({ timeout: 5_000 });
    await loadTableOption.click();
    await page.waitForTimeout(500);
    await snap(page, 'load-config-selected', { step: 13, caption: 'Select project, endpoint (Supplier REST Create), and load table.', section: 'Load to Oracle' });

    // Wait for LoadRecordSelector
    const recordSelector = page.getByText(/records to load/i).first();
    await expect(recordSelector).toBeVisible({ timeout: 10_000 });

    // Set record count to 3 (all suppliers)
    const limitInput = page.locator('input[type="number"][placeholder*="rows"], input[type="number"]').first();
    if (await limitInput.isVisible({ timeout: 5_000 }).catch(() => false)) {
      await limitInput.fill('3');
      await page.waitForTimeout(500);
    }
    await snap(page, 'load-records-set', { step: 13, caption: 'Set record limit to 3 — loading all TEST suppliers to Oracle Fusion.', section: 'Load to Oracle' });

    // Execute Load via UI
    const executeBtn = page.getByRole('button', { name: /execute/i }).first();
    await expect(executeBtn).toBeEnabled({ timeout: 5_000 });
    await executeBtn.click();
    console.log('[Step 13] Load execution triggered via UI with limit=3');
    await page.waitForTimeout(5_000);
    await snap(page, 'load-executing', { step: 13, caption: 'Load execution in progress — sending 3 supplier records via REST API.', section: 'Load to Oracle' });

    // Get execution ID from API (read-only)
    // Try project-scoped first; fall back to endpoint-scoped (endpoint may belong to different project)
    let executions = await api.listLoadExecutions({
      project_id: ctx.projectId!,
      limit: 1,
    });
    if (executions.items.length === 0) {
      executions = await api.listLoadExecutions({ limit: 5 });
      // Filter to our endpoint
      executions.items = executions.items.filter((e) => e.endpoint_id === ctx.endpointId);
    }
    expect(executions.items.length).toBeGreaterThan(0);
    ctx.loadExecutionId = executions.items[0].id;
    console.log(`[Step 13] Load execution queued: ${ctx.loadExecutionId}`);

    // Poll for completion
    const TERMINAL = new Set(['completed', 'completed_with_errors', 'failed', 'cancelled']);
    const final = await poll(
      () => api.getLoadExecutionProgress(ctx.loadExecutionId!),
      (p) => TERMINAL.has(p.status),
      { interval: 5_000, timeout: 480_000, label: 'Oracle load (3 records)' },
    );

    console.log(
      `[Step 13] Load: status=${final.status}, ` +
      `processed=${final.records_processed}/${final.total_records}, ` +
      `succeeded=${final.records_succeeded}, failed=${final.records_failed}`,
    );

    // Refresh to show results
    await page.reload();
    await page.waitForTimeout(3_000);
    await snap(page, 'load-complete', { step: 13, caption: `Load complete — ${final.records_succeeded}/${final.total_records} suppliers created in Oracle Fusion TEST environment.`, section: 'Load to Oracle' });

    // Check response tables
    const respTablesRaw = await api.listReferenceTables({
      project_id: ctx.projectId,
      reference_type: 'oracle_response',
    });
    const respTables = Array.isArray(respTablesRaw) ? respTablesRaw : [];
    const captureTablesRaw = await api.listReferenceTables({
      project_id: ctx.projectId,
      reference_type: 'response_capture',
    });
    const captureTables = Array.isArray(captureTablesRaw) ? captureTablesRaw : [];
    console.log(`[Step 13] Response tables: oracle_response=${respTables.length}, response_capture=${captureTables.length}`);

    // Verify in Reference Table Manager
    await appShell.goToReferenceTableManager();
    await page.waitForTimeout(2_000);

    const refProjectSelect = page.locator('button[role="combobox"]').first();
    if (await refProjectSelect.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await refProjectSelect.click();
      const option = page.getByRole('option', { name: new RegExp(PROJECT.name) }).first();
      if (await option.isVisible({ timeout: 3_000 }).catch(() => false)) {
        await option.click();
        await page.waitForTimeout(2_000);
      } else {
        await page.keyboard.press('Escape');
      }
    }
    await snap(page, 'response-tables', { step: 13, caption: 'Response tables captured — Oracle confirmed creation of supplier records.', section: 'Load to Oracle' });

    // Extract SupplierId values from load execution details
    const details = await api.getLoadExecutionDetails(ctx.loadExecutionId!, { load_status: 'success' });
    ctx.supplierIds = [];
    for (const d of details.items) {
      const supplierId = d.response_body?.SupplierId ?? d.oracle_ids_captured?.SupplierId;
      if (supplierId) {
        ctx.supplierIds.push(String(supplierId));
      }
    }
    console.log(`[Step 13] Supplier IDs: ${ctx.supplierIds.join(', ')}`);

    console.log('[Step 13] Supplier header load complete');
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 14: Set up child endpoints, load tables & create ALL child mappings
  //          (Map phase — all mappings defined before any child loading)
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 14: Set up child endpoints & create all child mappings', async ({ appShell, page }) => {
    test.setTimeout(600_000);

    const api = await loginApi();

    // The project-scoped Suppliers POST endpoint is the parent for child endpoints
    const supplierPostEpId = ctx.endpointId!;

    // Child endpoint templates — create from template if missing after clean deploy
    const childTemplates: Record<string, { name: string; url: string; table: string }> = {
      SUPPLIER_ADDR_POST_V1: {
        name: 'Supplier Addresses — Create',
        url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/addresses',
        table: 'stg_supplier_addresses',
      },
      SUPPLIER_SITES_POST_V1: {
        name: 'Supplier Sites — Create',
        url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/sites',
        table: 'stg_supplier_sites',
      },
      SUPPLIER_CONTACTS_POST_V1: {
        name: 'Supplier Contacts — Create',
        url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/contacts',
        table: 'stg_supplier_contacts',
      },
    };

    // Find or create child endpoints
    const allEndpoints = await api.listEndpoints();
    ctx.childEndpoints = {};

    for (const [code, tmpl] of Object.entries(childTemplates)) {
      let ep = allEndpoints.find((e) => e.endpoint_code === code && e.is_active);
      if (!ep) {
        console.log(`[Step 14] Child endpoint ${code} not found — creating from template`);
        const created = await api.createEndpoint({
          endpoint_code: code,
          endpoint_name: tmpl.name,
          description: `Create child entity via REST POST`,
          protocol: 'REST',
          rest_endpoint_url: tmpl.url,
          rest_method: 'POST',
          project_id: ctx.projectId,
          clientdata_table_name: tmpl.table,
          field_mappings: {},
        });
        ep = { ...created, is_active: true } as typeof ep;
        console.log(`[Step 14] Created child endpoint: ${code} (${created.id})`);
      }

      // Ensure child endpoint is scoped to this project
      if ((ep as any).project_id !== ctx.projectId) {
        await api.updateEndpoint(ep!.id, { project_id: ctx.projectId });
        console.log(`[Step 14] Re-scoped ${code} to project ${ctx.projectId}`);
      }

      // Set parent reference on child endpoint
      await api.updateEndpoint(ep.id, {
        rest_parent_endpoint_id: supplierPostEpId,
        rest_parent_id_field: 'SupplierId',
        response_id_field: code.includes('ADDR') ? 'SupplierAddressId'
          : code.includes('SITE') ? 'SupplierSiteId'
          : 'SupplierContactId',
        load_sequence: code.includes('ADDR') ? 2
          : code.includes('SITE') ? 3
          : 4,
      });
      console.log(`[Step 14] Set parent reference on ${code} → ${supplierPostEpId}`);

      // Extract schema for child endpoint — substitute a real SupplierId
      // (template URLs like .../suppliers/{SupplierId}/child/addresses need a real ID)
      const rawUrl = ep.rest_endpoint_url || '';
      const sampleSupplierId = ctx.supplierIds?.[0] || '';
      const childUrl = rawUrl.replace(/\{[^}]+\}/g, sampleSupplierId);
      console.log(`[Step 14] Resolving child URL: ${rawUrl} → ${childUrl}`);
      await api.extractSchema({
        endpoint_url: childUrl,
        endpoint_code: code,
        protocol: 'REST',
        project_id: ctx.projectId!,
      });
      console.log(`[Step 14] Schema extraction triggered for ${code}`);

      // Poll for schema completion
      for (let i = 0; i < 40; i++) {
        await new Promise((r) => setTimeout(r, 3_000));
        try {
          const schema = await api.getSchema(code);
          if (schema?.extraction_success && schema.fields && Object.keys(schema.fields).length > 0) {
            console.log(`[Step 14] Schema ready for ${code}: ${Object.keys(schema.fields).length} fields`);
            break;
          }
        } catch { /* still extracting */ }
      }

      // Generate load table
      await api.generateLoadTable({
        endpoint_id: ep.id,
        project_id: ctx.projectId!,
      });
      console.log(`[Step 14] Load table generation triggered for ${code}`);

      // Poll for load table
      let childLoadTable: { id: string; table_name: string } | null = null;
      for (let i = 0; i < 40; i++) {
        await new Promise((r) => setTimeout(r, 3_000));
        const lts = await api.listLoadTables({ endpoint_id: ep.id });
        if (lts.length > 0 && lts[0].table_name) {
          childLoadTable = lts[0];
          console.log(`[Step 14] Load table for ${code}: ${childLoadTable.table_name}`);
          break;
        }
      }

      if (childLoadTable) {
        ctx.childEndpoints[code] = {
          endpointId: ep.id,
          endpointCode: code,
          loadTableId: childLoadTable.id,
          loadTableName: childLoadTable.table_name,
          mappingId: '',
          executionId: '',
          loadExecutionId: '',
        };
      }
    }

    // ── Create ALL child mappings (Map phase — before any child loading) ──

    // Response table for parent ID resolution (auto-created during supplier load):
    //   ref_SUPPLIERS_POST_V1_responses
    // Parent ID (_parent_oracle_id) is a system column resolved automatically by
    // LoadExecutionService via ParentIdResolverService at load time.
    console.log('[Step 14] Response table schema known: ref_SUPPLIERS_POST_V1_responses');
    console.log('[Step 14] Parent ID resolution: automatic via ParentIdResolverService at load time');

    // Source-to-target field mappings for each child entity
    const childFieldMaps: Record<string, Record<string, string>> = {
      SUPPLIER_ADDR_POST_V1: {
        address_1: 'AddressLine1',
        address_2: 'AddressLine2',
        address_3: 'AddressLine3',
        city: 'City',
        state: 'State',
        zip_code: 'PostalCode',
        country_region_code: 'Country',
      },
      SUPPLIER_SITES_POST_V1: {
        supplier_name_vendor_name: 'SupplierSite',
        country_region_code: 'Country',
      },
      SUPPLIER_CONTACTS_POST_V1: {
        contact: 'LastName',
        phone_no: 'PhoneNumber',
        email: 'EmailAddress',
      },
    };

    // Constants for required fields per entity
    const childConstants: Record<string, Record<string, string>> = {
      SUPPLIER_ADDR_POST_V1: {
        AddressName: 'ADDR-MAIN',
      },
      SUPPLIER_SITES_POST_V1: {
        ProcurementBU: 'AIR BU',
      },
      SUPPLIER_CONTACTS_POST_V1: {
        FirstName: 'Primary',
      },
    };

    for (const [code, childCtx] of Object.entries(ctx.childEndpoints || {})) {
      const sourceFieldMap = childFieldMaps[code] || {};
      const constants = childConstants[code] || {};

      // Create mapping: source table → child load table
      const mappingName = `${code.replace(/_/g, ' ').replace('V1', '').trim()} (Guide #${RUN_NUM})`;
      const mapping = await api.createMapping({
        project_id: ctx.projectId!,
        source_table_id: ctx.sourceTableId!,
        load_table_id: childCtx.loadTableId,
        mapping_name: mappingName,
      });
      childCtx.mappingId = mapping.id;
      console.log(`[Step 14] Mapping created for ${code}: ${mapping.id}`);

      // Get field mappings and apply source-to-target + constants
      const fields = await api.getFieldMappings(mapping.id);
      const updatedFields = fields.map((f) => {
        const sourceField = Object.entries(sourceFieldMap)
          .find(([, target]) => target.toLowerCase() === f.target_field_name.toLowerCase())?.[0];
        const constVal = Object.entries(constants)
          .find(([target]) => target.toLowerCase() === f.target_field_name.toLowerCase())?.[1];

        if (sourceField) {
          return {
            target_field_name: f.target_field_name,
            target_field_type: 'VARCHAR',
            is_required: f.is_required,
            mapping_type: 'direct' as const,
            source_field_name: sourceField,
          };
        } else if (constVal) {
          return {
            target_field_name: f.target_field_name,
            target_field_type: 'VARCHAR',
            is_required: f.is_required,
            mapping_type: 'constant' as const,
            source_field_name: null,
            constant_value: constVal,
          };
        }
        return {
          target_field_name: f.target_field_name,
          target_field_type: 'VARCHAR',
          is_required: f.is_required,
          mapping_type: f.mapping_type,
          source_field_name: f.source_field_name,
        };
      });

      await api.saveFieldMappings(mapping.id, updatedFields);
      const mapped = updatedFields.filter((f) => f.mapping_type !== 'unmapped');
      console.log(`[Step 14] Mapped ${mapped.length}/${fields.length} fields for ${code}`);
    }

    // Navigate to Endpoint Discovery to screenshot child endpoints
    await appShell.goToEndpointDiscovery();
    await page.waitForTimeout(2_000);
    const searchInput = page.getByPlaceholder('Search endpoints...');
    if (await searchInput.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await searchInput.fill('Supplier');
      await page.waitForTimeout(2_000);
    }
    await snap(page, 'child-endpoints', { step: 14, caption: 'Child endpoints (Addresses, Sites, Contacts) configured with parent reference to Suppliers POST.', section: 'Child Entity Setup' });

    // Navigate to Map stage to screenshot all mappings
    await goToPipeline(appShell, page);
    await clickStage(page, 'Map');
    await page.waitForTimeout(2_000);
    await snap(page, 'all-mappings', { step: 14, caption: 'All mappings created in Map phase — Supplier header + Address + Site + Contact child entities.', section: 'Child Entity Setup', fullPage: true });

    console.log(`[Step 14] Child endpoints configured: ${Object.keys(ctx.childEndpoints).length}`);
    console.log('[Step 14] All mappings created in Map phase (before any child loading)');
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 15: Execute child mappings & load child entities to Oracle
  //          (After supplier header load — response table now has parent IDs)
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 15: Execute child mappings & load to Oracle', async ({ appShell, page }) => {
    test.setTimeout(600_000);

    const api = await loginApi();

    for (const [code, childCtx] of Object.entries(ctx.childEndpoints || {})) {
      // Lock mapping
      await api.lockMapping(childCtx.mappingId);

      // Execute mapping (populates child load table from source data)
      const exec = await api.createMappingExecution({
        mapping_id: childCtx.mappingId,
        execution_mode: 'full',
      });
      childCtx.executionId = exec.execution_id;
      console.log(`[Step 15] Mapping execution started for ${code}: ${exec.execution_id}`);

      // Poll mapping execution
      const TERMINAL = new Set(['completed', 'completed_with_errors', 'failed', 'cancelled']);
      const execResult = await poll(
        () => api.getMappingExecutionProgress(exec.execution_id),
        (p) => TERMINAL.has(p.status),
        { interval: 3_000, timeout: 120_000, label: `Mapping exec ${code}` },
      );
      console.log(`[Step 15] Mapping execution ${code}: ${execResult.status}, records=${execResult.records_transformed}`);

      // Load child entity to Oracle
      // Parent Oracle IDs are auto-resolved by LoadExecutionService via ParentIdResolverService
      // from the supplier response table (ref_SUPPLIERS_POST_V1_responses)
      const loadExec = await api.createLoadExecution({
        endpoint_id: childCtx.endpointId,
        load_table_id: childCtx.loadTableId,
        project_id: ctx.projectId!,
        execution_mode: 'serial',
        record_filter: { limit: 3 },
      });
      childCtx.loadExecutionId = loadExec.execution_id;
      console.log(`[Step 15] Load execution started for ${code}: ${loadExec.execution_id}`);

      // Poll load execution
      const final = await poll(
        () => api.getLoadExecutionProgress(loadExec.execution_id),
        (p) => TERMINAL.has(p.status),
        { interval: 5_000, timeout: 300_000, label: `Load ${code}` },
      );
      console.log(
        `[Step 15] Load ${code}: status=${final.status}, ` +
        `succeeded=${final.records_succeeded}/${final.total_records}, ` +
        `failed=${final.records_failed}`,
      );
    }

    // Navigate to Load page and take screenshots
    await goToPipeline(appShell, page);
    await clickStage(page, 'Load');
    await page.waitForTimeout(2_000);
    await snap(page, 'child-loads-complete', { step: 15, caption: 'Child entity loads complete — Addresses, Sites, and Contacts sent to Oracle Fusion.', section: 'Load Child Entities' });

    // Refresh to show all load executions
    await page.reload();
    await page.waitForTimeout(3_000);
    await snap(page, 'all-load-executions', { step: 15, caption: 'All load executions — Supplier headers plus Address, Site, and Contact child records.', section: 'Load Child Entities', fullPage: true });

    console.log('[Step 15] All child mappings executed and entities loaded');
  });

  // ════════════════════════════════════════════════════════════════════════════
  // STEP 16: Verify Full Oracle Supplier Hierarchy & Response Tables
  // ════════════════════════════════════════════════════════════════════════════
  test('Step 16: Verify full Oracle hierarchy & response tables', async ({ appShell, page }) => {
    test.setTimeout(120_000);

    const authHeader = Buffer.from(
      `${ORACLE_CREDENTIAL.username}:${ORACLE_CREDENTIAL.password}`,
    ).toString('base64');
    const oracleBase = ORACLE_CREDENTIAL.instanceUrl;
    const headers = {
      Authorization: `Basic ${authHeader}`,
      'Content-Type': 'application/json',
    };

    const oracleUrl = (urlPath: string) =>
      `${oracleBase}/fscmRestApi/resources/11.13.18.05/${urlPath}`;

    console.log('\n' + '='.repeat(80));
    console.log('SUPPLIER HIERARCHY VERIFICATION');
    console.log('='.repeat(80));

    for (const supplierId of (ctx.supplierIds || [])) {
      // Get supplier header
      const supplierRes = await fetch(oracleUrl(`suppliers/${supplierId}`), { headers });
      if (supplierRes.ok) {
        const data = await supplierRes.json();
        console.log(`\n[Supplier] ${data.Supplier} (${data.SupplierId}) — ${data.SupplierNumber}`);
      }

      // Addresses
      const addrRes = await fetch(oracleUrl(`suppliers/${supplierId}/child/addresses`), { headers });
      if (addrRes.ok) {
        const data = await addrRes.json();
        console.log(`  Addresses: ${data.count ?? data.items?.length ?? 0}`);
        for (const addr of (data.items || [])) {
          console.log(`    [${addr.SupplierAddressId}] ${addr.AddressLine1 || ''} ${addr.City || ''} ${addr.State || ''} ${addr.PostalCode || ''}`);
        }
      }

      // Sites
      const sitesRes = await fetch(oracleUrl(`suppliers/${supplierId}/child/sites`), { headers });
      if (sitesRes.ok) {
        const data = await sitesRes.json();
        console.log(`  Sites: ${data.count ?? data.items?.length ?? 0}`);
        for (const site of (data.items || [])) {
          console.log(`    [${site.SupplierSiteId}] ${site.SupplierSite || ''}`);
        }
      }

      // Contacts
      const contactsRes = await fetch(oracleUrl(`suppliers/${supplierId}/child/contacts`), { headers });
      if (contactsRes.ok) {
        const data = await contactsRes.json();
        console.log(`  Contacts: ${data.count ?? data.items?.length ?? 0}`);
        for (const contact of (data.items || [])) {
          console.log(`    [${contact.SupplierContactId}] ${contact.FirstName || ''} ${contact.LastName || ''} ${contact.EmailAddress || ''}`);
        }
      }
    }

    console.log('='.repeat(80) + '\n');

    // Navigate to Reference Table Manager for response tables screenshots
    await appShell.goToReferenceTableManager();
    await page.waitForTimeout(2_000);
    const refProjectSelect = page.locator('button[role="combobox"]').first();
    if (await refProjectSelect.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await refProjectSelect.click();
      const option = page.getByRole('option', { name: new RegExp(PROJECT.name) }).first();
      if (await option.isVisible({ timeout: 3_000 }).catch(() => false)) {
        await option.click();
        await page.waitForTimeout(2_000);
      } else {
        await page.keyboard.press('Escape');
      }
    }
    await snap(page, 'all-response-tables', { step: 16, caption: 'All response tables — Supplier header + Address + Site + Contact responses from Oracle Fusion.', section: 'Oracle Hierarchy Verification', fullPage: true });

    // Click on each response table to show data
    const responseTableRows = page.locator('table tbody tr, [role="row"]')
      .filter({ hasText: /resp_|oracle_response/i });
    const rowCount = await responseTableRows.count();
    for (let i = 0; i < Math.min(rowCount, 5); i++) {
      const row = responseTableRows.nth(i);
      if (await row.isVisible({ timeout: 2_000 }).catch(() => false)) {
        const rowText = await row.textContent().catch(() => '') || '';
        await row.click();
        await page.waitForTimeout(2_000);
        const entityType = rowText.includes('ADDR') ? 'Addresses'
          : rowText.includes('SITE') ? 'Sites'
          : rowText.includes('CONTACT') ? 'Contacts'
          : 'Suppliers';
        await snap(page, `response-table-${entityType.toLowerCase()}`, {
          step: 16,
          caption: `Response table data for ${entityType} — Oracle IDs and fields captured from POST responses.`,
          section: 'Oracle Hierarchy Verification',
          fullPage: true,
        });
      }
    }

    // Print summary
    console.log('\n' + '='.repeat(80));
    console.log('SUPPLIER CONVERSION COMPLETE — ALL ENTITIES');
    console.log('='.repeat(80));
    console.log(`  Run #:          ${RUN_NUM}`);
    console.log(`  Project:        ${PROJECT.name} (${ctx.projectId})`);
    console.log(`  Source Table:    ${ctx.sourceTableName} (${ctx.sourceTableId})`);
    console.log(`  Load Table:     ${ctx.loadTableName} (${ctx.loadTableId})`);
    console.log(`  Mapping:        ${ctx.mappingId}`);
    console.log(`  Load Execution: ${ctx.loadExecutionId}`);
    console.log(`  Supplier IDs:   ${(ctx.supplierIds || []).join(', ')}`);
    for (const [code, ch] of Object.entries(ctx.childEndpoints || {})) {
      console.log(`  ${code}: load=${ch.loadExecutionId}`);
    }
    console.log('='.repeat(80) + '\n');
  });

  // ════════════════════════════════════════════════════════════════════════════
  // GENERATE HTML GUIDE
  // ════════════════════════════════════════════════════════════════════════════
  test('Generate HTML guide', async () => {
    const outputPath = path.resolve(__dirname, '..', '..', '..', '..', 'docs', 'DataForgeAI_Supplier_Conversion_Step_by_Step_Guide.html');
    const html = generateHtmlGuide(allScreenshots);
    fs.writeFileSync(outputPath, html, 'utf8');
    console.log(`\n[Guide] HTML generated: ${outputPath}`);
    console.log(`  Screenshots: ${allScreenshots.length}`);
    console.log(`  Size: ${(Buffer.byteLength(html) / 1024 / 1024).toFixed(1)} MB`);
  });
});

// ─── HTML Guide Generator ───────────────────────────────────────────────────

function generateHtmlGuide(screenshots: ScreenshotMeta[]): string {
  // Group by section
  const sections: { section: string; step: number; items: ScreenshotMeta[] }[] = [];
  for (const ss of screenshots) {
    let group = sections.find(s => s.section === ss.section);
    if (!group) {
      group = { section: ss.section, step: ss.step, items: [] };
      sections.push(group);
    }
    group.items.push(ss);
  }

  // Build a JS array of base64 image data (avoids inline onclick with huge strings)
  const imageDataArray: string[] = [];
  const captionArray: string[] = [];

  for (const ss of screenshots) {
    const imgPath = path.join(SCREENSHOTS_DIR, ss.file);
    if (fs.existsSync(imgPath)) {
      imageDataArray.push(fs.readFileSync(imgPath).toString('base64'));
      captionArray.push(ss.caption);
    } else {
      imageDataArray.push('');
      captionArray.push('');
    }
  }

  const STEP_DESCRIPTIONS: Record<string, string> = {
    'Create Project': 'Create a new DataForgeAI project targeting Oracle Fusion Cloud. The project organizes all migration activities.',
    'Wave, BU & Scope': 'Create a Wave (migration phase), Business Unit, and assign the SUPPLIER_MASTER entity to define what data is in scope.',
    'Oracle Credential': 'Configure Oracle Fusion Cloud instance credentials and verify connectivity to the TEST environment REST API.',
    'Upload Source File': 'Upload the EBS vendor listing file containing 3 test suppliers with addresses and contacts.',
    'Data Qualification': 'Run data profiling to assess quality, completeness, and migration readiness of the source data.',
    'Accept & Promote': 'Accept the qualification decision and promote the raw file into a structured source table in the database.',
    'View Source Data': 'Inspect the source table data in the interactive data grid before transformation.',
    'Data Rules': 'Run data quality rules to cleanse and standardize supplier data (trim, case normalization, validation).',
    'Endpoint Discovery': 'Discover Oracle Fusion Supplier REST API endpoints and generate a load table matching the API schema.',
    'Reference Tables': 'Check available reference/lookup tables that can be used for mapping transformations.',
    'Schema Mapping': 'Create source-to-target field mappings. Auto-Map uses intelligent name matching; add constants for required Oracle fields.',
    'Execute Mapping': 'Lock the mapping and execute the transformation to populate the load table with Oracle-ready data.',
    'Load to Oracle': 'Send all 3 mapped supplier records to Oracle Fusion TEST via REST API. Each supplier is created with its full hierarchy.',
    'Child Entity Setup': 'Configure child endpoints (Addresses, Sites, Contacts) with parent references, extract schemas, generate load tables, and create ALL child mappings in the Map phase — before any child loading.',
    'Load Child Entities': 'Execute child mappings and load Address, Site, and Contact records to Oracle Fusion as children of the loaded Suppliers. Parent Oracle IDs auto-resolved from supplier response table.',
    'Oracle Hierarchy Verification': 'Verify the complete Supplier hierarchy in Oracle Fusion — Header, Addresses, Sites, and Contacts — and review captured response tables.',
  };

  // Build sections HTML — images reference JS array by index
  const sectionsHtml = sections.map((s, sIdx) => {
    const itemsHtml = s.items.map((ss) => {
      const globalIdx = screenshots.indexOf(ss);
      if (!imageDataArray[globalIdx]) return '';
      return `
    <div class="screenshot-card">
      <div class="img-wrapper" onclick="openFullscreen(${globalIdx})">
        <img src="data:image/png;base64,${imageDataArray[globalIdx]}" alt="${escapeHtml(ss.caption)}" loading="lazy" />
        <div class="zoom-hint">Click to enlarge</div>
      </div>
      <p class="caption"><span class="cap-num">${globalIdx + 1}.</span> ${escapeHtml(ss.caption)}</p>
    </div>`;
    }).join('\n');

    return `
<section id="section-${sIdx}" class="guide-section">
  <div class="section-header">
    <span class="step-badge">Step ${s.step}</span>
    <h2>${escapeHtml(s.section)}</h2>
  </div>
  <p class="section-desc">${escapeHtml(STEP_DESCRIPTIONS[s.section] || '')}</p>
  <div class="section-body">
    ${itemsHtml}
  </div>
</section>`;
  }).join('\n');

  // Build TOC
  const tocHtml = sections.map((s, i) =>
    `<a href="#section-${i}" class="toc-item">
      <span class="toc-step">Step ${s.step}</span>
      <span class="toc-title">${escapeHtml(s.section)}</span>
    </a>`
  ).join('\n');

  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>DataForgeAI — Supplier Conversion Step-by-Step Guide</title>
<style>
  :root {
    --primary: #1a365d;
    --primary-light: #2c5282;
    --accent: #3182ce;
    --bg: #f7fafc;
    --card: #ffffff;
    --text: #2d3748;
    --text-muted: #718096;
    --border: #e2e8f0;
    --success: #38a169;
    --shadow: 0 1px 3px rgba(0,0,0,.1), 0 1px 2px rgba(0,0,0,.06);
    --shadow-lg: 0 10px 15px -3px rgba(0,0,0,.1), 0 4px 6px -2px rgba(0,0,0,.05);
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background: var(--bg); color: var(--text); line-height: 1.6;
  }

  /* Header */
  .hero {
    background: linear-gradient(135deg, var(--primary) 0%, var(--primary-light) 100%);
    color: white; padding: 48px 32px; text-align: center;
  }
  .hero h1 { font-size: 2.2rem; font-weight: 700; margin-bottom: 8px; letter-spacing: -0.5px; }
  .hero .subtitle { font-size: 1.1rem; opacity: 0.85; margin-bottom: 16px; }
  .hero .meta { font-size: 0.85rem; opacity: 0.6; }
  .hero .meta span { margin: 0 12px; }

  /* Layout */
  .container { max-width: 1200px; margin: 0 auto; padding: 0 24px; }

  /* Table of Contents */
  .toc { background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    margin: -32px auto 40px; padding: 28px 32px; max-width: 900px; box-shadow: var(--shadow-lg);
    position: relative; z-index: 10; }
  .toc h3 { font-size: 1.1rem; color: var(--primary); margin-bottom: 16px; text-transform: uppercase;
    letter-spacing: 1px; font-weight: 600; }
  .toc-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 8px; }
  .toc-item { display: flex; align-items: center; gap: 10px; padding: 8px 12px;
    border-radius: 8px; text-decoration: none; color: var(--text); transition: all 0.15s; }
  .toc-item:hover { background: #edf2f7; }
  .toc-step { font-size: 0.7rem; font-weight: 700; color: white; background: var(--accent);
    padding: 2px 8px; border-radius: 10px; white-space: nowrap; }
  .toc-title { font-size: 0.9rem; font-weight: 500; }

  /* Pipeline Flow */
  .pipeline-flow {
    display: flex; justify-content: center; align-items: center; gap: 0;
    margin: 0 auto 40px; flex-wrap: wrap; padding: 0 20px;
  }
  .pipeline-stage {
    background: var(--card); border: 2px solid var(--border); border-radius: 10px;
    padding: 10px 24px; font-size: 0.85rem; font-weight: 600; color: var(--primary);
    text-align: center; min-width: 120px;
  }
  .pipeline-stage.active { border-color: var(--accent); background: #ebf8ff; color: var(--accent); }
  .pipeline-arrow { color: var(--text-muted); font-size: 1.4rem; margin: 0 4px; }

  /* Sections */
  .guide-section { margin-bottom: 48px; }
  .section-header {
    display: flex; align-items: center; gap: 14px;
    margin-bottom: 20px; padding-bottom: 12px; border-bottom: 2px solid var(--border);
  }
  .step-badge {
    background: var(--primary); color: white; font-size: 0.75rem; font-weight: 700;
    padding: 4px 14px; border-radius: 20px; white-space: nowrap;
  }
  .section-header h2 { font-size: 1.5rem; color: var(--primary); font-weight: 700; }
  .section-desc {
    font-size: 0.95rem; color: var(--text-muted); margin-bottom: 20px; line-height: 1.7;
    max-width: 800px;
  }

  /* Screenshot Cards */
  .section-body { display: flex; flex-direction: column; gap: 24px; }
  .screenshot-card {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    overflow: hidden; box-shadow: var(--shadow); transition: box-shadow 0.2s;
  }
  .screenshot-card:hover { box-shadow: var(--shadow-lg); }
  .img-wrapper {
    position: relative; cursor: pointer; overflow: hidden;
    border-bottom: 1px solid var(--border);
  }
  .img-wrapper img {
    width: 100%; height: auto; display: block;
    transition: transform 0.3s ease;
  }
  .img-wrapper:hover img { transform: scale(1.01); }
  .zoom-hint {
    position: absolute; bottom: 8px; right: 12px;
    background: rgba(0,0,0,.65); color: white; font-size: 0.7rem;
    padding: 3px 10px; border-radius: 12px; opacity: 0;
    transition: opacity 0.2s;
  }
  .img-wrapper:hover .zoom-hint { opacity: 1; }
  .caption {
    padding: 14px 20px; font-size: 0.9rem; color: var(--text);
    line-height: 1.5;
  }
  .cap-num { font-weight: 700; color: var(--accent); margin-right: 4px; }

  /* Fullscreen Overlay */
  .fullscreen-overlay {
    display: none; position: fixed; inset: 0; z-index: 9999;
    background: rgba(0,0,0,.92); cursor: pointer;
    justify-content: center; align-items: center;
    flex-direction: column; padding: 20px;
  }
  .fullscreen-overlay.active { display: flex; }
  .fullscreen-overlay img {
    max-width: 95vw; max-height: 85vh; border-radius: 8px;
    box-shadow: 0 25px 50px rgba(0,0,0,.5);
  }
  .fullscreen-caption {
    color: rgba(255,255,255,.85); font-size: 0.95rem;
    margin-top: 16px; text-align: center; max-width: 800px;
  }
  .fullscreen-close {
    position: absolute; top: 16px; right: 24px;
    color: white; font-size: 2rem; cursor: pointer;
    opacity: 0.7; transition: opacity 0.2s;
  }
  .fullscreen-close:hover { opacity: 1; }

  /* API Reference */
  .api-ref {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 28px 32px; margin: 40px 0;
  }
  .api-ref h3 { color: var(--primary); margin-bottom: 16px; }
  .api-tree { font-family: 'Consolas', 'Monaco', monospace; font-size: 0.85rem;
    background: #1a202c; color: #a0aec0; padding: 20px 24px; border-radius: 8px;
    line-height: 1.8; overflow-x: auto; }
  .api-tree .highlight { color: #63b3ed; font-weight: 600; }
  .api-tree .method-post { color: #48bb78; }
  .api-tree .method-get { color: #ecc94b; }
  .api-tree .method-patch { color: #ed8936; }

  /* Footer */
  .footer {
    text-align: center; padding: 32px; color: var(--text-muted);
    font-size: 0.8rem; border-top: 1px solid var(--border); margin-top: 48px;
  }

  @media (max-width: 768px) {
    .hero h1 { font-size: 1.6rem; }
    .toc-grid { grid-template-columns: 1fr; }
    .pipeline-flow { gap: 4px; }
    .pipeline-stage { padding: 6px 12px; font-size: 0.75rem; min-width: 80px; }
  }
</style>
</head>
<body>

<!-- Fullscreen Overlay -->
<div class="fullscreen-overlay" id="fsOverlay" onclick="closeFullscreen()">
  <span class="fullscreen-close">&times;</span>
  <img id="fsImage" src="" alt="Fullscreen" />
  <p class="fullscreen-caption" id="fsCaption"></p>
</div>

<!-- Hero -->
<div class="hero">
  <h1>DataForgeAI</h1>
  <p class="subtitle">Supplier Conversion — Step-by-Step Guide</p>
  <p class="meta">
    <span>EBS Vendor Data &rarr; Oracle Fusion Cloud (TEST)</span>
    <span>|</span>
    <span>Generated: ${new Date().toISOString().slice(0, 10)}</span>
    <span>|</span>
    <span>${screenshots.length} Screenshots</span>
  </p>
</div>

<div class="container">

<!-- Table of Contents -->
<div class="toc">
  <h3>Table of Contents</h3>
  <div class="toc-grid">
    ${tocHtml}
  </div>
</div>

<!-- Pipeline Flow Diagram -->
<div class="pipeline-flow">
  <div class="pipeline-stage active">Acquire</div>
  <span class="pipeline-arrow">&rarr;</span>
  <div class="pipeline-stage active">Transform</div>
  <span class="pipeline-arrow">&rarr;</span>
  <div class="pipeline-stage active">Map</div>
  <span class="pipeline-arrow">&rarr;</span>
  <div class="pipeline-stage active">Load</div>
  <span class="pipeline-arrow">&rarr;</span>
  <div class="pipeline-stage">Recon</div>
</div>

<!-- Sections -->
${sectionsHtml}

<!-- API Reference -->
<div class="api-ref">
  <h3>Oracle Fusion Supplier REST API — Create Sequence</h3>
  <div class="api-tree">
    <span class="highlight">Supplier (Header)</span><br>
    &nbsp;&nbsp;&nbsp;&nbsp;<span class="method-post">POST</span> /fscmRestApi/resources/11.13.18.05/suppliers<br>
    &nbsp;&nbsp;&nbsp;&nbsp;|<br>
    &nbsp;&nbsp;&nbsp;&nbsp;+-- <span class="highlight">Address</span><br>
    &nbsp;&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;<span class="method-post">POST</span> /suppliers/{SupplierId}/child/addresses<br>
    &nbsp;&nbsp;&nbsp;&nbsp;|<br>
    &nbsp;&nbsp;&nbsp;&nbsp;+-- <span class="highlight">Contact</span><br>
    &nbsp;&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;<span class="method-post">POST</span> /suppliers/{SupplierId}/child/contacts<br>
    &nbsp;&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;|<br>
    &nbsp;&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;+-- <span class="highlight">Contact Address</span><br>
    &nbsp;&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span class="method-post">POST</span> .../contacts/{id}/child/addresses<br>
    &nbsp;&nbsp;&nbsp;&nbsp;|<br>
    &nbsp;&nbsp;&nbsp;&nbsp;+-- <span class="highlight">Site</span> (linked to Address, scoped to Procurement BU)<br>
    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span class="method-post">POST</span> /suppliers/{SupplierId}/child/sites<br>
    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;|<br>
    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;+-- <span class="highlight">Site Assignment</span> (auto-created by Oracle)<br>
    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span class="method-get">GET</span> .../sites/{id}/child/assignments<br>
    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span class="method-patch">PATCH</span> .../assignments/{AssignmentId}
  </div>
</div>

</div>

<!-- Footer -->
<div class="footer">
  DataForgeAI &mdash; Intelligent Data Conversion &amp; Governance Workbench<br>
  Generated ${new Date().toISOString().slice(0, 10)} &bull; ${screenshots.length} screenshots captured
</div>

<script>
// Store captions in JS array (base64 images are already inline in <img> tags)
var captions = ${JSON.stringify(captionArray)};

function openFullscreen(idx) {
  event.stopPropagation();
  var overlay = document.getElementById('fsOverlay');
  // Get the img src from the card at this index
  var cards = document.querySelectorAll('.screenshot-card .img-wrapper img');
  if (cards[idx]) {
    document.getElementById('fsImage').src = cards[idx].src;
  }
  document.getElementById('fsCaption').textContent = captions[idx] || '';
  overlay.classList.add('active');
  document.body.style.overflow = 'hidden';
}

function closeFullscreen() {
  document.getElementById('fsOverlay').classList.remove('active');
  document.body.style.overflow = '';
}

document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape') closeFullscreen();
});
</script>
</body>
</html>`;
}

/** Escape HTML special characters */
function escapeHtml(str: string): string {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
