---
title: "Module 9: Purchase Orders"
chapter: 10
module_id: "MOD-09"
module_name: "Purchase Orders"
rule_prefix: "PO"
rule_count: 17
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 10 — Module 9: Purchase Orders


### 10.1 Business Purpose of Purchase Order Normalization

Purchase Orders (POs) in Oracle Fusion Procurement / Purchasing are the backbone of the procure-to-pay process. They connect demand (requisitions, projects, MRP) to supply (suppliers, contracts, inventory), and drive:
- Accurate commitments and budgeting.
- Supplier delivery performance.
- Three-way match with receipts and AP invoices.
- Compliance to negotiated contracts and pricing.

When PO data is inconsistent across the 8 OpCos and legacy systems, typical issues include:
- Duplicate POs for the same requirement.
- Wrong or incomplete supplier information.
- Incorrect ship-to locations and project/account coding.
- Broken three-way match due to mismatched quantities or prices.

This chapter describes, in simple English, how Conversion team will normalize Purchase Order data before loading into Oracle Fusion. The goals are to:
- Standardize PO headers (number, supplier, OpCo, dates, status).
- Normalize PO lines (items/services, quantities, UOM, price, account/project coding).
- Align ship-to/bill-to locations with the Address and Supplier rules.
- Reduce duplicates, overlaps, and conflicting POs across OpCos.

Each rule includes a description, a Before → After example, and a business reason, plus a Comment column for OpCo/stakeholder feedback. Technical implementation details are described in the Developer Edition using the same Rule IDs (for example, PO-G-001).


### 10.2 How Oracle Fusion Thinks About Purchase Orders (Business View)

In Oracle Fusion Procurement, a Purchase Order usually has:
- PO Header: PO Number, Supplier, Supplier Site, BU/OpCo, PO Type, PO Date, Status.
- Lines: Item/Service, Category, Quantity, UOM, Price, Currency.
- Distributions: Accounts, Projects/Tasks, Cost Centers, Locations.
- Parties & Addresses: Bill-to BU, Ship-to Location, Deliver-to Person.
- Controls: Matching options, tolerances, approval status.

Our normalization rules focus on making these elements consistent and complete across all OpCos, so that Procure-to-Pay (P2P) runs smoothly after cutover to Fusion.


### 10.3 PO Header Identity (PO Number, Supplier, OpCo)


| Rule ID  | Business Rule (What the rule does)                                                                                                                          | Example (Before → After)                                                                                                                              | Reason (Why this is important)                                                                    | Comment (OpCo / Stakeholder) |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- | ---------------------------- |
| PO-G-001 | Clean up PO descriptions and Buyer notes by trimming spaces and removing duplicated punctuation, keeping important reference numbers (e.g., RFQ, Contract). | Before: "  Blanket PO:  2025-ACME--North  "<br>After:  "Blanket PO: 2025-ACME North"                                                                  | Keeps headers readable and ensures that reference numbers are easy to search and reconcile.       |                              |
| PO-G-002 | Ensure each PO in Fusion has a unique internal PO Number, while legacy PO numbers from each OpCo are stored separately with an OpCo indicator.              | Example: ATS legacy PO "ATS-PO-4493M46", Dorse legacy PO "4493M46".<br>Both stored as legacy references; Fusion PO Number follows a central pattern.  | Prevents collisions when different OpCos ever used similar numbering schemes.                     |                              |
| PO-G-003 | Link each PO to a normalized Supplier and Supplier Site (from Supplier Master), instead of using free-text supplier names.                                  | Before: Supplier="ACME INDUSTRIES INC" free text.<br>After:  Supplier refers to normalized ACME supplier record and a specific site (e.g., ACME USA). | Ensures accurate supplier spend reporting, payment routing, and compliance with approved vendors. |                              |
| PO-G-004 | Capture OpCo and Business Unit ownership as explicit fields instead of encoding them inside the PO Number or description.                                   | Before: PO Number="ATS-US-PO-4493M46" encodes OpCo.<br>After:  PO Number="PO00056789"; OpCo="ATS"; BU="ATS US Procurement".                           | Separating identity and ownership simplifies reporting, approvals, and maintenance.               |                              |


### 10.4 PO Lines (Items/Services, Quantities, Pricing)


| Rule ID     | Business Rule (What the rule does)                                                                                                            | Example (Before → After)                                                                                                                         | Reason (Why this is important)                                                                                   | Comment (OpCo / Stakeholder) |
| ----------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| PO-LINE-001 | Map legacy item codes and descriptions on PO lines to normalized Item Master records or Purchasing Categories where appropriate.              | Before: Item="Custom Fan 42" free text.<br>After:  Item Code="FAN42-STD" mapped to item master, or Category="Fans" if non-catalog.               | Aligns procurement with standard items and categories, enabling better spend analysis and inventory integration. |                              |
| PO-LINE-002 | Normalize quantities to numeric values and standardize UOM using the central UOM list (EA, KG, M, LOT, etc.).                                 | Before: Qty="5 Nos".<br>After:  Quantity=5; UOM="EA".                                                                                            | Prevents conversion issues between ordered, received, and invoiced quantities.                                   |                              |
| PO-LINE-003 | Normalize unit prices and currency codes, ensuring that line amount equals quantity × price and applying any line-level discounts explicitly. | Before: Price="USD 1,200" with implicit 5% discount.<br>After:  Unit Price=1200; Discount=0.05; Currency="USD"; Line Amount=5 × 1200 × (1−0.05). | Ensures three-way match and financial accuracy of commitments and invoices.                                      |                              |
| PO-LINE-004 | Classify line types (Goods, Services, Milestone, Expense) into a standard set aligned with Fusion configuration.                              | Before: Line Type="Material", "Service", "Consulting".<br>After:  Standard line types: Goods / Services as per central mapping.                  | Supports correct accounting, receiving, and invoicing behavior for different line types.                         |                              |


### 10.5 Distributions (Accounts, Projects, Cost Centers)


| Rule ID     | Business Rule (What the rule does)                                                                                                                           | Example (Before → After)                                                                                                                      | Reason (Why this is important)                                                   | Comment (OpCo / Stakeholder) |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- | ---------------------------- |
| PO-DIST-001 | Normalize accounting distributions to match the target Fusion chart of accounts (COA), including Company, Cost Center, Account, Product, and other segments. | Before: Legacy account="100-456-789" with unclear segments.<br>After:  Mapped COA="01-100-456-789-000" with explicit Company and Cost Center. | Ensures costs are posted correctly and consistently for reporting and budgeting. |                              |
| PO-DIST-002 | For project-related POs, standardize project and task references using normalized Project Master (Module 6).                                                 | Example: Distribution linked to Project="ACME Upgrade" and Task="Installation" via normalized IDs.                                            | Supports project cost tracking and integration with Fusion PPM.                  |                              |
| PO-DIST-003 | Flag distributions where mandatory coding is missing (for example, no cost center, no account, or invalid project/task).                                     | Example: PO distribution with a blank Account segment.<br>Flagged for manual review before load.                                              | Prevents failed postings and misclassified expenses after go-live.               |                              |


### 10.6 Locations, Addresses, and Ship-To


| Rule ID     | Business Rule (What the rule does)                                                                                                               | Example (Before → After)                                                                                                                     | Reason (Why this is important)                                              | Comment (OpCo / Stakeholder) |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- | ---------------------------- |
| PO-ADDR-001 | Normalize Ship-to and Deliver-to locations using the Address rules (Module 1) and Location master, ensuring each PO uses valid Fusion locations. | Before: Ship-to="Jobsite Office Lot 5" free text.<br>After:  Ship-to Location mapped to a standard Fusion location, with normalized address. | Reduces delivery errors and supports tax, freight, and receiving processes. |                              |
| PO-ADDR-002 | Ensure Bill-to BU and Ship-to locations are consistent with the owning OpCo and legal structure.                                                 | Example: PO for ATS US should not use a Ship-to location from another legal entity without explicit configuration.                           | Prevents cross-entity mistakes that complicate tax and compliance.          |                              |
| PO-ADDR-003 | Flag POs where key address components are missing or invalid for the country (for example, missing ZIP for US, invalid state code).              | Example: US Ship-to address without ZIP or with an invalid state abbreviation.<br>Order is flagged for correction.                           | Ensures only deliverable, tax-compliant addresses are loaded into Fusion.   |                              |


### 10.7 Duplicate or Conflicting Purchase Orders


| Rule ID     | Business Rule (What the rule does)                                                                                                                    | Example (Before → After)                                                                                          | Reason (Why this is important)                                                                        | Comment (OpCo / Stakeholder) |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- | ---------------------------- |
| PO-DUPE-001 | Use normalized supplier, project/cost center, item set, and dates to flag potential duplicate POs for the same requirement.                           | Example: Two POs raised for the same supplier, same project, same item list, within days of each other.           | Helps avoid double commitments and overspending.                                                      |                              |
| PO-DUPE-002 | Identify POs that supersede or cancel earlier POs and mark them clearly with relationships, instead of having multiple active POs for the same scope. | Example: PO B is marked as a revision or cancellation of PO A based on legacy references.                         | Clarifies which PO is current and valid in both operations and finance.                               |                              |
| PO-DUPE-003 | Route suspected duplicates or conflicts to procurement / finance for review and decision (merge, close, or keep separate).                            | Example: System flags similar POs; procurement decides whether one should be closed or treated as separate scope. | Ensures human oversight of commercial and contractual decisions while leveraging automated detection. |                              |
