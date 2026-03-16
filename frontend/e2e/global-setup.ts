import { chromium, type FullConfig } from '@playwright/test';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import fs from 'fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const BASE_URL = process.env.BASE_URL ?? 'http://localhost:3001';
const API_URL = process.env.API_URL ?? 'http://localhost:8000';
const TEST_USER = process.env.TEST_USER ?? 'Admin';
const TEST_PASS = process.env.TEST_PASS ?? 'Admin';

const AUTH_DIR = join(__dirname, '.auth');
const AUTH_FILE = join(AUTH_DIR, 'user.json');

async function globalSetup(_config: FullConfig) {
  // Ensure auth directory exists
  if (!fs.existsSync(AUTH_DIR)) {
    fs.mkdirSync(AUTH_DIR, { recursive: true });
  }

  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();

    // ── 1. Wait for the frontend to be reachable ──────────────────────
    console.log(`[global-setup] Navigating to ${BASE_URL} ...`);
    await page.goto(BASE_URL, { timeout: 60_000 });
    // Wait for all JS chunks to load — critical on slow Linux Docker
    await page.waitForLoadState('networkidle', { timeout: 30_000 }).catch(() => {
      console.warn('[global-setup] networkidle timed out — proceeding anyway');
    });

    // ── 2. Clear any stale tokens from prior runs ─────────────────────
    // On Linux Docker a leftover token causes authApi.me() to hang if the
    // API container is still starting, trapping the app on "Loading…" spinner.
    await page.evaluate(() => {
      localStorage.removeItem('df_access_token');
      localStorage.removeItem('df_refresh_token');
      localStorage.removeItem('df_user');
    });
    // Reload so AuthContext re-evaluates with no token → shows LoginPage
    await page.reload({ waitUntil: 'networkidle', timeout: 30_000 }).catch(() => null);
    console.log('[global-setup] Cleared stored tokens — waiting for login form...');

    // ── 3. Wait for the login form ────────────────────────────────────
    const usernameField = page.getByPlaceholder('Enter your username');
    await usernameField.waitFor({ state: 'visible', timeout: 30_000 }).catch(() => null);

    if (!(await usernameField.isVisible())) {
      // Diagnostic: dump what the page actually shows
      const bodyText = await page.evaluate(() => document.body?.innerText?.slice(0, 500) ?? '(empty)');
      const title = await page.title();
      console.error(
        `[global-setup] Login form not visible after 30 s.\n` +
        `  Page title : "${title}"\n` +
        `  Body text  : "${bodyText}"\n` +
        `  Ensure the frontend is built, Nginx is serving, and JS chunks load at ${BASE_URL}`,
      );
      // Save empty auth state so tests can at least attempt to run
      await page.context().storageState({ path: AUTH_FILE });
      return;
    }

    // ── 4. Authenticate ───────────────────────────────────────────────
    console.log('[global-setup] Login page detected — authenticating...');
    await usernameField.fill(TEST_USER);
    await page.getByPlaceholder('Enter your password').fill(TEST_PASS);
    await page.getByRole('button', { name: /sign in/i }).click();

    // Wait for the sidebar — confirms login succeeded
    const sidebar = page.locator('aside');
    await sidebar.waitFor({ state: 'visible', timeout: 30_000 }).catch(() => {
      console.error('[global-setup] Sidebar did not appear after login — API may still be starting');
    });

    console.log('[global-setup] Login successful — saving auth state');

    // ── 5. Save auth state ────────────────────────────────────────────
    await page.context().storageState({ path: AUTH_FILE });

    // ── 6. Try to create a test project via API ───────────────────────
    const PROJECT_CODE = 'E2E-GOV';
    try {
      const token = await page.evaluate(() => localStorage.getItem('df_access_token'));
      if (token) {
        const authHeaders = {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        };

        // Trailing slash is required — FastAPI returns 307 without it,
        // and Node.js fetch may drop the POST body on redirect.
        const res = await fetch(`${API_URL}/api/v1/projects/`, {
          method: 'POST',
          headers: authHeaders,
          body: JSON.stringify({
            project_code: PROJECT_CODE,
            project_name: 'E2E Governance Test Project',
            description: 'Auto-created for Playwright E2E governance tests',
            status: 'active',
          }),
        });

        if (res.ok) {
          const project = await res.json();
          fs.writeFileSync(
            join(AUTH_DIR, 'test-project.json'),
            JSON.stringify({ id: project.id, code: project.project_code }),
          );
          console.log(`[global-setup] Test project created: ${project.project_code}`);
        } else {
          // Creation failed — check if the project already exists by code
          const body = await res.text().catch(() => '');
          console.log(`[global-setup] Project creation returned ${res.status}: ${body.slice(0, 200)}`);

          const lookup = await fetch(
            `${API_URL}/api/v1/projects/by-code/${PROJECT_CODE}`,
            { headers: authHeaders },
          );
          if (lookup.ok) {
            const existing = await lookup.json();
            fs.writeFileSync(
              join(AUTH_DIR, 'test-project.json'),
              JSON.stringify({ id: existing.id, code: existing.project_code }),
            );
            console.log(`[global-setup] Project already exists — reusing: ${existing.project_code} (${existing.id})`);
          } else {
            console.error(
              `[global-setup] Project creation failed (${res.status}) and project '${PROJECT_CODE}' not found — ` +
              `tests may fail. Verify the API is running and DB is migrated.`,
            );
          }
        }
      }
    } catch (err) {
      console.warn(`[global-setup] Could not create test project: ${err}`);
    }
  } finally {
    await browser.close();
  }
}

export default globalSetup;
