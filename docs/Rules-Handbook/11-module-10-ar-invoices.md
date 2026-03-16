---
title: "Module 10: AR Invoices"
chapter: 11
module_id: "MOD-10"
module_name: "AR Invoices"
rule_prefix: "AR"
rule_count: 16
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 11 — Module 10: AR Invoices


### 11.1 Business Purpose of AR Invoice Normalization

Accounts Receivable (AR) Invoices in Oracle Fusion Receivables are the core of the order-to-cash cycle. They represent what we bill to customers and drive:
- Revenue recognition and margin reporting.
- Customer statements and collections.
- Credit control and exposure management.
- Tax, statutory, and audit reporting.

When AR invoice data is inconsistent across the 8 OpCos and legacy systems, it causes issues like:
- Duplicate or missing invoices.
- Incorrect customer or site on invoices.
- Tax calculation errors.
- Misalignment between orders, projects, and revenue.

This chapter, in simple English, explains how Conversion team will normalize AR invoice data before loading into Oracle Fusion. The goals are to:
- Standardize invoice headers (number, customer, OpCo, dates, currency, status).
- Normalize invoice lines (items/services, quantities, pricing, tax flags).
- Align invoices with Sales Orders / Projects where applicable.
- Reduce duplicates and conflicting invoices across OpCos.

Each rule includes a description, a Before → After example, and a business reason, plus a Comment column for OpCo/stakeholder feedback. The detailed technical behavior is defined in the Developer Edition using the same Rule IDs (for example, AR-G-001).


### 11.2 How Oracle Fusion Thinks About AR Invoices (Business View)

In Oracle Fusion Receivables, an AR Invoice usually consists of:
- Header: Invoice Number, Customer, Bill-to Site, Currency, Invoice Date, Due Date, Payment Terms, Status.
- Lines: Item/Service, Description, Quantity, UOM, Unit Price, Line Amount.
- Taxes and Charges: Tax codes, tax amounts, freight/other charges.
- References: Sales Order, Project/Task, PO number, Contract, Ship-to.
- Accounting: Revenue account, tax account, other distribution segments.

Our normalization focuses on making these attributes consistent across OpCos so that AR, revenue, and tax reporting are reliable post go-live.


### 11.3 Invoice Header Identity (Number, Customer, OpCo)


| Rule ID  | Business Rule (What the rule does)                                                                                                                                                | Example (Before → After)                                                                                                                                 | Reason (Why this is important)                                                         | Comment (OpCo / Stakeholder) |
| -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- | ---------------------------- |
| AR-G-001 | Clean up invoice descriptions and reference fields (for example, customer PO, SO number) by trimming spaces and removing duplicated punctuation, while preserving key references. | Before: "  Inv for SO:  SO-2025-001--Rev1  "<br>After:  "Invoice for SO: SO-2025-001 Rev 1"                                                              | Improves readability and makes searching and reconciliation against orders/POs easier. |                              |
| AR-G-002 | Ensure each AR invoice in Fusion has a unique internal Invoice Number; legacy invoice numbers from each OpCo are stored separately with an OpCo indicator.                        | Example: ATS invoice "ATS-INV-1001", Dorse invoice "INV-1001".<br>Both stored as legacy references; Fusion Invoice Number follows a central pattern.     | Prevents invoice number collisions and preserves the trace back to legacy AR systems.  |                              |
| AR-G-003 | Link each invoice to a normalized Customer and Bill-to Site from Customer Master and Address rules.                                                                               | Before: Customer="ACME CORPORATION" free text; address different from master.<br>After:  Customer ID and Bill-to Site ID referencing normalized records. | Ensures statements, reminders, and collections go to the correct, agreed locations.    |                              |
| AR-G-004 | Capture OpCo and Business Unit explicitly as normalized fields instead of relying on encoded invoice numbers.                                                                     | Before: Invoice Number="ATS-US-INV-001234" embeds OpCo.<br>After:  Invoice Number="INV0001234"; OpCo="ATS"; BU="ATS US Receivables".                     | Supports consolidated reporting and correct ledger mapping by OpCo/BU.                 |                              |


### 11.4 Invoice Lines (Items/Services, Quantities, Pricing)


| Rule ID     | Business Rule (What the rule does)                                                                                                                    | Example (Before → After)                                                                                                                                            | Reason (Why this is important)                                                            | Comment (OpCo / Stakeholder) |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ---------------------------- |
| AR-LINE-001 | Map line items/services on invoices to normalized Item Master or Revenue Categories where possible, while preserving original free-text descriptions. | Before: Line Description="Custom fan 42".<br>After:  Item Code linked to Item Master or a Revenue Category for 'Fans', with original text stored in a remark field. | Enables product-level revenue analysis and matching against orders or projects.           |                              |
| AR-LINE-002 | Normalize quantities and UOM on invoice lines using the same standard UOM list as Orders and POs (EA, KG, M, etc.).                                   | Before: Qty="2 Nos".<br>After:  Quantity=2; UOM="EA".                                                                                                               | Ensures consistency between ordered, shipped, and invoiced quantities.                    |                              |
| AR-LINE-003 | Normalize unit prices and line amounts, ensuring line amount equals quantity × unit price, and standardize currency codes.                            | Before: Price="USD 5,000", Qty=2, Amount="9,800".<br>After:  Unit Price=5000; Quantity=2; Line Amount=10000; Currency="USD".                                        | Prevents revenue and tax calculation errors, and supports clean three-way reconciliation. |                              |


### 11.5 Dates, Currency, and Payment Terms


| Rule ID     | Business Rule (What the rule does)                                                                                                           | Example (Before → After)                                                                                                                              | Reason (Why this is important)                                         | Comment (OpCo / Stakeholder) |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- | ---------------------------- |
| AR-DATE-001 | Normalize key dates (Invoice Date, GL Date, Due Date) into MM/DD/YYYY format for Fusion-facing outputs and ensure basic logical consistency. | Before: Invoice Date="2025-03-10", Due Date="05-02-2025".<br>After:  Invoice Date="03/10/2025"; Due Date="05/02/2025" (and Due Date >= Invoice Date). | Supports aging analysis, cash forecasting, and correct GL posting.     |                              |
| AR-DATE-002 | Standardize currency codes to ISO codes (USD, CAD, INR, etc.), and validate that the invoice currency is allowed for the customer/ledger.    | Before: Currency="US Dollars".<br>After:  Currency="USD".                                                                                             | Ensures accurate currency conversions and reporting at group level.    |                              |
| AR-DATE-003 | Normalize payment terms by mapping legacy terms into a standard set configured in Fusion (for example, IMMEDIATE, 30 Days, 60 Days).         | Before: Terms="Net30", "30D", "30 days from invoice".<br>After:  Terms="30D" (standard).                                                              | Supports consistent due date calculation and credit policy monitoring. |                              |


### 11.6 Customer, Address, and Reference Linkages


| Rule ID     | Business Rule (What the rule does)                                                                                                  | Example (Before → After)                                                                                                                                                     | Reason (Why this is important)                                                           | Comment (OpCo / Stakeholder) |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | ---------------------------- |
| AR-CUST-001 | Ensure that each invoice is linked to a valid Bill-to Customer and Site, using normalized Address and Customer rules.               | Before: Bill-to address is free text and slightly different from customer master.<br>After:  Bill-to Site ID referencing a normalized customer site with USPS-style address. | Reduces disputes and returned mail, and improves collection efficiency.                  |                              |
| AR-CUST-002 | Where possible, link AR invoices back to Sales Orders, Projects, or Contracts using normalized IDs instead of free-text references. | Example: Invoice references SO-2025-001 and Project 'ACME Upgrade' with proper IDs.                                                                                          | Supports end-to-end traceability from opportunity → order → project → invoice → revenue. |                              |
| AR-CUST-003 | Capture customer PO numbers and other external references in normalized fields, after cleaning (similar to SO and PO rules).        | Before: Ref="PO#  4493M46--Rev1".<br>After:  Customer PO="4493M46 Rev 1".                                                                                                    | Helps customers reconcile our invoices with their internal POs and approvals.            |                              |


### 11.7 Duplicate or Conflicting Invoices and Adjustments


| Rule ID     | Business Rule (What the rule does)                                                                                                | Example (Before → After)                                                                                            | Reason (Why this is important)                                                | Comment (OpCo / Stakeholder) |
| ----------- | --------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- | ---------------------------- |
| AR-DUPE-001 | Use normalized invoice number, customer, amount, and date to flag potential duplicate invoices for the same transaction.          | Example: Two invoices for ACME, both for 10,000 USD, same date, same PO reference.                                  | Prevents double billing and customer disputes.                                |                              |
| AR-DUPE-002 | Identify credit memos and adjustment invoices that relate to base invoices and mark the relationships clearly.                    | Example: Credit Memo CM-1001 linked as an adjustment to Invoice INV-1001.                                           | Allows users to see the net exposure and full adjustment history per invoice. |                              |
| AR-DUPE-003 | Route suspected duplicates or conflicting invoices to finance / AR teams for review and decision (cancel, credit, keep separate). | Example: System flags two similar invoices; AR decides whether one is a duplicate or a legitimate separate invoice. | Ensures human oversight while reducing the risk of billing errors.            |                              |
