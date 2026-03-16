import type { Page, Locator } from '@playwright/test';

/** Page Object for the Create Decision dialog. */
export class CreateDecisionDialog {
  readonly page: Page;
  readonly dialog: Locator;
  readonly titleInput: Locator;
  readonly descriptionInput: Locator;
  readonly rationaleInput: Locator;
  readonly clientApprovalCheckbox: Locator;
  readonly logBtn: Locator;
  readonly cancelBtn: Locator;

  constructor(page: Page) {
    this.page = page;
    this.dialog = page.getByRole('dialog');
    this.titleInput = page.getByPlaceholder('Decision title *');
    this.descriptionInput = page.getByPlaceholder('Description *').first();
    this.rationaleInput = page.getByPlaceholder('Rationale / Justification');
    this.clientApprovalCheckbox = page.getByText('Requires client approval');
    this.logBtn = page.getByRole('button', { name: /Log Decision/i });
    this.cancelBtn = page.getByRole('button', { name: /Cancel/i });
  }

  async isVisible(): Promise<boolean> {
    return this.dialog.isVisible();
  }

  async fillForm(data: {
    title: string;
    description: string;
    decisionType?: string;
    impact?: string;
    rationale?: string;
    requiresClientApproval?: boolean;
  }) {
    await this.titleInput.fill(data.title);
    await this.descriptionInput.fill(data.description);

    if (data.rationale) {
      await this.rationaleInput.fill(data.rationale);
    }
    if (data.decisionType) {
      await this.selectDropdown('Type', data.decisionType);
    }
    if (data.impact) {
      await this.selectDropdown('Impact', data.impact);
    }
    if (data.requiresClientApproval) {
      await this.clientApprovalCheckbox.click();
    }
  }

  async submit() {
    await this.logBtn.click();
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
