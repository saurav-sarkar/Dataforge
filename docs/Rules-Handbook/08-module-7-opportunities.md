---
title: "Module 7: Opportunities"
chapter: 8
module_id: "MOD-07"
module_name: "Opportunities"
rule_prefix: "OPP"
rule_count: 16
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 8 — Module 7: Opportunities


### 8.1 Business Purpose of Opportunity Normalization

Opportunities (sales pipeline records) connect Marketing → Sales → Projects / Orders → Revenue. In Oracle Fusion Sales / CX (and integrated PPM/ERP), opportunities drive:
- Pipeline visibility and forecasting (by OpCo, BU, region, product, customer).
- Sales performance and incentive calculations.
- Handover from sales to project execution or order booking.
- Strategic planning (win/loss analysis, hit rates, pricing patterns).

When opportunity data is inconsistent across OpCos and legacy systems, the group faces problems like:
- Inflated or double-counted pipeline (duplicate opportunities for the same deal).
- Misaligned stages and probabilities (each OpCo using its own scale).
- Inconsistent amounts, currencies, and close dates.
- Poor linkages to customer master, items, and projects.

This chapter explains, in simple English, how Conversion team will normalize opportunity data before loading into Oracle Fusion. The goal is to:
- Ensure opportunity records are clean, deduplicated, and consistently structured.
- Align sales stages and probabilities across OpCos.
- Standardize amounts, currencies, and dates.
- Link opportunities correctly to customers, contacts, items, OpCos, and (where relevant) projects.

Each rule below describes what the rule does, gives an example (before → after), explains the business reason, and leaves a Comment column for OpCos and stakeholders to capture feedback or exceptions. The corresponding technical implementation details live in the Developer Edition using the same Rule IDs (for example, OPP-G-001).


### 8.2 How Oracle Fusion Thinks About Opportunities (Business View)

In Oracle Fusion Sales / CX, an "Opportunity" typically has:
- Opportunity Name and Number.
- Customer / Account and Contact.
- Sales Stage and Probability.
- Expected Close Date.
- Primary Salesperson and Sales Team.
- Amount (Revenue), Currency, and sometimes split by products / lines.
- Source (Lead, Campaign, Referral, etc.).
- Links to quotes, orders, or projects once the deal progresses.

Our normalization rules focus on:
- Identity (opportunity name, number, customer, OpCo).
- Sales structure (stage, probability, owner, territory/OpCo).
- Financials (amount, currency, dates).
- Duplicates and overlaps across OpCos.


### 8.3 Opportunity Identity (Number, Name, Customer, OpCo)


| Rule ID   | Business Rule (What the rule does)                                                                                                                                   | Example (Before → After)                                                                                                                                       | Reason (Why this is important)                                                                 | Comment (OpCo / Stakeholder) |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | ---------------------------- |
| OPP-G-001 | Clean up opportunity names by trimming spaces, removing duplicate punctuation, and following a simple pattern like: <Customer> – <Short Description> where possible. | Before: "  ACME   -  Retrofit Fan Upgrade opp  "<br>After:  "ACME – Retrofit Fan Upgrade"                                                                      | Clear, consistent opportunity names make reporting and deduplication much easier across OpCos. |                              |
| OPP-G-002 | Ensure each opportunity in Fusion has a unique internal Opportunity Number; legacy opportunity IDs from each OpCo are stored separately with an OpCo indicator.      | Example: ATS legacy opp "ATS-OPP-001", Dorse legacy opp "OPP-001".<br>Both stored as legacy references, not as the Fusion Opportunity Number.                  | Prevents ID clashes and keeps a clear audit trail back to legacy CRM/Excel systems.            |                              |
| OPP-G-003 | Link each opportunity to a normalized customer (from Customer Master) and, where possible, to a primary contact person.                                              | Before: Customer="ACME CORPORATION" (free text).<br>After:  Customer is a reference to normalized "ACME Corporation" in Customer Master, with a named contact. | Ensures pipeline and revenue are rolled up correctly by customer and contact across all OpCos. |                              |
| OPP-G-004 | Capture owning OpCo and sales organization / BU for each opportunity in a standardized way.                                                                          | Example: Owning OpCo="ATS"; Sales BU="ATS US Sales".                                                                                                           | Makes it clear which entity owns the opportunity and simplifies OpCo-wise forecasting.         |                              |


### 8.4 Sales Stage, Probability, and Ownership


| Rule ID       | Business Rule (What the rule does)                                                                                                                           | Example (Before → After)                                                                                                                   | Reason (Why this is important)                                                         | Comment (OpCo / Stakeholder) |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------- | ---------------------------- |
| OPP-STAGE-001 | Normalize legacy sales stages from different OpCos into a standard stage model (for example: Qualify, Develop, Propose, Negotiate, Closed Won, Closed Lost). | Before: "Prospecting", "RFQ", "Offer sent".<br>After:  Stages mapped into Qualify / Develop / Propose / Negotiate as per harmonized model. | Without a common stage model, group-level pipeline views and forecasts are unreliable. |                              |
| OPP-STAGE-002 | Align stage probabilities to the standard model so that similar stages have similar probabilities across OpCos.                                              | Example: Local "Offer Sent" → Global Stage "Propose" with probability=50%.                                                                 | Supports consistent forecast calculations and comparison across OpCos.                 |                              |
| OPP-STAGE-003 | Ensure each opportunity has a clearly identified primary salesperson and sales owner (person or team).                                                       | Example: Primary Salesperson="John Doe"; Sales Team includes other contributors.                                                           | Ownership clarity is key for accountability, follow-up, and incentive calculations.    |                              |


### 8.5 Opportunity Amount, Currency, and Dates


| Rule ID     | Business Rule (What the rule does)                                                                                                                                                                             | Example (Before → After)                                                                                                                  | Reason (Why this is important)                                                | Comment (OpCo / Stakeholder) |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- | ---------------------------- |
| OPP-FIN-001 | Normalize opportunity amount fields to numeric values and, if multiple currencies are used, convert or classify them to a reporting currency as per group strategy.                                            | Before: Amount="USD 1,000,000" or "1 Cr".<br>After:  Amount=1000000; Currency="USD" (and separate reporting currency amount if required). | Clean numeric amounts are essential for forecasting and financial planning.   |                              |
| OPP-FIN-002 | Standardize currency codes to ISO codes (USD, CAD, INR, GBP, etc.), aligned with the ledger or BU settings.                                                                                                    | Before: Currency="US Dollars", "Rs", or "Pounds".<br>After:  Currency="USD", "INR", "GBP".                                                | Ensures comparability and correct conversions in multi-currency environments. |                              |
| OPP-FIN-003 | Normalize key dates (Created Date, Expected Close Date, Actual Close Date) into MM/DD/YYYY format for Fusion-facing outputs and perform basic logical checks (for example, close date not before create date). | Before: Close="2025-01-15" or "15-01-2025".<br>After:  "01/15/2025" (and validated against create date).                                  | Date consistency is crucial for age analysis and forecast timings.            |                              |


### 8.6 Linkages to Items, Projects, and Orders


| Rule ID      | Business Rule (What the rule does)                                                                                                                 | Example (Before → After)                                                                                                                        | Reason (Why this is important)                                                        | Comment (OpCo / Stakeholder) |
| ------------ | -------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | ---------------------------- |
| OPP-LINK-001 | Where product / item information exists, map it to the normalized Item Master or Product catalog instead of free-text line descriptions only.      | Before: Line="Custom fan size 42" free text.<br>After:  Linked to a known item or configured product where feasible, with free-text supplement. | Improves pipeline analysis by product, category, and margin.                          |                              |
| OPP-LINK-002 | For project-based opportunities, capture a potential or target project type and (if known) a project/program reference.                            | Example: Opportunity marked as "Project-based", with target project type="Contract" and link to program="ACME-2025 Upgrades".                   | Smooths the transition from opportunity to project creation and financial planning.   |                              |
| OPP-LINK-003 | If the opportunity is already linked to a quote or order in a legacy system, keep that reference in separate fields so it can be reconciled later. | Example: Legacy Quote="Q-2025-0123" stored in a "Legacy Quote ID" field.                                                                        | Helps ensure the same deal is not booked twice in Fusion and supports reconciliation. |                              |


### 8.7 Duplicate and Cross-OpCo Opportunities


| Rule ID      | Business Rule (What the rule does)                                                                                               | Example (Before → After)                                                                                                   | Reason (Why this is important)                                                                        | Comment (OpCo / Stakeholder) |
| ------------ | -------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- | ---------------------------- |
| OPP-DUPE-001 | Use normalized opportunity name, customer, close date window, amount band, and OpCo to flag potential duplicate opportunities.   | Example: Two opportunities "ACME Fan Retrofit" at similar values, for the same customer, closing in the same quarter.      | Reduces double-counting of pipeline and avoids duplicate work on the same deal.                       |                              |
| OPP-DUPE-002 | Flag opportunities where multiple OpCos may be bidding separately for the same group-level opportunity and mark them as related. | Example: ATS and Dorse both pursuing different scopes for ACME's plant; both flagged as related under a group opportunity. | Improves group-level visibility and coordination, while allowing OpCos to track their own components. |                              |
| OPP-DUPE-003 | Route suspected duplicates or overlaps to sales leadership / PMO for review and decision (merge, link, or keep separate).        | Example: System suggests that two opportunities look identical; sales decides if they represent one or multiple deals.     | Ensures human oversight of commercial decisions while still leveraging automated detection.           |                              |
