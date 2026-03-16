---
title: "Module 4: Item Master"
chapter: 5
module_id: "MOD-04"
module_name: "Item Master"
rule_prefix: "ITEM"
rule_count: 16
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 5 — Module 4: Item Master


### 5.1 Business Purpose of Item Master Normalization

The Item Master is at the heart of almost every process in Oracle Fusion: Sales Orders, Purchase Orders, Inventory, Manufacturing, Costing, Planning, Projects, and Asset capitalization. Inconsistent item data across OpCos or poorly structured descriptions and codes can result in:
- Wrong item selected in sales and purchase transactions.
- Duplicate items for the same physical product.
- Inaccurate stock levels, costing, and margin analysis.
- Difficulty rolling up demand or spend across the group.

This chapter explains, in simple language, the rules that Conversion team will use to clean and normalize Item Master data before loading it into Oracle Fusion.

For each rule, we list what it does, give an example, explain why it is important, and leave a Comment column for OpCo and stakeholder feedback. The technical details are in the Developer Edition under the same Rule IDs.


### 5.2 How Oracle Fusion Thinks About Items (Business View)

In Oracle Fusion, an "Item" includes:
- Item Number — Unique internal code.
- Item Description — Human-readable summary.
- Item Organization / Master Org — Where core attributes are controlled.
- Attributes — Inventory, purchasing, sales, costing, planning, etc.
- Units of Measure (UOM) — Primary UOM and conversions.
- Item Categories — Grouping for reporting and GL mapping.
- Cross-References — Customer, supplier, and legacy item codes.

Our rules ensure that the same physical product appears consistently across OpCos and works correctly inside Fusion.


### 5.3 Global Rules for Item Names and Descriptions


| Rule ID    | Business Rule (What the rule does)                                                                                                   | Example (Before → After)                                                                                      | Reason (Why this is important)                                                                                      | Comment (OpCo / Stakeholder) |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| ITEM-G-001 | Remove extra spaces, leading/trailing spaces, and excessive punctuation from item descriptions.                                      | Before: "  10mm   Hex Bolt---SS 304  "<br>After:  "10 mm Hex Bolt SS 304"                                     | Messy descriptions cause confusion, make searching harder, and increase the chance of duplicate items.              |                              |
| ITEM-G-002 | Standardize spacing around units, dimensions, and symbols (for example, space between number and unit).                              | Before: "10mm" or "10  mm"<br>After:  "10 mm"                                                                 | Consistent spacing improves readability and allows pattern-based matching in the rule engine.                       |                              |
| ITEM-G-003 | Avoid lifecycle notes ("Old", "Do not use", "Test") inside the main description. Move them to status or notes fields instead.        | Before: "10 mm Hex Bolt (DO NOT USE)"<br>After:  "10 mm Hex Bolt"; Status/Note carries the "Do not use" info. | Descriptions should describe the item itself. Lifecycle and usage flags must be controlled via separate attributes. |                              |
| ITEM-G-004 | Where practical, align descriptions to a simple pattern (for example, [Size] [Type] [Material] [Finish]) for major product families. | Before: "Bolt, Hex, 10 mm, SS 304"<br>After:  "10 mm Hex Bolt SS 304"                                         | Pattern-based descriptions help users find items quickly and support future automation and analytics.               |                              |


### 5.4 Item Numbers, Legacy Codes, and Cross-References

Different OpCos and legacy systems often have their own part numbers for the same physical item. Our approach is to keep a clean Fusion item number and treat all others as cross-references.


| Rule ID    | Business Rule (What the rule does)                                                                                                                                                | Example (Before → After)                                                                                 | Reason (Why this is important)                                                                 | Comment (OpCo / Stakeholder) |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | ---------------------------- |
| ITEM-G-010 | Preserve legacy item numbers in a separate "Legacy Item Number" field with an OpCo indicator. Do not reuse them as the main Fusion item number if there is any chance of overlap. | Example: ATS uses "BOLT-10MM"; Dorse uses "10MM-HB-SS" for the same item. Both are kept as legacy codes. | Prevents conflicts while still allowing users to search by familiar legacy item numbers.       |                              |
| ITEM-G-011 | Use a single group-wide convention for Fusion item numbers (for example, 8–10 digit numeric codes).                                                                               | Example: Internal Item Number = "10000010" (numeric, fixed length).                                      | A consistent numbering pattern simplifies integration, training, and future OpCo onboarding.   |                              |
| ITEM-G-012 | Store customer and supplier part numbers as cross-references, not in the core item number field.                                                                                  | Example: Customer PN="CUST-PN-777"; Supplier PN="SUPP-PN-888" linked to internal Item Number "10000010". | Keeps the internal item number clean and avoids confusion between internal and external codes. |                              |


### 5.5 Units of Measure (UOM) and Conversions


| Rule ID      | Business Rule (What the rule does)                                                                                    | Example (Before → After)                                         | Reason (Why this is important)                                                                       | Comment (OpCo / Stakeholder) |
| ------------ | --------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- | ---------------------------- |
| ITEM-UOM-001 | Pick a standard Primary UOM (EA, KG, M, L, etc.) and map local variations (Nos, Number, PCS) to these standard codes. | Before: Primary UOM = "Nos"<br>After:  Primary UOM = "EA"        | Fusion’s UOM model expects a controlled list of codes. Too many synonyms cause confusion and errors. |                              |
| ITEM-UOM-002 | Define and validate clear conversion factors between UOMs (e.g., 1 BOX = 10 EA).                                      | Example: 1 BOX = 10 EA; 1 PALLET = 50 BOX = 500 EA.              | Correct conversions are critical for inventory, costing, and planning accuracy.                      |                              |
| ITEM-UOM-003 | Avoid multiple conflicting conversion rates for the same item and UOM pair.                                           | Example: BOX→EA must always be the same number for a given item. | Inconsistent conversions quickly create stock and costing discrepancies.                             |                              |


### 5.6 Item Categories and Product Lines


| Rule ID      | Business Rule (What the rule does)                                                                  | Example (Before → After)                                                                                        | Reason (Why this is important)                                        | Comment (OpCo / Stakeholder) |
| ------------ | --------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- | ---------------------------- |
| ITEM-CAT-001 | Map each legacy item group or product line into a shared Fusion category hierarchy.                 | Before: One OpCo uses "FASTENERS"; another uses "BOLTS".<br>After: Both map into a common Fusion category path. | Enables consolidated reporting and GL mapping across OpCos.           |                              |
| ITEM-CAT-002 | Ensure all active, stocked, or revenue-generating items have at least one valid reporting category. | Example: All standard bolts mapped under a single "Fasteners" reporting category.                               | Missing categories will break reporting and analytics at group level. |                              |


### 5.7 Cross-OpCo Item Mapping and Templates


| Rule ID        | Business Rule (What the rule does)                                                                                                                              | Example (Before → After)                                                                               | Reason (Why this is important)                                                                    | Comment (OpCo / Stakeholder) |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------- | ---------------------------- |
| ITEM-XOPCO-001 | For items shared across multiple OpCos, define a common group-level item template (core description, attributes) and align local items to it wherever possible. | Example: A standard fan assembly used by ATS and Airetech mapped to one group template.                | Supports a unified catalog while still allowing local differences in packaging or tax attributes. |                              |
| ITEM-XOPCO-002 | Use a structured decision process to decide when similar items should be merged vs kept as variants.                                                            | Example: Slightly different tolerance or material grade may justify separate items instead of merging. | Avoids over-merging technically different items, which could create quality or warranty issues.   |                              |


### 5.8 Duplicate Items and Variant Management


| Rule ID       | Business Rule (What the rule does)                                                                                  | Example (Before → After)                                                                            | Reason (Why this is important)                                                                     | Comment (OpCo / Stakeholder) |
| ------------- | ------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | ---------------------------- |
| ITEM-DUPE-001 | Identify potential duplicate items using normalized descriptions, key attributes (size, material, rating), and UOM. | Example: "10 mm Hex Bolt SS 304" and "Bolt Hex 10mm Stainless 304" flagged as potential duplicates. | Helps reduce unnecessary duplicate items and improves catalog quality.                             |                              |
| ITEM-DUPE-002 | Send duplicate candidates for review by engineering / product owners; do not auto-merge.                            | Example: System suggests merging two fan models; engineering decides to MERGE or KEEP SEPARATE.     | Item consolidation must be controlled by experts because it affects design, costing, and warranty. |                              |
