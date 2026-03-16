import { test, expect } from '../../fixtures/base.fixture';

test.describe('DFSecure Page — Navigation & Layout', () => {
  test.beforeEach(async ({ appShell, ensureLoggedIn }) => {
    await appShell.goToDFSecure();
  });

  test('displays the DFSecure page heading', async ({ page }) => {
    const heading = page.locator('h1, h2').filter({ hasText: /DFSecure|Security Manager/ });
    await expect(heading.first()).toBeVisible({ timeout: 10_000 });
  });

  test('shows all 10 tabs', async ({ page }) => {
    const expectedTabs = [
      'Dashboard', 'Users', 'Role Matrix', 'Assignments',
      'Data Access', 'Scans', 'ESS Jobs', 'Approvals',
      'Audit Trail', 'Settings',
    ];

    for (const tabLabel of expectedTabs) {
      const tab = page.locator('button').filter({ hasText: tabLabel });
      await expect(tab.first()).toBeVisible({ timeout: 5_000 });
    }
  });

  test('defaults to Dashboard tab with status cards', async ({ page }) => {
    // Dashboard should show status cards
    const serviceStatus = page.locator('text=Service Status');
    await expect(serviceStatus.first()).toBeVisible({ timeout: 10_000 });
  });

  test('can switch to Users tab', async ({ page }) => {
    await page.locator('button').filter({ hasText: 'Users' }).first().click();
    await page.waitForTimeout(500);
    // Users tab should show connection selector
    const selector = page.locator('select, button').filter({ hasText: /Select connection|connection/i });
    await expect(selector.first()).toBeVisible({ timeout: 5_000 });
  });

  test('can switch to Role Matrix tab with sub-tabs', async ({ page }) => {
    await page.locator('button').filter({ hasText: 'Role Matrix' }).first().click();
    await page.waitForTimeout(500);
    // Role Matrix has sub-tabs: Requirements, Role Profiles, SoD Rules
    const requirements = page.locator('button').filter({ hasText: 'Requirements' });
    const profiles = page.locator('button').filter({ hasText: 'Role Profiles' });
    const sod = page.locator('button').filter({ hasText: 'SoD Rules' });
    await expect(requirements.first()).toBeVisible({ timeout: 5_000 });
    await expect(profiles.first()).toBeVisible({ timeout: 5_000 });
    await expect(sod.first()).toBeVisible({ timeout: 5_000 });
  });

  test('can switch to Scans tab with sub-tabs', async ({ page }) => {
    await page.locator('button').filter({ hasText: 'Scans' }).first().click();
    await page.waitForTimeout(500);
    // Scans has sub-tabs: Compliance Scans, Env Comparison, Access Reviews
    const compliance = page.locator('button').filter({ hasText: 'Compliance Scans' });
    const comparison = page.locator('button').filter({ hasText: 'Env Comparison' });
    const reviews = page.locator('button').filter({ hasText: 'Access Reviews' });
    await expect(compliance.first()).toBeVisible({ timeout: 5_000 });
    await expect(comparison.first()).toBeVisible({ timeout: 5_000 });
    await expect(reviews.first()).toBeVisible({ timeout: 5_000 });
  });

  test('can switch to Assignments tab with sub-tabs', async ({ page }) => {
    await page.locator('button').filter({ hasText: 'Assignments' }).first().click();
    await page.waitForTimeout(500);
    const individual = page.locator('button').filter({ hasText: 'Individual' });
    const bulk = page.locator('button').filter({ hasText: 'Bulk Operations' });
    await expect(individual.first()).toBeVisible({ timeout: 5_000 });
    await expect(bulk.first()).toBeVisible({ timeout: 5_000 });
  });

  test('can switch to Data Access tab with sub-tabs', async ({ page }) => {
    await page.locator('button').filter({ hasText: 'Data Access' }).first().click();
    await page.waitForTimeout(500);
    const assignments = page.locator('button').filter({ hasText: 'Assignments' });
    const templates = page.locator('button').filter({ hasText: 'Policy Templates' });
    await expect(assignments.first()).toBeVisible({ timeout: 5_000 });
    await expect(templates.first()).toBeVisible({ timeout: 5_000 });
  });

  test('can switch to Settings tab', async ({ page }) => {
    await page.locator('button').filter({ hasText: 'Settings' }).first().click();
    await page.waitForTimeout(500);
    // Settings shows Railguard policies or connection config
    const settingsContent = page.locator('text=/Railguard|Connection|Settings/i');
    await expect(settingsContent.first()).toBeVisible({ timeout: 5_000 });
  });

  test('can switch to Audit Trail tab', async ({ page }) => {
    await page.locator('button').filter({ hasText: 'Audit Trail' }).first().click();
    await page.waitForTimeout(500);
    // Should show audit trail heading or empty state
    const auditContent = page.locator('text=/Audit|No audit/i');
    await expect(auditContent.first()).toBeVisible({ timeout: 5_000 });
  });
});
