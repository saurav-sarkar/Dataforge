---
title: "Module 2: Customer Master"
chapter: 3
module_id: "MOD-02"
module_name: "Customer Master"
rule_prefix: "CUST"
rule_count: 16
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 3 — Module 2: Customer Master


### 3.1 Business Purpose of Customer Master Normalization

The Customer Master is one of the most critical data objects in Oracle Fusion. It is used by Sales, Receivables (AR), Tax, Credit, Collections, and Reporting. If customer data is inconsistent across OpCos, the same real-world customer can appear many times under slightly different names, addresses, and codes.

This chapter explains, in simple language, the rules that Conversion team will use to clean and normalize customer data before loading it into Oracle Fusion. The goal is to:
- Make sure the same customer looks the same across all OpCos.
- Reduce duplicate customer records.
- Improve invoice accuracy, collections, and customer analytics.
- Align legacy data to how Oracle Fusion expects customer structures to be set up.

For each rule, there is a Reason column to explain why the rule exists, and a Comment column where OpCos and stakeholders can record feedback, exceptions, or local requirements. Technical details for these rules can be found in the Developer Edition under the same Rule IDs (e.g., CUST-G-001).


### 3.2 How Oracle Fusion Thinks About Customers (Business View)

In Oracle Fusion, a "Customer" is not just a single flat record. At a high level, it is split into:
- Party (Who) — The legal entity or organization (e.g., "ABC Manufacturing Inc.").
- Customer Account (Commercial Relationship) — How we do business with that party (e.g., credit terms, currency).
- Customer Sites (Where) — Physical or mailing locations (Bill-to, Ship-to, etc.).
- Site Uses (What For) — The specific use of each site (Bill-to, Ship-to, Sold-to, Deliver-to, etc.).

Our rulebook focuses on making sure that, across all OpCos, the same real-world organization ends up as:
- One Party in Fusion (where possible),
- With one or more Customer Accounts (if needed),
- With multiple Sites and Site Uses as required for invoicing and shipping.


### 3.3 Global Rules for Customer Names & Identity

These rules apply to all customer records from all OpCos, regardless of country. They focus on how the customer name and unique identifiers are cleaned and standardized.


| Rule ID    | Business Rule (What the rule does)                                                                                                                            | Example (Before → After)                                                                    | Reason (Why this is important)                                                                                                                                                | Comment (OpCo / Stakeholder)                             |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| CUST-G-001 | Remove extra spaces, leading/trailing spaces, and duplicate punctuation from the customer name.                                                               | Before: "  ABC   Manufacturing,, Inc.  "<br>After:  "ABC Manufacturing, Inc."               | Extra spaces and strange punctuation cause the same customer to appear different across systems. Cleaning this up makes matching and reporting more reliable.                 |                                                          |
| CUST-G-002 | Store a clean version of the customer name for searching and matching (Search Name), while preserving the original legacy name for audit/reference.           | Legacy: "ABC Mfg Co (North Division)"<br>Search Name: "ABC MANUFACTURING CO NORTH DIVISION" | Sometimes OpCos use local abbreviations or comments in the name field. A separate Search Name lets us standardize for matching while keeping the original text for reference. |                                                          |
| CUST-G-003 | Standardize common legal suffixes (Inc, Ltd, LLC, Pvt Ltd, GmbH, etc.) in a consistent way, but do not remove them.                                           | Before: "ABC Manufacturing incorporated"<br>After:  "ABC Manufacturing Inc"                 | Legal suffixes matter, but there should be one standard way of writing them to avoid duplicates like "ABC Manufacturing Inc." vs "ABC Manufacturing Incorporated".            | Would need index of common approved suffixes             |
| CUST-G-004 | Normalize case for the internal matching version of the customer name (usually UPPER CASE), even if the display name is in Title Case.                        | Stored (match): "ABC MANUFACTURING INC"<br>Displayed: "ABC Manufacturing Inc"               | Using one consistent case internally makes it easier to match records from different OpCos and systems.                                                                       |                                                          |
| CUST-G-005 | Ensure each customer has at least one stable internal key that links all legacy records (for example, a Consolidated Customer ID or a mapping to legacy IDs). | Example: A consolidated ID like "CUST_CONSOL_000123" linked to multiple legacy IDs.         | Without a consolidated key, the same customer loaded from multiple OpCos can become multiple parties or accounts in Fusion. A stable internal key reduces this risk.          | Should provide standard format for Air “Consolidated ID” |


### 3.4 Customer Numbers and Codes

Customer numbers are often different in each legacy system. This section covers how we treat legacy numbers, new Fusion customer numbers, and any OpCo-specific codes.


| Rule ID    | Business Rule                                                                                                                                                                       | Example (Before → After)                                                                                 | Reason                                                                                                                                                        | Comment |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| CUST-G-010 | Preserve legacy customer numbers in a dedicated "Legacy Customer Number" field with an OpCo indicator, instead of trying to reuse them directly as the main Fusion customer number. | Legacy: OpCo=Airetech, Cust#=C1234<br>Fusion: Customer Number="10000123", Legacy Number="AIRETECH:C1234" | Direct reuse of legacy numbers can cause conflicts between OpCos and restrict numbering rules in Fusion. Preserving them separately still keeps traceability. |         |
| CUST-G-011 | Fusion customer numbers follow a single numbering scheme agreed at the group level (for example, numeric-only or prefixed by region).                                               | Example: 8-digit numeric codes starting from 10000000.                                                   | A single numbering pattern avoids confusion and makes it easier to onboard new OpCos or systems in future.                                                    |         |
| CUST-G-012 | Where required, maintain an OpCo-specific code or short name in a separate attribute (e.g., "OpCo Customer Code").                                                                  | Example: OpCo Code="ATS-CUST-00123" stored in a dedicated field.                                         | This allows OpCos to retain familiar identifiers without polluting the core Fusion customer number.                                                           |         |


### 3.5 Tax Registration & Legal Identifiers (Business View)

Many customers have tax registration numbers (GST, VAT, PAN, EIN, etc.) that must be captured correctly for tax, invoicing, and compliance. Poor quality here can cause serious financial and legal issues.


| Rule ID      | Business Rule                                                                                                                | Example (Before → After)                                                                      | Reason                                                                                                       | Comment |
| ------------ | ---------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ | ------- |
| CUST-TAX-001 | Store tax registration numbers without spaces or dashes in the internal format, but allow formatted display where needed.    | Before: "12-3456789" (US EIN)<br>After internal: "123456789"                                  | Standardizing the internal storage makes it easier to validate and match tax numbers from different sources. |         |
| CUST-TAX-002 | Where possible, validate tax numbers against known patterns (length, allowed characters) per country.                        | Example: Indian GSTIN must be 15 characters, alphanumeric, with specific structure.           | Basic pattern checks catch obvious errors early (for example, truncated or malformed numbers).               |         |
| CUST-TAX-003 | Do not silently change tax numbers; if a tax number looks invalid, flag it for review and keep the original value for audit. | Example: GSTIN fails pattern check → mark as "Invalid Format" but keep value in source field. | Tax identifiers are sensitive. Business needs to review and fix them; we should not guess corrections.       |         |


### 3.6 Contact Details (Phone, Email, Website)

Contact details must be clean and consistent to support communication, dunning, collections, and CRM analytics. These rules apply to primary contact channels stored against the customer.


| Rule ID       | Business Rule                                                                                                                                       | Example (Before → After)                                                                  | Reason                                                                                                 | Comment |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ | ------- |
| CUST-COMM-001 | Trim extra spaces from email addresses and convert the domain part to lower case.                                                                   | Before: " AR@EXAMPLE.COM  "<br>After:  "AR@example.com"                                   | Email systems treat the domain as case-insensitive; a standardized form reduces duplicates and errors. |         |
| CUST-COMM-002 | Where country information is known, store phone numbers in an internationally recognizable format with country code where possible (e.g., +1, +91). | Before: "(206) 555-1234"<br>After:  "+12065551234" (or as per agreed format)              | A consistent phone format is important for integration with telephony systems and duplicate detection. |         |
| CUST-COMM-003 | Remove obvious non-phone content from phone fields (for example, "ask for John" comments). Move such text to a notes field where needed.            | Before: "+12065551234 (ask for John)"<br>After: Phone="+12065551234"; Note="ask for John" | Keeps phone fields machine-usable while preserving helpful comments in a proper place.                 |         |


### 3.7 Duplicate Customers and Consolidation (Business View)

Because data is coming from multiple OpCos and legacy systems, the same customer may appear many times. Conversion team will help identify potential duplicates so that we can consolidate them in Fusion where appropriate.


| Rule ID       | Business Rule                                                                                                                                   | Example                                                                                                   | Reason                                                                                                       | Comment |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ | ------- |
| CUST-DUPE-001 | Use a combination of normalized customer name, tax registration, and standardized address to identify strong candidate duplicates across OpCos. | Example: "ABC Manufacturing Inc" in one OpCo and "ABC Mfg. Inc." in another with same tax ID and address. | A multi-factor approach reduces false matches and helps us identify true group-wide customers.               |         |
| CUST-DUPE-002 | Flag duplicates for business review; do not automatically merge customers without explicit approval and a clear consolidation design.           | Example: Two records flagged as 0.95 match score → sent to data steward for decision.                     | Customer consolidation has commercial, legal, and operational implications. Business must remain in control. |         |
