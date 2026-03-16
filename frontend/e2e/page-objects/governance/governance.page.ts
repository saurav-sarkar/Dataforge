import type { Page, Locator } from '@playwright/test';

/** Page Object for the main GovernancePage. */
export class GovernancePage {
  readonly page: Page;

  // ── Header ──────────────────────────────────────────────────────────────
  readonly heading: Locator;
  readonly subtitle: Locator;
  readonly projectSelector: Locator;
  readonly raiseIssueBtn: Locator;
  readonly logDecisionBtn: Locator;
  readonly newTaskBtn: Locator;

  // ── Tabs ────────────────────────────────────────────────────────────────
  readonly dashboardTab: Locator;
  readonly issuesTab: Locator;
  readonly decisionsTab: Locator;
  readonly tasksTab: Locator;

  // ── Filters ─────────────────────────────────────────────────────────────
  readonly issueSearchInput: Locator;
  readonly decisionSearchInput: Locator;
  readonly taskSearchInput: Locator;
  readonly dashboardSearchInput: Locator;

  // ── Bulk actions ────────────────────────────────────────────────────────
  readonly bulkStatusBtn: Locator;
  readonly bulkAssignBtn: Locator;
  readonly clearSelectionBtn: Locator;

  // ── Export ──────────────────────────────────────────────────────────────
  readonly exportCsvBtn: Locator;

  constructor(page: Page) {
    this.page = page;

    // Header
    this.heading = page.getByRole('heading', { name: /Issues, Tasks & Decisions/i });
    this.subtitle = page.getByText(/Raise issues, track tasks, and log decisions/i);
    this.projectSelector = page.getByRole('combobox').filter({ hasText: /Select project/ }).first();
    this.raiseIssueBtn = page.getByRole('button', { name: /Raise Issue/i });
    this.logDecisionBtn = page.getByRole('button', { name: /Log Decision/i });
    this.newTaskBtn = page.getByRole('button', { name: /New Task/i });

    // Tabs
    this.dashboardTab = page.getByRole('tab', { name: /Dashboard/i });
    this.issuesTab = page.getByRole('tab', { name: /Issues/i });
    this.decisionsTab = page.getByRole('tab', { name: /Decisions/i });
    this.tasksTab = page.getByRole('tab', { name: /Tasks/i });

    // Filters
    this.issueSearchInput = page.getByPlaceholder('Search issues...');
    this.decisionSearchInput = page.getByPlaceholder('Search decisions...');
    this.taskSearchInput = page.getByPlaceholder('Search tasks...');
    this.dashboardSearchInput = page.getByPlaceholder(/Search across all/i);

    // Bulk actions
    this.bulkStatusBtn = page.getByRole('button', { name: /Bulk Status/i });
    this.bulkAssignBtn = page.getByRole('button', { name: /Bulk Assign/i });
    this.clearSelectionBtn = page.getByRole('button', { name: /Clear/i });

    // Export
    this.exportCsvBtn = page.getByRole('button', { name: /Export CSV/i });
  }

  // ── Navigation helpers ──────────────────────────────────────────────────

  async selectProject(projectName: string) {
    await this.projectSelector.click();
    await this.page.getByRole('option', { name: new RegExp(projectName, 'i') }).click();
  }

  async switchToIssues() {
    await this.issuesTab.click();
  }

  async switchToDecisions() {
    await this.decisionsTab.click();
  }

  async switchToTasks() {
    await this.tasksTab.click();
  }

  async switchToDashboard() {
    await this.dashboardTab.click();
  }

  // ── Issue helpers ───────────────────────────────────────────────────────

  async openCreateIssue() {
    await this.raiseIssueBtn.click();
  }

  async searchIssues(query: string) {
    await this.switchToIssues();
    await this.issueSearchInput.fill(query);
  }

  /** Click an issue row by its title. */
  async clickIssue(title: string) {
    await this.page.getByText(title).click();
  }

  /** Get issue rows count. */
  async getIssueCount(): Promise<number> {
    const cards = this.page.locator('[class*="CardContent"]').filter({
      has: this.page.locator('span.text-xs.font-mono'),
    });
    return cards.count();
  }

  /** Toggle checkbox for an issue by title. */
  async toggleIssueCheckbox(title: string) {
    const card = this.page.locator('div').filter({ hasText: title }).first();
    await card.locator('input[type="checkbox"]').check();
  }

  // ── Decision helpers ────────────────────────────────────────────────────

  async openCreateDecision() {
    await this.logDecisionBtn.click();
  }

  async searchDecisions(query: string) {
    await this.switchToDecisions();
    await this.decisionSearchInput.fill(query);
  }

  // ── Task helpers ────────────────────────────────────────────────────────

  async openCreateTask() {
    await this.newTaskBtn.click();
  }

  async searchTasks(query: string) {
    await this.switchToTasks();
    await this.taskSearchInput.fill(query);
  }

  // ── Dashboard helpers ───────────────────────────────────────────────────

  async searchDashboard(query: string) {
    await this.switchToDashboard();
    await this.dashboardSearchInput.fill(query);
  }

  // ── Stat cards ──────────────────────────────────────────────────────────

  getStatCard(label: string): Locator {
    return this.page.locator('div').filter({ hasText: label }).first();
  }
}
