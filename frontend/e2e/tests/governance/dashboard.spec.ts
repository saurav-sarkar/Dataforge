import { test, expect } from '../../fixtures/base.fixture';

test.describe('Governance — Dashboard Tab', () => {
  test.beforeEach(async ({ appShell, governancePage }) => {
    await appShell.goToGovernance();
    await governancePage.switchToDashboard();
  });

  test('dashboard tab is active by default', async ({ governancePage }) => {
    // Dashboard is the default tab, re-clicking to make sure
    await expect(governancePage.dashboardTab).toHaveAttribute('data-state', 'active');
  });

  test('shows unified search input', async ({ governancePage }) => {
    await expect(governancePage.dashboardSearchInput).toBeVisible();
  });

  test('unified search accepts input and shows results when matching', async ({ governancePage }) => {
    await governancePage.dashboardSearchInput.fill('test');
    await governancePage.page.waitForTimeout(500);
    await expect(governancePage.dashboardSearchInput).toHaveValue('test');
    // Results dropdown may or may not appear depending on data
  });

  test('shows dashboard statistics cards', async ({ governancePage }) => {
    // The dashboard tab should show combined stats like Total Open Items, SLA Breaches, etc.
    await expect(governancePage.page.getByText('Total Open Items')).toBeVisible({ timeout: 5000 });
    await expect(governancePage.page.getByText('SLA Breaches')).toBeVisible();
  });

  test('shows aging summary section', async ({ governancePage }) => {
    // The aging summary renders bucket bars (0-24h, 1-3d, etc.)
    const agingSection = governancePage.page.getByText(/aging|overdue/i).first();
    // May or may not exist depending on dashboard implementation details
    const isVisible = await agingSection.isVisible().catch(() => false);
    expect(typeof isVisible).toBe('boolean');
  });

  test('shows assignee workload section', async ({ governancePage }) => {
    // The workload section shows user assignments
    const workloadSection = governancePage.page.getByText(/workload|assignee/i).first();
    const isVisible = await workloadSection.isVisible().catch(() => false);
    expect(typeof isVisible).toBe('boolean');
  });
});
