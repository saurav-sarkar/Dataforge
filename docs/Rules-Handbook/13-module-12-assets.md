---
title: "Module 12: Assets"
chapter: 13
module_id: "MOD-12"
module_name: "Assets"
rule_prefix: "ASSET"
rule_count: 18
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 13 — Module 12: Assets


### 13.1 Business Purpose of Asset Normalization

Fixed Assets in Oracle Fusion Assets represent long‑term resources such as plants, machinery, vehicles, IT equipment, tools, and leasehold improvements. Clean, standardized asset data is critical for:
- Accurate depreciation and financial reporting (P&L, balance sheet, fixed asset register).
- Statutory, tax, and audit compliance in each country.
- Insurance coverage, physical verification, and asset tagging.
- Project capitalization and cost control.

In the current landscape, each of the 8 OpCos may maintain asset information differently — separate spreadsheets, local ERPs, FA subledgers, or manually maintained lists. Typical issues include:
- Duplicate or partially duplicated assets under slightly different names.
- Inconsistent capitalization dates, useful life, and depreciation methods.
- Missing or incorrect asset locations, cost centers, and custodians.
- Poor linkage between AP invoices, projects, and the resulting assets.

This chapter explains, in simple English, how Conversion team will normalize Asset data before loading into Oracle Fusion Assets. The goals are to:
- Standardize asset identifiers and descriptions across OpCos.
- Harmonize asset categories, books, useful lives, and depreciation rules.
- Ensure asset cost and accumulated depreciation tie back to AP/PO/Project sources.
- Provide clean locations, custodians, and tags for physical control.
- Reduce duplicates, obsolete records, and inconsistencies in the asset register.

Each rule includes a description, a Before → After example, and a business reason, plus a Comment column for OpCo/stakeholder feedback. Technical details for implementation live in the Developer Edition using the same Rule IDs (for example, ASSET-G-001).


### 13.2 How Oracle Fusion Thinks About Assets (Business View)

In Oracle Fusion Assets, an Asset typically has:
- Identity: Asset Number, Description, Tag Number, Serial Number, Asset Type.
- Books & Categories: Corporate book, tax books, asset category (e.g., Buildings, Vehicles, IT Equipment).
- Cost & Depreciation: Original cost, additions, adjustments, accumulated depreciation, NBV, useful life.
- Location & Ownership: Asset location, cost center, owner/custodian, company/legal entity.
- Source Links: AP invoices, POs, Projects, manual journals.
- Status & Lifecycle: In service, CIP (Construction in Progress), retired, sold, transferred.

Our normalization rules are designed so that, after conversion, each OpCo sees a single, consistent asset register in Fusion, while still allowing drill‑back to the original OpCo‑specific identifiers and histories.


### 13.3 Asset Identity (Asset Number, Description, Tag)


| Rule ID     | Business Rule (What the rule does)                                                                                                                                                                                      | Example (Before → After)                                                                                                                                                        | Reason (Why this is important)                                                                          | Comment (OpCo / Stakeholder) |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | ---------------------------- |
| ASSET-G-001 | Clean up asset descriptions by trimming spaces, fixing repeated punctuation, and standardizing basic naming patterns (e.g., "Plant 3 Compressor 1"). Do not remove meaningful local labels (Plant names, Line numbers). | Before: "  COMPRESSOR -  PLANT-3  #1  "<br>After:  "Compressor - Plant 3 #1"                                                                                                    | Improves readability and allows search, grouping, and reporting by wording patterns.                    |                              |
| ASSET-G-002 | Assign each asset a unique internal Asset Number in Fusion, while preserving legacy asset numbers from each OpCo as separate reference fields with OpCo indicators.                                                     | Example: ATS legacy asset "ATS-FA-000123", Dorse legacy asset "FA123".<br>Both stored as legacy references; Fusion Asset Number follows a central pattern (e.g., FA-000000123). | Avoids ID collisions and allows easy cross‑reference back to legacy registers during audit and true‑up. |                              |
| ASSET-G-003 | Standardize Tag Number and Serial Number fields where used, removing free‑text clutter and keeping only hardware tags and manufacturer serials.                                                                         | Before: Tag="PLANT3_COMPRESSOR1 (old tag)".<br>After:  Tag="P3-COMP-01" (standard tag); notes moved to comments.                                                                | Tag and serial numbers must be clear and unique to support physical verification and maintenance.       |                              |


### 13.4 Asset Categorization and Attributes


| Rule ID        | Business Rule (What the rule does)                                                                                                                                                     | Example (Before → After)                                                                                      | Reason (Why this is important)                                                            | Comment (OpCo / Stakeholder) |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ---------------------------- |
| ASSET-ATTR-001 | Map local or legacy asset category names into a standardized Asset Category hierarchy aligned with Fusion Assets (e.g., "Vehicles", "Plant & Machinery", "IT Equipment", "Buildings"). | Before: Category="Plant 3 Machinery", "Compressors".<br>After:  Category="Plant & Machinery > Compressors".   | Supports consistent depreciation rules, reporting by category, and statutory disclosures. |                              |
| ASSET-ATTR-002 | Normalize asset type (Owned, Leased, Capitalized Lease, CIP, Land) into a standard set aligned with Fusion configuration.                                                              | Before: Type="Lease", "Finance Lease", "CIP Asset".<br>After:  Type="LEASED" or "CIP" as per group standards. | Ensures correct accounting treatment and depreciation behavior across OpCos.              |                              |
| ASSET-ATTR-003 | Standardize key technical attributes such as model, capacity, and manufacturer names (where captured) using consistent case and spelling, without losing local meaning.                | Before: Manufacturer="GE  power  systems".<br>After:  Manufacturer="GE Power Systems".                        | Helps engineering, maintenance, and procurement teams identify and group similar assets.  |                              |


### 13.5 Cost, Depreciation, and Accounting


| Rule ID        | Business Rule (What the rule does)                                                                                                                                                               | Example (Before → After)                                                                                                                                                                | Reason (Why this is important)                                                                 | Comment (OpCo / Stakeholder) |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | ---------------------------- |
| ASSET-ACCT-001 | Normalize asset cost to numeric values in the correct currency, consolidating multiple legacy cost components into a single Original Cost field plus separate tracked adjustments (if required). | Before: Separate columns for cost, freight, installation with mixed currencies.<br>After:  Original Cost in functional currency, with optional breakdown stored in reference fields.    | Supports consistent NBV calculation and ties correctly to AP/PO/Project sources.               |                              |
| ASSET-ACCT-002 | Standardize useful life and depreciation methods by mapping local lives and methods to the group‑approved Fusion Asset Book rules for each category and country.                                 | Before: Useful Life=7 years in one OpCo, 10 years in another for the same asset type.<br>After:  Useful Life=10 years for "Plant & Machinery" as per group policy in that legal entity. | Ensures comparable depreciation across OpCos and accurate statutory and management accounts.   |                              |
| ASSET-ACCT-003 | Validate that accumulated depreciation plus NBV equals original cost (within tolerance), and flag assets with negative NBV or inconsistent totals for review.                                    | Example: Cost=10,000; Accum Depn=11,000; NBV=-1,000 (flagged).<br>After:  Asset flagged as "Requires adjustment" before load.                                                           | Prevents loading mathematically inconsistent assets that would cause GL reconciliation issues. |                              |


### 13.6 Links to AP, Purchase Orders, Projects, and Inventory


| Rule ID        | Business Rule (What the rule does)                                                                                                                                         | Example (Before → After)                                                                       | Reason (Why this is important)                                                              | Comment (OpCo / Stakeholder) |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- | ---------------------------- |
| ASSET-LINK-001 | Where possible, link assets to their originating AP invoices and POs using normalized invoice and PO references.                                                           | Example: Asset "Plant 3 Compressor 1" linked to PO "PO00056789" and AP invoice "APINV0001001". | Supports audit requirements, warranty tracking, and future replacements or upgrades.        |                              |
| ASSET-LINK-002 | For assets that were originally built under Projects (CIP), link to the normalized Project and Task IDs and ensure status transitions from CIP to In‑Service are recorded. | Example: Asset built from Project "ACME Upgrade"; CIP costs reclassified on in‑service date.   | Preserves the trail from project spend to capitalized asset and supports project close‑out. |                              |
| ASSET-LINK-003 | For inventory‑to‑asset transfers (e.g., spare parts capitalized as assets), record source inventory references where available.                                            | Example: Capitalized transformer linked to inventory item and issue transaction number.        | Allows future analysis of when and how stock items became fixed assets.                     |                              |


### 13.7 Asset Location, Custodian, and Physical Control


| Rule ID       | Business Rule (What the rule does)                                                                                                                 | Example (Before → After)                                                                                                                                    | Reason (Why this is important)                                                      | Comment (OpCo / Stakeholder) |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- | ---------------------------- |
| ASSET-LOC-001 | Normalize asset locations using the standard Location master (sites, plants, buildings, floors, rooms) and Address rules (for external locations). | Before: Location="Plant3-Bldg-B-Floor1-Room#3" free text.<br>After:  Location broken into Site, Building, Floor, Room referencing standard Location master. | Provides clear location for physical verification, insurance, and risk assessments. |                              |
| ASSET-LOC-002 | Standardize custodian/owner names using normalized Employee or Position data from the Employee module.                                             | Before: Custodian="RAMESH K", "Ramesh Kumar".<br>After:  Custodian linked to Employee ID "E12345" with proper name from HR system.                          | Clarifies responsibility and accountability for each asset.                         |                              |
| ASSET-LOC-003 | Flag assets with missing or invalid location, cost center, or custodian for manual review before load.                                             | Example: Asset with blank location and no cost center.<br>After:  Marked as "Incomplete" in conversion outputs.                                             | Prevents "orphan" assets that cannot be easily found or owned after go‑live.        |                              |


### 13.8 Duplicate, Obsolete, and Retired Assets


| Rule ID        | Business Rule (What the rule does)                                                                                                                                                   | Example (Before → After)                                                                     | Reason (Why this is important)                                                                                      | Comment (OpCo / Stakeholder) |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| ASSET-DUPE-001 | Use normalized asset descriptions, serial numbers, locations, and cost to flag probable duplicate asset records (for example, same machine loaded twice in different local systems). | Example: Two records for "Compressor - Plant 3 #1" with same serial number and similar cost. | Reduces over‑statement of assets and simplifies asset tracking and audits.                                          |                              |
| ASSET-DUPE-002 | Identify assets that are marked as scrapped/retired in one system but still active in another OpCo list, and escalate for decision on final status before Fusion load.               | Example: Asset retired in ATS but still appearing as active in C&J list.                     | Ensures Fusion does not show long‑scrapped assets as active, preventing distorted depreciation and insurance costs. |                              |
| ASSET-DUPE-003 | Route suspected duplicates, status conflicts, or extreme anomalies (for example, zero cost, massive NBV, negative life) to Finance and local asset coordinators for final decision.  | Example: Asset flagged as duplicate with conflicting costs; marked for Finance review.       | Combines automated detection with human judgement to clean up legacy noise before go‑live.                          |                              |
