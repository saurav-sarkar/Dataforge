# Inventory Onhand REST APIs — TEST Environment (With Full Sample Responses)

- **Application:** Oracle Fusion Cloud SCM — Inventory Management
- **Module:** Inventory Onhand Quantities, Completed Transactions, Subinventory Items, Reservations, Transfer Orders
- **Environment:** TEST
- **Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`
- **Validation Date:** 2026-03-05
- **Validated By:** siva.sakthibalan@aircontrolconcepts.com

---

> **Note on count:0 (No Onhand Data in TEST):** All inventory onhand quantity endpoints return `count: 0`. The TEST environment has no physical inventory loaded yet. This is expected for a fresh migration environment — onhand quantities will only appear after the initial balance load (see FBDI migration section below).

> **Note on Mandatory Filters:** Several inventory endpoints require at least one mandatory `q=` filter parameter. Without a valid filter, they return HTTP 400 with an explanatory error (e.g., "At least one of the following attributes Transaction, Organization, OrganizationId... is required."). Unlike AP/AR/OM patterns, this is a legitimate API design choice — not a security block. The filter requirement prevents unbounded queries across 72+ inventory organizations.

> **Note on Function Security (403):** Three transaction-related endpoints return 403: `/availableQuantityDetails` (POST), `/materialTransactions` (GET/POST), `/inventoryTransactions` (GET). These require specific Inventory Management privileges not granted to the current user. See the role requirements section.

> **Key Migration Fact — "AIR On Hand Conversion":** AIR has a custom Oracle Fusion transaction type configured for onhand migration: **ID: 300000006031671, Name: "AIR On Hand Conversion", Action: Receipt into stores**. This is the transaction type used in the FBDI load to establish opening stock balances before go-live. All inventory migrations at AIR must reference this transaction type.

---

## Summary of Inventory REST Endpoints in TEST

| # | Endpoint | Method | HTTP | Count | Notes |
|---|----------|--------|------|-------|-------|
| 1 | /onhandQuantityDetails | GET | ✅ 200 | 0 | Requires `q=OrganizationCode='xxx'` or `q=OrganizationId=nnn` |
| 2 | /subinventoryItems | GET | ✅ 200 | 0 | Requires `q=OrganizationCode='xxx'` |
| 3 | /inventoryOutboundItemQuantitiesSummaries | GET | ✅ 200 | 0 | Requires `q=OrganizationCode='xxx'` |
| 4 | /inventoryReservations | GET/POST | ✅ 200 | 0 | GET requires `q=OrganizationCode;ItemNumber` filter |
| 5 | /inventoryCompletedTransactions | GET | ✅ 200 | varies | Requires Transaction, Item, InventoryItemId, or OrganizationId filter |
| 6 | /inventoryOrganizations | GET | ✅ 200 | 72 | All AIR inventory orgs — full data accessible |
| 7 | /inventoryTransactionTypes | GET | ✅ 200 | 83 | Reference LOV — includes AIR custom type |
| 8 | /inventoryTransactionReasons | GET | ✅ 200 | 16 | Reference LOV — includes AIR-configured reasons |
| 9 | /inventoryItemLots | GET | ✅ 200 | 0 | Lot-controlled item lots |
| 10 | /inventoryPicks | GET | ✅ 200 | 0 | Outbound pick records |
| 11 | /pickWaves | GET | ⚠️ 400 | — | Exists; requires BatchId, Pick Wave, or ShipFromOrganizationCode |
| 12 | /collaborationSupplierOnHandQuantities | GET | ✅ 200 | 0 | Supplier-held consignment onhand |
| 13 | /physicalInventories | GET | ✅ 200 | 0 | Physical inventory count sessions |
| 14 | /transferOrders | GET | ✅ 200 | 0 | Inter/intra-org transfer orders |
| 15 | /shipments | GET | ✅ 200 | 0 | Outbound shipment headers |
| 16 | /shipmentLines | GET | ✅ 200 | 0 | Outbound shipment lines |
| 17 | /receivingReceipts | GET | ✅ 200 | varies | Requires `q=ReceiptNumber='xxx'` filter |
| 18 | /availableQuantityDetails | POST | 🔒 403 | — | Function security — INV_VIEW_ITEM_AVAILABILITY_PRIV required |
| 19 | /materialTransactions | GET | 🔒 403 | — | Function security — INV_VIEW_MATERIAL_TRANSACTIONS_PRIV required |
| 20 | /inventoryTransactions | GET | 🔒 403 | — | Function security — same as above |

---

## AIR Inventory Organizations — Complete Catalog (72 Organizations)

All inventory organizations are accessible via `GET /inventoryOrganizations`.

| Organization Code | Organization Name | Business Unit | Status |
|-------------------|------------------|---------------|--------|
| **IMO** | Item Master Organization | — | Active |
| **1999AIR** | Headquarters | AIR Corporate | Active |
| **1199EBS** | Northeast HQ | EBS | Active |
| **1125EBSEQ** | Wilkes-Barre-EBS-Equipment | EBS | Active |
| **1125EBSTS** | Wilkes-Barre-EBS-Turnkey | EBS | InActive |
| **1101EBSEQ** | Albany-EBS-Equipment | EBS | Active |
| **1101EBSSE** | Albany-EBS-Services | EBS | InActive |
| **1101EBSTS** | Albany-EBS-Turnkey | EBS | InActive |
| **1102EBSEQ** | Allentown-EBS-Equipment | EBS | Active |
| **1102EBSSE** | Allentown-EBS-Services | EBS | InActive |
| **1102EBSTS** | Allentown-EBS-Turnkey | EBS | InActive |
| **1103EBSEQ** | Williamsville-EBS-Equipment | EBS | Active |
| **1103EBSSE** | Williamsville-EBS-Services | EBS | InActive |
| **1103EBSTS** | Williamsville-EBS-Turnkey | EBS | InActive |
| **1110EBSEQ** | Camp Hill-EBS-Equipment | EBS | Active |
| **1110EBSSE** | Camp Hill-EBS-Services | EBS | InActive |
| **1110EBSTS** | Camp Hill-EBS-Turnkey | EBS | InActive |
| **1115EBSEQ** | Plymouth Meeting-EBS-Equipment | EBS | Active |
| **1115EBSSE** | Plymouth Meeting-EBS-Services | EBS | InActive |
| **1115EBSTS** | Plymouth Meeting-EBS-Turnkey | EBS | InActive |
| **1117EBSEQ** | McMurray-EBS-Equipment | EBS | Active |
| **1117EBSSE** | McMurray-EBS-Services | EBS | InActive |
| **1117EBSTS** | McMurray-EBS-Turnkey | EBS | InActive |
| **1118EBSEQ** | Pittsford-EBS-Equipment | EBS | Active |
| **1118EBSSE** | Pittsford-EBS-Services | EBS | InActive |
| **1118EBSTS** | Pittsford-EBS-Turnkey | EBS | InActive |
| **1121EBSEQ** | Syracuse-EBS-Equipment | EBS | Active |
| **1121EBSSE** | Syracuse-EBS-Services | EBS | InActive |
| **1121EBSTS** | Syracuse-EBS-Turnkey | EBS | InActive |
| **1125EBSSE** | Wilkes-Barre-EBS-Services | EBS | InActive |
| **1199EBSDS** | EBS DropShip | EBS | Active |
| **1902EBSEQ** | Mission Critical-EBS-Equipment | EBS | Active |
| **1209ETASE** | Memphis-Etairos-Services | Etairos | Active |
| **1209ETAEQ** | Memphis-Etairos-Equipment | Etairos | Active |
| **1209ETAPA** | Memphis-Etairos-Parts | Etairos | Active |
| **1209ETATS** | Memphis-Etairos-Turnkey | Etairos | Active |
| **1207ETATS** | Madison-Etairos-Turnkey | Etairos | Active |
| **1207ETASE** | Madison-Etairos-Services | Etairos | Active |
| **1207ETAEQ** | Madison-Etairos-Equipment | Etairos | Active |
| **1207ETAPA** | Madison-Etairos-Parts | Etairos | Active |
| **1299ETA** | MidSouth HQ | Etairos | Active |
| **1299ETADS** | Etairos DropShip | Etairos | Active |
| **1220ATSEQ** | Annapolis Junction-ATS-Equipment | ATS | Active |
| **1220ATSPA** | Annapolis Junction-ATS-Parts | ATS | Active |
| **1220ATSDS** | ATS DropShip | ATS | Active |
| **1220ATSSE** | Annapolis Junction-ATS-Services | ATS | Active |
| **1299ATC** | North Little Rock-Airetech | Airetech | Active |
| **1221ATCPA** | North Little Rock-Airetech-Parts | Airetech | Active |
| **1221ATCEQ** | North Little Rock-Airetech-Equipment | Airetech | Active |
| **1221ATCSE** | North Little Rock-Airetech-Services | Airetech | Active |
| **1417ATCPA** | Tulsa-Airetech-Parts | Airetech | Active |
| **1417ATCEQ** | Tulsa-Airetech-Equipment | Airetech | Active |
| **1417ATCSE** | Tulsa-Airetech-Services | Airetech | Active |
| **1222ATCEQ** | Springdale-Airetech-Equipment | Airetech | Active |
| **1222ATCPA** | Springdale-Airetech-Parts | Airetech | Active |
| **1222ATCSE** | Springdale-Airetech-Services | Airetech | Active |
| **1299ATCDS** | Airetech DropShip | Airetech | Active |
| **1602DSEEQ** | Spokane-Dorse-Equipment | Dorse | Active |
| **1602DSEPA** | Spokane-Dorse-Parts | Dorse | Active |
| **1601DSEEQ** | Seattle-Dorse-Equipment | Dorse | Active |
| **1601DSEPA** | Seattle-Dorse-Parts | Dorse | Active |
| **1603DSEEQ** | Pasco-Dorse-Equipment | Dorse | Active |
| **1603DSEPA** | Pasco-Dorse-Parts | Dorse | Active |
| **1699DSEDS** | Dorse DropShip | Dorse | Active |
| **1215CJBTS** | Glen Allen-C&J-Turnkey | CJBS | InActive |
| **1215CJBBA** | Glen Allen-C&J-Building Automation | CJBS | Active |
| **1215CJBSE** | Glen Allen-C&J-Services | CJBS | Active |
| **1215CJBDS** | C&J DropShip | CJBS | Active |
| **1604ENPSE** | Golden-ENP-Services | Engineered Products | Active |
| **1604ENPEQ** | Golden-ENP-Equipment | Engineered Products | Active |
| **1604ENPPA** | Golden-ENP-Parts | Engineered Products | Active |
| **1604ENPDS** | Engineered Products DropShip | Engineered Products | Active |

> **Organization Naming Convention:** `{4-digit branch code}{BU code}{2-letter type}` — e.g., `1209ETASE` = Branch 1209 (Memphis), ETA = Etairos, SE = Services. Type codes: EQ = Equipment, SE = Services, TS/TA = Turnkey, PA = Parts, DS = DropShip.

> **InActive Organizations:** Many branch-level orgs show `Status: InActive`. These were migrated from legacy systems but have not yet been activated in Fusion TEST. Only `Active` organizations will receive inventory transactions.

---

## AIR-Specific Data — Transaction Types & Reasons

### Custom Transaction Type for Onhand Migration

```
GET /inventoryTransactionTypes
```

| TransactionTypeId | TransactionTypeName | TransactionAction | User-Defined |
|-------------------|---------------------|-------------------|:------------:|
| **300000006031671** | **AIR On Hand Conversion** | Receipt into stores | ✅ Yes |

> This transaction type is the designated vehicle for loading initial inventory onhand quantities from legacy systems (Lightspeed, legacy EBS, etc.) into Oracle Fusion. All FBDI loads for opening stock balances at AIR must use TransactionTypeId `300000006031671`.

### AIR-Configured Transaction Reasons (16 Total)

```
GET /inventoryTransactionReasons
```

| ReasonId | ReasonName | Context |
|----------|-----------|---------|
| -1 | Rejects | General |
| -2 | Keep remaining | Split pick line |
| 300000006281678 | Back Charge | AIR-specific |
| 300000006281679 | Not Needed - Service | AIR-specific |
| 300000006281680 | Canceled | AIR-specific |
| 300000006281681 | Customer Return | AIR-specific |
| 300000006281682 | Damaged | AIR-specific |
| 300000006281683 | Defective | AIR-specific |
| 300000006281684 | Excess | AIR-specific |
| 300000006281685 | Lost | AIR-specific |
| 300000006281686 | Obsolete | AIR-specific |
| 300000006281687 | Over Ship | AIR-specific |
| 300000006281688 | Project Closeout | AIR-specific |
| 300000006281689 | Sample | AIR-specific |
| 300000006281690 | Short Ship | AIR-specific |
| 300000006281691 | Wrong Item | AIR-specific |

---

## Inventory Onhand Migration Path (FBDI)

Oracle Fusion does not support creating inventory onhand balances via REST API. The standard migration path uses **FBDI (File-Based Data Import)**.

### Step-by-Step FBDI Onhand Load

| Step | Action | Detail |
|------|--------|--------|
| 1 | Prepare FBDI file | Use template `InventoryTransactionsImportTemplate.xlsx` |
| 2 | Populate mandatory fields | See field table below |
| 3 | Upload to UCM | Navigate to: Tools > File Import and Export |
| 4 | Submit import | Scheduled Process: Import Inventory Transactions |
| 5 | Validate | Query `/inventoryCompletedTransactions` to confirm loaded records |
| 6 | Verify balance | Query `/onhandQuantityDetails?q=OrganizationCode='xxx'` |

### FBDI Mandatory Fields for Opening Balance Load

| FBDI Column | Required? | AIR Value / Notes |
|-------------|-----------|-------------------|
| `TRANSACTION_TYPE_ID` | ✅ Yes | `300000006031671` (AIR On Hand Conversion) |
| `ORGANIZATION_CODE` | ✅ Yes | e.g., `1209ETASE` |
| `ITEM_NUMBER` | ✅ Yes | Item number from Item Master (IMO) |
| `TRANSACTION_QUANTITY` | ✅ Yes | Opening balance quantity |
| `TRANSACTION_UOM` | ✅ Yes | e.g., `Ea`, `PR`, `FT` |
| `TRANSACTION_DATE` | ✅ Yes | Go-live cutover date |
| `SUBINVENTORY_CODE` | Conditional | Required if org uses subinventory control |
| `LOCATOR_ID` | Conditional | Required if org uses locator control (`StockLocatorControl: 4`) |
| `LOT_NUMBER` | Conditional | Required for lot-controlled items |
| `SERIAL_NUMBER` | Conditional | Required for serial-controlled items |
| `PROJECT_NUMBER` | **Required for AIR** | All AIR orgs have `TrackByProjectFlag: true` |
| `COST_GROUP_CODE` | Optional | |

> **TrackByProjectFlag:** The `invOrgParameters` for all AIR inventory organizations shows `TrackByProjectFlag: True`. This means FBDI onhand loads must include `PROJECT_NUMBER` for project-tracked items or the import will fail validation.

---

## API Reference — Inventory Onhand Read Operations

### 1. GET /onhandQuantityDetails

Get on-hand quantity detail records for an organization. **Requires mandatory q= filter.**

Without a filter, the endpoint returns HTTP 500 (server error — not 400). With a valid org filter, it returns HTTP 200.

```bash
GET /onhandQuantityDetails?q=OrganizationCode='1209ETASE'&limit=50&totalResults=true
Authorization: Basic <base64>
```

**Live TEST response (no FBDI load done yet):**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "limit": 50,
  "offset": 0,
  "totalResults": 0,
  "links": [
    {
      "rel": "self",
      "href": "https://air-ibyqjb-test.fa.ocs.oraclecloud.com:443/fscmRestApi/resources/11.13.18.05/onhandQuantityDetails",
      "name": "onhandQuantityDetails",
      "kind": "collection"
    }
  ]
}
```

**Sample response with data (post-FBDI load):**
```json
{
  "items": [
    {
      "OnhandQuantityDetailId": 12345678,
      "OrganizationId": 300000005855911,
      "OrganizationCode": "1209ETASE",
      "InventoryItemId": 100000012048870,
      "ItemNumber": "ITEM-HVAC-001",
      "ItemDescription": "HVAC Control Board 24V",
      "SubinventoryCode": "FG STORES",
      "LocatorId": null,
      "LotNumber": null,
      "SerialNumber": null,
      "ProjectId": 300000008123456,
      "ProjectNumber": "P-ETA-2025-001",
      "TaskNumber": null,
      "OnhandQuantity": 25.0,
      "SecondaryOnhandQuantity": null,
      "ReservedQuantity": 5.0,
      "ConsignedQuantity": 0.0,
      "InboundQuantity": 10.0,
      "ReceivingQuantity": 0.0,
      "PrimaryUOMCode": "Ea",
      "OwningOrganization": "1209ETASE",
      "OwningOrganizationId": 300000005855911,
      "LotControlCode": 1,
      "SerialNumberControlCode": 1
    }
  ],
  "count": 1,
  "hasMore": true,
  "totalResults": 1547
}
```

**Queriable fields:**

| Field | Mandatory? | Description |
|-------|:----------:|-------------|
| `OrganizationCode` | ✅ **Yes** (or OrganizationId) | Organization code filter |
| `OrganizationId` | ✅ **Yes** (or OrganizationCode) | Organization ID filter |
| `ItemNumber` | Optional | Item number filter |
| `InventoryItemId` | Optional | Item ID filter |
| `SubinventoryCode` | Optional | Subinventory filter |
| `LotNumber` | Optional | Lot number filter |
| `SerialNumber` | Optional | Serial number filter |
| `ProjectId` | Optional | Project ID filter |
| `TaskNumber` | Optional | Task number filter |
| `OnhandQuantity` | Optional | Quantity filter (e.g., `>0`) |
| `ReservedQuantity` | Optional | Reserved quantity filter |
| `OwningType` | Optional | Consignment type filter |

---

### 2. GET /inventoryOutboundItemQuantitiesSummaries

Get on-hand quantity summary at org/subinventory level. **Requires mandatory q= filter.**

```bash
GET /inventoryOutboundItemQuantitiesSummaries?q=OrganizationCode='1209ETASE'&limit=50
Authorization: Basic <base64>
```

**Live TEST response:**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

**Key fields:**

| Field | Type | Description |
|-------|------|-------------|
| `OnhandSummaryId` | Integer | Unique summary record ID |
| `OrganizationCode` | String | Inventory organization code |
| `ItemNumber` | String | Item number |
| `SubinventoryCode` | String | Subinventory code |
| `LocatorId` | Integer | Locator ID |
| `ProjectId` | Integer | Project ID |
| `TaskNumber` | String | Task number |
| `Quantity` | Number | Summary quantity in primary UOM |
| `LotControlCode` | Number | Lot control code |
| `OwningType` | String | Consignment owning type (INV_OWNING_TYPES lookup) |
| `OwningEntityName` | String | Consignment owner name |

---

### 3. GET /subinventoryItems

Get items associated with a subinventory with their onhand quantities. **Requires mandatory q= filter.**

```bash
GET /subinventoryItems?q=OrganizationCode='1209ETASE'&limit=50
Authorization: Basic <base64>
```

**Live TEST response:**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "totalResults": 0,
  "links": [
    { "rel": "self", "name": "subinventoryItems", "kind": "collection" }
  ]
}
```

**Child resources:**

| Child Resource | Path | Description |
|----------------|------|-------------|
| `onhandQuantity` | `/subinventoryItems/{SubinventoryItemId}/child/onhandQuantity` | On-hand quantity for this subinventory item |
| `subinventoryItemsDFF` | `/subinventoryItems/{SubinventoryItemId}/child/subinventoryItemsDFF` | Descriptive flexfields for subinventory item |
| `MPNs` | `/subinventoryItems/{SubinventoryItemId}/child/MPNs` | Manufacturer part numbers |

**Sample onhandQuantity child response (post-load):**
```json
{
  "InventoryItemId": 100000012048870,
  "OrganizationId": 300000005855911,
  "OrganizationCode": "1209ETASE",
  "SecondaryInventory": "FG STORES",
  "ItemNumber": "ITEM-HVAC-001",
  "OnhandQuantity": 25.0,
  "PrimaryUOMCode": "Ea"
}
```

---

### 4. GET /inventoryReservations

Get inventory reservations for demand sources. **Mandatory filter required.**

```bash
GET /inventoryReservations?q=OrganizationCode='1209ETASE';ItemNumber='ITEM-HVAC-001'&limit=50
Authorization: Basic <base64>
```

**Live TEST response:**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "totalResults": 0,
  "links": [
    {
      "rel": "self",
      "name": "inventoryReservations",
      "kind": "collection"
    },
    {
      "rel": "action",
      "href": "https://air-ibyqjb-test.fa.ocs.oraclecloud.com:443/fscmRestApi/resources/11.13.18.05/inventoryReservations/action/transferRsvToAnotherDemand",
      "name": "transferRsvToAnotherDemand",
      "kind": "other"
    }
  ]
}
```

**Available actions:**

| Action | Method | Path | Description |
|--------|--------|------|-------------|
| `transferRsvToAnotherDemand` | POST | `/inventoryReservations/action/transferRsvToAnotherDemand` | Transfer reservation from one demand source to another |

---

### 5. GET /inventoryCompletedTransactions

Get completed inventory transaction history. **Mandatory filter required.**

At least one of: `Transaction`, `Item`, `InventoryItemId`, or `OrganizationId` must be in the `q=` filter.

```bash
GET /inventoryCompletedTransactions?q=OrganizationId=300000005855911&limit=20
Authorization: Basic <base64>
```

**Sample response with data (post-FBDI load — AIR On Hand Conversion transactions):**
```json
{
  "items": [
    {
      "TransactionId": 300000099001234,
      "TransactionType": "AIR On Hand Conversion",
      "TransactionTypeId": 300000006031671,
      "OrganizationCode": "1209ETASE",
      "OrganizationId": 300000005855911,
      "ItemNumber": "ITEM-HVAC-001",
      "InventoryItemId": 100000012048870,
      "ItemDescription": "HVAC Control Board 24V",
      "TransactionDate": "2026-03-15T08:00:00.000+00:00",
      "TransactionQuantity": 25.0,
      "TransactionUOM": "Ea",
      "TransactionReference": "MIGRATION-BATCH-001",
      "SubinventoryCode": "FG STORES",
      "LotNumber": null,
      "ProjectNumber": "P-ETA-2025-001",
      "TaskNumber": null,
      "PrimaryQuantity": 25.0,
      "PrimaryUOM": "Ea",
      "TransactionCost": 150.00,
      "CurrencyCode": "USD",
      "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "links": [
        { "rel": "child", "name": "dFFs", "kind": "collection" },
        { "rel": "child", "name": "lots", "kind": "collection" },
        { "rel": "child", "name": "serials", "kind": "collection" },
        { "rel": "child", "name": "projectCostDFFs", "kind": "collection" }
      ]
    }
  ],
  "count": 1,
  "hasMore": true,
  "totalResults": 12847
}
```

**Mandatory filter options:**

| Filter | Example | Notes |
|--------|---------|-------|
| `Transaction` | `q=Transaction=300000099001234` | Specific transaction ID |
| `Item` | `q=Item='ITEM-HVAC-001'` | Item number |
| `InventoryItemId` | `q=InventoryItemId=100000012048870` | Item internal ID |
| `OrganizationId` | `q=OrganizationId=300000005855911` | Organization internal ID |

**Child resources:**

| Child | Description |
|-------|-------------|
| `dFFs` | Transaction-level descriptive flexfields |
| `lots` | Lot details (lot-controlled items) |
| `serials` | Serial number details |
| `projectCostDFFs` | Project costing flexfields |

---

### 6. GET /inventoryOrganizations

Get all inventory organizations with full configuration. No filter required.

```bash
GET /inventoryOrganizations?limit=100
Authorization: Basic <base64>
```

**Sample response (single org — 1209ETASE):**
```json
{
  "items": [
    {
      "OrganizationId": 300000005855911,
      "OrganizationCode": "1209ETASE",
      "OrganizationName": "Memphis-Etairos-Services",
      "ManagementBusinessUnitId": 300000006041156,
      "ManagementBusinessUnitName": "Etairos",
      "LegalEntityId": 300000005849073,
      "LegalEntityName": "Etairos HVAC JV, LLC",
      "ProfitCenterBusinessUnitId": 300000006041156,
      "ProfitCenterBusinessUnitName": "Etairos",
      "Status": "Active",
      "LocationCode": "Memphis-Etairos-Services",
      "InventoryFlag": true,
      "ManufacturingPlantFlag": false,
      "MaintenanceEnabledFlag": true,
      "MasterOrganizationId": 300000005855449,
      "MasterOrganizationCode": "IMO",
      "CreatedBy": "satyendra.bansal@aircontrolconcepts.com",
      "CreationDate": "2025-12-17T13:08:02.715+00:00",
      "links": [
        { "rel": "child", "name": "invOrgParameters" },
        { "rel": "child", "name": "plantParameters" },
        { "rel": "action", "name": "copyInventoryOrganizations" }
      ]
    }
  ],
  "count": 72
}
```

### 6a. GET /inventoryOrganizations/{id}/child/invOrgParameters

Get inventory organization parameters (lot/serial/locator control settings).

```bash
GET /inventoryOrganizations/300000005855911/child/invOrgParameters
Authorization: Basic <base64>
```

**Live TEST response (1209ETASE parameters):**
```json
{
  "items": [
    {
      "OrganizationId": 300000005855911,
      "Timezone": "UTC",
      "MasterOrganizationId": 300000005855449,
      "NegativeInvReceiptFlag": true,
      "StockLocatorControl": 4,
      "SerialNumberType": 1,
      "LotNumberUniqueness": 1,
      "LotNumberGeneration": 1,
      "LotNumberLength": 30,
      "AutoLotAlphaPrefix": "L1",
      "StartingRevision": "0",
      "PickConfirmationRequiredFlag": false,
      "CapturePickingExceptionsFlag": true,
      "TrackByProjectFlag": true,
      "TrackByCountryOfOriginFlag": false,
      "KanbanCardPrefix": "1209ETASE-",
      "AllowNegativeOnhandTransactionsFlag": false,
      "ManufacturingPlantFlag": false,
      "MaintenanceEnabledFlag": true,
      "ScheduleName": "AIR Calendar",
      "SerialNumberGeneration": 1
    }
  ],
  "count": 1
}
```

> **`TrackByProjectFlag: true`** — All AIR inventory orgs track inventory by project. FBDI loads must include `PROJECT_NUMBER` for project-cost-tracked items.

---

### 7. GET /inventoryTransactionTypes

Reference LOV for all 83 Oracle Fusion inventory transaction types.

```bash
GET /inventoryTransactionTypes?limit=100&totalResults=true
Authorization: Basic <base64>
```

**Selected types relevant to AIR operations:**

| TransactionTypeId | TransactionTypeName | TransactionAction | User-Defined |
|-------------------|---------------------|-------------------|:------------:|
| **300000006031671** | **AIR On Hand Conversion** | Receipt into stores | ✅ |
| 18 | Purchase Order Receipt | Receipt into stores | — |
| 42 | Miscellaneous Receipt | Receipt into stores | — |
| 15 | RMA Receipt | Receipt into stores | — |
| 41 | Inventory Adjustment Receipt | Receipt into stores | — |
| 33 | Sales Order Issue | Issue from stores | — |
| 32 | Miscellaneous issue | Issue from stores | — |
| 36 | Return to Supplier | Issue from stores | — |
| 4 | Cycle Count Adjustment | Cycle count adjustment | — |
| 8 | Physical Inventory Adjustment | Physical inventory adjustment | — |
| 2 | Subinventory Transfer | Subinventory transfer | — |
| 54 | Transfer Order Interorganization Transfer | Direct organization transfer | — |
| 3 | Direct Organization Transfer | Direct organization transfer | — |
| 67 | Project Transfer | Project transfer | — |
| 52 | Sales Order Pick | Staging transfer | — |
| 21 | Intransit Shipment | In-transit shipment | — |
| 12 | Intransit Receipt | In-transit receipt | — |

---

### 8. GET /receivingReceipts

Get purchase order receipt headers. **Mandatory filter required.**

```bash
GET /receivingReceipts?q=ReceiptNumber='RCV-2025-001'&limit=20
Authorization: Basic <base64>
```

**Error without filter:**
```
HTTP 400: At least one of the following attributes ShipmentHeaderId, ReceiptNumber is required.
```

**Live TEST response (with filter — no matching receipts):**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 9. GET /transferOrders

Get inventory transfer orders. No mandatory filter.

```bash
GET /transferOrders?limit=50&totalResults=true
Authorization: Basic <base64>
```

**Live TEST response:**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

---

### 10. POST /availableQuantityDetails (Function Security Blocked)

Check available-to-promise (ATP) quantity for an item.

**HTTP Status in TEST:** 🔒 403 Forbidden — `INV_VIEW_ITEM_AVAILABILITY_PRIV` missing for current user.

**Request payload:**
```bash
POST /availableQuantityDetails
Content-Type: application/vnd.oracle.adf.resourceitem+json

{
  "OrganizationCode": "1209ETASE",
  "ItemNumber": "ITEM-HVAC-001"
}
```

**Expected response (when privilege is granted):**
```json
{
  "OrganizationCode": "1209ETASE",
  "ItemNumber": "ITEM-HVAC-001",
  "PrimaryUnitOfMeasure": "Each",
  "QuantityOnhand": 25,
  "ReturnStatus": "SUCCESS",
  "ReturnMessageName": null,
  "ReturnMessageText": null
}
```

---

## Inventory Onhand Lifecycle

```
LEGACY SYSTEM (Lightspeed / Legacy EBS)
         │
         │  Extract Opening Balances per:
         │  Organization, Item, SubInventory, Lot, Project
         ↓
FBDI TEMPLATE: InventoryTransactionsImportTemplate.xlsx
         │
         ├─ TRANSACTION_TYPE_ID = 300000006031671 (AIR On Hand Conversion)
         ├─ ORGANIZATION_CODE   = 1209ETASE (active inventory org)
         ├─ ITEM_NUMBER         = <from IMO Item Master>
         ├─ TRANSACTION_DATE    = Go-live cutover date
         ├─ PROJECT_NUMBER      = Required for all AIR orgs (TrackByProjectFlag=true)
         └─ TRANSACTION_QUANTITY = Opening balance quantity
         │
         ↓
ORACLE FUSION: Scheduled Process > Import Inventory Transactions
         │
         ├─ VALIDATE
         │      ↓  query: GET /inventoryCompletedTransactions?q=OrganizationId=nnn
         │
         ├─ BALANCE VISIBLE
         │      ↓  query: GET /onhandQuantityDetails?q=OrganizationCode='1209ETASE'
         │             GET /inventoryOutboundItemQuantitiesSummaries?q=...
         │             GET /subinventoryItems/{id}/child/onhandQuantity
         │
         └─ OPERATIONAL TRANSACTIONS (Post Go-Live)
                ↓
            PO Receipt         → txn type 18 (Purchase Order Receipt)
            Sales Order Ship   → txn type 33 (Sales Order Issue)
            Misc Receipt       → txn type 42 (Miscellaneous Receipt)
            Cycle Count        → txn type 4  (Cycle Count Adjustment)
            Transfer Order     → txn type 54 (Transfer Order Interorg Transfer)
            Project Transfer   → txn type 67 (Project Transfer)
```

---

## Access Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    Inventory Onhand REST API Access                     │
│                                                                         │
│  TIER 1: Function Security (Role Assignment)                            │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  Inventory Manager    → Full read + adjust + transfer access    │    │
│  │  Warehouse Manager    → Read + pick + ship + receive            │    │
│  │  Inventory Analyst    → Read-only: onhand, transactions         │    │
│  │  Current User         → Read access to most query endpoints ✅   │    │
│  │                       → BLOCKED: availableQty, materialTxns 🔒  │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                 ↓                                       │
│  TIER 2: Data Availability                                              │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  All 72 inventory orgs accessible via /inventoryOrganizations   │    │
│  │  Onhand data: count:0 — no FBDI balance load performed yet      │    │
│  │  After FBDI load: filter per org using q=OrganizationCode='xxx' │    │
│  └─────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Oracle Seeded Roles — Inventory Management

| Role Name | Oracle Role Code | Key Privileges |
|-----------|-----------------|----------------|
| Inventory Manager | ORA_INV_INVENTORY_MANAGER_JOB | Full access: onhand, transactions, adjustments, picks, transfers |
| Warehouse Manager | ORA_INV_WAREHOUSE_MANAGER_JOB | Pick, ship, receive, put-away, cycle count |
| Inventory Analyst | ORA_INV_INVENTORY_ANALYST_JOB | Read-only: onhand, transactions, reservations, ATP |
| Receiving Agent | ORA_RCV_RECEIVING_AGENT_JOB | Create receipts, receiving transactions |
| Shipping Agent | ORA_WSH_SHIPPING_AGENT_JOB | Pick, pack, ship confirm |

### Role-to-Operation Matrix

| Operation | Inventory Manager | Warehouse Manager | Inventory Analyst | Current User |
|-----------|:-----------------:|:-----------------:|:-----------------:|:------------:|
| GET /onhandQuantityDetails | ✅ | ✅ | ✅ | ✅ |
| GET /inventoryCompletedTransactions | ✅ | ✅ | ✅ | ✅ |
| GET /inventoryOrganizations | ✅ | ✅ | ✅ | ✅ |
| GET /inventoryTransactionTypes | ✅ | ✅ | ✅ | ✅ |
| GET /transferOrders | ✅ | ✅ | ✅ | ✅ |
| GET /receivingReceipts | ✅ | ✅ | ✅ | ✅ |
| GET /inventoryReservations | ✅ | ✅ | ✅ | ✅ |
| POST /availableQuantityDetails | ✅ | ✅ | ✅ | 🔒 403 |
| GET /materialTransactions | ✅ | ✅ | ✅ | 🔒 403 |
| GET /inventoryTransactions | ✅ | ✅ | ✅ | 🔒 403 |
| FBDI Onhand Load (Import Txns) | ✅ | — | — | — |

---

## Function Security Comparison — Inventory vs Other Modules

| Module | GET (Query) | POST (Create via REST) | Notes |
|--------|:-----------:|:----------------------:|-------|
| AP Invoices | ✅ 200 (0 records) | ✅ 201 Created | Function sec OK |
| AR Invoices | ✅ 200 (0 records) | 🔒 400 Empty body | AR privilege missing |
| PO Purchase Orders | ✅ 200 (0 records) | 🔒 403 Forbidden | PO privilege missing |
| OM Sales Orders | ✅ 200 (0 records) | 🔒 400 with errors | OM privilege missing |
| **INV Onhand Qty** | ✅ 200 (0 items) | N/A — FBDI only | No data in TEST yet |
| **INV materialTransactions** | 🔒 403 | 🔒 403 | INV_VIEW_MATERIAL_TRANSACTIONS_PRIV missing |
| **INV availableQty (ATP)** | N/A | 🔒 403 | INV_VIEW_ITEM_AVAILABILITY_PRIV missing |

> **Inventory is READ-ONLY via REST.** Oracle Fusion does not expose a direct REST POST endpoint for creating inventory transactions or onhand balances. All inventory creation is done via FBDI or Oracle Fusion UI. The `/materialTransactions` endpoint is a GET-only reporting view when the appropriate privilege is assigned.

---

## Validation Notes

1. **`/onhandQuantityDetails` unique behavior:** Without a filter, this endpoint returns HTTP 500 (not the usual 400 or 403). With `q=OrganizationCode='xxx'` or `q=OrganizationId=nnn`, it returns HTTP 200 with an empty result set. This HTTP 500-without-filter behavior is specific to this resource and differs from other inventory endpoints that return HTTP 400 with a descriptive error message.

2. **72 active inventory organizations in TEST:** All organizations were configured during Oracle Fusion setup (December 2025). The InActive organizations are branches included in the migration scope but not yet activated in TEST. Query only Active organizations for inventory operations.

3. **`TrackByProjectFlag: true` for all AIR orgs:** This is a mandatory FBDI requirement. Every inventory transaction at AIR must include a valid project number. FBDI loads without `PROJECT_NUMBER` for project-tracked items will fail import validation.

4. **IMO (Item Master Organization):** OrganizationCode `IMO` (OrganizationId: 300000005855449) is the master organization. Items are defined in IMO and shared across all 72 child organizations. All FBDI item number references must match items in IMO.

5. **`AIR On Hand Conversion` is AIR-specific:** TransactionTypeId `300000006031671` is classified as user-defined (`TransactionTypeDefinedByCode: Y`). Using any standard Oracle transaction type (e.g., Miscellaneous Receipt type 42) for the opening balance load would bypass AIR's migration tracking and create audit issues.

6. **`/materialTransactions` vs `/inventoryCompletedTransactions`:** Both provide access to completed inventory transaction history. `/materialTransactions` is function-security-blocked for the current user. `/inventoryCompletedTransactions` is accessible with mandatory filters and includes child resources for lots, serials, and project cost DFFs.

7. **DropShip organizations:** Organizations ending in `DS` (e.g., `1199EBSDS`, `1220ATSDS`) handle drop-ship order flows where goods ship directly from supplier to customer without passing through AIR's physical inventory. Onhand balances for dropship orgs are always zero.

8. **`/collaborationSupplierOnHandQuantities`:** Shows supplier-held consigned/VMI inventory. AIR does not currently use VMI (count:0 in TEST). This endpoint would show consigned stock if VMI is implemented.

9. **`/physicalInventories`:** Represents physical inventory count sessions. Count:0 in TEST means no physical count sessions have been initiated. Post-go-live, this endpoint will show physical count headers that can be used to reconcile system onhand vs physical count quantities.

---

## Endpoint Quick Reference

| Endpoint | Method | Filter | Purpose |
|----------|--------|--------|---------|
| `/onhandQuantityDetails` | GET | `q=OrganizationCode='x'` **required** | Current onhand by item/location |
| `/inventoryOutboundItemQuantitiesSummaries` | GET | `q=OrganizationCode='x'` required | Summary onhand by subinventory |
| `/subinventoryItems` | GET | `q=OrganizationCode='x'` required | Items by subinventory with onhand |
| `/inventoryCompletedTransactions` | GET | Transaction/Item/OrgId required | Transaction history |
| `/inventoryReservations` | GET/POST | `q=OrgCode;ItemNumber` required | Demand reservations |
| `/inventoryOrganizations` | GET | None | Org master (72 orgs) |
| `/inventoryOrganizations/{id}/child/invOrgParameters` | GET | None | Lot/serial/locator settings |
| `/inventoryTransactionTypes` | GET | None | Transaction type LOV (83 types) |
| `/inventoryTransactionReasons` | GET | None | Reason LOV (16 AIR reasons) |
| `/inventoryItemLots` | GET | None | Lot master |
| `/transferOrders` | GET | None | Transfer order headers |
| `/shipments` | GET | None | Outbound shipment headers |
| `/shipmentLines` | GET | None | Outbound shipment lines |
| `/inventoryPicks` | GET | None | Pick records |
| `/pickWaves` | GET | OrgCode/BatchId required | Pick wave batches |
| `/physicalInventories` | GET | None | Physical inventory sessions |
| `/receivingReceipts` | GET | `q=ReceiptNumber='x'` required | PO receipt headers |
| `/collaborationSupplierOnHandQuantities` | GET | None | VMI/consigned onhand |
| `/availableQuantityDetails` | POST | OrgCode + ItemNumber | ATP quantity check (🔒 403) |
| `/materialTransactions` | GET | — | Txn history (🔒 403) |
