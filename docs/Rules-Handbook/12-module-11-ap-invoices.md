---
title: "Module 11: AP Invoices"
chapter: 12
module_id: "MOD-11"
module_name: "AP Invoices"
rule_prefix: "AP"
rule_count: 16
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 12 — Module 11: AP Invoices


### 12.1 Business Purpose of AP Invoice Normalization

Accounts Payable (AP) Invoices in Oracle Fusion Payables represent what we owe to suppliers. They drive:
- Accurate liability and cash-flow planning.
- Supplier payment performance and early payment discounts.
- Tax, regulatory, and audit compliance.
- True cost of projects, inventory, and overheads.

When AP invoice data is inconsistent across the 8 OpCos and legacy systems, typical issues include:
- Duplicate payments to the same supplier.
- Invoices posted against wrong supplier or site.
- Tax/MIS reporting errors.
- Misalignment between POs, receipts, and invoices (three-way match failures).

This chapter, in simple English, explains how Conversion team will normalize AP invoice data before loading into Oracle Fusion. The goals are to:
- Standardize invoice headers (number, supplier, OpCo, currency, dates, payment terms).
- Normalize invoice lines (items/services, quantities, amounts, tax flags).
- Align invoices with POs, receipts, and projects where applicable.
- Reduce duplicate or conflicting invoices and support clean three-way match.

Each rule below has a description, a Before → After example, and a business reason, plus a Comment column for OpCo/stakeholder feedback. Technical details live in the Developer Edition using the same Rule IDs (for example, AP-G-001).


### 12.2 How Oracle Fusion Thinks About AP Invoices (Business View)

In Oracle Fusion Payables, an AP Invoice usually consists of:
- Header: Invoice Number, Supplier, Supplier Site, Invoice Date, GL Date, Currency, Payment Terms, Status.
- Lines: Item/Service or Expense, Description, Quantity, UOM, Unit Price, Line Amount.
- Taxes and Charges: Tax codes and tax amounts, freight/other charges.
- References: PO, Receipt, Project/Task, Contract, Packing Slip, Bill of Lading.
- Accounting: Charge account segments (COA), tax accounts, project distributions.

Our normalization rules make these attributes consistent across OpCos so that Procure-to-Pay (P2P), cost accounting, and compliance work smoothly after go-live.


### 12.3 Invoice Header Identity (Number, Supplier, OpCo)


| Rule ID  | Business Rule (What the rule does)                                                                                                                                                                                   | Example (Before → After)                                                                                                                                            | Reason (Why this is important)                                                                  | Comment (OpCo / Stakeholder) |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- | ---------------------------- |
| AP-G-001 | Clean up invoice descriptions and reference fields (for example, supplier invoice reference, packing slip, PO number) by trimming spaces and removing duplicated punctuation, while keeping key references readable. | Before: "  Inv from ACME for PO:  4493M46--Rev1  "<br>After:  "Invoice from ACME for PO 4493M46 Rev 1"                                                              | Improves readability for users and supports matching to POs and receipts.                       |                              |
| AP-G-002 | Ensure each AP invoice in Fusion has a unique internal Invoice Number; legacy supplier invoice numbers and OpCo-specific numbers are stored separately with an OpCo indicator.                                       | Example: ATS legacy invoice "ATS-AP-4493M46", Dorse legacy invoice "4493M46".<br>Both stored as legacy references; Fusion invoice number follows a central pattern. | Prevents collisions and still preserves the original supplier reference for queries and audits. |                              |
| AP-G-003 | Link each invoice to a normalized Supplier and Supplier Site from the Supplier Master, instead of using free-text suppliers.                                                                                         | Before: Supplier="ACME INDUSTRIES" free text with slight spelling variations.<br>After:  Supplier ID and Supplier Site ID referencing normalized records.           | Ensures accurate supplier balances, payments, and spend analysis.                               |                              |
| AP-G-004 | Capture OpCo and Business Unit explicitly for each invoice, instead of encoding them inside invoice numbers or description text.                                                                                     | Before: Invoice Number="ATS-US-AP-1001" embeds OpCo.<br>After:  Invoice Number="APINV0001001"; OpCo="ATS"; BU="ATS US Payables".                                    | Supports correct ledger assignment and consolidated reporting by OpCo/BU.                       |                              |


### 12.4 Invoice Lines (Items/Services, Expenses, Amounts)


| Rule ID     | Business Rule (What the rule does)                                                                                                                        | Example (Before → After)                                                                                                                                            | Reason (Why this is important)                                                               | Comment (OpCo / Stakeholder) |
| ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- | ---------------------------- |
| AP-LINE-001 | Map line descriptions to normalized Items, Services, or Expense Categories where appropriate, while preserving original free-text descriptions for audit. | Before: Line Description="Fan repair service - Plant 3".<br>After:  Mapped to Service Category "Maintenance Services", with original text stored in a remark field. | Enables spend analysis by category and supports matching with POs or projects.               |                              |
| AP-LINE-002 | Normalize quantities and UOM on AP invoice lines using the same standard UOM list used in POs (EA, KG, M, etc.), where quantities are meaningful.         | Before: Qty="3 Nos".<br>After:  Quantity=3; UOM="EA".                                                                                                               | Keeps consistency between PO, receipt, and invoice for three-way match and inventory impact. |                              |
| AP-LINE-003 | Normalize unit prices, line amounts, and currency codes, ensuring that line amount equals quantity × unit price (where applicable).                       | Before: Qty=3, Unit Price="USD 1,200", Line Amount="3,400".<br>After:  Unit Price=1200; Quantity=3; Line Amount=3600; Currency="USD".                               | Avoids over/under-payment and ensures accurate cost and tax calculations.                    |                              |


### 12.5 Dates, Currency, and Payment Terms


| Rule ID     | Business Rule (What the rule does)                                                                                                                    | Example (Before → After)                                                                                                                              | Reason (Why this is important)                                                              | Comment (OpCo / Stakeholder) |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- | ---------------------------- |
| AP-DATE-001 | Normalize key dates (Invoice Date, GL Date, Due Date, Discount Date) to MM/DD/YYYY format for Fusion-facing outputs and enforce basic logical checks. | Before: Invoice Date="2025-04-01", Due Date="01-03-2025".<br>After:  Invoice Date="04/01/2025"; Due Date="05/01/2025" (and Due Date >= Invoice Date). | Supports AP aging, discount capture, and audit trails.                                      |                              |
| AP-DATE-002 | Standardize currency codes using ISO standards (USD, CAD, INR, etc.), and validate that invoice currency is allowed for the OpCo/ledger.              | Before: Currency="US Dollars".<br>After:  Currency="USD".                                                                                             | Ensures consistent multi-currency reporting and payment processing.                         |                              |
| AP-DATE-003 | Normalize payment terms by mapping legacy terms to a standard set configured in Fusion (for example, IMMEDIATE, 15D, 30D, 45D).                       | Before: Terms="Net 30", "30 Days", "30D from Invoice".<br>After:  Terms="30D" (standard).                                                             | Enables consistent due date calculation, discount determination, and supplier negotiations. |                              |


### 12.6 Supplier, Address, and PO/Receipt Linkages


| Rule ID     | Business Rule (What the rule does)                                                                                                                | Example (Before → After)                                                                                                                                                                     | Reason (Why this is important)                                                                       | Comment (OpCo / Stakeholder) |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- | ---------------------------- |
| AP-SUPP-001 | Ensure each AP invoice is linked to the correct Supplier and Supplier Site, using normalized names and addresses from Supplier and Address rules. | Before: Supplier and remit-to address typed manually with minor variations.<br>After:  Supplier ID and Site ID referencing normalized records with USPS-style or country-standard addresses. | Reduces misdirected payments and un-applied credits, and improves supplier statement reconciliation. |                              |
| AP-SUPP-002 | Where applicable, link AP invoices to POs and Receipts using normalized PO numbers and receipt references instead of free-text.                   | Example: Invoice line linked to PO "PO00056789" and Receipt "RCPT-2025-0001" via proper IDs.                                                                                                 | Supports three-way match (PO–Receipt–Invoice) and controls over- or under-billing.                   |                              |
| AP-SUPP-003 | For project-related invoices, link invoice lines to Projects and Tasks using normalized IDs from the Project Master.                              | Example: Invoice for installation services linked to Project "ACME Upgrade" and Task "Installation".                                                                                         | Ensures project costs are accurate and complete, supporting margin analysis and billing.             |                              |


### 12.7 Duplicate or Conflicting AP Invoices and Credits


| Rule ID     | Business Rule (What the rule does)                                                                                                     | Example (Before → After)                                                                                           | Reason (Why this is important)                                                                     | Comment (OpCo / Stakeholder) |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------- | ---------------------------- |
| AP-DUPE-001 | Use normalized supplier, supplier invoice number, amount, currency, and invoice date to flag potential duplicate AP invoices.          | Example: Two invoices from ACME with the same supplier invoice number and amount on similar dates.                 | Prevents duplicate payments and the need for later recovery from suppliers.                        |                              |
| AP-DUPE-002 | Identify credit memos and adjustment invoices that relate to base AP invoices and mark the relationships clearly.                      | Example: Credit Memo "CM-4493M46" linked as a credit to AP Invoice "AP-4493M46".                                   | Allows AP and finance teams to see the net liability and full adjustment history for each invoice. |                              |
| AP-DUPE-003 | Route suspected duplicate or conflicting AP invoices to AP/Finance teams for review and decision (hold, cancel, pay, or apply credit). | Example: System flags two similar invoices; AP decides whether one is a duplicate or a legitimate separate charge. | Ensures human control while using automation to catch high-risk cases early.                       |                              |
