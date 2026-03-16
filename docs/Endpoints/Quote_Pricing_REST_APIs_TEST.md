# Oracle Fusion Quote & Pricing REST APIs
**Environment:** TEST (air-ibyqjb-test.fa.ocs.oraclecloud.com)
**Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`
**Validated:** 2026-03-05 | **Module:** Oracle Pricing Cloud (QP)

---

## Module Overview

Oracle Fusion separates quoting and pricing into distinct products. In this environment, the FSCM REST API exposes the **Oracle Pricing Cloud** engine — the pricing rules, strategy assignments, and matrices that drive how prices are calculated for sales orders and service orders. A traditional "Quote" document module (like Oracle CPQ) is a separate licensed product not surfaced through this REST catalog.

### What Was Found vs. What Was Not

| Module | REST Available | Notes |
|---|---|---|
| Oracle Pricing Cloud (QP) | ✅ 13 endpoints | Price lists, strategies, segments, matrices |
| Oracle CPQ (Configure Price Quote) | ❌ No REST | Separate product, separate URL |
| Oracle Order Management Quotes | ❌ No REST | `/quotes`, `/salesQuotes` all 404 |
| Oracle Procurement Negotiations | ❌ No REST | `/negotiations`, `/rfqHeaders` all 404 |

**Key finding:** AIR has already configured the Oracle Pricing Cloud module. Three pricing strategy assignments and six pricing matrices are live in TEST — the pricing engine is wired up for Sales Orders, Service Orders, and Material Transfers.

---

## Endpoint Summary

| # | Endpoint | GET | POST | Count | Description |
|---|---|---|---|---|---|
| 1 | `/pricingStrategyAssignments` | ✅ 200 | — | **3** | Maps pricing strategies to transaction types ← HAS DATA |
| 2 | `/pricingMatrixes` | ✅ 200 | — | **6** | Pricing decision matrices with dimensions/rules ← HAS DATA |
| 3 | `/pricingSegments` | ✅ 200 | — | **2** | Customer segment classification rules ← HAS DATA |
| 4 | `/priceLists` | ✅ 200 | ✅ 400* | 0 | Price lists (item-level pricing) |
| 5 | `/pricingStrategies` | ✅ 200 | ✅ 400* | 0 | Pricing strategies by Business Unit |
| 6 | `/discountLists` | ✅ 200 | ✅ 400* | 0 | Discount lists |
| 7 | `/promotions` | ✅ 200 | ✅ 201 | 0 | Promotional pricing rules |
| 8 | `/pricingTiers` | ✅ 200 | ✅ 400* | 0 | Tiered pricing structures |
| 9 | `/pricingTerms` | ✅ 200 | ✅ 400* | 0 | Payment/pricing terms |
| 10 | `/currencyConversionLists` | ✅ 200 | — | 0 | Currency conversion rate lists |
| 11 | `/costLists` | ✅ 200 | ✅ 400* | 0 | Cost lists (cost-based pricing) |
| 12 | `/configuratorModels` | ✅ 200 | ✅ 400* | 0 | Product configurator models |
| 13 | `/sourcingRules` | ✅ 200 | 🔒 403 | 0 | Sourcing rules (planning) |

*400 = POST is enabled but required fields are missing; endpoint is POST-capable.

---

## Oracle Pricing Cloud Architecture at AIR

The pricing engine flows top-down: a transaction comes in, the system looks up which pricing strategy applies (via strategy assignments), the strategy points to price lists and discount lists, and pricing is calculated.

```
TRANSACTION (Sales Order / Service Order / Material Transfer)
    │
    ▼
PRICING STRATEGY ASSIGNMENT MATRIX
  ├── Dimension: Channel Method
  ├── Dimension: Pricing Segment  ←─── Customer is classified into a segment
  ├── Dimension: Transaction Type        (e.g., "AIR Corporate Pricing Segment")
  ├── Dimension: Business Unit
  └── → Resolves to: PRICING STRATEGY
             │
             ▼
        PRICING STRATEGY
          ├── Price Lists        ← item-level base prices
          ├── Discount Lists     ← customer/volume discounts
          ├── Promotions         ← time-limited promotional pricing
          └── Pricing Terms      ← payment terms tied to pricing
```

**What AIR has configured in TEST (as of Dec 2025):**
- **3 strategy assignments:** Sales Orders, Service Orders, Material Transfers
- **6 pricing matrices:** including Subscription Rules and Subscription Entitlements
- **2 pricing segments:** AIR Corporate Pricing Segment (base) + AIR Corporate Pricing Segment New
- **0 price lists:** Price lists are not yet created — item-level pricing not configured
- **0 discount lists / promotions / tiers:** Pricing rules not yet built out

---

## 1. GET /pricingStrategyAssignments

Defines which pricing strategy applies for a given combination of transaction type, business unit, pricing segment, and channel. This is the entry point of the pricing engine — every order line first hits this matrix to determine its strategy.

**Count: 3 — ACTIVE AIR CONFIGURATION**

**Mandatory Filters:** None  
**Query Parameters (validated):** `q=StrategyAssignmentLevel`, `q=StrategyAssignmentLevelCode`, `q=PricingContext`, `q=PricingContextCode`, `q=TransactionType`, `q=TransactionTypeCode`, `q=StartDate`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/pricingStrategyAssignments?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response:**
```json
{
  "items": [
    {
      "StrategyAssignmentId": 300000006547304,
      "StrategyAssignmentLevel": "Header",
      "StrategyAssignmentLevelCode": "HEADER",
      "PricingContext": "Sales",
      "PricingContextCode": "SALES",
      "TransactionType": "Sales order",
      "TransactionTypeCode": "ORA_SALES_ORDER",
      "MatrixId": 300000006859220,
      "StartDate": "2020-01-01T10:47:00+00:00",
      "EndDate": null,
      "CreationDate": "2025-12-24T14:16:25+00:00",
      "CreatedBy": "bhava.vemuru@aircontrolconcepts.com",
      "LastUpdateDate": "2025-12-24T14:16:25+00:00",
      "LastUpdatedBy": "bhava.vemuru@aircontrolconcepts.com"
    }
  ],
  "count": 3,
  "hasMore": false,
  "totalResults": 3
}
```

**Child resource:** `/pricingStrategyAssignments/{id}/child/pricingMatrixes` — returns the decision matrix behind each assignment.

**Filter by transaction type:**
```
GET /pricingStrategyAssignments?q=TransactionTypeCode='ORA_SALES_ORDER'
```

### AIR's 3 Pricing Strategy Assignments

| StrategyAssignmentId | Level | Context | Transaction Type | Matrix ID | Active Since |
|---|---|---|---|---|---|
| 300000006547304 | Header | Sales | Sales order | 300000006859220 | 2020-01-01 |
| 300000006859234 | Header | Sales | Service order | 300000006859235 | 2020-01-01 |
| 300000006859252 | Line | Material Transfer | All | 300000006859262 | 2020-01-01 |

- **Sales order (HEADER)** — determines pricing strategy for all standard sales orders at the header level. Matrix 300000006859220 resolves strategy based on Channel Method, Pricing Segment, Transaction Type, Business Unit, and Precedence.
- **Service order (HEADER)** — determines pricing strategy for service orders (field service, repair). Matrix 300000006859235 uses the same dimension set.
- **Material Transfer (LINE)** — applies at the line level for internal transfers between business units. Matrix 300000006859262 resolves strategy using From/To Business Unit dimensions.

---

## 2. GET /pricingMatrixes

Pricing decision matrices — each matrix defines the dimensions (inputs) and rules (rows) that resolve to an output value (a pricing strategy, a pricing segment, etc.). Oracle Pricing Cloud uses a matrix-based lookup engine throughout.

**Count: 6 — ACTIVE AIR CONFIGURATION**

**Mandatory Filters:** None  
**Query Parameters (validated):** `q=MatrixName`, `q=MatrixId`  
**Children:** `dimensions`, `rules`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/pricingMatrixes?limit=10&totalResults=true
Authorization: Basic <base64>
```

**Sample Response:**
```json
{
  "items": [
    {
      "MatrixId": 300000006859220,
      "MatrixName": "88704aca-8a7f-4e78-a3b3-0a66470e8359",
      "MatrixClassName": "Sales Pricing Strategy Assignment",
      "MatrixClassId": 300000006859191,
      "CreationDate": "2025-12-24T14:11:19+00:00",
      "CreatedBy": "bhushan.pawar@aircontrolconcepts.com",
      "LastUpdateDate": "2025-12-24T14:16:25+00:00",
      "LastUpdatedBy": "bhushan.pawar@aircontrolconcepts.com",
      "ChangeTypeCode": null,
      "ChangeType": null,
      "EntityApprovalStatusCode": null,
      "EntityApprovalStatus": null
    }
  ],
  "count": 6
}
```

**Get matrix dimensions:**
```
GET /pricingMatrixes/{MatrixId}/child/dimensions?limit=20
```

**Get matrix rules:**
```
GET /pricingMatrixes/{MatrixId}/child/rules?limit=50
```

### AIR's 6 Pricing Matrices

| MatrixId | MatrixClassName | Dimensions | Rules | Created By |
|---|---|---|---|---|
| 300000006859220 | Sales Pricing Strategy Assignment | Channel Method, Pricing Segment, Transaction Type, Pricing Strategy, Business Unit, Precedence | 3 | bhushan.pawar |
| 300000006859235 | Sales Pricing Strategy Assignment | Channel Method, Pricing Segment, Transaction Type, Pricing Strategy, Business Unit, Precedence | 3 | bhushan.pawar |
| 300000006859262 | Line Pricing Strategy Assignment | To Business Unit, From Business Unit, Pricing Strategy | 3 | bhushan.pawar |
| 300000006859191 | Pricing Segment | Revenue Potential, Customer Size, Cost To Serve, Customer Value, Customer Rating, Pricing Segment, Precedence | 2 | bhushan.pawar |
| 300000005822008 | Subscription Rules | Business Unit, Renewal Rules Template, Subscription Profile, Event Notification Rules and Templates Set, Precedence | 3 | bhava.vemuru |
| 300000005824189 | Subscription Entitlements | Severity, Channel Type, Calendar, First Response Metric, First Response Warning Threshold, Resolution Metric, Resolution Warning Threshold | 3 | mohit.gupta |

**Note on MatrixName values:** Matrix names are stored as internal UUIDs (e.g., `88704aca-8a7f-4e78-a3b3-0a66470e8359`). Human-readable names are in `MatrixClassName`. The UUID is the `q=MatrixName` query value when filtering.

---

## 3. GET /pricingSegments

Customer segment classification rules. Each rule maps a customer's attributes (Revenue Potential, Customer Size, Cost To Serve, etc.) to a named pricing segment. The segment then drives which pricing strategy is selected via the strategy assignment matrix.

**Count: 2 — ACTIVE AIR CONFIGURATION**

**Mandatory Filters:** None  
**Query Parameters (validated):** `q=Dimension1`, `q=Dimension1Value`, `q=Dimension1KeyValue`, `q=MatrixId`, `q=MatrixRuleId`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/pricingSegments?limit=10&totalResults=true
Authorization: Basic <base64>
```

**Sample Response:**
```json
{
  "items": [
    {
      "MatrixRuleId": 300000006859200,
      "MatrixId": 300000006859191,
      "Dimension1": "Revenue Potential",
      "Dimension1Value": "High",
      "Dimension1KeyValue": "ORA_HIGH",
      "Dimension2": "Customer Size",
      "Dimension2Value": null,
      "Dimension2KeyValue": null,
      "Dimension3": "Cost To Serve",
      "Dimension3Value": null,
      "Dimension3KeyValue": null,
      "Dimension4": "Customer Value",
      "Dimension4Value": null,
      "Dimension4KeyValue": null,
      "Dimension5": "Customer Rating",
      "Dimension5Value": null,
      "Dimension5KeyValue": null,
      "Dimension6": "Pricing Segment",
      "Dimension6Value": "AIR Corporate Pricing Segment New",
      "Dimension6KeyValue": "AIR New Pricing Segment"
    }
  ],
  "count": 2
}
```

### AIR's 2 Pricing Segment Rules

| MatrixRuleId | Revenue Potential | Output Pricing Segment | Segment Key |
|---|---|---|---|
| 300000006859200 | High (ORA_HIGH) | AIR Corporate Pricing Segment New | AIR New Pricing Segment |
| 300000006859199 | (any / default) | AIR Corporate Pricing Segment | AIR Corporate Pricing Segment |

This tells us: customers with **High Revenue Potential** are classified into the "New" segment (potentially a premium or targeted pricing track), while all other customers fall into the default "AIR Corporate Pricing Segment."

**Filter by Revenue Potential dimension:**
```
GET /pricingSegments?q=Dimension1KeyValue='ORA_HIGH'
```

---

## 4. GET/POST /priceLists

Price lists define the base selling price of items/services, optionally by currency, effective date range, and customer qualifications. Price lists are attached to pricing strategies.

**Count: 0 — Not yet configured**

**Mandatory Filters:** None  
**Query Parameters (validated):** `q=Currency`, `q=Status`, `q=StartDate`, `q=EndDate`, `q=BusinessUnitId`, `q=PriceListType`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/priceLists?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response (after price lists are created):**
```json
{
  "items": [
    {
      "PriceListId": 300000007001001,
      "Name": "AIR EBS Standard Price List",
      "PriceListCode": "AIR_EBS_STANDARD",
      "Currency": "USD",
      "PriceListType": "SEGMENT",
      "Status": "ACTIVE",
      "BusinessUnitId": 300000000309001,
      "BusinessUnitName": "AIR EBS Business Unit",
      "StartDate": "2026-01-01",
      "EndDate": null,
      "Description": "Standard list prices for EBS business unit",
      "CreatedBy": "pricing.admin@aircontrolconcepts.com"
    }
  ]
}
```

**POST /priceLists — Create a Price List:**
```json
{
  "Name": "AIR EBS Standard Price List",
  "Currency": "USD",
  "StartDate": "2026-01-01T00:00:00+00:00",
  "BusinessUnitId": 300000000309001,
  "PriceListType": "SEGMENT",
  "Status": "ACTIVE"
}
```

**Required POST fields:** `Name` (unique), `Currency` (valid currency code — must be an Oracle-seeded or configured currency), `StartDate`, `BusinessUnitId`

**POST error codes:**
- `QP-2715100` — "A price list with the name X already exists"
- `QP-2715246` — "You must enter a value for the Currency attribute"
- Currency validation: `"The value of the attribute Currency isn't valid"` if the currency code is not configured in Oracle Fusion

---

## 5. GET/POST /pricingStrategies

A pricing strategy is a named configuration that bundles together the price lists, discount lists, and pricing terms that apply to a particular customer segment or business context. The strategy assignment matrix points each transaction to the correct strategy.

**Count: 0 — Not yet configured**

**Mandatory Filters:** None  
**Query Parameters (validated):** `q=BusinessUnitId`, `q=Status`

**POST /pricingStrategies — Create a Strategy:**
```json
{
  "Name": "AIR EBS Corporate Strategy",
  "BusinessUnitId": 300000000309001,
  "Status": "ACTIVE",
  "StartDate": "2026-01-01T00:00:00+00:00"
}
```

**Required POST fields:** `Name`, `BusinessUnitId` (valid Business Unit ID — `"The value of the attribute Business Unit isn't valid"` if the BU doesn't exist or is not enabled for pricing)

---

## 6. GET/POST /discountLists

Discount lists define markdown percentages or amounts applied on top of base prices from price lists. Attached to pricing strategies per customer segment.

**Count: 0 — Not yet configured**

**Mandatory Filters:** None  
**Query Parameters (validated):** `q=Status`, `q=StartDate`, `q=EndDate`, `q=CurrencyCode`

**POST /discountLists — Create a Discount List:**
```json
{
  "DiscountListName": "AIR EBS Volume Discount",
  "BusinessUnitId": 300000000309001,
  "CurrencyCode": "USD",
  "StartDate": "2026-01-01T00:00:00+00:00",
  "Status": "ACTIVE"
}
```

**Required POST fields:** `DiscountListName` (the field name in the payload is `DiscountListName`, not `Name`), `BusinessUnitId`, `CurrencyCode`

---

## 7. GET/POST /promotions

Promotional pricing rules — time-bound discounts or special prices for campaigns, seasonal events, or targeted customer groups.

**Count: 0 — Not yet configured**  
**POST returns HTTP 201** (create action is enabled with empty payload; no required fields enforced at the API layer — validation happens downstream)

**Mandatory Filters:** None  
**Query Parameters (validated):** `q=PromotionCode`, `q=StartDate`, `q=EndDate`

**POST /promotions — Create a Promotion:**
```json
{
  "Name": "Spring 2026 HVAC Equipment Promo",
  "PromotionCode": "SPRING2026_EQUIP",
  "StartDate": "2026-03-01T00:00:00+00:00",
  "EndDate": "2026-05-31T23:59:59+00:00",
  "Description": "10% off all equipment orders over $50,000"
}
```

---

## 8. GET/POST /pricingTiers

Tiered pricing structures — define price breaks by quantity or amount thresholds (e.g., 1–10 units at $X, 11–50 units at $Y).

**Count: 0 — Not yet configured**

**Mandatory Filters:** None  
**No valid q= fields validated**

**Required POST fields:** `ParentEntityType` — `"You must enter the ParentEntityType attribute"`

---

## 9. GET/POST /pricingTerms

Payment terms linked to pricing rules — allows pricing strategies to specify different terms for different customer segments (e.g., Net 30 for standard customers, Net 60 for large accounts).

**Count: 0 — Not yet configured**

**Mandatory Filters:** None  
**No valid q= fields validated**

**Required POST fields:** `AdjustmentType` (discount amount type), `AdjustmentAmount`, pricing `Currency`

---

## 10. GET /currencyConversionLists

Currency conversion rate lists for multi-currency pricing.

**Count: 0 — Not yet configured**

**Note:** `POST /currencyConversionLists` returns `"Invalid attribute 'Name' in the payload"` — field name for POST differs from what's expected; consult Oracle Pricing documentation for correct POST schema.

---

## 11. GET/POST /costLists

Cost lists — define the cost basis used for cost-plus pricing calculations.

**Count: 0 — Not yet configured**

**Mandatory Filters:** None  
**Query Parameters (validated):** `q=Status`, `q=StartDate`, `q=EndDate`, `q=Currency`

**Required POST fields:** `ChargeDefinitionId` (must be a valid charge definition — `"The value of the attribute ChargeDefinitionId isn't valid"`)

---

## 12. GET/POST /configuratorModels

Product configurator models — define valid configuration rules for configurable products (e.g., HVAC unit options, accessories, installation bundles).

**Count: 0 — Not yet configured**

**Mandatory Filters:** None  
**Query Parameters (validated):** `q=Name`

**Required POST fields:** `ModelId` (internal ID), `Name`, `DeletedFlag`

---

## 13. GET /sourcingRules

Sourcing rules define how to source supply for demand — relevant for planning and replenishment. POST is blocked (HTTP 403).

**Count: 0**  
**POST: 403 Forbidden**  
**Query Parameters (validated):** `q=OrganizationCode`

---

## Query Field Reference

| Endpoint | Valid q= Fields | Notes |
|---|---|---|
| `/pricingStrategyAssignments` | `StrategyAssignmentLevel`, `StrategyAssignmentLevelCode`, `PricingContext`, `PricingContextCode`, `TransactionType`, `TransactionTypeCode`, `StartDate` | `q=MatrixId` returns 500 when no data |
| `/pricingMatrixes` | `MatrixName`, `MatrixId` | MatrixName stores UUID values |
| `/pricingSegments` | `Dimension1`, `Dimension1Value`, `Dimension1KeyValue`, `MatrixId`, `MatrixRuleId` | MatrixId/RuleId return 500 when no match |
| `/priceLists` | `Currency`, `Status`, `StartDate`, `EndDate`, `BusinessUnitId`, `PriceListType` | `q=Name` is NOT a valid filter |
| `/pricingStrategies` | `BusinessUnitId`, `Status` | `q=Name` is NOT a valid filter |
| `/discountLists` | `Status`, `StartDate`, `EndDate`, `CurrencyCode` | `q=Name` is NOT a valid filter |
| `/promotions` | `PromotionCode`, `StartDate`, `EndDate` | `q=Name` is NOT a valid filter |
| `/costLists` | `Status`, `StartDate`, `EndDate`, `Currency` | `q=Name` is NOT a valid filter |
| `/configuratorModels` | `Name` | — |
| `/sourcingRules` | `OrganizationCode` | POST blocked (403) |

**Pattern observed:** `q=Name` is not a valid filter on any Oracle Pricing Cloud endpoint. Pricing objects are not queryable by name — use Status, Currency, BusinessUnitId, or date range filters instead.

---

## POST Required Fields Reference

| Endpoint | Required Fields | Key Error Codes |
|---|---|---|
| `/priceLists` | `Name` (unique), `Currency`, `StartDate`, `BusinessUnitId` | QP-2715100 (duplicate name), QP-2715246 (missing currency) |
| `/pricingStrategies` | `Name`, `BusinessUnitId` | "Business Unit isn't valid" |
| `/discountLists` | `DiscountListName`, `BusinessUnitId`, `CurrencyCode` | Field name is `DiscountListName`, not `Name` |
| `/promotions` | None enforced at API level | POST returns 201 with empty `{}` payload |
| `/pricingTiers` | `ParentEntityType` | — |
| `/pricingTerms` | `AdjustmentType`, `AdjustmentAmount`, `Currency` | QP-2715047 |
| `/costLists` | `ChargeDefinitionId` | Must be a valid configured charge definition |
| `/configuratorModels` | `ModelId`, `Name`, `DeletedFlag` | — |

---

## AIR Pricing Configuration — Current State

### What is Configured (live in TEST)

```
CONFIGURED ✅
├── Pricing Strategy Assignments (3)
│   ├── Sales Orders → Strategy matrix (by BU, Segment, Channel)
│   ├── Service Orders → Strategy matrix (by BU, Segment, Channel)
│   └── Material Transfers → Strategy matrix (by From/To BU)
│
├── Pricing Matrices (6)
│   ├── Sales Pricing Strategy Assignment (for Sales Orders)
│   ├── Sales Pricing Strategy Assignment (for Service Orders)
│   ├── Line Pricing Strategy Assignment (Material Transfer)
│   ├── Pricing Segment (customer classification)
│   ├── Subscription Rules
│   └── Subscription Entitlements
│
└── Pricing Segments (2)
    ├── AIR Corporate Pricing Segment (default)
    └── AIR Corporate Pricing Segment New (high Revenue Potential customers)
```

### What is Not Yet Configured (count:0)

```
NOT CONFIGURED ❌
├── Price Lists       ← item-level base prices not set
├── Discount Lists    ← no volume or customer discounts defined
├── Pricing Strategies ← no strategy objects created (strategies referenced
│                         in assignments must exist for pricing to resolve)
├── Promotions        ← no promotional pricing
├── Pricing Terms     ← no payment terms linked to pricing
├── Cost Lists        ← no cost-based pricing
└── Currency Conversion Lists ← no multi-currency conversion rates
```

**Implication:** The pricing engine framework is in place — the strategy assignment matrices are configured telling Oracle *how* to look up the right strategy. But the strategies themselves, and the price lists/discount lists they would reference, are empty. When a Sales Order is created in TEST today, the pricing engine would find the assignment matrix but fail to resolve a complete pricing strategy because no strategy objects exist yet.

---

## Oracle CPQ vs Oracle Pricing Cloud — Key Distinction

AIR's Lightspeed system handles quoting (customer-facing quote documents). In Oracle Fusion, the equivalent is either:

| Product | Purpose | Access |
|---|---|---|
| **Oracle CPQ Cloud** | Configure Price Quote — full customer-facing quote document, approval workflows, PDF generation | Separate URL/product not in fscmRestApi |
| **Oracle Pricing Cloud (QP)** | Pricing engine behind OM orders — calculates price when an order is created | ✅ These endpoints |
| **Oracle Order Management** | Sales orders (which can function as quotes) | `/salesOrders` endpoint (documented separately) |

For AIR's migration, the pricing data to load is: **Price Lists** (item prices) and optionally **Discount Lists** (customer-specific discounts), which feed into **Pricing Strategies** that are then referenced by the already-configured strategy assignment matrices.

---

## Pricing Setup Sequence

For AIR to complete the Oracle Pricing Cloud configuration, steps should follow this dependency order:

```
Step 1: Create Pricing Strategies (one per BU / customer segment combination)
        POST /pricingStrategies
        → "AIR EBS Corporate Strategy"
        → "AIR ATS Corporate Strategy"
        → "AIR EBS New Customer Strategy"
        → etc.

Step 2: Create Price Lists (item-level base prices)
        POST /priceLists
        → "AIR EBS Standard Price List" (USD)
        → Link to Pricing Strategies from Step 1

Step 3: Create Discount Lists (optional — volume/customer discounts)
        POST /discountLists
        → "AIR Large Account Volume Discount"

Step 4: Populate Pricing Matrix Rules (update the 3 existing matrices)
        → Set Pricing Strategy column in the Sales/Service/Material Transfer matrices
        → Link BU + Segment combinations to strategies from Step 1
        → This makes the pricing engine resolve end-to-end

Step 5: Create Promotions (if applicable)
        POST /promotions
        → Seasonal or campaign-specific pricing

Step 6: Test via Sales Order
        POST /salesOrders → pricing should auto-calculate from price list
```

---

## Role-to-Operation Matrix

| Operation | REST API | Oracle Seeded Role |
|---|---|---|
| View pricing strategy assignments | GET /pricingStrategyAssignments | Pricing Manager |
| View pricing matrices | GET /pricingMatrixes | Pricing Manager |
| View pricing segments | GET /pricingSegments | Pricing Manager |
| Create price lists | POST /priceLists | Pricing Manager |
| Create pricing strategies | POST /pricingStrategies | Pricing Administrator |
| Create discount lists | POST /discountLists | Pricing Manager |
| Create promotions | POST /promotions | Pricing Manager |
| View cost lists | GET /costLists | Pricing Manager |
| Create cost lists | POST /costLists | Pricing Administrator |

**Oracle Seeded Job Roles:**
- `ORA_QP_PRICING_ADMINISTRATOR_JOB` — Full pricing administration
- `ORA_QP_PRICING_MANAGER_JOB` — Create and manage price lists, discount lists, strategies
- `ORA_QP_PRICING_ANALYST_JOB` — Read-only pricing inquiry and reporting

---

## Validation Notes

1. **`q=Name` does not work on any pricing endpoint.** Oracle Pricing Cloud objects are not searchable by name. Use `Status`, `Currency`, `BusinessUnitId`, or date range filters. This is a consistent behavior across `/priceLists`, `/pricingStrategies`, `/discountLists`, `/promotions`, and `/costLists`.

2. **MatrixName stores internal UUIDs, not human-readable names.** The `MatrixName` field in `/pricingMatrixes` holds a UUID (e.g., `88704aca-8a7f-4e78-a3b3-0a66470e8359`), not the display name. The readable name is in `MatrixClassName` (e.g., "Sales Pricing Strategy Assignment"). When querying `q=MatrixName`, use the UUID value.

3. **Pricing strategy assignments are configured but strategies themselves don't exist yet.** The three strategy assignment matrices reference pricing strategies that have not been created via `/pricingStrategies`. This means the pricing engine framework is wired (the routing logic exists) but the destination strategies are empty — Sales Orders created in TEST today would not resolve a valid price.

4. **`POST /promotions` accepts an empty `{}` payload** and returns HTTP 201 with an empty response body. This appears to be a quirk of the promotions endpoint where the resource is created with all-null fields. The promotion is not visible in a GET — Oracle likely garbage-collects zero-field objects, or they require additional fields to become visible.

5. **`POST /sourcingRules` is blocked (403).** Sourcing rules are configured through Oracle Planning / Supply Chain Management and are not writeable via the FSCM REST API with the current integration user's roles.

6. **`POST /discountLists` uses `DiscountListName`, not `Name`.** This is an inconsistency across the pricing module — most resources use `Name`, but DiscountListHeader uses `DiscountListName` as the payload field. Using `Name` returns "Attribute Name in DiscountListHeaderTLEO is required."

7. **`POST /priceLists` currency must be Oracle-configured.** The error "The value of the attribute Currency isn't valid" means the currency code must exist in Oracle Fusion's currency setup (Manage Currencies). USD, CAD, EUR are typically pre-seeded; custom currencies require setup.

8. **Subscription matrices are live.** Two of the six matrices (Subscription Rules and Subscription Entitlements) were created by `bhava.vemuru` and `mohit.gupta` in January 2026, suggesting AIR is also configuring Oracle Subscription Management — a distinct product add-on for recurring revenue contracts, service agreements, and entitlements.

---

*Document covers Oracle Fusion Quote & Pricing REST API validation against AIR TEST environment (11.13.18.05). 13 endpoints validated. Pricing engine framework is configured (3 strategy assignments, 6 matrices, 2 segments). Price lists, strategies, discount lists not yet created — pricing engine is wired but empty. No Oracle CPQ or native Quote document endpoints present in this REST catalog version.*
