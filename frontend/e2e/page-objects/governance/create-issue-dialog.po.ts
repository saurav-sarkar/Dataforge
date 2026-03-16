import type { Page, Locator } from '@playwright/test';

/** Page Object for the Create Issue dialog. */
export class CreateIssueDialog {
  readonly page: Page;
  readonly dialog: Locator;
  readonly titleInput: Locator;
  readonly descriptionInput: Locator;
  readonly createBtn: Locator;
  readonly cancelBtn: Locator;

  constructor(page: Page) {
    this.page = page;
    this.dialog = page.getByRole('dialog');
    this.titleInput = page.getByPlaceholder('Issue title *');
    this.descriptionInput = page.getByPlaceholder('Description *').first();
    this.createBtn = page.getByRole('button', { name: /Create Issue/i });
    this.cancelBtn = page.getByRole('button', { name: /Cancel/i });
  }

  async isVisible(): Promise<boolean> {
    return this.dialog.isVisible();
  }

  async fillForm(data: {
    title: string;
    description: string;
    issueType?: string;
    severity?: string;
    priority?: number;
    assignedTo?: string;
  }) {
    await this.titleInput.fill(data.title);
    await this.descriptionInput.fill(data.description);

    if (data.issueType) {
      await this.selectDropdown('Type', data.issueType);
    }
    if (data.severity) {
      await this.selectDropdown('Severity', data.severity);
    }
    if (data.priority) {
      await this.selectDropdown('Priority', `P${data.priority}`);
    }
    if (data.assignedTo) {
      await this.selectDropdown('Assign to', data.assignedTo);
    }
  }

  async submit() {
    await this.createBtn.click();
  }

  async cancel() {
    await this.cancelBtn.click();
  }

  private async selectDropdown(placeholder: string, value: string) {
    // Radix Select: click trigger, then select option
    const trigger = this.dialog.getByRole('combobox').filter({ hasText: new RegExp(placeholder, 'i') }).first();
    if (await trigger.isVisible()) {
      await trigger.click();
      await this.page.getByRole('option', { name: new RegExp(value, 'i') }).first().click();
    }
  }
}
