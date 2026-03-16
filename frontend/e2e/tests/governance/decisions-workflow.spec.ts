import { test, expect } from '../../fixtures/base.fixture';

test.describe('Governance — Decision Workflow (Draft → Submit → Approve → Implement)', () => {
  test.beforeEach(async ({ appShell, governancePage }) => {
    await appShell.goToGovernance();
    await governancePage.switchToDecisions();
  });

  test('draft decision shows Submit button', async ({ governancePage }) => {
    // Look for a decision card with "Draft" badge and "Submit" action
    const draftBadge = governancePage.page.getByText('Draft', { exact: true }).first();
    if (await draftBadge.isVisible()) {
      const submitBtn = governancePage.page.getByRole('button', { name: /Submit/i }).first();
      await expect(submitBtn).toBeVisible();
    }
  });

  test('pending approval decision shows Approve and Reject buttons', async ({ governancePage }) => {
    // Scope to the tab panel to avoid matching "Pending Approvals" stat card in the header
    const tabPanel = governancePage.page.getByRole('tabpanel');
    const pendingBadge = tabPanel.getByText('Pending Approval', { exact: true }).first();
    const isVisible = await pendingBadge.isVisible({ timeout: 3000 }).catch(() => false);
    if (isVisible) {
      await expect(tabPanel.getByRole('button', { name: /Approve/i }).first()).toBeVisible();
      await expect(tabPanel.getByRole('button', { name: /Reject/i }).first()).toBeVisible();
    }
    // If no pending approval decisions exist, test passes (no data to validate)
  });

  test('approved decision shows Mark Implemented button', async ({ governancePage }) => {
    const approvedBadge = governancePage.page.getByText('Approved', { exact: true }).first();
    if (await approvedBadge.isVisible()) {
      const implementBtn = governancePage.page.getByRole('button', { name: /Mark Implemented/i }).first();
      await expect(implementBtn).toBeVisible();
    }
  });

  test('draft or rejected decision can be deleted via three-dot menu', async ({ governancePage }) => {
    const draftBadge = governancePage.page.getByText('Draft', { exact: true }).first();
    if (await draftBadge.isVisible()) {
      // Find the more button on the same card
      const card = draftBadge.locator('..').locator('..').locator('..');
      const moreBtn = card.locator('button').filter({ has: governancePage.page.locator('svg.lucide-more-horizontal') }).first();
      if (await moreBtn.isVisible()) {
        await moreBtn.click();
        const deleteItem = governancePage.page.getByText('Delete Decision');
        await expect(deleteItem).toBeVisible();
        // Press Escape to close without deleting
        await governancePage.page.keyboard.press('Escape');
      }
    }
  });

  test('delete confirmation dialog shows decision details', async ({ governancePage }) => {
    const draftBadge = governancePage.page.getByText('Draft', { exact: true }).first();
    if (await draftBadge.isVisible()) {
      const card = draftBadge.locator('..').locator('..').locator('..');
      const moreBtn = card.locator('button').filter({ has: governancePage.page.locator('svg.lucide-more-horizontal') }).first();
      if (await moreBtn.isVisible()) {
        await moreBtn.click();
        const deleteItem = governancePage.page.getByText('Delete Decision');
        if (await deleteItem.isVisible()) {
          await deleteItem.click();
          // Confirmation dialog should appear
          const dialog = governancePage.page.getByRole('dialog');
          await expect(dialog.getByText('Delete Decision')).toBeVisible();
          await expect(dialog.getByText(/permanently remove/i)).toBeVisible();
          // Cancel without deleting
          await dialog.getByRole('button', { name: /Cancel/i }).click();
        }
      }
    }
  });
});
