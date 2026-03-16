/**
 * Supplier Load — Screenshot Capture for User Guide
 * ──────────────────────────────────────────────────────────────────────────────
 * Runs the full supplier load lifecycle and captures screenshots at every
 * click / navigation / UI state change for the Word document user guide.
 *
 * Run:
 *   pnpm playwright test --config=e2e/playwright.config.ts tests/supplier-load/supplier-load-screenshots.spec.ts --headed
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test, expect } from '../../fixtures/base.fixture';
import { ApiClient } from '../../helpers/api-client';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// ─── Screenshot Helper ───────────────────────────────────────────────────────
const SCREENSHOTS_DIR = path.resolve(__dirname, '..', '..', 'screenshots', 'supplier-load-guide');
let screenshotCounter = 0;

async function snap(page: import('@playwright/test').Page, name: string) {
  screenshotCounter++;
  const paddedNum = String(screenshotCounter).padStart(2, '0');
  const filename = `${paddedNum}-${name}.png`;
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, filename), fullPage: false });
  console.log(`  [Screenshot] ${filename}`);
}

// ─── Run Counter ─────────────────────────────────────────────────────────────
const COUNTER_FILE = path.resolve(__dirname, '..', '..', '.e2e-supplier-ui-counter');

function getRunCounter(): number {
  let counter = 1;
  try {
    const content = fs.readFileSync(COUNTER_FILE, 'utf8').trim();
    counter = parseInt(content, 10) || 1;
  } catch { /* file doesn't exist yet — start at 1 */ }
  return counter;
}

function bumpRunCounter(): number {
  const counter = getRunCounter() + 1;
  fs.writeFileSync(COUNTER_FILE, String(counter), 'utf8');
  return counter;
}

const RUN_NUM = getRunCounter();
const PAD2 = String(RUN_NUM).padStart(2, '0');

// ─── Test Data ───────────────────────────────────────────────────────────────

const PROJECT = {
  name: `SupplierLoad E2E #${PAD2}`,
  client: 'E2E',
  description: `E2E Supplier Load UI — EBS to Oracle Fusion TEST (Run #${RUN_NUM})`,
  targetSystem: 'Oracle Fusion Cloud',
};

const WAVE = { code: `WAVE-${PAD2}`, name: `Wave ${RUN_NUM}` };
const BU = { code: 'EP', name: 'EP' };
const ENTITY_CODE = 'SUPPLIER_MASTER';

const ORACLE_CREDENTIAL = {
  configName: `Oracle Fusion TEST (SL-UI #${PAD2})`,
  instanceUrl: 'https://air-ibyqjb-test.fa.ocs.oraclecloud.com',
  environment: 'TEST',
  authType: 'BASIC',
  username: 'siva.sakthibalan@aircontrolconcepts.com',
  password: '1234Hjkl',
};

const UPLOAD = {
  filePath: path.resolve(__dirname, '..', '..', '..', '..', 'tests', 'test_data', 'EBS_Vendor_Listing.xlsx'),
  fileName: 'EBS_Vendor_Listing.xlsx',
};

const ORACLE_REST = {
  version: '11.13.18.05',
  basePath: '/fscmRestApi/resources',
};

const DNU_PREFIX = '-DNU-01';

// ─── Shared State ───────────────────────────────────────────────────────────

interface TestContext {
  projectId: string;
  waveId: string;
  buId: string;
  fileId: string;
  sourceTableId: string;
  endpointId: string;
  loadTableId: string;
  loadTableName: string;
  mappingId: string;
  executionId: string;
  loadExecutionId: string;
  supplierId: number;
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

function basicAuth(user: string, pass: string): string {
  return `Basic ${Buffer.from(`${user}:${pass}`).toString('base64')}`;
}

function oracleUrl(resource: string, query?: string): string {
  const base = `${ORACLE_CREDENTIAL.instanceUrl}${ORACLE_REST.basePath}/${ORACLE_REST.version}/${resource}`;
  return query ? `${base}?${query}` : base;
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

async function goToPipelineWithProject(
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

async function clickPipelineStage(page: import('@playwright/test').Page, stageName: string) {
  const stageBtn = page.locator('button').filter({ hasText: new RegExp(`^${stageName}$`) }).first();
  if (await stageBtn.isVisible({ timeout: 3_000 }).catch(() => false)) {
    await stageBtn.click();
    await page.waitForTimeout(500);
  }
}

async function clickSubTab(page: import('@playwright/test').Page, tabName: string) {
  const tab = page.locator('button, [role="tab"]').filter({ hasText: new RegExp(tabName, 'i') });
  if (await tab.first().isVisible({ timeout: 5_000 }).catch(() => false)) {
    await tab.first().click();
    await page.waitForTimeout(500);
  }
}

// ─── Large viewport ──────────────────────────────────────────────────────────
test.use({
  viewport: { width: 1920, height: 1080 },
  launchOptions: { args: ['--start-maximized'] },
});

// ─── Test Suite ─────────────────────────────────────────────────────────────

test.describe('Supplier Load — Screenshot Capture for User Guide', () => {
  test.describe.configure({ mode: 'serial' });
  test.setTimeout(300_000);

  // ══════════════════════════════════════════════════════════════════════════
  // Step 1: Create Project
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 1: Create project', async ({ appShell, page }) => {
    bumpRunCounter();
    console.log(`\n[Screenshots] Run #${RUN_NUM} — Project: "${PROJECT.name}"`);

    await appShell.goToProjects();
    await expect(page.locator('h1, h2, h3').filter({ hasText: /projects/i }).first()).toBeVisible({ timeout: 10_000 });
    await snap(page, 'step01-projects-page');

    // Click "New Project"
    await page.getByRole('button', { name: /new/i }).click();
    await page.waitForTimeout(500);
    const dialog = page.locator('[role="dialog"]');
    await expect(dialog).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step01-new-project-dialog-empty');

    // Fill form
    await dialog.locator('#name').fill(PROJECT.name);
    await dialog.locator('#client').fill(PROJECT.client);
    await dialog.locator('#desc').fill(PROJECT.description);
    const targetCheckbox = dialog.locator('label').filter({ hasText: PROJECT.targetSystem }).first();
    await expect(targetCheckbox).toBeVisible({ timeout: 5_000 });
    await targetCheckbox.locator('input[type="checkbox"]').check();
    await snap(page, 'step01-new-project-dialog-filled');

    // Create
    const createBtn = dialog.getByRole('button', { name: /create project/i });
    await expect(createBtn).toBeEnabled({ timeout: 5_000 });
    await createBtn.click();
    await expect(dialog).not.toBeVisible({ timeout: 15_000 });
    await expect(page.getByText(PROJECT.name).first()).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step01-project-created');

    // Activate via API (no UI activate button exists)
    const api = await loginApi();
    const proj = await api.findProjectByName(PROJECT.name);
    expect(proj).toBeTruthy();
    ctx.projectId = proj!.id;
    if (proj!.status !== 'active') {
      await api.updateProject(proj!.id, { status: 'active' });
    }
    console.log(`[Step 1] Project: ${ctx.projectId}`);
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 2: Create Wave, BU, assign scope
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 2: Create Wave, BU, and assign scope', async ({ appShell, page }) => {
    await appShell.goToProjects();
    await page.waitForTimeout(1_000);
    await page.getByText(PROJECT.name).first().click();
    await expect(page.locator('h1').filter({ hasText: PROJECT.name })).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step02-project-detail');

    // ── Create Wave ──
    const wavesTab = page.locator('[role="tab"]').filter({ hasText: /waves/i });
    await wavesTab.click();
    await page.waitForTimeout(500);
    await snap(page, 'step02-waves-tab');

    await page.getByRole('button', { name: /add wave/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Wave' })).toBeVisible();
    await page.getByPlaceholder('WAVE-01').fill(WAVE.code);
    await page.getByPlaceholder('Wave 1').fill(WAVE.name);
    await page.locator('input[type="date"]').first().fill(dateStr(0));
    await page.locator('input[type="date"]').last().fill(dateStr(14));
    await snap(page, 'step02-create-wave-dialog-filled');

    await page.getByRole('button', { name: /^create$/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Wave' })).not.toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(WAVE.code).first()).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step02-wave-created');

    // ── Create BU ──
    const busTab = page.locator('[role="tab"]').filter({ hasText: /BU/ });
    await busTab.click();
    await page.waitForTimeout(500);
    await snap(page, 'step02-bus-tab');

    await page.getByRole('button', { name: /add bu/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Business Unit' })).toBeVisible();
    await page.getByPlaceholder('BU-US').fill(BU.code);
    await page.getByPlaceholder('US Operations').fill(BU.name);
    await snap(page, 'step02-create-bu-dialog-filled');

    await page.getByRole('button', { name: /^create$/i }).click();
    await expect(page.getByRole('heading', { name: 'Create Business Unit' })).not.toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(BU.name).first()).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step02-bu-created');

    // ── Open Wave → Scope → Assign BU ──
    await wavesTab.click();
    await page.waitForTimeout(500);
    await page.getByText(WAVE.name).first().click();
    await page.waitForTimeout(1_000);
    await snap(page, 'step02-wave-detail');

    const scopeTab = page.locator('[role="tab"]').filter({ hasText: /scope/i });
    await scopeTab.click();
    await page.waitForTimeout(500);
    await snap(page, 'step02-scope-tab');

    await page.getByRole('button', { name: /assign bu/i }).first().click();
    const buDialog = page.locator('[role="dialog"]');
    await expect(buDialog.getByRole('heading', { name: 'Assign Business Units' })).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step02-assign-bu-dialog');

    await buDialog.locator('button').filter({ hasText: new RegExp(`^\\s*${BU.name}`, 'i') }).first().click();
    await snap(page, 'step02-bu-selected');

    await buDialog.getByRole('button', { name: /^assign/i }).click();
    await expect(buDialog).not.toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(BU.name).first()).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step02-bu-assigned');

    // ── Assign Entity Type ──
    await page.getByRole('button', { name: /assign entity/i }).first().click();
    const entityDialog = page.locator('[role="dialog"]');
    await expect(entityDialog.getByRole('heading', { name: 'Assign Entity Types' })).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step02-assign-entity-dialog');

    await entityDialog.locator('button').filter({ hasText: ENTITY_CODE }).first().click();
    await snap(page, 'step02-entity-selected');

    await entityDialog.getByRole('button', { name: /^assign/i }).click();
    await expect(entityDialog).not.toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(ENTITY_CODE).first()).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step02-entity-assigned');

    console.log('[Step 2] Wave, BU, and scope assignment complete');
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 3: Add Oracle credential & test connection
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 3: Add Oracle credential & test connection', async ({ appShell, page }) => {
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

    const settingsTab = page.locator('[role="tab"]').filter({ hasText: /settings/i });
    await settingsTab.click();
    await page.waitForTimeout(500);
    await snap(page, 'step03-settings-tab');

    await page.getByRole('button', { name: /add credential/i }).click();
    await expect(page.getByRole('heading', { name: /add oracle fusion instance credential/i })).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step03-add-credential-dialog-empty');

    await page.locator('#cfg-name').fill(ORACLE_CREDENTIAL.configName);
    await page.locator('#cfg-url').fill(ORACLE_CREDENTIAL.instanceUrl);
    await page.locator('#cfg-env').fill(ORACLE_CREDENTIAL.environment);
    await page.locator('#cfg-user').fill(ORACLE_CREDENTIAL.username);
    await page.locator('#cfg-pass').fill(ORACLE_CREDENTIAL.password);
    await snap(page, 'step03-add-credential-dialog-filled');

    await page.getByRole('button', { name: /create instance/i }).click();
    await expect(page.getByRole('heading', { name: /add oracle fusion instance credential/i })).not.toBeVisible({ timeout: 15_000 });
    await expect(page.getByText(ORACLE_CREDENTIAL.configName).first()).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step03-credential-created');

    // Test connection
    await page.getByRole('button', { name: /^test$/i }).first().click();
    await page.waitForTimeout(5_000);
    await snap(page, 'step03-connection-testing');

    const fetchEndpointsBtn = page.getByRole('button', { name: /fetch endpoints/i });
    await expect(fetchEndpointsBtn).toBeVisible({ timeout: 5_000 });
    await expect(fetchEndpointsBtn).toBeEnabled({ timeout: 15_000 });
    await snap(page, 'step03-connection-tested-success');

    console.log('[Step 3] Oracle credential added and connection tested');
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 4: Upload EBS_Vendor_Listing.xlsx
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 4: Upload EBS_Vendor_Listing.xlsx', async ({ appShell, page }) => {
    test.setTimeout(180_000);
    expect(fs.existsSync(UPLOAD.filePath), `File must exist: ${UPLOAD.filePath}`).toBe(true);

    await goToPipelineWithProject(appShell, page);
    await clickPipelineStage(page, 'Acquire');
    await clickSubTab(page, 'File Management');
    await expect(page.locator('h2').filter({ hasText: /file management/i })).toBeVisible({ timeout: 10_000 });
    await snap(page, 'step04-pipeline-acquire-file-management');

    // Upload dialog
    await page.getByRole('button', { name: /upload files/i }).first().click();
    const dialog = page.locator('[role="dialog"]');
    await expect(dialog).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step04-upload-dialog-empty');

    await dialog.locator('input[type="file"]').setInputFiles(UPLOAD.filePath);
    await expect(dialog.getByText(UPLOAD.fileName)).toBeVisible({ timeout: 3_000 });
    await snap(page, 'step04-file-selected');

    // Select Wave
    const waveSelect = dialog.locator('button[role="combobox"]').nth(0);
    await waveSelect.click();
    await page.getByRole('option', { name: WAVE.name }).click();
    await page.waitForTimeout(1_500);
    await snap(page, 'step04-wave-selected');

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
    await snap(page, 'step04-upload-form-complete');

    // Click Upload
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
    await goToPipelineWithProject(appShell, page);
    await clickPipelineStage(page, 'Acquire');
    await clickSubTab(page, 'File Management');
    await expect(page.getByText(UPLOAD.fileName).first()).toBeVisible({ timeout: 10_000 });
    await snap(page, 'step04-file-uploaded-visible');

    // Get file ID from API (read-only)
    const api = await loginApi();
    const files = await api.searchFiles({ project_id: ctx.projectId, search: UPLOAD.fileName });
    const match = files.find((f) => f.original_filename === UPLOAD.fileName);
    expect(match, 'Uploaded file should be found').toBeTruthy();
    ctx.fileId = match!.file_id;
    console.log(`[Step 4] File uploaded: ${ctx.fileId}`);
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 5: Qualify the file
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 5: Qualify the file', async ({ appShell, page }) => {
    test.setTimeout(180_000);
    const api = await loginApi();

    await goToPipelineWithProject(appShell, page);
    await clickPipelineStage(page, 'Acquire');
    await clickSubTab(page, 'Data Profiling');
    await page.waitForTimeout(2_000);
    await expect(page.getByText(UPLOAD.fileName).first()).toBeVisible({ timeout: 10_000 });
    await snap(page, 'step05-data-profiling-tab');

    // Click Qualify All
    const qualifyBtn = page.getByRole('button', { name: /qualify all/i });
    await expect(qualifyBtn).toBeEnabled({ timeout: 5_000 });
    await snap(page, 'step05-before-qualify');
    await qualifyBtn.click();
    await page.waitForTimeout(3_000);
    await snap(page, 'step05-qualification-in-progress');

    // Poll for completion
    let qualScore: Awaited<ReturnType<typeof api.getQualificationScore>> = null;
    for (let attempt = 0; attempt < 40; attempt++) {
      await page.waitForTimeout(3_000);
      qualScore = await api.getQualificationScore(ctx.fileId!);
      if (qualScore && qualScore.readiness_score !== null) break;
    }
    expect(qualScore).toBeTruthy();

    // Reload to show results
    await goToPipelineWithProject(appShell, page);
    await clickPipelineStage(page, 'Acquire');
    await clickSubTab(page, 'Data Profiling');
    await page.waitForTimeout(3_000);
    await snap(page, 'step05-qualification-complete');

    console.log(`[Step 5] Qualification: readiness=${qualScore!.readiness_score}%, decision=${qualScore!.decision}`);
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 6: Promote to Source Table
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 6: Promote to Source Table', async ({ appShell, page }) => {
    test.setTimeout(180_000);
    const api = await loginApi();

    await goToPipelineWithProject(appShell, page);
    await clickPipelineStage(page, 'Acquire');
    await clickSubTab(page, 'Data Profiling');
    await page.waitForTimeout(3_000);

    const fileRow = page.locator('table tbody tr').filter({ hasText: UPLOAD.fileName }).first();
    await expect(fileRow).toBeVisible({ timeout: 15_000 });

    // Check if file is BLOCKED
    const qualScore = await api.getQualificationScore(ctx.fileId!);
    if (qualScore && qualScore.decision === 'BLOCKED') {
      console.log('[Step 6] File is BLOCKED — accepting for next phase');

      await fileRow.click();
      await page.waitForTimeout(2_000);
      await snap(page, 'step06-qualification-report-expanded');

      const acceptBtn = page.getByRole('button', { name: /accept for next phase|accept.*next/i }).first();
      await expect(acceptBtn).toBeVisible({ timeout: 10_000 });
      await acceptBtn.click();
      await page.waitForTimeout(500);

      const acceptDialog = page.locator('[role="dialog"]');
      await expect(acceptDialog).toBeVisible({ timeout: 5_000 });
      const reasonTextarea = acceptDialog.locator('textarea');
      await expect(reasonTextarea).toBeVisible({ timeout: 3_000 });
      await reasonTextarea.fill('E2E test — accepting for promotion');
      await snap(page, 'step06-accept-dialog-filled');

      const confirmBtn = acceptDialog.getByRole('button', { name: /confirm/i });
      await expect(confirmBtn).toBeEnabled({ timeout: 5_000 });
      await confirmBtn.click();
      await expect(acceptDialog).not.toBeVisible({ timeout: 10_000 });
      await snap(page, 'step06-decision-overridden');

      // Reload
      await goToPipelineWithProject(appShell, page);
      await clickPipelineStage(page, 'Acquire');
      await clickSubTab(page, 'Data Profiling');
      await page.waitForTimeout(3_000);
    }

    // Click Promote
    const updatedFileRow = page.locator('table tbody tr').filter({ hasText: UPLOAD.fileName }).first();
    await expect(updatedFileRow).toBeVisible({ timeout: 15_000 });
    const promoteBtn = updatedFileRow.getByRole('button', { name: /^promote$/i });
    await expect(promoteBtn).toBeVisible({ timeout: 10_000 });
    await expect(promoteBtn).toBeEnabled({ timeout: 5_000 });
    await snap(page, 'step06-promote-button-visible');

    await promoteBtn.click();
    const promoDialog = page.locator('[role="dialog"]');
    await expect(promoDialog.getByText('Promote to Source Table')).toBeVisible({ timeout: 5_000 });
    await snap(page, 'step06-promote-dialog');

    await promoDialog.getByRole('button', { name: /^promote$/i }).click();
    await expect(promoDialog).not.toBeVisible({ timeout: 10_000 });
    await snap(page, 'step06-promotion-initiated');

    // Poll promotion status
    let promoStatus: Awaited<ReturnType<typeof api.getPromotionStatus>> = null;
    for (let attempt = 0; attempt < 40; attempt++) {
      await page.waitForTimeout(3_000);
      promoStatus = await api.getPromotionStatus(ctx.fileId!);
      if (promoStatus && (promoStatus.promotion_status === 'completed' || promoStatus.promotion_status === 'failed')) break;
    }
    expect(promoStatus).toBeTruthy();
    expect(promoStatus!.promotion_status).toBe('completed');
    ctx.sourceTableId = promoStatus!.source_table_id!;

    // Show completed state
    await goToPipelineWithProject(appShell, page);
    await clickPipelineStage(page, 'Acquire');
    await clickSubTab(page, 'Data Profiling');
    await page.waitForTimeout(2_000);
    await snap(page, 'step06-promotion-complete');

    console.log(`[Step 6] Source table: ${promoStatus!.source_table_name} (${promoStatus!.row_count} rows)`);
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 7: View Source Table data
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 7: View Source Table data', async ({ appShell, page }) => {
    test.setTimeout(60_000);

    await goToPipelineWithProject(appShell, page);
    await clickPipelineStage(page, 'Acquire');
    await clickSubTab(page, 'Source Tables');
    await page.waitForTimeout(2_000);
    await snap(page, 'step07-source-tables-tab');

    const sourceTableRow = page.locator('table tbody tr, [role="row"]')
      .filter({ hasText: /src_.*supplier|ebs_vendor/i })
      .first();
    await expect(sourceTableRow).toBeVisible({ timeout: 10_000 });

    const viewBtn = sourceTableRow.locator('button[title="View Data"], button').filter({ has: page.locator('svg') }).first();
    if (await viewBtn.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await viewBtn.click();
      await page.waitForTimeout(3_000);
      const dataGrid = page.locator('[role="grid"], table').first();
      await expect(dataGrid).toBeVisible({ timeout: 10_000 });
      await snap(page, 'step07-source-table-data-view');
      console.log('[Step 7] Source table data viewed');
    }
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 8: Run rules
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 8: Run rule execution', async ({ appShell, page }) => {
    test.setTimeout(180_000);

    await goToPipelineWithProject(appShell, page);
    await clickPipelineStage(page, 'Transform');
    await page.waitForTimeout(1_000);
    await clickSubTab(page, 'Rules');
    await page.waitForTimeout(2_000);
    await snap(page, 'step08-transform-rules-tab');

    const runRulesBtn = page.getByRole('button', { name: /run rules|execute rules|run all/i }).first();
    if (await runRulesBtn.isVisible({ timeout: 5_000 }).catch(() => false)) {
      await runRulesBtn.click();
      await page.waitForTimeout(3_000);
      await snap(page, 'step08-rules-executing');
      console.log('[Step 8] Rule execution triggered');
    } else {
      console.log('[Step 8] No "Run Rules" button — no rules configured for SUPPLIER_MASTER');
    }
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 9: Generate Load Table via Endpoint Discovery
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 9: Generate Load Table via Endpoint Discovery', async ({ appShell, page }) => {
    test.setTimeout(240_000);
    const api = await loginApi();

    await appShell.goToEndpointDiscovery();
    await page.waitForTimeout(2_000);
    await snap(page, 'step09-endpoint-discovery-page');

    // Search for Supplier
    const searchInput = page.getByPlaceholder('Search endpoints...');
    await expect(searchInput).toBeVisible({ timeout: 5_000 });
    await searchInput.fill('Supplier');
    await page.waitForTimeout(2_000);
    await snap(page, 'step09-endpoint-search-supplier');

    // Find and click Supplier CREATE endpoint
    const supplierEndpoint = page.locator('button, a, [role="treeitem"], tr, [role="row"]')
      .filter({ hasText: /supplier.*create|FIN_SUPPLIER_REST_CREATE/i })
      .first();

    if (await supplierEndpoint.isVisible({ timeout: 10_000 }).catch(() => false)) {
      await supplierEndpoint.click();
    } else {
      const finDomain = page.locator('button').filter({ hasText: /Financials|FIN/i }).first();
      if (await finDomain.isVisible({ timeout: 3_000 }).catch(() => false)) {
        await finDomain.click();
        await page.waitForTimeout(1_000);
      }
      const supplierEpRetry = page.locator('button, a, [role="treeitem"], tr, [role="row"]')
        .filter({ hasText: /supplier.*create|FIN_SUPPLIER_REST_CREATE|supplier/i })
        .first();
      await expect(supplierEpRetry).toBeVisible({ timeout: 10_000 });
      await supplierEpRetry.click();
    }
    await page.waitForTimeout(2_000);
    await snap(page, 'step09-supplier-endpoint-selected');

    // Schema tab
    const schemaTab = page.locator('[role="tab"], button').filter({ hasText: /Schema/i }).first();
    if (await schemaTab.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await schemaTab.click();
      await page.waitForTimeout(1_000);
    }

    const extractBtn = page.getByRole('button', { name: /extract schema|re-extract/i }).first();
    if (await extractBtn.isVisible({ timeout: 5_000 }).catch(() => false)) {
      await snap(page, 'step09-before-extract-schema');
      await extractBtn.click();
      console.log('[Step 9] Schema extraction initiated');

      const endpoints = await api.listEndpoints({ project_id: ctx.projectId });
      const ep = endpoints.find((e) => e.endpoint_code === 'FIN_SUPPLIER_REST_CREATE')
        ?? endpoints.find((e) => e.endpoint_code.includes('SUPPLIER') && e.endpoint_code.includes('CREATE'));
      expect(ep).toBeTruthy();
      ctx.endpointId = ep!.id;

      for (let attempt = 0; attempt < 30; attempt++) {
        await page.waitForTimeout(3_000);
        const schema = await api.getSchemaByEndpointCode(ep!.endpoint_code);
        if (schema && schema.fields_count && schema.fields_count > 0) {
          console.log(`[Step 9] Schema ready: ${schema.fields_count} fields`);
          break;
        }
      }
      await snap(page, 'step09-schema-extracted');
    }

    // Load Table tab
    const loadTableTab = page.locator('[role="tab"], button').filter({ hasText: /Load Table/i }).first();
    await expect(loadTableTab).toBeVisible({ timeout: 5_000 });
    await loadTableTab.click();
    await page.waitForTimeout(1_000);
    await snap(page, 'step09-load-table-tab');

    const generateBtn = page.getByRole('button', { name: /generate load table/i }).first();
    if (await generateBtn.isVisible({ timeout: 5_000 }).catch(() => false)) {
      await snap(page, 'step09-before-generate-load-table');
      await generateBtn.click();
      console.log('[Step 9] Load table generation initiated');

      const successToast = page.getByText(/load table.*generated|generated.*load table|created|already exists/i).first();
      await expect(successToast).toBeVisible({ timeout: 60_000 }).catch(() => {});
      await page.waitForTimeout(3_000);
      await snap(page, 'step09-load-table-generated');
    }

    // Get IDs from API (read-only)
    const endpoints2 = await api.listEndpoints({ project_id: ctx.projectId });
    const supplierEp = endpoints2.find((e) => e.endpoint_code === 'FIN_SUPPLIER_REST_CREATE')
      ?? endpoints2.find((e) => e.endpoint_code.includes('SUPPLIER') && e.endpoint_code.includes('CREATE'));
    if (supplierEp) {
      ctx.endpointId = supplierEp.id;
    }

    // Try with endpoint_id first, then without (load table may be global)
    let loadTables = ctx.endpointId
      ? await api.listLoadTables({ project_id: ctx.projectId, endpoint_id: ctx.endpointId })
      : [];
    for (let attempt = 0; attempt < 40; attempt++) {
      if (loadTables.length > 0) {
        const lt = loadTables[0];
        const status = lt.generation_status || lt.status;
        if (status === 'completed' || lt.table_name) break;
      }
      await page.waitForTimeout(3_000);
      loadTables = ctx.endpointId
        ? await api.listLoadTables({ project_id: ctx.projectId, endpoint_id: ctx.endpointId })
        : [];
    }

    // Fallback: try listing all load tables without endpoint filter
    if (loadTables.length === 0) {
      loadTables = await api.listLoadTables({ project_id: ctx.projectId });
    }
    // Final fallback: search by table name pattern
    if (loadTables.length === 0) {
      const allLt = await api.listLoadTables({});
      loadTables = allLt.filter((lt) => lt.table_name?.includes('fin_supplier_rest_create'));
    }

    expect(loadTables.length).toBeGreaterThan(0);
    const lt = loadTables[0];
    ctx.loadTableId = lt.id;
    ctx.loadTableName = lt.table_name;
    console.log(`[Step 9] Load table: ${ctx.loadTableName} (${ctx.loadTableId})`);
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 10: Check reference tables
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 10: Check reference tables', async ({ appShell, page }) => {
    test.setTimeout(60_000);

    await appShell.goToReferenceTableManager();
    await page.waitForTimeout(2_000);

    const projectSelect = page.locator('button[role="combobox"]').first();
    if (await projectSelect.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await projectSelect.click();
      const option = page.getByRole('option', { name: new RegExp(PROJECT.name) }).first();
      if (await option.isVisible({ timeout: 3_000 }).catch(() => false)) {
        await option.click();
        await page.waitForTimeout(2_000);
      } else {
        await page.keyboard.press('Escape');
      }
    }
    await snap(page, 'step10-reference-table-manager');

    const api = await loginApi();
    const refTables = await api.listReferenceTables({ project_id: ctx.projectId });
    const tables = Array.isArray(refTables) ? refTables : [];
    console.log(`[Step 10] Reference tables: ${tables.length}`);
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 11: Create mapping & auto-map
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 11: Create mapping & auto-map via UI', async ({ appShell, page }) => {
    test.setTimeout(180_000);
    const api = await loginApi();

    await goToPipelineWithProject(appShell, page);
    await clickPipelineStage(page, 'Map');
    await page.waitForTimeout(2_000);
    await snap(page, 'step11-pipeline-map-stage');

    // Create New Mapping
    const mappingSelectorBtn = page.locator('button').filter({ hasText: /select mapping|no mapping|choose/i }).first();
    if (await mappingSelectorBtn.isVisible({ timeout: 5_000 }).catch(() => false)) {
      await mappingSelectorBtn.click();
      await page.waitForTimeout(500);
      await snap(page, 'step11-mapping-selector-dropdown');

      const createItem = page.locator('[role="menuitem"], [role="option"], button')
        .filter({ hasText: /create new mapping/i })
        .first();
      await expect(createItem).toBeVisible({ timeout: 5_000 });
      await createItem.click();
      await page.waitForTimeout(500);

      const dialog = page.locator('[role="dialog"]');
      await expect(dialog).toBeVisible({ timeout: 5_000 });
      await snap(page, 'step11-create-mapping-dialog-empty');

      // Fill mapping name
      const nameInput = dialog.locator('input').first();
      await nameInput.fill(`EBS Vendor → Supplier (UI Run #${RUN_NUM})`);

      // Source Table select
      const sourceBtn = dialog.locator('button[role="combobox"]').filter({ hasText: /select source table|source/i }).first();
      await expect(sourceBtn).toBeVisible({ timeout: 5_000 });
      await sourceBtn.click();
      await page.waitForTimeout(500);
      await snap(page, 'step11-source-table-dropdown');

      const sourceOption = page.getByRole('option').filter({ hasText: /supplier|vendor|src_/i }).first();
      await expect(sourceOption).toBeVisible({ timeout: 5_000 });
      await sourceOption.click();
      await page.waitForTimeout(500);
      await snap(page, 'step11-source-table-selected');

      // Load Table select
      const loadBtn = dialog.locator('button[role="combobox"]').filter({ hasText: /select load table|load/i }).first();
      await expect(loadBtn).toBeVisible({ timeout: 5_000 });
      await loadBtn.click();
      await page.waitForTimeout(500);
      await snap(page, 'step11-load-table-dropdown');

      const loadOption = page.getByRole('option').filter({ hasText: /fin.supplier.rest.create/i }).first();
      await expect(loadOption).toBeVisible({ timeout: 5_000 });
      await loadOption.click();
      await page.waitForTimeout(500);
      await snap(page, 'step11-create-mapping-dialog-filled');

      // Create Mapping
      const createMappingBtn = dialog.getByRole('button', { name: /create mapping/i });
      await expect(createMappingBtn).toBeEnabled({ timeout: 5_000 });
      await createMappingBtn.click();
      await expect(dialog).not.toBeVisible({ timeout: 10_000 });
    } else {
      throw new Error('[Step 11] MappingSelector not found');
    }

    await page.waitForTimeout(3_000);
    const fieldGrid = page.locator('button').filter({ hasText: /Unmapped|Mapped/i }).first();
    await expect(fieldGrid).toBeVisible({ timeout: 15_000 });
    await snap(page, 'step11-field-mapping-grid');

    // Auto Map
    const autoMapBtn = page.getByRole('button', { name: /auto map/i }).first();
    await expect(autoMapBtn).toBeVisible({ timeout: 10_000 });
    await snap(page, 'step11-before-auto-map');

    await autoMapBtn.click();
    const autoMapToast = page.getByText(/auto-mapped|auto map.*\d/i).first();
    await expect(autoMapToast).toBeVisible({ timeout: 30_000 }).catch(() => {});
    await page.waitForTimeout(3_000);
    await snap(page, 'step11-auto-map-complete');

    // Get mapping ID (read-only)
    const mappings = await api.listMappings({ project_id: ctx.projectId });
    const ourMapping = mappings.find((m) => m.mapping_name.includes(`Run #${RUN_NUM}`) || m.mapping_name.includes(`UI Run #${RUN_NUM}`));
    expect(ourMapping).toBeTruthy();
    ctx.mappingId = ourMapping!.id;

    // Poll auto-map
    let fields = await api.getFieldMappings(ctx.mappingId!);
    let mapped = fields.filter((f) => f.mapping_type !== 'unmapped' && f.source_field_name);
    for (let attempt = 0; attempt < 15 && mapped.length < 3; attempt++) {
      await page.waitForTimeout(2_000);
      fields = await api.getFieldMappings(ctx.mappingId!);
      mapped = fields.filter((f) => f.mapping_type !== 'unmapped' && f.source_field_name);
    }
    console.log(`[Step 11] Auto-map: ${mapped.length}/${fields.length} fields mapped`);

    // Add constant mappings (no UI for bulk constant editing)
    const constantMappings: Record<string, string> = {
      'businessrelationship': 'Spend Authorized',
      'taxorganizationtype': 'Corporation',
    };
    const updatedFields = fields.map((f) => {
      const constVal = constantMappings[f.target_field_name.toLowerCase()];
      if (constVal && !f.source_field_name) {
        return { target_field_name: f.target_field_name, target_field_type: 'VARCHAR', is_required: f.is_required, mapping_type: 'constant' as const, source_field_name: null, constant_value: constVal };
      }
      return { target_field_name: f.target_field_name, target_field_type: 'VARCHAR', is_required: f.is_required, mapping_type: f.mapping_type, source_field_name: f.source_field_name };
    });
    await api.saveFieldMappings(ctx.mappingId!, updatedFields);
    const totalMapped = updatedFields.filter((f) => f.mapping_type !== 'unmapped').length;
    console.log(`[Step 11] Mapped fields: ${totalMapped}/${fields.length} (incl constants)`);
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 12: Lock mapping & execute
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 12: Lock mapping & execute via UI', async ({ appShell, page }) => {
    test.setTimeout(240_000);
    const api = await loginApi();

    await goToPipelineWithProject(appShell, page);
    await clickPipelineStage(page, 'Map');
    await page.waitForTimeout(2_000);

    // Select mapping
    const mappingSelectorBtn = page.getByRole('button', { name: /^select mapping/i }).first();
    await expect(mappingSelectorBtn).toBeVisible({ timeout: 10_000 });
    await mappingSelectorBtn.click();
    await page.waitForTimeout(1_000);

    const anyMenuItem = page.locator('[role="menuitem"]').first();
    await expect(anyMenuItem).toBeVisible({ timeout: 10_000 });
    await snap(page, 'step12-mapping-selector-dropdown');

    const mappingOption = page.locator('[role="menuitem"]')
      .filter({ hasText: new RegExp(`Run #${RUN_NUM}`, 'i') })
      .first();
    await expect(mappingOption).toBeVisible({ timeout: 5_000 });
    await mappingOption.click();
    await page.waitForTimeout(2_000);
    await snap(page, 'step12-mapping-selected');

    // Lock mapping
    const fullscreenBtn = page.getByRole('button', { name: 'Fullscreen' });
    await expect(fullscreenBtn).toBeVisible({ timeout: 5_000 });
    const lockUnlockBtn = fullscreenBtn.locator('xpath=../button[not(@disabled)]').first();
    if (await lockUnlockBtn.isVisible({ timeout: 5_000 }).catch(() => false)) {
      await lockUnlockBtn.click();
      await page.waitForTimeout(1_000);
      await expect(page.getByText(/mapping locked|mapping unlocked/i).first()).toBeVisible({ timeout: 5_000 }).catch(() => {});
      await snap(page, 'step12-mapping-locked');
    }

    // Execute mapping
    const executeBtn = page.getByRole('button', { name: /^Execute$/i }).first();
    await expect(executeBtn).toBeEnabled({ timeout: 10_000 });
    await snap(page, 'step12-before-execute');

    await executeBtn.click();
    await page.waitForTimeout(2_000);
    await snap(page, 'step12-execute-clicked');

    await expect(page.getByText(/execution started/i).first()).toBeVisible({ timeout: 15_000 }).catch(() => {});

    // Get execution ID (read-only)
    await page.waitForTimeout(3_000);
    const execs = await api.listMappingExecutions({ mapping_id: ctx.mappingId });
    expect(execs.items.length).toBeGreaterThan(0);
    ctx.executionId = execs.items[0].id;

    const TERMINAL = new Set(['completed', 'completed_with_errors', 'failed', 'cancelled']);
    const final = await poll(
      () => api.getMappingExecutionProgress(ctx.executionId!),
      (p) => TERMINAL.has(p.status),
      { interval: 3_000, timeout: 180_000, label: 'Mapping execution' },
    );

    await snap(page, 'step12-execution-complete');
    console.log(`[Step 12] Execution: ${final.status}, transformed=${final.records_transformed}`);
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 13: Load supplier record #1 to Oracle
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 13: Load supplier record #1 to Oracle Fusion TEST', async ({ appShell, page }) => {
    test.setTimeout(300_000);
    const api = await loginApi();

    await goToPipelineWithProject(appShell, page);
    await clickPipelineStage(page, 'Load');
    await page.waitForTimeout(1_000);
    await expect(page.getByText(/load orchestration/i).first()).toBeVisible({ timeout: 10_000 });
    await snap(page, 'step13-load-orchestration-page');

    // Ensure "Single Entity" tab
    const singleEntityTab = page.locator('[role="tab"]').filter({ hasText: /single entity/i });
    if (await singleEntityTab.isVisible({ timeout: 2_000 }).catch(() => false)) {
      await singleEntityTab.click();
      await page.waitForTimeout(500);
    }

    // Select Project
    const projectSelect = page.locator('.grid button[role="combobox"], select').first();
    if (await projectSelect.isVisible({ timeout: 3_000 }).catch(() => false)) {
      await projectSelect.click();
      await page.getByRole('option', { name: new RegExp(PROJECT.name) }).first().click();
      await page.waitForTimeout(2_000);
    }
    await snap(page, 'step13-project-selected');

    // Select Oracle Endpoint
    const endpointSelect = page.locator('.grid button[role="combobox"], select').nth(1);
    await endpointSelect.click();
    await page.waitForTimeout(500);
    await snap(page, 'step13-endpoint-dropdown');

    const endpointOption = page.getByRole('option').filter({ hasText: /supplier.*create|create.*supplier|fin.supplier.rest.create/i }).first();
    await expect(endpointOption).toBeVisible({ timeout: 5_000 });
    await endpointOption.click();
    await page.waitForTimeout(1_000);
    await snap(page, 'step13-endpoint-selected');

    // Select Load Table
    const loadTableSelect = page.locator('.grid button[role="combobox"], select').nth(2);
    await loadTableSelect.click();
    await page.waitForTimeout(500);
    await snap(page, 'step13-load-table-dropdown');

    const loadTableOption = page.getByRole('option').filter({ hasText: /fin.supplier.rest.create/i }).first();
    await expect(loadTableOption).toBeVisible({ timeout: 5_000 });
    await loadTableOption.click();
    await page.waitForTimeout(500);
    await snap(page, 'step13-load-table-selected');

    // Record Selector
    const recordSelector = page.getByText(/records to load/i).first();
    const recordSelectorVisible = await recordSelector.isVisible({ timeout: 10_000 }).catch(() => false);

    if (recordSelectorVisible) {
      const limitInput = page.locator('input[type="number"][placeholder*="rows"]').first();
      await expect(limitInput).toBeVisible({ timeout: 5_000 });
      await limitInput.fill('1');
      await page.waitForTimeout(500);
      await snap(page, 'step13-record-limit-set');

      const executeBtn = page.getByRole('button', { name: /execute.*first.*1|execute.*selected|execute.*all/i }).first();
      await expect(executeBtn).toBeEnabled({ timeout: 5_000 });
      await snap(page, 'step13-before-execute-load');

      await executeBtn.click();
      await page.waitForTimeout(3_000);
      await snap(page, 'step13-load-execution-triggered');

      const executions = await api.listLoadExecutions({ project_id: ctx.projectId!, limit: 1 });
      expect(executions.items.length).toBeGreaterThan(0);
      ctx.loadExecutionId = executions.items[0].id;

      // Poll for completion
      const TERMINAL = new Set(['completed', 'completed_with_errors', 'failed', 'cancelled']);
      const final = await poll(
        () => api.getLoadExecutionProgress(ctx.loadExecutionId!),
        (p) => TERMINAL.has(p.status),
        { interval: 3_000, timeout: 240_000, label: 'Oracle load #1' },
      );

      console.log(`[Step 13] Load #1: status=${final.status}, succeeded=${final.records_succeeded}, failed=${final.records_failed}`);

      // Handle duplicate supplier scenario
      if (final.status === 'failed' && final.records_failed > 0 && final.records_succeeded === 0) {
        const failedDetails = await api.getLoadExecutionDetails(ctx.loadExecutionId!, { load_status: 'failed', limit: 1 });
        const errorMsg = failedDetails.items[0]?.error_message || '';
        if (errorMsg.includes('already') || errorMsg.includes('POZ-2130594') || errorMsg.includes('duplicate')) {
          const authHeader = basicAuth(ORACLE_CREDENTIAL.username, ORACLE_CREDENTIAL.password);
          const headers = { 'Authorization': authHeader, 'Content-Type': 'application/json', 'REST-Framework-Version': '4' };
          const searchUrl = oracleUrl('suppliers', 'limit=1&orderBy=CreationDate:desc');
          const searchRes = await fetch(searchUrl, { headers });
          if (searchRes.ok) {
            const data = await searchRes.json();
            if (data.items?.length > 0) {
              ctx.supplierId = data.items[0].SupplierId;
              console.log(`[Step 13] Found existing supplier: ${data.items[0].Supplier} (SupplierId=${ctx.supplierId})`);
            }
          }
        }
      } else {
        const details = await api.getLoadExecutionDetails(ctx.loadExecutionId!, { load_status: 'success', limit: 1 });
        if (details.items.length > 0 && details.items[0].oracle_ids_captured) {
          ctx.supplierId = Number(details.items[0].oracle_ids_captured['SupplierId'] || 0);
        }
      }

      // Reload to show execution history
      await page.waitForTimeout(3_000);
      await page.reload();
      await page.waitForTimeout(3_000);
      await snap(page, 'step13-load-execution-complete');
    } else {
      throw new Error('[Step 13] LoadRecordSelector not visible');
    }
  });

  // ══════════════════════════════════════════════════════════════════════════
  // Step 14: Print Oracle Supplier hierarchy
  // ══════════════════════════════════════════════════════════════════════════
  test('Step 14: Print full Supplier hierarchy from Oracle Fusion', async () => {
    test.setTimeout(120_000);

    const authHeader = basicAuth(ORACLE_CREDENTIAL.username, ORACLE_CREDENTIAL.password);
    const headers = { 'Authorization': authHeader, 'Content-Type': 'application/json', 'REST-Framework-Version': '4' };

    if (!ctx.supplierId) {
      const listUrl = oracleUrl('suppliers', 'limit=5&orderBy=CreationDate:desc');
      const listRes = await fetch(listUrl, { headers });
      if (listRes.ok) {
        const data = await listRes.json();
        if (data.items?.length > 0) {
          ctx.supplierId = data.items[0].SupplierId;
          console.log(`[Step 14] Using: ${data.items[0].Supplier} (${ctx.supplierId})`);
        }
      }
    }

    if (!ctx.supplierId) { console.log('[Step 14] SKIPPED'); return; }

    const SID = ctx.supplierId;
    console.log(`\n${'='.repeat(80)}\nSUPPLIER HIERARCHY — SupplierId: ${SID}\n${'='.repeat(80)}`);

    const supplierRes = await fetch(oracleUrl(`suppliers/${SID}`), { headers });
    if (supplierRes.ok) {
      const s = await supplierRes.json();
      console.log(`\n  Supplier: ${s.Supplier} (#${s.SupplierNumber})`);
      console.log(`  Status: ${s.Status}, Type: ${s.TaxOrganizationType}`);
      console.log(`  Relationship: ${s.BusinessRelationship}`);
      console.log(`  Created: ${s.CreationDate}`);
    }

    console.log(`\n${'='.repeat(80)}\nSUPPLIER HIERARCHY COMPLETE\n${'='.repeat(80)}`);
  });
});
