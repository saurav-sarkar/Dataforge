---
title: "Module 3: Supplier Master"
chapter: 4
module_id: "MOD-03"
module_name: "Supplier Master"
rule_prefix: "SUPP"
rule_count: 19
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 4 — Module 3: Supplier Master


### 4.1 Business Purpose of Supplier Master Normalization

The Supplier Master is the backbone for all purchasing and accounts payable (AP) activities in Oracle Fusion. It drives Purchase Orders, Goods Receipts, Invoices, Payments, Withholding Tax, and statutory reporting. If supplier data is inconsistent across OpCos, the group faces risks such as:
- Paying the same supplier multiple times under different names.
- Invoices failing due to invalid tax or bank details.
- Incorrect 1099 / TDS / Withholding Tax reporting.
- Poor visibility of group-wide spend per supplier.

This chapter explains, in simple business language, the rules that Conversion team will use to clean and normalize Supplier Master data before loading it into Oracle Fusion. The goal is to:
- Make sure the same supplier looks the same across all OpCos.
- Reduce duplicate supplier records.
- Improve payment accuracy and compliance.
- Align legacy supplier data to how Oracle Fusion expects supplier structures to be set up.

For each rule, a Reason column explains why it exists, and a Comment column is provided for OpCos and stakeholders to record feedback, local exceptions, or approvals. Technical implementation details are documented in the Developer Edition under the same Rule IDs (e.g., SUPP-G-001).


### 4.2 How Oracle Fusion Thinks About Suppliers (Business View)

In Oracle Fusion, a "Supplier" is also not just a single flat record. It is split into several layers:
- Party (Who) — The legal entity or organization (e.g., "XYZ Bearings GmbH").
- Supplier (Commercial Identity) — The party as a supplier to the enterprise.
- Supplier Site (Where) — Locations for ordering and payment (e.g., HQ, Plant, Shared Service Center).
- Site Usage (What For) — How each site is used: Purchasing, Pay, RFQ, etc.
- Bank Accounts & Payment Methods — Where and how payments are sent.

Our rulebook focuses on making sure that, across all OpCos, the same real-world supplier ends up as:
- One Party in Fusion where appropriate,
- A Supplier entity with standard naming and numbering,
- One or more Supplier Sites (e.g., multiple plants or billing centers),
- Clean and validated bank, tax, and contact details.


### 4.3 Global Rules for Supplier Names & Identity

These rules apply to all suppliers from all OpCos. They standardize supplier naming so that group-wide spend and risk can be viewed clearly.


| Rule ID    | Business Rule (What the rule does)                                                                                                                                             | Example (Before → After)                                                                         | Reason (Why this is important)                                                                                                       | Comment (OpCo / Stakeholder) |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------- |
| SUPP-G-001 | Remove extra spaces, leading/trailing spaces, and duplicate punctuation from the supplier name.                                                                                | Before: "  XYZ   Bearings,, GmbH  "<br>After:  "XYZ Bearings, GmbH"                              | Without basic cleanup, the same supplier can appear under many slightly different names, making reporting and control difficult.     |                              |
| SUPP-G-002 | Store a clean internal version of the supplier name (Supplier Search Name) in a consistent format for matching and deduplication, while preserving the original for reference. | Legacy: "X.Y.Z. Bearings Co (Europe)"<br>Search Name: "XYZ BEARINGS CO EUROPE"                   | A normalized search name allows us to identify the same supplier across OpCos even when the legacy names are messy or abbreviated.   |                              |
| SUPP-G-003 | Standardize legal suffixes (Ltd, Limited, LLC, Inc, GmbH, S.A., Pvt Ltd, etc.) but do not remove them.                                                                         | Before: "XYZ Bearings Gesellschaft mit beschränkter Haftung"<br>After:  "XYZ Bearings GmbH"      | Legal suffixes are important for contracts and legal documents. They must be present but standardized to avoid duplicate variations. |                              |
| SUPP-G-004 | Normalize the internal matching version of the name to a consistent case (usually UPPER CASE), even if the display name uses Title Case.                                       | Stored for matching: "XYZ BEARINGS GMBH"<br>Displayed: "XYZ Bearings GmbH"                       | Consistent case inside the engine is critical for reliable fuzzy matching and deduplication across systems.                          |                              |
| SUPP-G-005 | Ensure that each supplier is linked to a stable internal consolidated key that ties together all legacy IDs for that supplier.                                                 | Example: A consolidated ID like "SUPP_CONSOL_000045" linked to legacy codes from multiple OpCos. | This prevents the same supplier being accidentally loaded as multiple distinct suppliers in Fusion.                                  |                              |


### 4.4 Supplier Numbers and Codes

Supplier numbering must be stable and traceable across the group. Legacy supplier numbers are often reused or overlap across OpCos, so they cannot be used as-is in Fusion without risk.


| Rule ID    | Business Rule                                                                                                                                                 | Example (Before → After)                                                                           | Reason                                                                                                             | Comment |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ | ------- |
| SUPP-G-010 | Preserve legacy supplier numbers in a dedicated "Legacy Supplier Number" field with an OpCo indicator, instead of reusing them as the Fusion supplier number. | Legacy: OpCo=ATS, Vendor#=V0001<br>Fusion: Supplier Number="20000045"; Legacy Supplier="ATS:V0001" | Reusing legacy numbers directly can cause duplicates and conflicts when multiple OpCos are merged into one system. |         |
| SUPP-G-011 | Fusion supplier numbers follow a single group-wide numbering pattern (for example, numeric-only, fixed length, or a specific prefix).                         | Example: 8–10 digit numeric supplier numbers, auto-generated by Fusion or by rule.                 | Consistent numbering makes it easier to operate and integrate with other systems (AP automation, banks, etc.).     |         |
| SUPP-G-012 | Where needed, maintain an OpCo-specific supplier code as a separate attribute (e.g., "OpCo Supplier Code").                                                   | Example: "DORSE-SUP-000123" stored in a dedicated field.                                           | Allows OpCos to keep familiar identifiers for local reporting without compromising the central supplier number.    |         |


### 4.5 Tax & Statutory Registration Numbers

Supplier tax registration information is critical for compliance (GST/VAT, TDS/Withholding, 1099, etc.). Errors here can lead to penalties, blocked invoices, or incorrect tax reporting.


| Rule ID      | Business Rule                                                                                                                     | Example (Before → After)                                                       | Reason                                                                                                        | Comment |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------- | ------- |
| SUPP-TAX-001 | Store tax registration numbers in a normalized internal format (no spaces, no dashes), and keep the original value for reference. | Before: "DE 123 456 789"<br>After internal: "DE123456789"                      | A normalized format makes it easier to validate and match, while keeping the original preserves auditability. |         |
| SUPP-TAX-002 | Apply basic pattern validation per country (length, structure) and flag registrations that do not match expected patterns.        | Example: EU VAT, Indian GSTIN, US EIN/TIN formats.                             | Pattern validation catches clearly incorrect tax IDs early so business can review and correct them.           |         |
| SUPP-TAX-003 | Do not auto-correct or guess tax numbers. Invalid or suspicious numbers must be flagged and sent for review.                      | Example: A GSTIN with 12 characters instead of 15 is flagged "Invalid Format". | Tax IDs are legally sensitive. Human review is required before any correction.                                |         |


### 4.6 Bank Accounts and Payment Methods (Business View)

Bank and payment data are highly sensitive. They must be clean, validated where possible, and protected. Incorrect bank details can cause payment failures, delays, or misdirected funds.


| Rule ID       | Business Rule                                                                                                                                          | Example (Before → After)                                                                                                                         | Reason                                                                                         | Comment |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------- | ------- |
| SUPP-BANK-001 | Store bank account numbers and routing/IFSC/IBAN codes in separate, clearly labeled fields. Do not mix them in one text field.                         | Before: "IBAN: DE89 3704 0044 0532 0130 00, BIC: COBADEFFXXX" in one free-text field.<br>After: IBAN="DE89370400440532013000", BIC="COBADEFFXXX" | Separating these values makes it possible to validate them and integrate with payment systems. |         |
| SUPP-BANK-002 | Normalize country-specific bank formats (e.g., IBAN for EU, IFSC+Account for India) and perform basic pattern checks.                                  | Example: IBAN length and structure verified; Indian IFSC length and alphanumeric pattern checked.                                                | Reduces failed payments and simplifies integration with banks and payment gateways.            |         |
| SUPP-BANK-003 | Do not carry bank details from legacy systems where ownership is unclear or the data is incomplete; flag such suppliers for bank detail re-onboarding. | Example: Missing IBAN for EU supplier → mark as "Bank Details to be Confirmed".                                                                  | Ensures that payments are not attempted to unverified or incomplete bank accounts.             |         |


### 4.7 Contact Details and Ordering/Remittance Channels

Supplier contact details (emails, phone numbers, websites) are used for RFQs, POs, invoice follow-up, and payment queries. These must be usable and well-structured.


| Rule ID       | Business Rule                                                                                             | Example (Before → After)                                                        | Reason                                                                               | Comment |
| ------------- | --------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ | ------- |
| SUPP-COMM-001 | Clean up email addresses, remove extra spaces, and standardize to a consistent format (lowercase domain). | Before: " AP@XYZ-BEARINGS.COM  "<br>After:  "AP@xyz-bearings.com"               | Supports reliable communication and reduces bounce rates.                            |         |
| SUPP-COMM-002 | Separate general contact emails (e.g., info@) from AP-specific emails (e.g., invoices@) where possible.   | Example: AP Email="ap@xyz-bearings.com", General Email="info@xyz-bearings.com". | Ensures that invoices and payment communication go to the right mailbox.             |         |
| SUPP-COMM-003 | Normalize phone numbers to a standard format with country code where possible, similar to Customer rules. | Before: "(044) 2345 6789"<br>After:  "+914423456789" (or agreed group standard) | Reliable phone formats support follow-up and integration with telephony/CRM systems. |         |


### 4.8 Duplicate Suppliers and Consolidation (Business View)

Different OpCos often have the same supplier set up with different names, tax IDs, or bank details. Conversion team will surface these as potential duplicates so that the group can decide whether to consolidate them into a single group-wide supplier in Fusion.


| Rule ID       | Business Rule                                                                                                                           | Example                                                                                                 | Reason                                                                                              | Comment |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- | ------- |
| SUPP-DUPE-001 | Use a combination of normalized supplier name, tax registration, and bank country to identify strong duplicate candidates across OpCos. | Example: "XYZ Bearings GmbH" in one OpCo and "X.Y.Z. Bearings" in another with same VAT ID and country. | This multi-factor approach avoids relying only on name, which can be misleading.                    |         |
| SUPP-DUPE-002 | Flag duplicates for review by Procurement/AP and data governance teams; do not automatically merge supplier records.                    | Example: System suggests consolidation with match score 0.93; human reviews and approves/rejects.       | Supplier consolidation affects contracts, pricing, and payment history. It must be business-driven. |         |
