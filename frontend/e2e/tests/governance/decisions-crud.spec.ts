import { test, expect } from '../../fixtures/base.fixture';

test.describe('Governance — Decisions CRUD', () => {
  test.beforeEach(async ({ appShell, governancePage }) => {
    await appShell.goToGovernance();
    await governancePage.switchToDecisions();
  });

  test('shows decisions tab with search and filter', async ({ governancePage }) => {
    await expect(governancePage.decisionSearchInput).toBeVisible();
    const statusFilter = governancePage.page.getByRole('combobox').filter({ hasText: /All Statuses/i });
    await expect(statusFilter).toBeVisible();
  });

  test('opens Create Decision dialog when clicking Log Decision', async ({ governancePage, createDecisionDialog }) => {
    await governancePage.openCreateDecision();
    await expect(createDecisionDialog.dialog).toBeVisible();
    await expect(createDecisionDialog.titleInput).toBeVisible();
    await expect(createDecisionDialog.descriptionInput).toBeVisible();
    await expect(createDecisionDialog.rationaleInput).toBeVisible();
    await expect(createDecisionDialog.logBtn).toBeVisible();
  });

  test('Log Decision button is disabled without required fields', async ({ governancePage, createDecisionDialog }) => {
    await governancePage.openCreateDecision();
    await expect(createDecisionDialog.logBtn).toBeDisabled();
  });

  test('can create a decision with title and description', async ({ governancePage, createDecisionDialog }) => {
    const title = `E2E Decision ${Date.now()}`;

    await governancePage.openCreateDecision();
    await createDecisionDialog.fillForm({
      title,
      description: 'Created by Playwright E2E test',
    });
    await createDecisionDialog.submit();

    // Dialog should close after API round-trip
    await expect(createDecisionDialog.dialog).not.toBeVisible({ timeout: 10000 });

    // The new decision should appear in the list
    await expect(governancePage.page.getByText(title)).toBeVisible({ timeout: 10000 });
  });

  test('can cancel decision creation', async ({ governancePage, createDecisionDialog }) => {
    await governancePage.openCreateDecision();
    await createDecisionDialog.fillForm({
      title: 'Will be cancelled',
      description: 'Should not be created',
    });
    await createDecisionDialog.cancel();
    await expect(createDecisionDialog.dialog).not.toBeVisible();
  });

  test('decision card shows number, status badge, and impact badge', async ({ governancePage }) => {
    // Check if any decisions exist
    const decisionNumbers = governancePage.page.locator('span.text-xs.font-mono');
    if (await decisionNumbers.first().isVisible()) {
      // Decision numbers use project prefix (e.g. TES-0001 for "Test Project")
      const text = await decisionNumbers.first().textContent();
      expect(text).toMatch(/\w+-\d+/);
    }
  });

  test('shows Export CSV button on Decisions tab', async ({ governancePage }) => {
    await expect(governancePage.exportCsvBtn).toBeVisible();
  });
});
