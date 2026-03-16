import type { Page, Locator } from '@playwright/test';

/** Page Object for the Create Task dialog. */
export class CreateTaskDialog {
  readonly page: Page;
  readonly dialog: Locator;
  readonly titleInput: Locator;
  readonly descriptionInput: Locator;
  readonly dueDateInput: Locator;
  readonly createBtn: Locator;
  readonly cancelBtn: Locator;

  constructor(page: Page) {
    this.page = page;
    this.dialog = page.getByRole('dialog');
    this.titleInput = page.getByPlaceholder('Task title *');
    this.descriptionInput = page.getByPlaceholder('Description *').first();
    this.dueDateInput = page.locator('input[type="date"]');
    this.createBtn = page.getByRole('button', { name: /Create Task/i });
    this.cancelBtn = page.getByRole('button', { name: /Cancel/i });
  }

  async isVisible(): Promise<boolean> {
    return this.dialog.isVisible();
  }

  async fillForm(data: {
    title: string;
    description: string;
    taskType?: string;
    priority?: number;
    assignedTo?: string;
    dueDate?: string;
  }) {
    await this.titleInput.fill(data.title);
    await this.descriptionInput.fill(data.description);

    if (data.taskType) {
      await this.selectDropdown('Type', data.taskType);
    }
    if (data.priority) {
      await this.selectDropdown('Priority', `P${data.priority}`);
    }
    if (data.assignedTo) {
      await this.selectDropdown('Assign to', data.assignedTo);
    }
    if (data.dueDate) {
      await this.dueDateInput.fill(data.dueDate);
    }
  }

  async submit() {
    await this.createBtn.click();
  }

  async cancel() {
    await this.cancelBtn.click();
  }

  private async selectDropdown(placeholder: string, value: string) {
    const trigger = this.dialog.getByRole('combobox').filter({ hasText: new RegExp(placeholder, 'i') }).first();
    if (await trigger.isVisible()) {
      await trigger.click();
      await this.page.getByRole('option', { name: new RegExp(value, 'i') }).first().click();
    }
  }
}
