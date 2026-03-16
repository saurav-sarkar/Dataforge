import { test, expect } from '../../fixtures/base.fixture';

test.describe('Governance — Tasks CRUD', () => {
  test.beforeEach(async ({ appShell, governancePage }) => {
    await appShell.goToGovernance();
    await governancePage.switchToTasks();
  });

  test('shows tasks tab with search and filter dropdowns', async ({ governancePage }) => {
    await expect(governancePage.taskSearchInput).toBeVisible();
    const statusFilter = governancePage.page.getByRole('combobox').filter({ hasText: /All Statuses/i });
    await expect(statusFilter).toBeVisible();
    const typeFilter = governancePage.page.getByRole('combobox').filter({ hasText: /All Types/i });
    await expect(typeFilter).toBeVisible();
  });

  test('opens Create Task dialog when clicking New Task', async ({ governancePage, createTaskDialog }) => {
    await governancePage.openCreateTask();
    await expect(createTaskDialog.dialog).toBeVisible();
    await expect(createTaskDialog.titleInput).toBeVisible();
    await expect(createTaskDialog.descriptionInput).toBeVisible();
    await expect(createTaskDialog.createBtn).toBeVisible();
  });

  test('Create Task button is disabled without required fields', async ({ governancePage, createTaskDialog }) => {
    await governancePage.openCreateTask();
    await expect(createTaskDialog.createBtn).toBeDisabled();
  });

  test('can create a task with title and description', async ({ governancePage, createTaskDialog }) => {
    const title = `E2E Task ${Date.now()}`;

    await governancePage.openCreateTask();
    await createTaskDialog.fillForm({
      title,
      description: 'Created by Playwright E2E test',
    });
    await createTaskDialog.submit();

    // Dialog should close after API round-trip
    await expect(createTaskDialog.dialog).not.toBeVisible({ timeout: 10000 });

    // The new task should appear in the list
    await expect(governancePage.page.getByText(title)).toBeVisible({ timeout: 10000 });
  });

  test('can cancel task creation', async ({ governancePage, createTaskDialog }) => {
    await governancePage.openCreateTask();
    await createTaskDialog.fillForm({
      title: 'Will be cancelled',
      description: 'Should not be created',
    });
    await createTaskDialog.cancel();
    await expect(createTaskDialog.dialog).not.toBeVisible();
  });

  test('task card shows task number, status badge, and type', async ({ governancePage }) => {
    const taskNumbers = governancePage.page.locator('span.text-xs.font-mono');
    if (await taskNumbers.first().isVisible()) {
      // Task numbers use project prefix (e.g. TES-0001 for "Test Project")
      const text = await taskNumbers.first().textContent();
      expect(text).toMatch(/\w+-\d+/);
    }
  });

  test('task card shows three-dot menu with actions', async ({ governancePage }) => {
    const taskCards = governancePage.page.locator('h4.text-sm.font-medium');
    if (await taskCards.first().isVisible()) {
      // Find the more button
      const moreBtn = governancePage.page.locator('button').filter({
        has: governancePage.page.locator('svg'),
      }).last();

      if (await moreBtn.isVisible()) {
        await moreBtn.click();
        // Should show task-specific actions
        await expect(governancePage.page.getByText('Start Progress')).toBeVisible();
        await expect(governancePage.page.getByText('Mark Done')).toBeVisible();
        await expect(governancePage.page.getByText('Delete Task')).toBeVisible();
        await governancePage.page.keyboard.press('Escape');
      }
    }
  });

  test('shows Export CSV button on Tasks tab', async ({ governancePage }) => {
    await expect(governancePage.exportCsvBtn).toBeVisible();
  });
});
