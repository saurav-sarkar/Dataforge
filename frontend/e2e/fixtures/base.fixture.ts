import { test as base, expect } from '@playwright/test';
import { AppShellPage } from '../page-objects/app-shell.page';
import { GovernancePage } from '../page-objects/governance/governance.page';
import { CreateIssueDialog } from '../page-objects/governance/create-issue-dialog.po';
import { CreateDecisionDialog } from '../page-objects/governance/create-decision-dialog.po';
import { CreateTaskDialog } from '../page-objects/governance/create-task-dialog.po';

const TEST_USER = process.env.TEST_USER ?? 'Admin';
const TEST_PASS = process.env.TEST_PASS ?? 'Admin';

/** Extended test with page object model fixtures. */
export const test = base.extend<{
  appShell: AppShellPage;
  governancePage: GovernancePage;
  createIssueDialog: CreateIssueDialog;
  createDecisionDialog: CreateDecisionDialog;
  createTaskDialog: CreateTaskDialog;
  ensureLoggedIn: void;
}>({
  /** Ensures the user is logged in before the test proceeds. */
  ensureLoggedIn: [async ({ page }, use) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    // Race: wait for EITHER the login form OR the sidebar.
    const usernameField = page.getByPlaceholder('Enter your username');
    const sidebar = page.locator('aside');

    const winner = await Promise.race([
      usernameField.waitFor({ state: 'visible', timeout: 15_000 })
        .then(() => 'login' as const),
      sidebar.waitFor({ state: 'visible', timeout: 15_000 })
        .then(() => 'sidebar' as const),
    ]).catch(() => 'timeout' as const);

    if (winner === 'timeout') {
      // App is likely stuck on "Loading DataForgeAI…" because authApi.me()
      // is hanging on a stale/expired token while the API is still starting.
      // Clear tokens and reload to force the login form to appear.
      await page.evaluate(() => {
        localStorage.removeItem('df_access_token');
        localStorage.removeItem('df_refresh_token');
        localStorage.removeItem('df_user');
      });
      await page.reload({ waitUntil: 'domcontentloaded' });
      await usernameField.waitFor({ state: 'visible', timeout: 15_000 }).catch(() => {
        throw new Error(
          'Login form did not appear even after clearing stored tokens. ' +
          'Ensure the frontend and API are running.'
        );
      });
    }

    if (winner === 'login' || winner === 'timeout') {
      // Need to log in
      if (await usernameField.isVisible()) {
        await usernameField.fill(TEST_USER);
        await page.getByPlaceholder('Enter your password').fill(TEST_PASS);
        await page.getByRole('button', { name: /sign in/i }).click();

        // Wait for the sidebar to appear — this confirms login succeeded
        await sidebar.waitFor({ state: 'visible', timeout: 30_000 }).catch(() => {
          throw new Error(
            'Login failed — sidebar did not appear after clicking Sign In. ' +
            'Ensure the API is running on port 8000 and Docker services are up: ' +
            'docker compose up -d'
          );
        });
      }
    }
    // winner === 'sidebar' → already logged in, proceed

    await use();
  }, { auto: true }],

  appShell: async ({ page }, use) => {
    await use(new AppShellPage(page));
  },
  governancePage: async ({ page }, use) => {
    await use(new GovernancePage(page));
  },
  createIssueDialog: async ({ page }, use) => {
    await use(new CreateIssueDialog(page));
  },
  createDecisionDialog: async ({ page }, use) => {
    await use(new CreateDecisionDialog(page));
  },
  createTaskDialog: async ({ page }, use) => {
    await use(new CreateTaskDialog(page));
  },
});

export { expect };
