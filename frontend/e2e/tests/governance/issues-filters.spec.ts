import { test, expect } from '../../fixtures/base.fixture';

test.describe('Governance — Issues Filters', () => {
  test.beforeEach(async ({ appShell, governancePage }) => {
    await appShell.goToGovernance();
    await governancePage.switchToIssues();
  });

  test('shows search input on Issues tab', async ({ governancePage }) => {
    await expect(governancePage.issueSearchInput).toBeVisible();
    await expect(governancePage.issueSearchInput).toHaveAttribute('placeholder', 'Search issues...');
  });

  test('shows status, severity, and type filter dropdowns', async ({ governancePage }) => {
    // Status filter
    const statusFilter = governancePage.page.getByRole('combobox').filter({ hasText: /All Statuses/i });
    await expect(statusFilter).toBeVisible();

    // Severity filter
    const severityFilter = governancePage.page.getByRole('combobox').filter({ hasText: /All Severities/i });
    await expect(severityFilter).toBeVisible();

    // Type filter
    const typeFilter = governancePage.page.getByRole('combobox').filter({ hasText: /All Types/i });
    await expect(typeFilter).toBeVisible();
  });

  test('can filter issues by search text', async ({ governancePage }) => {
    await governancePage.issueSearchInput.fill('nonexistent-query-xyz');
    // Should show empty state or filtered results
    await governancePage.page.waitForTimeout(500);
    // Verify the search input has the value
    await expect(governancePage.issueSearchInput).toHaveValue('nonexistent-query-xyz');
  });

  test('shows Export CSV button', async ({ governancePage }) => {
    await expect(governancePage.exportCsvBtn).toBeVisible();
  });

  test('can open status filter dropdown and see options', async ({ governancePage }) => {
    const statusFilter = governancePage.page.getByRole('combobox').filter({ hasText: /All Statuses/i });
    await statusFilter.click();

    // Should see status options
    await expect(governancePage.page.getByRole('option', { name: 'Open', exact: true })).toBeVisible();
    await expect(governancePage.page.getByRole('option', { name: /In Progress/i })).toBeVisible();

    // Close by pressing Escape
    await governancePage.page.keyboard.press('Escape');
  });

  test('can open severity filter dropdown and see options', async ({ governancePage }) => {
    const severityFilter = governancePage.page.getByRole('combobox').filter({ hasText: /All Severities/i });
    await severityFilter.click();

    await expect(governancePage.page.getByRole('option', { name: /Critical/i })).toBeVisible();
    await expect(governancePage.page.getByRole('option', { name: /Medium/i })).toBeVisible();

    await governancePage.page.keyboard.press('Escape');
  });
});
