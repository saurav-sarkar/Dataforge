import { test, expect } from '../../fixtures/base.fixture';

test.describe('Governance — Issues Bulk Operations', () => {
  test.beforeEach(async ({ appShell, governancePage }) => {
    await appShell.goToGovernance();
    await governancePage.switchToIssues();
  });

  test('shows bulk action buttons when issues are selected', async ({ governancePage }) => {
    // Find checkboxes on issue cards
    const checkboxes = governancePage.page.locator('input[type="checkbox"]');
    const count = await checkboxes.count();

    if (count > 0) {
      await checkboxes.first().check();

      // Bulk action buttons should appear
      await expect(governancePage.bulkStatusBtn).toBeVisible();
      await expect(governancePage.bulkAssignBtn).toBeVisible();
      await expect(governancePage.clearSelectionBtn).toBeVisible();
    }
  });

  test('shows selected count when issues are checked', async ({ governancePage }) => {
    const checkboxes = governancePage.page.locator('input[type="checkbox"]');
    const count = await checkboxes.count();

    if (count > 0) {
      await checkboxes.first().check();
      await expect(governancePage.page.getByText(/1 selected/i)).toBeVisible();
    }
  });

  test('clear button deselects all issues', async ({ governancePage }) => {
    const checkboxes = governancePage.page.locator('input[type="checkbox"]');
    const count = await checkboxes.count();

    if (count > 0) {
      await checkboxes.first().check();
      await expect(governancePage.page.getByText(/1 selected/i)).toBeVisible();

      await governancePage.clearSelectionBtn.click();
      // Bulk actions should disappear
      await expect(governancePage.bulkStatusBtn).not.toBeVisible();
    }
  });

  test('Bulk Status button opens dialog with status selector', async ({ governancePage }) => {
    const checkboxes = governancePage.page.locator('input[type="checkbox"]');
    const count = await checkboxes.count();

    if (count > 0) {
      await checkboxes.first().check();
      await governancePage.bulkStatusBtn.click();

      const dialog = governancePage.page.getByRole('dialog');
      await expect(dialog).toBeVisible();
      await expect(dialog.getByText(/Bulk Status Update/i)).toBeVisible();

      // Close dialog
      await governancePage.page.getByRole('button', { name: /Cancel/i }).click();
    }
  });

  test('Bulk Assign button opens dialog with user selector', async ({ governancePage }) => {
    const checkboxes = governancePage.page.locator('input[type="checkbox"]');
    const count = await checkboxes.count();

    if (count > 0) {
      await checkboxes.first().check();
      await governancePage.bulkAssignBtn.click();

      const dialog = governancePage.page.getByRole('dialog');
      await expect(dialog).toBeVisible();
      await expect(dialog.getByText(/Bulk Assign/i)).toBeVisible();

      // Close dialog
      await governancePage.page.getByRole('button', { name: /Cancel/i }).click();
    }
  });
});
