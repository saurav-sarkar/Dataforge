---
title: "Module 6: Projects"
chapter: 7
module_id: "MOD-06"
module_name: "Projects"
rule_prefix: "PROJ"
rule_count: 14
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 7 — Module 6: Projects


### 7.1 Business Purpose of Project Master Normalization

Projects in Oracle Fusion (especially in Fusion Project Portfolio Management / PPM) are the backbone of:
- Tracking revenue and costs for customer projects.
- Internal initiatives (IT, Capex, R&D, transformation programs).
- Time entry and billing (for professional services and engineering teams).
- Asset capitalization and project-to-asset flows.
- Budgeting and forecasting (by project, program, or portfolio).

When project master data is inconsistent across OpCos and legacy systems, problems include:
- Duplicate projects for the same customer engagement.
- Inconsistent project names, codes, and structures (tasks/WBS).
- Wrong owning organization, BU, or legal entity.
- Misaligned dates and currencies (difficult to compare or roll up).
- Poor visibility of group-wide project pipeline and profitability.

This chapter describes, in business language, how Conversion team will normalize project data before loading into Oracle Fusion. The goal is to:
- Standardize project identity (numbers, names, customer link, OpCo).
- Normalize project structure (tasks, phases, WBS) enough for good reporting.
- Ensure key dates and currency information are consistent.
- Reduce duplicate or overlapping project entries across OpCos.

Each rule below includes a description, example, and business reason, plus a Comment column where OpCos and stakeholders can add notes, local exceptions, or approval comments. Technical details appear in the Developer Edition with the same Rule IDs (for example, PROJ-G-001).


### 7.2 How Oracle Fusion Thinks About Projects (Business View)

In Oracle Fusion PPM, a "Project" typically has:
- Project Number – Unique code used for transactions.
- Project Name – Human-friendly name.
- Project Type – Determines accounting behavior (Capex, Opex, Contract, Indirect, etc.).
- Owning Organization / Business Unit – Who owns and manages the project.
- Project Customer – For external/customer projects.
- Project Dates – Start date, finish date, close date.
- Currency – Project functional and billing currencies.
- Tasks / WBS – Breakdown into phases, tasks, and subtasks.
- Classifications – Project classifications, programs, and attributes.

Our normalization rules focus on getting these elements into a clean, consistent shape across all OpCos before we move them into Fusion.


### 7.3 Project Identity (Number, Name, Customer, OpCo)


| Rule ID    | Business Rule (What the rule does)                                                                                                                           | Example (Before → After)                                                                                                                            | Reason (Why this is important)                                                                                  | Comment (OpCo / Stakeholder) |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| PROJ-G-001 | Clean up project names by trimming spaces, removing duplicated punctuation, and standardizing basic patterns like customer name + project short description. | Before: "  ACME   Corp -  Plant Upgrade-Phase1  "<br>After:  "ACME Corp – Plant Upgrade Phase 1"                                                    | Clean project names make reports readable and reduce confusion when multiple OpCos work with the same customer. |                              |
| PROJ-G-002 | Ensure each project has a unique internal Project Number in Fusion, and treat legacy project numbers as separate reference fields with an OpCo indicator.    | Example: ATS legacy project "ATS-PRJ-1001"; Dorse legacy project "PRJ-1001".<br>Both stored as legacy references, not as the Fusion Project Number. | Prevents clashes when multiple systems have used the same project code pattern.                                 |                              |
| PROJ-G-003 | Link each external project to a normalized customer entity (from Customer Master) instead of free-text customer names.                                       | Before: Project Customer="ACME CORP" (spelled differently in each OpCo).<br>After:  Project Customer refers to normalized ACME customer record.     | Ensures project revenue and costs roll up correctly by customer across OpCos.                                   |                              |
| PROJ-G-004 | Record and standardize the owning OpCo and Business Unit for each project.                                                                                   | Example: Owning OpCo="ATS"; Owning BU="ATS US Projects".                                                                                            | Clear ownership drives correct costing, approvals, and reporting by OpCo/BU.                                    |                              |


### 7.4 Project Structure (Type, Tasks, WBS)


| Rule ID         | Business Rule (What the rule does)                                                                                                                                     | Example (Before → After)                                                                            | Reason (Why this is important)                                                                              | Comment (OpCo / Stakeholder) |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- | ---------------------------- |
| PROJ-STRUCT-001 | Normalize project types into a standard set aligned with Fusion (e.g., Capital, Contract, Indirect, Internal).                                                         | Before: Types like "Capex", "Capital", "Project-Cap".<br>After:  Project Type="Capital" (standard). | Project type drives accounting behavior and must be controlled.                                             |                              |
| PROJ-STRUCT-002 | Ensure that each project has at least one top-level task that represents the overall project, with child tasks used for phases or major deliverables where applicable. | Example: Task 1.0 "Overall Project" with subtasks 1.1 "Design", 1.2 "Construction".                 | A minimal structured WBS improves cost tracking and progress reporting without over-complicating the model. |                              |
| PROJ-STRUCT-003 | Clean and standardize task names and numbers (no duplicated punctuation, consistent numbering patterns).                                                               | Before: "1-  Design--Phase".<br>After:  "1.0 Design Phase".                                         | Consistent task naming makes project reports and timesheet entry more user-friendly.                        |                              |


### 7.5 Dates, Currency, and Financial Controls


| Rule ID      | Business Rule (What the rule does)                                                                                                         | Example (Before → After)                                                                                                   | Reason (Why this is important)                                                               | Comment (OpCo / Stakeholder) |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- | ---------------------------- |
| PROJ-FIN-001 | Normalize key project dates (start, finish, close) into MM/DD/YYYY format for Fusion-facing outputs and check basic logical consistency.   | Before: Start="2024-03-01", Finish="01-08-2024".<br>After:  Start="03/01/2024", Finish="08/01/2024" (and Finish >= Start). | Dates are central for planning, billing, and reporting; inconsistent formats lead to errors. |                              |
| PROJ-FIN-002 | Standardize project functional currency and, where needed, billing currency, using ISO currency codes (USD, CAD, INR, etc.).               | Before: Currency="US Dollars" or "Rs".<br>After:  Currency="USD" or "INR".                                                 | Consistent currency codes are essential for multi-currency reporting and conversions.        |                              |
| PROJ-FIN-003 | Flag projects where financial control attributes are missing or inconsistent (for example, missing project type, owning org, or currency). | Example: A revenue project without customer or currency set is flagged for review.                                         | Avoids loading incomplete projects that cannot be used for billing or cost collection.       |                              |


### 7.6 Cross-OpCo Project Alignment


| Rule ID        | Business Rule (What the rule does)                                                                                                                                                   | Example (Before → After)                                                                                                          | Reason (Why this is important)                                                             | Comment (OpCo / Stakeholder) |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ | ---------------------------- |
| PROJ-XOPCO-001 | Identify projects that are actually the same customer engagement spanning multiple OpCos and link them through a common group project key or program ID.                             | Example: ATS project "ACME Plant Upgrade" and Dorse project "ACME Upgrade Phase 1" linked to group program "ACME Global Upgrade". | Improves visibility of group-wide initiatives while allowing local execution in each OpCo. |                              |
| PROJ-XOPCO-002 | Where OpCos have separate internal tracking codes for the same program, keep them as separate projects in Fusion but record the cross-linking relationship in a dedicated attribute. | Example: Two local projects share a common "Group Program ID" attribute.                                                          | Supports consolidated reporting without forcing an artificial single project.              |                              |


### 7.7 Duplicate and Overlapping Projects


| Rule ID       | Business Rule (What the rule does)                                                                                                               | Example (Before → After)                                                                                          | Reason (Why this is important)                                                                              | Comment (OpCo / Stakeholder) |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- | ---------------------------- |
| PROJ-DUPE-001 | Use normalized project name, customer, dates, and OpCo to flag potential duplicate or overlapping projects.                                      | Example: Two projects named "ACME Fan Upgrade" starting within 2 weeks of each other for the same customer.       | Helps avoid double-counting or splitting what should be a single project/engagement.                        |                              |
| PROJ-DUPE-002 | Route potential duplicates to PMO / finance / business owners for review and decision (merge, close one, or keep both with a clear explanation). | Example: System suggests merging two small overlapping projects; PMO decides whether they should remain separate. | Project consolidation decisions impact revenue, costing, and forecasting and must be owned by the business. |                              |
