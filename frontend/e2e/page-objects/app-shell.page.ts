import type { Page } from '@playwright/test';

/** Page Object for the AppShell sidebar navigation. */
export class AppShellPage {
  readonly page: Page;

  constructor(page: Page) {
    this.page = page;
  }

  /**
   * Navigate to a page via sidebar click.
   * Sidebar sections may be collapsed — first expand if needed,
   * then click the nav item by its label text.
   *
   * IMPORTANT: If the section title matches the label (e.g., "Data Pipeline"),
   * use nth(1) to target the nav item button (not the section header toggle).
   */
  async navigateTo(label: string, sectionTitle?: string) {
    const sidebar = this.page.locator('aside');

    // If a section is specified, try to expand it first
    if (sectionTitle) {
      const sectionBtn = sidebar.locator('button').filter({ hasText: sectionTitle }).first();
      if (await sectionBtn.isVisible({ timeout: 1_000 }).catch(() => false)) {
        // Check if the nav item is already visible
        const item = sidebar.locator('button span').filter({ hasText: new RegExp(`^\\s*${label}\\s*$`) });
        if (!(await item.first().isVisible({ timeout: 500 }).catch(() => false))) {
          await sectionBtn.click();
          await this.page.waitForTimeout(300);
        }
      }
    }

    // Find the nav item — it's a <button> inside the sidebar
    // If label matches the section title, nth(0) is the section header, nth(1) is the nav item
    const candidates = sidebar.locator('button').filter({ hasText: label });
    const count = await candidates.count();

    let navItem;
    if (count > 1 && sectionTitle && sectionTitle === label) {
      // Section header and nav item have same text — use the second one (nav item)
      navItem = candidates.nth(1);
    } else {
      navItem = candidates.first();
    }

    await navItem.waitFor({ state: 'visible', timeout: 5_000 });
    await navItem.click();
    await this.page.waitForTimeout(500);
  }

  /** Navigate to the Data Pipeline page. */
  async goToDataPipeline() {
    await this.navigateTo('Data Pipeline', 'Data Pipeline');
  }

  /** Navigate to the Governance page (Issues & Decisions). */
  async goToGovernance() {
    await this.navigateTo('Issues & Decisions', 'Tools');
  }

  /** Navigate to the Projects page. */
  async goToProjects() {
    await this.navigateTo('Projects & Waves', 'Projects');
  }

  /** Navigate to the Dashboard page. */
  async goToDashboard() {
    await this.navigateTo('Dashboard', 'Overview');
  }

  /** Navigate to the Reference Table Manager page. */
  async goToReferenceTableManager() {
    await this.navigateTo('Reference Table Manager', 'Tools');
  }

  /** Navigate to the Endpoint Discovery page. */
  async goToEndpointDiscovery() {
    await this.navigateTo('Endpoint Discovery', 'Tools');
  }

  /** Navigate to the DFSecure page. */
  async goToDFSecure() {
    await this.navigateTo('DFSecure', 'Tools');
  }

  // ── Legacy helpers (pages now inside pipeline, but still accessible via sidebar section) ──

  /** @deprecated Use Data Pipeline > Acquire > File Management instead */
  async goToFiles() {
    await this.navigateTo('Data Pipeline', 'Data Pipeline');
  }

  /** @deprecated Use Data Pipeline > Acquire > Data Profiling instead */
  async goToProfiling() {
    await this.navigateTo('Data Pipeline', 'Data Pipeline');
  }

  /** @deprecated Use Data Pipeline > Acquire > Source Tables instead */
  async goToSourceTables() {
    await this.navigateTo('Data Pipeline', 'Data Pipeline');
  }

  /** @deprecated Use Data Pipeline > Map > Schema Mappings instead */
  async goToMapping() {
    await this.navigateTo('Data Pipeline', 'Data Pipeline');
  }

  /** @deprecated Use Data Pipeline > Load > Load Orchestration instead */
  async goToLoadOrchestration() {
    await this.navigateTo('Data Pipeline', 'Data Pipeline');
  }

  /** @deprecated Reference Tables is now under Reference Table Manager */
  async goToReferenceTables() {
    await this.navigateTo('Reference Table Manager', 'Tools');
  }

  /** @deprecated Oracle Fusion is no longer a direct sidebar item */
  async goToOracle() {
    await this.navigateTo('Data Pipeline', 'Data Pipeline');
  }
}
