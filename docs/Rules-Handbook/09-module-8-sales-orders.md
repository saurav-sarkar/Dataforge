---
title: "Module 8: Sales Orders"
chapter: 9
module_id: "MOD-08"
module_name: "Sales Orders"
rule_prefix: "SO"
rule_count: 17
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 9 — Module 8: Sales Orders


### 9.1 Business Purpose of Sales Order Normalization

Sales Orders in Oracle Fusion Order Management / OM connect the front office (Quotes, Opportunities) to the back office (Fulfilment, Inventory, AR Invoices, and Revenue). Clean, normalized sales order data is critical for:
- Accurate booking of customer demand across OpCos.
- Correct shipment, delivery, and invoicing.
- Reliable revenue and margin reporting.
- Order-to-cash cycle time analysis and automation.

If sales order data is inconsistent or fragmented across legacy systems and the 8 OpCos, it leads to:
- Duplicate or conflicting orders for the same customer/project.
- Wrong ship-to/bill-to addresses (returns, delays, customer dissatisfaction).
- Incorrect pricing, tax, and discount application.
- Mismatched order vs. invoice vs. revenue figures.

This chapter, in simple English, describes how Conversion team will normalize Sales Order data before loading into Oracle Fusion. The goal is to:
- Standardize order headers (customer, order number, OpCo, dates, status).
- Normalise order lines (items, quantities, units of measure, pricing).
- Align ship-to and bill-to parties/addresses with the Customer and Address rules.
- Reduce duplicates, overlaps, and inconsistent orders across OpCos.

Each rule includes a clear description, a Before → After example, and a Reason column, plus an empty Comment column where OpCos and stakeholders can capture local notes or exceptions. The detailed technical behavior behind each rule is defined in the Developer Edition using the same Rule IDs (for example, SO-G-001).


### 9.2 How Oracle Fusion Thinks About Sales Orders (Business View)

In Oracle Fusion Order Management, a Sales Order usually consists of:
- Order Header: Order Number, Customer/Account, OpCo / Business Unit, Order Type, Order Date, Status.
- Parties: Bill-to Customer, Bill-to Site, Ship-to Customer, Ship-to Site, Sold-to.
- Lines: Item/Service, Quantity, UOM, Price, Currency, Line Type, Ship-from Org.
- Fulfilment: Requested Date, Promise Date, Shipment details, Delivery status.
- Financials: Invoicing rules, payment terms, taxes, discounts, revenue classification.

Our normalization focuses on getting this information coherent and consistent across all OpCos before we migrate or interface orders into Fusion.

Etraction Criteria for AIR SO OpCo

- 1. EBS – Base Extraction Criteria (Standard Rules)


| S.No | Order Type                     | Condition (Logic)                                     | Comments / Business Meaning                     |
| ---- | ------------------------------ | ----------------------------------------------------- | ----------------------------------------------- |
| 10   | Project Status = 'In Progress' | Only extract rows where project status is In Progress | Project-based open orders needing migration     |
| 20   | Ignore                         | Shipped = Yes AND Invoice Number IS NOT NULL          | Fully shipped & invoiced → Exclude from SO load |
| 30   | RMA                            | Quantity < 0                                          | Negative quantity indicates RMA Return Order    |
| 40   | Bill Only                      | Shipped = Yes AND Invoice = NULL                      | Shipped but not invoiced → Load as Bill-Only    |
| 50   | Drop Ship                      | Shipped = No AND Vendor PO IS NOT NULL                | Vendor PO exists → Drop Ship order              |
| 60   | Standard Sales Order           | Shipped = No AND Vendor PO IS NULL                    | Normal open sales orders                        |

- 2. Dorse – Detailed Extraction Criteria


| S.No | Scenario Name                 | Description / Extraction Logic                                                 | Comments / Additional Behavior                                        | SO Numbers (If provided)                 |
| ---- | ----------------------------- | ------------------------------------------------------------------------------ | --------------------------------------------------------------------- | ---------------------------------------- |
| 1    | Drop Ship Orders              | Drop ship sales orders that require PO creation                                | Vendor PO must be derived/mapped                                      | —                                        |
| 2    | Drop Shipped but not invoiced | Drop ship order AND PO received, but invoice pending                           | Treat as pending billing                                              | —                                        |
| 3    | Standard Sales Orders         | Includes: Back-to-back orders (SO open + PO open) with Warehouse & EFF details | Flag where Is_DorseDropShip = TRUE                                    | —                                        |
| 4    | Bill Only                     | Orders where quantity shipped = ordered quantity and no invoice                | Load lines in DOO_ORDER_LINES_ALL_INT with Process Name = 'Bill Only' | Remaining quantity = 0 becomes Bill Only |
| 5    | RMA Orders                    | RMA with credit return (with or without item)                                  | Quantity negative signals RMA logic                                   | —                                        |

- 3. ATS – Extraction Criteria


| Order Type           | Comments / Extraction Logic                                                                                                            |
| -------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Standard Sales Order | Ship-to is warehouse; regular fulfillment path                                                                                         |
| Bill Only            | Startup / Labor Line based orders                                                                                                      |
| Drop Ship #1         | Qty Remaining ≠ 0 AND not a labor/startup line AND line description is not blank AND Drop Ship PO exists                               |
| Drop Ship #2         | Qty Remaining ≠ 0 AND not a labor/startup line AND line description is not blank → Drop Ship logic repeats due to special ATS behavior |

- 4. EP – Extraction Criteria


| Order Type           | Comments / Extraction Logic  |
| -------------------- | ---------------------------- |
| Standard Sales Order | PO Type column = NULL        |
| Drop Ship            | PO Type column = 'Drop Ship' |

- 5. AirTech – TBD

AirTech extraction rules will follow the EBS base criteria unless exceptions are provided by the business.

Pending Input:

AirTech-specific rules

Any custom flags (e.g., startup items, installation lines, or special drop ship logic)

- 6. C&J – Not Applicable

Business confirmed:
- C&J has no SO extraction in scope
- Category = NA

- 7. Etairos – Placeholder (Awaiting Details)

- 8. Consolidated Extraction Criteria – Master Table

MASTER EXTRACTION CRITERIA MATRIX


| OpCo       | Order Type / Scenario       | Condition / Logic                      | Notes / Comments                      |
| ---------- | --------------------------- | -------------------------------------- | ------------------------------------- |
| EBS (Base) | Standard SO                 | Shipped = No AND Vendor PO = NULL      | Regular open SO                       |
|            | Drop Ship                   | Shipped = No AND Vendor PO ≠ NULL      | Vendor PO exists                      |
|            | Bill Only                   | Shipped = Yes AND Invoice = NULL       | Requires billing                      |
|            | RMA                         | Qty < 0                                | Return order                          |
|            | Ignore                      | Shipped = Yes AND Invoice ≠ NULL       | Closed transaction                    |
| Dorse      | Drop Ship                   | Vendor PO must be created              | Includes open PO lines                |
|            | Drop Ship – Pending Invoice | PO Received but invoice missing        | Pending billing                       |
|            | Standard SO + Back-to-Back  | SO & PO open simultaneously            | Uses EFF/Warehouse                    |
|            | Bill Only                   | Load with "Process Name = Bill Only"   | Remaining qty = 0                     |
|            | RMA                         | Negative Qty                           | Credit/Return                         |
| ATS        | Standard SO                 | Ship-to Warehouse                      | Normal route                          |
|            | Bill Only                   | Startup / Labor Lines                  | Service lines                         |
|            | Drop Ship                   | Qty Remaining ≠ 0; valid PO; non-labor | Drop Ship criteria                    |
| EP         | Standard SO                 | PO Type = NULL                         | Regular                               |
|            | Drop Ship                   | PO Type = 'Drop Ship'                  | Supplier drop ship                    |
| AirTech    | TBD                         | Pending Validation                     | Will follow EBS rules unless modified |
| Etairos    | TBD                         | Pending                                | Will be updated                       |

Item Extraction Criteria based on Sales Person


| Acct String Value | Generic Item                                     | ETA Value                     |
| ----------------- | ------------------------------------------------ | ----------------------------- |
| APPLIED           | GENERIC ITEM LEGACY CONVERSION-APPLIED EQUIPMENT | Equipment                     |
| HYDRONICS         | GENERIC ITEM LEGACY CONVERSION-HYDRONICS         | Hydronics                     |
| AIR DISTRIBUTION  | GENERIC ITEM LEGACY CONVERSION-AIR DISTRIBUTION  | Air Distribution              |
| CONTROLS PRODUCTS | GENERIC ITEM LEGACY CONVERSION-CONTROLS PRODUCTS | ALL C&J SALES                 |
| PARTS             | GENERIC ITEM LEGACY CONVERSION-PARTS             | Parts, Warehouse, Aftermarket |
| SERVICE           | GENERIC ITEM LEGACY CONVERSION-SERVICE           | Service & Solutions           |

Item Extraction Logic for Generic Item


| GENERIC ITEM LEGACY CONVERSION-AFTERMARKET EQUIPMENT        |
| ----------------------------------------------------------- |
| GENERIC ITEM LEGACY CONVERSION-AIR BALANCING                |
| GENERIC ITEM LEGACY CONVERSION-AIR DISTRIBUTION             |
| GENERIC ITEM LEGACY CONVERSION-APPLIANCES                   |
| GENERIC ITEM LEGACY CONVERSION-APPLIED EQUIPMENT            |
| GENERIC ITEM LEGACY CONVERSION-COMMISSIONS - AAON           |
| GENERIC ITEM LEGACY CONVERSION-COMMISSIONS - JCI            |
| GENERIC ITEM LEGACY CONVERSION-COMMISSIONS - OTHER          |
| GENERIC ITEM LEGACY CONVERSION-CONTROLS PRODUCTS            |
| GENERIC ITEM LEGACY CONVERSION-ELECTRICAL                   |
| GENERIC ITEM LEGACY CONVERSION-HYDRONICS                    |
| GENERIC ITEM LEGACY CONVERSION-INSTALLATIONS                |
| GENERIC ITEM LEGACY CONVERSION-LIGHT COMMERCIAL             |
| GENERIC ITEM LEGACY CONVERSION-OUT OF TERRIORTY COMMISSIONS |
| GENERIC ITEM LEGACY CONVERSION-PALLET/CRATING               |
| GENERIC ITEM LEGACY CONVERSION-PARTS                        |
| GENERIC ITEM LEGACY CONVERSION-PLANNED SERVICE AGREEMENTS   |
| GENERIC ITEM LEGACY CONVERSION-PLUMBING                     |
| GENERIC ITEM LEGACY CONVERSION-RECONDITIONED                |
| GENERIC ITEM LEGACY CONVERSION-SERVICE                      |
| GENERIC ITEM LEGACY CONVERSION-STORAGE/WAREHOUSING          |
| GENERIC ITEM LEGACY CONVERSION-THIRD PARTY FULLFILLMENT     |
| GENERIC ITEM LEGACY CONVERSION-TURNKEY                      |
| GENERIC ITEM LEGACY CONVERSION-WARRANTY                     |

EFF Logic Across the OpCo :

Header Level EFF:


| #   | Field name                                                                                                                                                                                                                                              |                                                                                                                                                                               |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Source Transaction Identifier                                                                                                                                                                                                                           |                                                                                                                                                                               |
| 2   | Source Transaction System                                                                                                                                                                                                                               |                                                                                                                                                                               |
| 3   | Context Code                                                                                                                                                                                                                                            |                                                                                                                                                                               |
| 4   | Header EFF's:<br>Incentive Compensation: House Account, Test and Balance, Specification Strength<br>Work Order Profitability: Lead Number, Opportunity Number, Quote Name, Line of Business, Branch, Opportunity Name<br> Mandatory Fields as per Opco: | Mandatory EFF's as per Opco:<br>Dorse - House Account<br>ATS, Etairos - Specification Strength (Values for Specification Strength: Flat, Strong BOD, BOD, Listed, Not Listed) |

Line Level EFF:


| #   | Field name                                                                                                                                                                                                                                                                                                                                                                                                     | Explanation / Comments                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Source Transaction Identifier                                                                                                                                                                                                                                                                                                                                                                                  |                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| 2   | Source Transaction System                                                                                                                                                                                                                                                                                                                                                                                      |                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| 3   | Source Transaction Line Id                                                                                                                                                                                                                                                                                                                                                                                     |                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| 4   | Source Transaction Schedule Id                                                                                                                                                                                                                                                                                                                                                                                 |                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| 5   | Context Code                                                                                                                                                                                                                                                                                                                                                                                                   |                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| 6   | Incentive Compensation<br>   Margin:<br>   Internal Item Type:<br>   Specifications:<br>   Margin Amount:<br>   Owner:<br>   Order Writer<br>   Engineer:<br>   Estimator:<br>   Contractor:<br>   Unit Cost:<br>   Shared?:<br>   Opco Sales Volume Split%:<br>   Primary Opco Share:<br>   Secondary Opco Share:<br>   Secondary Opco Name:<br>   Owner Involved?<br>   Owner Driven?<br>   Product Champion | 1. Mandatory attributes for all Opcos - Unit Cost, Margin Amount, Primary Salesperson, Sales credits<br><br> 2. Mandatory attributes for ATS Opco - Owner, Owner Involved?, Owner Driven?<br><br> 3. Mandatory attributes for Dorse Opco - Owner (or) Order Writer (or) Estimator (or) Engineer, Product Champion, Internal Item Type<br><br> 4. If Order has Service, then Startup Item should be updated with associated Parent Item under Parent Line Item, Parent Line Number fields<br><br> 5. If Order has Interco Jobsplit, then Opco Sales Volume Split%, Primary Opco Share, Secondary Opco Share, Secondary Opco Name details are to be updated (It is for applicable Opcos)<br><br> 6. Inorder to create PO automatically, chose Buyer in Suggested Buyer field [Vendor Price is captured from Unit Cost entered on each line automatically]<br><br> All details are to be captured for Incentive Compensation calculation purpose" |
| 6   | Line Of Business<br>   Quote Desc:<br>   Custom Desc:<br>   Parts Desc:<br>   Scope Of Work:<br>   Servicing Branch:<br>   Servicing BU:<br>   Secondary Branch:<br>   Parent Line Item:<br>   Parent Line Number:<br><br>Dropship<br>   Vendor Price:<br>   Suggested Buyer:                                                                                                                                  |                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |


### 9.3 Order Header Identity (Order Number, Customer, OpCo)


| Rule ID  | Business Rule (What the rule does)                                                                                                                                 | Example (Before → After)                                                                                                                              | Reason (Why this is important)                                                               | Comment (OpCo / Stakeholder) |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- | ---------------------------- |
| SO-G-001 | Clean up sales order descriptions and customer PO references by trimming spaces and removing duplicated punctuation, while respecting customer PO identifiers.     | Before: "  Customer PO:  1234-PO--Rev1  "<br>After:  "Customer PO: 1234-PO Rev 1"                                                                     | Clean descriptions and PO references make it easier to reconcile orders and avoid confusion. |                              |
| SO-G-002 | Ensure each order in Fusion has a unique internal Order Number; legacy order numbers from each OpCo are stored separately with an OpCo indicator for traceability. | Example: ATS order "ATS-SO-1001", Dorse order "SO-1001".<br>Both stored as legacy references, but Fusion Order Number follows a central pattern.      | Prevents ID clashes when multiple OpCos use overlapping numbering ranges.                    |                              |
| SO-G-003 | Link each sales order to a normalized customer (from Customer Master) and, where relevant, to a specific site or project/opportunity reference.                    | Before: Sold-to="ACME CORP" free text.<br>After:  Sold-to references normalized ACME customer, with Bill-to and Ship-to sites tied to address master. | Ensures that customer-level reporting, AR, and collections are consistent.                   |                              |
| SO-G-004 | Capture OpCo and Business Unit ownership explicitly in normalized fields instead of burying them in free-text order numbers or descriptions.                       | Before: Order Number="ATS-US-2025-0001" encodes region.<br>After:  Order Number="SO00012345"; OpCo="ATS"; BU="ATS US OM".                             | Separating identity and ownership makes reporting and maintenance much easier.               |                              |


### 9.4 Order Lines (Items, Quantities, Pricing)


| Rule ID     | Business Rule (What the rule does)                                                                                                                  | Example (Before → After)                                                                                                                                  | Reason (Why this is important)                                                                         | Comment (OpCo / Stakeholder) |
| ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ | ---------------------------- |
| SO-LINE-001 | Map legacy item codes and descriptions on order lines to normalized Item Master records (where possible), while preserving original text for audit. | Before: Item="Fan-42-Inch-Cust" free text.<br>After:  Item Code="FAN42-STD", Description="Standard 42" fan", plus original text stored in a remark field. | Aligns order lines with standard items so that costing, inventory, and margin analysis work correctly. |                              |
| SO-LINE-002 | Normalize quantities to numeric values and ensure they are consistent with the Unit of Measure (UOM).                                               | Before: Qty="10 Nos".<br>After:  Quantity=10; UOM="EA" (Each).                                                                                            | Prevents conversion issues and mismatches between ordered and shipped quantities.                      |                              |
| SO-LINE-003 | Standardize Unit of Measure codes across OpCos (EA, KG, M, LOT, etc.), mapping local terms into a central UOM set.                                  | Before: UOM="Nos", "Pieces", "EA".<br>After:  UOM="EA" for all single units.                                                                              | Ensures inventory and fulfilment systems interpret order quantities consistently.                      |                              |
| SO-LINE-004 | Normalize unit prices and discount fields, ensuring that total line amount equals quantity × price ± discounts, and standardize currency codes.     | Before: Price="USD 1,000", Discount="10%".<br>After:  Unit Price=1000; Discount=0.10; Currency="USD", Line Amount=9000 for Qty=10.                        | Correct financial calculations at line level are essential for accurate billing and margin reporting.  |                              |


### 9.5 Dates, Statuses, and Fulfilment


| Rule ID     | Business Rule (What the rule does)                                                                                                                                             | Example (Before → After)                                                                                                                        | Reason (Why this is important)                                                    | Comment (OpCo / Stakeholder) |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- | ---------------------------- |
| SO-STAT-001 | Normalize key dates (Order Date, Requested Date, Promise Date, Shipment Date, Invoice Date) into MM/DD/YYYY format for Fusion-facing outputs and check basic logical ordering. | Before: Order Date="2025-01-10", Ship Date="09-01-2025".<br>After:  Order Date="01/10/2025", Ship Date="01/09/2025" is flagged as inconsistent. | Date consistency is critical for order-to-cash metrics and SLA reporting.         |                              |
| SO-STAT-002 | Map legacy order statuses to a standard status model used in Fusion (for example: Entered, Booked, Awaiting Shipping, Shipped, Closed, Cancelled).                             | Before: Status="New", "Confirmed", "Dispatched".<br>After:  Status mapped to Entered / Booked / Shipped as per central model.                   | Enables consistent status-based reporting and orchestration across OpCos.         |                              |
| SO-STAT-003 | Identify partially shipped or partially invoiced orders and set appropriate flags for follow-up or validation.                                                                 | Example: Order lines where shipped quantity < ordered quantity and status is not clearly marked.                                                | Helps operations and finance teams manage open backlog and avoid revenue leakage. |                              |


### 9.6 Addresses & Party Sites (Bill-To, Ship-To)


| Rule ID     | Business Rule (What the rule does)                                                                                                                            | Example (Before → After)                                                                                                                                            | Reason (Why this is important)                                               | Comment (OpCo / Stakeholder) |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- | ---------------------------- |
| SO-ADDR-001 | Normalize Bill-to and Ship-to addresses using the Address rules (Module 1) and link them to customer sites/party sites where possible.                        | Before: Ship-to address is a free-text line inconsistent with customer master.<br>After:  Ship-to is a reference to a normalized ACME site with USPS-style address. | Reduces misdeliveries and supports tax, freight, and logistics calculations. |                              |
| SO-ADDR-002 | Ensure that Bill-to and Ship-to customers/sites are consistent with the Sold-to customer, except in controlled exceptions (for example, third-party billing). | Example: Sold-to="ACME Corp", Bill-to="ACME Shared Services", Ship-to="ACME Plant 3".                                                                               | Improves AR accuracy and reduces customer disputes on billing/shipping.      |                              |
| SO-ADDR-003 | Flag orders where key address components are missing or invalid (for example, missing ZIP for US orders, invalid state code).                                 | Example: US Ship-to address with no ZIP or an unrecognized state.<br>Order is flagged for manual review.                                                            | Ensures only deliverable, tax-valid addresses are loaded into Fusion.        |                              |


### 9.7 Duplicate or Conflicting Sales Orders


| Rule ID     | Business Rule (What the rule does)                                                                                                           | Example (Before → After)                                                                                     | Reason (Why this is important)                                                                | Comment (OpCo / Stakeholder) |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------- | ---------------------------- |
| SO-DUPE-001 | Use normalized order number, customer, PO reference, item list, and dates to flag potential duplicate orders for the same PO or project.     | Example: Two orders for ACME with the same PO number and similar items, created within a few days.           | Avoids double booking and shipping the same demand twice.                                     |                              |
| SO-DUPE-002 | Identify conflicting orders (for example, one order cancelling or superseding another) and mark them with clear relationships.               | Example: Order B is marked as a revision/cancellation of Order A with a reference in both records.           | Helps operations and finance understand which order is currently valid.                       |                              |
| SO-DUPE-003 | Route suspected duplicates or conflicts to sales operations / order management teams for review and decision (merge, cancel, keep separate). | Example: System highlights a potential duplicate; order management decides whether to cancel one or proceed. | Keeps human control over commercial decisions while using automated detection to reduce risk. |                              |
