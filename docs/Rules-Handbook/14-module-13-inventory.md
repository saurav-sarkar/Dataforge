---
title: "Module 13: Inventory"
chapter: 14
module_id: "MOD-13"
module_name: "Inventory"
rule_prefix: "INV"
rule_count: 21
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 14 — Module 13: Inventory


### 14.1 Business Purpose of Inventory Normalization

Inventory in Oracle Fusion Supply Chain Management represents stock held across plants, warehouses, branches, and field locations. It covers raw materials, work in progress (WIP), finished goods, spare parts, and consignment stock. Clean, standardized inventory data is critical for:
- Accurate stock visibility and order fulfillment.
- Material planning (MRP/MPS) and procurement.
- Costing and margin analysis.
- Physical stock counts, shrinkage control, and audit.
- Smooth cutover from legacy ERPs to Fusion across the 8 OpCos.

Today, each OpCo may track inventory differently: different item codes, unit of measure conventions, warehouse names, and lot/serial practices. Common issues include:
- Same physical item with multiple item codes and descriptions.
- Inconsistent UOMs (e.g., NOS vs EA vs PCS) leading to quantity confusion.
- Free-text subinventory/warehouse names.
- Lot and serial numbers recorded in comments rather than structured fields.
- Negative stocks, mismatched on-hand vs accounting balances.

This chapter explains how Conversion team will normalize Inventory data before loading into Oracle Fusion. The goals are to:
- Align on-hand quantities with the normalized Item Master (Module 4).
- Standardize UOMs, subinventories, and locator structures.
- Clean up lot/serial/batch information.
- Ensure inventory valuation agrees with costing and GL.
- Reduce duplicate or obsolete on-hand records across OpCos.

Each rule includes a description, a Before → After example, and a business reason, plus a Comment column for OpCo/stakeholder feedback. Technical details for implementation live in the Developer Edition using the same Rule IDs (for example, INV-G-001).


### 14.2 How Oracle Fusion Thinks About Inventory (Business View)

In Oracle Fusion, Inventory is organized as:
- Items: Defined in Item Master (common across modules; see Item Master module).
- Inventory Orgs: Logical entities like plants/distribution centers.
- Subinventories: Logical groupings within an org (e.g., MAIN, FG, RM, SPARES).
- Locators: More granular bins/locations inside a subinventory.
- On-hand: Quantities by Item, Org, Subinventory, Locator, Lot, Serial.
- Lots & Serials: Batch and individual item tracking for traceability.
- Costs: Item costs by org (standard, average, etc.) feeding into GL.
- Transactions: Receipts, issues, transfers, adjustments.

Our inventory normalization rules sit on top of the normalized Item Master and Chart of Accounts so that stock quantities, locations, and values are aligned across OpCos.


### 14.3 Inventory Identity and Global Rules (Item/Org)


| Rule ID   | Business Rule (What the rule does)                                                                                                              | Example (Before → After)                                                                                                                             | Reason (Why this is important)                                                    | Comment (OpCo / Stakeholder) |
| --------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- | ---------------------------- |
| INV-G-001 | Ensure that every inventory on-hand record refers to a normalized Item from the Item Master module, not a free-text or legacy-only item code.   | Before: Item Code="COMP-01" in one OpCo, "Compressor-1" in another.<br>After:  Both mapped to common Item Code="COMPRESSOR_1" with a single Item ID. | Prevents fragmentation of stock across multiple codes for the same physical item. |                              |
| INV-G-002 | Standardize inventory organization identifiers so that each physical site/warehouse is mapped to a valid Fusion Inventory Org and legal entity. | Before: Org="Seattle Warehouse", "SEA_WHSE".<br>After:  Org="INV_ORG_SEATTLE" mapped to the correct BU/legal entity.                                 | Supports consistent costing, accounting, and replenishment planning.              |                              |
| INV-G-003 | Capture OpCo explicitly as a field rather than encoding it in item codes or warehouse names.                                                    | Before: Subinventory="ATS-FG-PLANT3".<br>After:  Subinventory="FG_PLANT3" with OpCo="ATS".                                                           | Enables cross-OpCo consolidation without changing how local teams refer to stock. |                              |


### 14.4 On-hand Quantities and Units of Measure


| Rule ID     | Business Rule (What the rule does)                                                                                                                                               | Example (Before → After)                                                                                              | Reason (Why this is important)                                                            | Comment (OpCo / Stakeholder) |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ---------------------------- |
| INV-QTY-001 | Normalize on-hand quantities into the primary UOM defined in the Item Master (for example, EA, KG, M), converting from legacy UOMs where needed using agreed conversion factors. | Before: 100 NOS, Item primary UOM=EA.<br>After:  100 EA (if NOS is mapped to EA with 1:1 conversion).                 | Prevents confusion over what quantity actually exists and simplifies MRP and costing.     |                              |
| INV-QTY-002 | Where legacy systems store pack/weight-based quantities, derive both stock units and secondary quantities where needed (for example, boxes and pieces, kg and tons).             | Before: Qty=10 boxes of 50 units each.<br>After:  Primary Qty=500 EA; Secondary Qty=10 BOX.                           | Allows both warehouse and planning teams to see quantities in meaningful units.           |                              |
| INV-QTY-003 | Flag negative on-hand quantities and extreme balances (e.g., very large values) for review before load.                                                                          | Example: Item shows -25 EA or 999,999 EA on hand.<br>After:  Marked as "Requires investigation" in conversion output. | Avoids loading obviously incorrect balances that will cause operational and audit issues. |                              |


### 14.5 Subinventories, Locators, and Warehouses


| Rule ID     | Business Rule (What the rule does)                                                                                                                            | Example (Before → After)                                                                                           | Reason (Why this is important)                                                                 | Comment (OpCo / Stakeholder) |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------- | ---------------------------- |
| INV-LOC-001 | Normalize subinventory names into a standard naming convention (e.g., MAIN, FG, RM, SPARES) per org, while keeping a reference to the legacy name.            | Before: "Main Warehouse", "PRIMARY", "MAIN_WHSE".<br>After:  Subinventory="MAIN"; Legacy Name captured separately. | Ensures consistent reporting and simplifies user training in Fusion.                           |                              |
| INV-LOC-002 | Standardize locator structures into Site → Building → Aisle → Rack → Bin (or another agreed pattern), breaking down free-text locator strings where feasible. | Before: "PL3-B2-A1-R1-BIN05".<br>After:  Site="PL3", Building="B2", Aisle="A1", Rack="R1", Bin="05".               | Improves physical stock management and counting procedures.                                    |                              |
| INV-LOC-003 | Flag on-hand records with missing or invalid subinventory/locator for manual review and correction.                                                           | Example: On-hand with blank subinventory.<br>After:  Marked as "Incomplete location" in exception report.          | Prevents stock appearing in Fusion in a “nowhere” location that users cannot transact against. |                              |


### 14.6 Lots, Serials, and Batches


| Rule ID     | Business Rule (What the rule does)                                                                                                                   | Example (Before → After)                                                                                           | Reason (Why this is important)                                                | Comment (OpCo / Stakeholder) |
| ----------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------- | ---------------------------- |
| INV-LOT-001 | Extract lot or batch numbers from free-text comments or descriptions where possible and move them into structured Lot fields.                        | Before: Description="RESIN LOT# ABC123"; Lot field blank.<br>After:  Lot="ABC123"; Description cleaned to "Resin". | Supports traceability for quality issues, recalls, and expiry management.     |                              |
| INV-LOT-002 | Normalize serial numbers for serial-controlled items and ensure that each serial is unique across the relevant scope (org/OpCo/group as defined).    | Before: Serial recorded as "SN:  0001-PL3".<br>After:  Serial="0001-PL3"; extra text removed.                      | Enables reliable equipment tracking and service history.                      |                              |
| INV-LOT-003 | Where expiry dates or manufacturing dates exist in legacy systems, convert them into standard date format (MM/DD/YYYY) and link them to lot records. | Before: Expiry="2025-12-31".<br>After:  Expiry Date="12/31/2025".                                                  | Supports FEFO/FIFO strategies and regulatory compliance for certain products. |                              |


### 14.7 Costing and Valuation


| Rule ID      | Business Rule (What the rule does)                                                                                                                                                                    | Example (Before → After)                                                                                                                                  | Reason (Why this is important)                                        | Comment (OpCo / Stakeholder) |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- | ---------------------------- |
| INV-COST-001 | Ensure that inventory cost information (standard cost, average cost, last purchase price) is present in a consistent currency and UOM, aligned with the costing method chosen in Fusion for each org. | Before: Cost in EUR for some sites, USD for others, with mixed UOM.<br>After:  Costs converted to functional currency with UOM matching item primary UOM. | Supports accurate inventory valuation and margin reporting.           |                              |
| INV-COST-002 | Validate that total inventory valuation (quantity × cost) at item/org level reasonably agrees with legacy GL or valuation reports (within agreed tolerance).                                          | Example: Legacy GL shows 1,000,000 USD; converted valuation is 1,020,000 USD.<br>After:  Variance logged and approved if within tolerance.                | Prevents major surprises in opening balances at go-live.              |                              |
| INV-COST-003 | Flag items with zero or missing cost that still have positive on-hand quantities.                                                                                                                     | Example: On-hand 500 EA, cost=0.<br>After:  Logged as exception requiring costing decision.                                                               | Ensures all stock has a value for financial and management reporting. |                              |


### 14.8 Reservations, Allocations, and Open Transactions


| Rule ID     | Business Rule (What the rule does)                                                                                                                                                      | Example (Before → After)                                                                                                                     | Reason (Why this is important)                                                             | Comment (OpCo / Stakeholder) |
| ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ | ---------------------------- |
| INV-RES-001 | Identify open reservations or allocations in legacy systems (for example, stock reserved to Sales Orders or Projects) and decide, per OpCo, which ones should be recreated in Fusion.   | Example: 50 EA reserved in legacy for SO-12345.<br>After:  Either recreated as reservation in Fusion or released before cutover by decision. | Prevents double-commitment of stock and helps manage customer expectations during cutover. |                              |
| INV-RES-002 | Detect in-transit or in-process transactions (e.g., shipments not yet received, WIP issues) and treat them according to a cutover policy (complete them in legacy vs reopen in Fusion). | Example: Goods shipped from Plant A to Plant B but not received at cutover.<br>After:  Policy-driven decision documented and executed.       | Avoids phantom gains/losses of stock between systems at go-live.                           |                              |
| INV-RES-003 | Flag any inventory records where open reservations exceed on-hand quantity.                                                                                                             | Example: On-hand 100 EA; reservations total 150 EA.<br>After:  Marked as "Over-reserved" exception.                                          | Forces cleanup before go-live to avoid impossible allocations in Fusion.                   |                              |


### 14.9 Duplicate, Obsolete, and Inactive Inventory


| Rule ID      | Business Rule (What the rule does)                                                                                                                        | Example (Before → After)                                                                                                                                                 | Reason (Why this is important)                                                                    | Comment (OpCo / Stakeholder) |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------- | ---------------------------- |
| INV-DUPE-001 | Use normalized item, location, and lot/serial information to flag probable duplicate on-hand records created due to system splits or data entry patterns. | Example: Same item and lot at same bin in two separate records with similar quantities.<br>After:  Marked as "merge candidates".                                         | Improves clarity and avoids double counting of stock.                                             |                              |
| INV-DUPE-002 | Identify obsolete or non-moving stock based on last transaction date and business-defined thresholds (e.g., no movement for 24/36 months).                | Example: Item with last movement in 2018 and current on-hand 200 EA.<br>After:  Flagged as "Obsolete" for business decision (write-off, scrap, or reclass).              | Helps management deal explicitly with slow-moving or dead stock rather than carrying it silently. |                              |
| INV-DUPE-003 | Align inventory status (active/inactive) with Item Master and business rules so that on-hand exists only for items allowed to be stocked.                 | Example: On-hand inventory for an item that Item Master defines as "inactive".<br>After:  Flagged for review (either clear stock or reactivate item with justification). | Avoids future transactions on items that should no longer be used.                                |                              |
