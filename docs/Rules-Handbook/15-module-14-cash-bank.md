---
title: "Module 14: Cash / Bank"
chapter: 15
module_id: "MOD-14"
module_name: "Cash / Bank"
rule_prefix: "CASH"
rule_count: 15
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 15 — Module 14: Cash / Bank

### 15.1 Business Purpose of Cash / Bank Normalization

Cash and Bank data in Oracle Fusion represents the organization’s liquid funds:

Bank accounts (operating, collection, payroll, etc.)

Petty cash locations

Incoming receipts from customers

Outgoing payments to suppliers and employees

Bank statements used for reconciliation

Clean, standardized Cash / Bank data is critical for:

Daily cash visibility & treasury decisions
(e.g., can we release a big payment run today?)

Accurate AR and AP payment status
(which invoices are really paid vs only “marked paid” in legacy?)

Reliable bank reconciliations and audit trails

Fraud control and segregation of duties

Regulatory and tax reporting
(e.g., source of funds, cash transaction limits, etc.)

Across the 8 OpCos, cash and bank data often comes from different ERPs and bank interfaces. Common issues:

The same physical bank account appears under different names/codes in different OpCos.

Cheque numbers, UTR/transaction IDs, and value dates are inconsistent or incomplete.

Bank names and branches are stored as free text with spelling variations.

Bank statement lines don’t clearly match AR receipts or AP payments.

Opening bank balances in GL do not match bank statements or petty cash books.

This chapter explains how Conversion team will normalize Cash and Bank data before loading into Oracle Fusion Cash Management, Receivables, Payables and GL. The goals are to:

Standardize bank account master data across all OpCos.

Harmonize opening balances for cash and bank accounts.

Clean up payment / receipt references (cheque numbers, UTRs, etc.).

Align bank statement lines with AR, AP and GL.

Prepare for smooth reconciliation and strong fraud controls at go-live.

Each rule below includes:

A plain-language description (what the rule does),

A Before → After example,

A Reason (why this matters),

And a Comment column for OpCo / stakeholder inputs.

Technical implementation details live in the Developer Edition, referenced by the same Rule IDs (e.g., CASH-BANK-001).


### 15.2 How Oracle Fusion Thinks About Cash / Bank (Business View)

In Oracle Fusion, Cash and Bank data is structured around:

Bank Accounts

Per legal entity and currency

With bank name, branch, account number, and usage
(Payables, Receivables, Payroll, General)

Cash Accounts

Petty cash and other non-bank cash locations

Bank Statements

Imported from banks (MT940, BAI2, CAMT etc.)

Contain statement headers & lines (credits, debits, charges)

Payments and Receipts

AP Payments linked to bank accounts

AR Receipts linked to bank accounts

Reconciliation

Matching bank statement lines to payments, receipts, charges and GL entries

GL Integration

Each bank/cash account is tied to a specific GL account in the Chart of Accounts

Our normalization rules ensure that after conversion:

Each OpCo sees accurate opening positions in Fusion Cash Management.

Bank account masters are clean and non-duplicated.

Opening balances are reconciled and documented.

Bank statements can be matched reliably to AR / AP / GL.

Auditors have a clear trail from legacy to Fusion.


### 15.3 Bank Account Master Data

Objective: Ensure that each physical bank account has one clean master record in Fusion with correct legal entity, ledger and usage.


| Rule ID       | Business Rule (What the rule does)                                                                                                                         | Example (Before → After)                                                                                                                                                                             | Reason (Why this is important)                                                                         | Comment (OpCo / Stakeholder) |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ | ---------------------------- |
| CASH-BANK-001 | Standardize bank account identifiers (bank name, branch, account number, currency) so that the same physical account is represented once across all OpCos. | Before: “HDFC Bank Ltd – AC# 12345”, “HDFC12345” in another file. After: Bank Name = “HDFC Bank Ltd”; Branch = “Chennai Main”; Account Number = “12345”; Currency = “INR”; one shared master record. | Prevents duplicate bank accounts and confusion on which account is used for which payments / receipts. |                              |
| CASH-BANK-002 | Normalize bank account names and descriptions to a standard naming convention, while keeping legacy names as reference/notes.                              | Before: “ATS Main HDFC-12345”, “HDFC Main ATS”. After: Account Name = “ATS HDFC Main A/C 12345”; legacy names stored in notes or alias fields.                                                       | Gives consistent dropdown names for users and makes tasks like reconciliations and reporting easier.   |                              |
| CASH-BANK-003 | Map each bank account to the correct legal entity, ledger, and usage (AP, AR, Payroll, General) as per Fusion design.                                      | Account “12345” → Legal Entity = “ATS India Pvt Ltd”; Ledger = “ATS India INR”; Usage = “AP & AR”.                                                                                                   | Ensures legal compliance, correct postings in GL, and clean segregation between OpCos and ledgers.     |                              |


### 15.4 Opening Balances for Cash and Bank

Objective: Start Fusion with opening balances that are reconciled and supported by clear documentation.


| Rule ID       | Business Rule (What the rule does)                                                                                                                                                                   | Example (Before → After)                                                                                                                                                                                        | Reason (Why this is important)                                                                                        | Comment (OpCo / Stakeholder) |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| CASH-OBAL-001 | For each bank and cash account, derive a single opening balance as of cutover that agrees with both the legacy GL and the latest reconciled bank statement (within a defined tolerance).             | GL balance = 1,000,000; Last reconciled bank statement = 995,000; difference = 5,000 (in transit). Decision: Opening balance set to 1,000,000 with a documented recon file showing 5,000 as “in-transit items”. | Gives a clean start in Fusion and avoids unexplained differences between GL and bank.                                 |                              |
| CASH-OBAL-002 | Classify unreconciled items (cheques issued not presented, deposits in transit, bank charges not posted, etc.) and define how they are treated at cutover (adjusted in legacy vs carried to Fusion). | Cheques issued but not presented = 50,000. Decision: Either re-enter as payments in Fusion or treat as a legacy adjustment; this is documented and agreed with Finance.                                         | Treasury and Finance know exactly what “in-flight” items exist and how they’re handled.                               |                              |
| CASH-OBAL-003 | Ensure petty cash balances are physically verified and supported by count certificates from each OpCo / location before loading as opening balances.                                                 | Petty cash book shows 10,000; branch head signs a physical count certificate confirming 10,000.                                                                                                                 | Reduces risk of “paper-only” petty cash with no physical money in the box, and gives auditors a clear evidence trail. |                              |


### 15.5 Payment and Receipt Reference Normalization

Objective: Clean up references (cheques, UTRs, etc.) so bank statements can be matched reliably to AR and AP transactions.


| Rule ID      | Business Rule (What the rule does)                                                                                                                                     | Example (Before → After)                                                                                                                                                | Reason (Why this is important)                                                                  | Comment (OpCo / Stakeholder) |
| ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- | ---------------------------- |
| CASH-TXN-001 | Standardize cheque numbers, UTR/transaction IDs and reference fields to clean formats without leading/trailing spaces or embedded description text.                    | Before: “Chq# 000123 / HDFC” → After: Cheque Number = “000123”, Bank = “HDFC” in a separate field.                                                                      | Matching bank lines to payments/receipts becomes simpler and more reliable.                     |                              |
| CASH-TXN-002 | Normalize payment methods (CHEQUE, NEFT, RTGS, WIRE, CARD, CASH, ACH, etc.) into a single standard list, aligned with Fusion payment methods.                          | Before: “Cheque”, “Chq”, “CHK” → After: Payment Method = “CHEQUE”.                                                                                                      | Consistent reporting and correct mapping to payment formats, templates and controls.            |                              |
| CASH-TXN-003 | Convert transaction date and value date to MM/DD/YYYY and flag cases where value date is much later than transaction date (e.g., delayed credits) for Treasury review. | Txn Date = “2025-01-01”; Value Date = “2025-01-20” → Stored as Txn Date = “01/01/2025”; Value Date = “01/20/2025”; flagged for review if gap exceeds defined threshold. | Helps Treasury understand true cash availability and investigate unusual delays or bank issues. |                              |


### 15.6 Bank Statement Lines and Mapping to AR/AP/GL

Objective: Make bank statement lines readable and matchable to AR receipts, AP payments and GL entries.


| Rule ID     | Business Rule (What the rule does)                                                                                                                                                     | Example (Before → After)                                                                                                                                | Reason (Why this is important)                                                       | Comment (OpCo / Stakeholder) |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ | ---------------------------- |
| CASH-BS-001 | Clean up bank statement line descriptions: trim spaces, remove repeated punctuation, standardize spacing but preserve key identifiers (cheque numbers, UTRs, customer/supplier codes). | Before: “ NEFT CR UTR 12345-12345-001 // CUSTOMER ABC ” → After: “NEFT CR UTR 12345-12345-001 CUSTOMER ABC”.                                            | Improves readability and helps automated and manual matching during reconciliation.  |                              |
| CASH-BS-002 | Standardize debit/credit indicators and amount sign conventions so every line clearly shows whether it increases or decreases the bank balance.                                        | Some lines use DR/CR, others use +/−. After rule: all lines carry a normalized DR/CR flag and a consistent amount sign convention.                      | Prevents mistakes when analyzing cash movements and building reconciliation reports. |                              |
| CASH-BS-003 | Mark statement lines that clearly correspond to AR receipts or AP payments by using normalized references (invoice numbers, receipt numbers, cheque numbers, UTR, etc.).               | Bank line contains “SO-12345” and “Cust ABC” → matched to AR receipt for invoice SO-12345; line is tagged as “AR_RECEIPT” with a high confidence level. | Enables partial or full auto-reconciliation in Fusion, saving a lot of manual work.  |                              |


### 15.7 Fraud Control and Audit Trail

Objective: Make risky items visible and ensure that all important decisions and adjustments are traceable.


| Rule ID          | Business Rule (What the rule does)                                                                                                                                                     | Example (Before → After)                                                                                                                   | Reason (Why this is important)                                                                                  | Comment (OpCo / Stakeholder) |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| CASH-CONTROL-001 | Ensure voided/stopped/cancelled cheques or payments in legacy systems are clearly marked and not re-created as active payments in Fusion.                                              | Cheque 000123 is voided in legacy. After: recorded in history but flagged as VOIDED and excluded from the active payment load into Fusion. | Prevents accidental remaking of voided instruments and avoids duplicate or unauthorized payments after go-live. |                              |
| CASH-CONTROL-002 | Identify and flag unusual transactions (very large values, suspicious round figures, back-dated entries, etc.) for separate manual review before loading or approving reconciliations. | One cash withdrawal of 5,000,000 with minimal description is highlighted as “High-Risk” and reviewed/approved by Finance / Treasury.       | Supports fraud risk management, strengthens controls during the sensitive cutover period.                       |                              |
| CASH-CONTROL-003 | Maintain an audit trail of all normalization and mapping decisions for cash and bank data, including who approved adjustments and when.                                                | Opening balance adjustment of 10,000 on HDFC account is logged with reason, approver, date/time and reference to supporting documents.     | Gives auditors and management confidence that every change is traceable and justified.                          |                              |

Note: All Rule IDs above (CASH-BANK-xxx, CASH-OBAL-xxx, etc.) correspond 1:1 with more technical definitions and field mappings in the Developer Edition.
