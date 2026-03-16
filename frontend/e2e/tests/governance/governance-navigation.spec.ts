import { test, expect } from '../../fixtures/base.fixture';

test.describe('Governance Page — Navigation & Layout', () => {
  test.beforeEach(async ({ appShell }) => {
    await appShell.goToGovernance();
  });

  test('displays correct page heading and subtitle', async ({ governancePage }) => {
    await expect(governancePage.heading).toBeVisible();
    await expect(governancePage.subtitle).toBeVisible();
  });

  test('shows project selector in header', async ({ governancePage }) => {
    // The project selector should be visible
    const selector = governancePage.page.locator('button').filter({ hasText: /Select project|—/ }).first();
    await expect(selector).toBeVisible();
  });

  test('shows all four tabs: Dashboard, Issues, Decisions, Tasks', async ({ governancePage }) => {
    await expect(governancePage.dashboardTab).toBeVisible();
    await expect(governancePage.issuesTab).toBeVisible();
    await expect(governancePage.decisionsTab).toBeVisible();
    await expect(governancePage.tasksTab).toBeVisible();
  });

  test('defaults to Dashboard tab', async ({ governancePage }) => {
    await expect(governancePage.dashboardTab).toHaveAttribute('data-state', 'active');
  });

  test('can switch between tabs', async ({ governancePage }) => {
    await governancePage.switchToIssues();
    await expect(governancePage.issuesTab).toHaveAttribute('data-state', 'active');

    await governancePage.switchToDecisions();
    await expect(governancePage.decisionsTab).toHaveAttribute('data-state', 'active');

    await governancePage.switchToTasks();
    await expect(governancePage.tasksTab).toHaveAttribute('data-state', 'active');

    await governancePage.switchToDashboard();
    await expect(governancePage.dashboardTab).toHaveAttribute('data-state', 'active');
  });

  test('shows stat cards with governance metrics', async ({ governancePage }) => {
    await expect(governancePage.getStatCard('Open Issues')).toBeVisible();
    await expect(governancePage.getStatCard('Critical Open')).toBeVisible();
    await expect(governancePage.getStatCard('Resolved')).toBeVisible();
    await expect(governancePage.getStatCard('Total Issues')).toBeVisible();
    await expect(governancePage.getStatCard('Pending Approvals')).toBeVisible();
    await expect(governancePage.getStatCard('Decisions')).toBeVisible();
    await expect(governancePage.getStatCard('Open Tasks')).toBeVisible();
    await expect(governancePage.getStatCard('Blocked Tasks')).toBeVisible();
  });

  test('shows action buttons: Raise Issue, Log Decision, New Task', async ({ governancePage }) => {
    await expect(governancePage.raiseIssueBtn).toBeVisible();
    await expect(governancePage.logDecisionBtn).toBeVisible();
    await expect(governancePage.newTaskBtn).toBeVisible();
  });
});
