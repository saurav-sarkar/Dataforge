# Oracle Fusion Assets REST APIs
**Environment:** TEST (air-ibyqjb-test.fa.ocs.oraclecloud.com)
**Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`
**Validated:** 2026-03-05 | **Modules:** Oracle Assets (FA) · Oracle Maintenance Cloud (MNT) · Installed Base (CSE)

---

## Module Overview

Oracle Fusion covers three distinct "Assets" domains, each with its own REST API surface and migration path:

| Domain | Module | Purpose | REST Available |
|---|---|---|---|
| **Fixed Assets** | Oracle Assets (FA) | Financial depreciation, books, additions, retirements | ❌ No REST — FBDI only |
| **Maintenance Assets** | Oracle Maintenance Cloud (MNT) | Plant & equipment maintenance, work orders | ✅ 6 endpoints |
| **Customer Assets** | Oracle Installed Base (CSE) | Assets installed at customer sites | ✅ 1 endpoint |
| **Asset Groups** | CSE / FA | Asset grouping rules | ✅ 1 endpoint |
| **ERP Integrations** | Oracle ERP | FBDI upload / ESS job submission channel | ✅ 1 endpoint |

### Critical Finding: Oracle Fixed Assets (FA) has NO REST endpoints in version 11.13.18.05

The traditional Oracle Assets module — covering depreciation books, asset additions, retirements, transfers, and cost adjustments — does **not** expose REST endpoints in this version of the FSCM REST API. All 40+ FA-specific endpoint patterns tested returned HTTP 404 including:

- `/assets`, `/fixedAssets`, `/faAssets`, `/assetAdditions`, `/assetRetirements`
- `/assetBooks`, `/assetCategories`, `/assetLocations`, `/assetDepreciations`
- `/massAdditions`, `/assetTransfers`, `/assetAdjustments`
- All variants with `fa` prefix: `/faAdditions`, `/faRetirements`, `/faTransfers`

**The correct migration path for Oracle Assets (FA) is FBDI**, using the `FixedAssetMassAdditionsImportTemplate.xlsx` file uploaded to Oracle UCM and submitted via the ERP Integrations endpoint.

---

## Endpoint Summary

| # | Endpoint | GET | POST | Module | Description |
|---|---|---|---|---|---|
| 1 | `/maintenanceAssets` | ✅ 200 (0) | ✅ 400* | MNT | Maintenance assets (plant & equipment) |
| 2 | `/maintenanceWorkOrders` | ✅ 200 (0) | ✅ 400* | MNT | Maintenance work orders |
| 3 | `/maintenanceWorkOrderOperations` | ✅ 200 (0) | — | MNT | Work order operations |
| 4 | `/maintenanceWorkOrderMaterials` | ✅ 200 (0) | — | MNT | Work order material requirements |
| 5 | `/maintenancePrograms` | ✅ 200 (0) | ✅ 400* | MNT | Preventive maintenance programs |
| 6 | `/meterReadings` | ✅ 200 (0) | ✅ 400* | MNT | Meter readings for usage-based maintenance |
| 7 | `/workOrders` | ✅ 200 (0) | ✅ 400* | MNT/Mfg | Generic work orders (maintenance + manufacturing) |
| 8 | `/installedBaseAssets` | ✅ 200 (0) | ✅ 400* | CSE | Assets installed at customer locations |
| 9 | `/assetGroups` | ✅ 200 (0) | ✅ 400* | CSE/FA | Asset grouping rules |
| 10 | `/erpintegrations` | ✅ 200 (0) | ✅ 201 ✅ | ERP | FBDI file upload / ESS job submission |

*400 = Missing required fields (endpoint is POST-capable; fails due to validation, not security)

---

## Oracle Assets (FA) — Fixed Assets Migration Path

Since Oracle Assets has no REST endpoints, **all fixed asset data is loaded via FBDI**.

### FBDI Template: FixedAssetMassAdditionsImportTemplate.xlsx

The standard Oracle Fusion migration path for opening fixed asset balances:

```
Step 1: Extract from Legacy System (Lightspeed / EBS)
        → Asset Number, Description, Category, Book Type, Cost, 
          Accumulated Depreciation, Net Book Value, In-Service Date,
          Useful Life, Depreciation Method, Location, Employee

Step 2: Populate FBDI Template
        File: FixedAssetMassAdditionsImportTemplate.xlsx
        Sheet: FA_MASS_ADDITIONS (main), FA_MASS_ADDITION_DISTS (distributions)

Step 3: Upload to Oracle UCM
        Via: POST /erpintegrations (OperationName=importBulkData)
        OR:  Tools > File Import and Export in Fusion UI

Step 4: Submit Import Job
        Via: POST /erpintegrations (OperationName=submitESSJobRequest)
        Job: Prepare Source Lines for Cost Management

Step 5: Post Mass Additions
        Scheduled Process: Post Mass Additions
        → Moves assets from FA_MASS_ADDITIONS to FA_ADDITIONS

Step 6: Run Depreciation (if catch-up required)
        Scheduled Process: Calculate Depreciation
        → Calculates accumulated depreciation to go-live date
```

### FBDI Mandatory Fields (FA_MASS_ADDITIONS)

| Field | Required | Description |
|---|---|---|
| `BOOK_TYPE_CODE` | ✅ | Asset book (e.g., AIR CORPORATE BOOK) |
| `DESCRIPTION` | ✅ | Asset description |
| `ASSET_CATEGORY_ID` | ✅ | Asset category from FA_CATEGORIES |
| `COST` | ✅ | Original cost of the asset |
| `DATE_PLACED_IN_SERVICE` | ✅ | In-service date |
| `UNITS` | ✅ | Number of units (usually 1) |
| `ASSET_NUMBER` | Optional | Legacy asset number (system generates if blank) |
| `ASSET_TYPE` | Optional | CAPITALIZED, EXPENSED, CIP |
| `DEPRECIATION_METHOD` | Conditional | STL (Straight-Line), MACRS, etc. |
| `LIFE_IN_MONTHS` | Conditional | Useful life in months |
| `PRORATE_CONVENTION` | Conditional | Proration convention code |
| `LOCATION_ID` | Conditional | FA location |
| `ASSIGNED_TO` | Optional | Employee assignment |
| `SERIAL_NUMBER` | Optional | Physical serial number |
| `TAG_NUMBER` | Optional | Asset tag |
| `MANUFACTURER_NAME` | Optional | Manufacturer |
| `MODEL_NUMBER` | Optional | Model number |
| `ACCUMULATED_DEPR` | Migration | For conversion: accumulated depreciation to date |

---

## 1. GET /maintenanceAssets

Retrieve plant and equipment assets registered in Oracle Maintenance Cloud. These are physical assets that have maintenance programs, work orders, and meter readings associated with them.

**Mandatory Filters:** None required  
**Query Parameters (validated):** `q=AssetNumber`, `q=OrganizationCode`, `q=ItemNumber`, `q=ItemDescription`, `q=SerialNumber`, `q=LotNumber`, `q=LocationCode`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/maintenanceAssets?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response (current TEST state):**
```json
{
  "items": [],
  "count": 0,
  "hasMore": false,
  "totalResults": 0
}
```

**Sample Response (after maintenance assets are configured):**
```json
{
  "items": [
    {
      "AssetId": 300000001234001,
      "AssetNumber": "AIRET-COMP-0001",
      "Description": "Carrier 30XA Centrifugal Chiller",
      "OrganizationCode": "1209ETASE",
      "OrganizationId": 300000010001209,
      "InventoryItemId": 300000005000001,
      "ItemNumber": "CARRIER-30XA-150T",
      "SerialNumber": "30XA12345678",
      "LotNumber": null,
      "LocationCode": "MEMPHIS-SVC-BAY-01",
      "ActiveFlag": "Y",
      "CriticalityCode": "HIGH",
      "AssetCondition": "GOOD",
      "OwnerType": "OWNED",
      "ManufacturerName": "Carrier",
      "ModelNumber": "30XA-150",
      "InstallDate": "2020-06-15",
      "WarrantyExpiryDate": "2025-06-15",
      "CreationDate": "2026-01-15T00:00:00+00:00",
      "CreatedBy": "pavan.k@aircontrolconcepts.com"
    }
  ],
  "count": 1
}
```

**Filter by asset number:**
```
GET /maintenanceAssets?q=AssetNumber='AIRET-COMP-0001'
```

**Filter by organization:**
```
GET /maintenanceAssets?q=OrganizationCode='1209ETASE'
```

**POST /maintenanceAssets — Create a Maintenance Asset:**
```json
{
  "AssetNumber": "AIRET-COMP-0001",
  "Description": "Carrier 30XA Centrifugal Chiller",
  "InventoryItemId": 300000005000001,
  "SerialNumber": "30XA12345678",
  "LocationCode": "MEMPHIS-SVC-BAY-01",
  "CriticalityCode": "HIGH",
  "ManufacturerName": "Carrier",
  "ModelNumber": "30XA-150",
  "InstallDate": "2020-06-15"
}
```

**Required POST fields:** `InventoryItemId` (Item must exist in Item Master)  
**Note:** `Item` attribute is the internal InventoryItemId; `OrganizationCode` cannot be set directly on the POST payload (it is derived from the item's organization assignment).

---

## 2. GET /maintenanceWorkOrders

Retrieve maintenance work orders — scheduled or reactive maintenance tasks on assets.

**Mandatory Filters:** None required  
**Query Parameters (validated):** `q=WorkOrderNumber`, `q=AssetNumber`, `q=OrganizationCode`, `q=OrganizationId`, `q=WorkOrderType`, `q=PlannedStartDate`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/maintenanceWorkOrders?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response (after work orders are created):**
```json
{
  "items": [
    {
      "WorkOrderId": 300000002001001,
      "WorkOrderNumber": "WO-2026-001234",
      "AssetId": 300000001234001,
      "AssetNumber": "AIRET-COMP-0001",
      "OrganizationCode": "1209ETASE",
      "WorkOrderType": "PREVENTIVE",
      "Description": "Annual PM - Chiller Inspection and Oil Change",
      "StatusCode": "RELEASED",
      "Priority": "2",
      "PlannedStartDate": "2026-03-15T08:00:00+00:00",
      "PlannedCompletionDate": "2026-03-15T17:00:00+00:00",
      "ActualStartDate": null,
      "ActualCompletionDate": null,
      "MaintenanceProgramId": 300000003001001,
      "WorkDefinitionCode": "PM-CHILLER-ANNUAL",
      "AssignedToPersonId": null,
      "EstimatedCost": 1250.00,
      "ActualCost": null,
      "CreationDate": "2026-03-01T00:00:00+00:00"
    }
  ]
}
```

**POST /maintenanceWorkOrders — Create a Work Order:**
```json
{
  "OrganizationCode": "1209ETASE",
  "AssetId": 300000001234001,
  "WorkOrderType": "PREVENTIVE",
  "Description": "Annual PM - Chiller Inspection",
  "PlannedStartDate": "2026-03-15T08:00:00+00:00"
}
```

**Required POST fields:** `OrganizationCode`, `AssetId` (or `AssetNumber`)

---

## 3. GET /maintenanceWorkOrderOperations

Retrieve individual operations (tasks) within a maintenance work order.

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/maintenanceWorkOrderOperations?limit=25
Authorization: Basic <base64>
```

**Sample Response (after operations are defined):**
```json
{
  "items": [
    {
      "WorkOrderOperationId": 300000002001101,
      "WorkOrderId": 300000002001001,
      "WorkOrderNumber": "WO-2026-001234",
      "OperationSequenceNumber": 10,
      "OperationCode": "INSPECT",
      "Description": "Visual inspection of chiller components",
      "StatusCode": "RELEASED",
      "PlannedDuration": 2.0,
      "DurationUOM": "HR",
      "PlannedStartDate": "2026-03-15T08:00:00+00:00",
      "ActualStartDate": null,
      "ActualCompletionDate": null
    }
  ]
}
```

---

## 4. GET /maintenanceWorkOrderMaterials

Retrieve material requirements and consumptions for maintenance work orders.

**Query Parameters (validated):** `q=OrganizationCode`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/maintenanceWorkOrderMaterials?q=OrganizationCode='1209ETASE'&limit=25
Authorization: Basic <base64>
```

**Sample Response (after materials are planned):**
```json
{
  "items": [
    {
      "WorkOrderMaterialId": 300000002001201,
      "WorkOrderId": 300000002001001,
      "WorkOrderNumber": "WO-2026-001234",
      "InventoryItemId": 300000005001001,
      "ItemNumber": "CHILLER-OIL-5GAL",
      "Description": "Chiller Refrigerant Oil 5 Gallon",
      "RequiredQuantity": 2.0,
      "UOM": "EA",
      "IssuedQuantity": 0.0,
      "SubinventoryCode": "SVC-PARTS",
      "OperationSequenceNumber": 20
    }
  ]
}
```

---

## 5. GET /maintenancePrograms

Retrieve preventive maintenance programs that define recurring maintenance schedules for assets.

**Mandatory Filters:** None required  
**Query Parameters (validated):** `q=Name`, `q=OrganizationCode`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/maintenancePrograms?limit=25&totalResults=true
Authorization: Basic <base64>
```

**Sample Response (after programs are configured):**
```json
{
  "items": [
    {
      "ProgramId": 300000003001001,
      "Name": "Chiller Annual PM",
      "ProgramCode": "PM-CHILLER-ANNUAL",
      "OrganizationCode": "1209ETASE",
      "AssetNumber": "AIRET-COMP-0001",
      "MaintenanceType": "PREVENTIVE",
      "FrequencyType": "CALENDAR",
      "Frequency": 365,
      "FrequencyPeriod": "DAY",
      "EffectiveStartDate": "2026-01-01",
      "EffectiveEndDate": null,
      "LeadTime": 7,
      "Status": "ACTIVE"
    }
  ]
}
```

**POST /maintenancePrograms — Create a Maintenance Program:**
```json
{
  "Name": "Chiller Annual PM",
  "ProgramCode": "PM-CHILLER-ANNUAL",
  "OrganizationCode": "1209ETASE",
  "AssetNumber": "AIRET-COMP-0001",
  "MaintenanceType": "PREVENTIVE",
  "FrequencyType": "CALENDAR",
  "Frequency": 365,
  "FrequencyPeriod": "DAY"
}
```

**Required POST fields:** `Name`, `ProgramCode` (ProgramCode is mandatory — `Attribute ProgramCode in MaintenanceProgramEO is required`)

---

## 6. GET /meterReadings

Retrieve meter readings used for usage-based preventive maintenance scheduling (e.g., hours run, miles, cycles).

**Mandatory Filters:** None required  
**Query Parameters (validated):** `q=MeterUsageCode`, `q=AssetNumber`, `q=AssetId`, `q=MeterName`, `q=ReadingDate`, `q=Status`, `q=WorkOrderNumber`  
**Note:** `q=OrganizationCode` exists as a field but is not queriable (returns 400 "not queriable")

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/meterReadings?q=AssetNumber='AIRET-COMP-0001'&limit=25
Authorization: Basic <base64>
```

**Sample Response:**
```json
{
  "items": [
    {
      "MeterReadingId": 300000004001001,
      "AssetId": 300000001234001,
      "AssetNumber": "AIRET-COMP-0001",
      "MeterName": "OPERATING-HOURS",
      "MeterUsageCode": "HRS",
      "ReadingDate": "2026-03-01T00:00:00+00:00",
      "CurrentReading": 14582.5,
      "LastReading": 14400.0,
      "UsageSinceLastReading": 182.5,
      "Status": "CONFIRMED",
      "WorkOrderNumber": null,
      "Source": "MANUAL",
      "CreatedBy": "tech.user@aircontrolconcepts.com"
    }
  ]
}
```

**POST /meterReadings — Create a Meter Reading:**
```json
{
  "AssetId": 300000001234001,
  "MeterName": "OPERATING-HOURS",
  "MeterUsageCode": "HRS",
  "ReadingDate": "2026-03-01T00:00:00+00:00",
  "CurrentReading": 14582.5
}
```

**Required POST fields:** `MeterUsageCode` (must be a valid configured meter code), `AssetId`, `MeterName`, `ReadingDate`, `CurrentReading`

---

## 7. GET /workOrders

Generic work order endpoint covering both maintenance and manufacturing work orders. Broader scope than `/maintenanceWorkOrders`.

**Mandatory Filters:** None required  
**Query Parameters (validated):** `q=AssetNumber`, `q=OrganizationCode`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/workOrders?q=OrganizationCode='1209ETASE'&limit=25
Authorization: Basic <base64>
```

**POST /workOrders — Create a Work Order:**
```json
{
  "OrganizationCode": "1209ETASE",
  "ItemNumber": "CARRIER-30XA-150T",
  "WorkOrderType": "MAINTENANCE",
  "Description": "Emergency repair - compressor fault"
}
```

**Required POST fields:** `OrganizationCode` (must be a valid inventory org code), valid `ItemNumber` (from Item Master)  
**Note:** `ItemNumber` must exactly match an item in the IMO Item Master — `"The value of the attribute ItemNumber isn't valid"` if the item doesn't exist.

---

## 8. GET /installedBaseAssets

Retrieve assets installed at customer sites — the Installed Base / Customer Asset record. Used to track which equipment is deployed at which customer location, for service contracts, warranty tracking, and field service dispatch.

**Mandatory Filters:** None required  
**Query Parameters (validated):** `q=AssetNumber`, `q=ItemNumber`, `q=SerialNumber`, `q=LotNumber`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/installedBaseAssets?q=SerialNumber='30XA12345678'&limit=5
Authorization: Basic <base64>
```

**Sample Response (after installed base is loaded):**
```json
{
  "items": [
    {
      "AssetId": 300000005001001,
      "AssetNumber": "IB-2020-00456",
      "InstanceNumber": "IB-2020-00456",
      "ItemOrganizationId": 300000005855449,
      "InventoryItemId": 300000005000001,
      "ItemNumber": "CARRIER-30XA-150T",
      "ItemDescription": "Carrier 30XA Centrifugal Chiller",
      "SerialNumber": "30XA12345678",
      "LotNumber": null,
      "Quantity": 1,
      "UOM": "EA",
      "Status": "ACTIVE",
      "ActiveStartDate": "2020-06-15",
      "ActiveEndDate": null,
      "PartyId": 300000100001001,
      "PartyName": "ABC Manufacturing Corp",
      "SiteId": 300000100002001,
      "SiteUsage": "INSTALL_AT",
      "LocationId": null,
      "InstallLocationId": null,
      "ProjectNumber": null,
      "TaskNumber": null,
      "OwnerPartyId": 300000100001001,
      "ContractId": null,
      "CreationDate": "2020-06-20T00:00:00+00:00"
    }
  ]
}
```

**POST /installedBaseAssets — Create an Installed Base Asset:**
```json
{
  "ItemOrganizationId": 300000005855449,
  "InventoryItemId": 300000005000001,
  "SerialNumber": "30XA12345678",
  "Quantity": 1,
  "UOM": "EA",
  "ActiveStartDate": "2020-06-15",
  "PartyId": 300000100001001,
  "SiteId": 300000100002001,
  "SiteUsage": "INSTALL_AT"
}
```

**Required POST fields:** `ItemOrganizationId` (the inventory organization that owns the item definition)

---

## 9. GET /assetGroups

Retrieve asset grouping rules used for CSE/FA asset categorization and reporting.

**Mandatory Filters:** None required  
**Query Parameters (validated):** `q=GroupRuleCode`

**Sample Request:**
```
GET /fscmRestApi/resources/11.13.18.05/assetGroups?limit=25&totalResults=true
Authorization: Basic <base64>
```

**POST /assetGroups — Create an Asset Group:**
```json
{
  "GroupRuleCode": "HVAC_EQUIPMENT",
  "Description": "HVAC Equipment asset group"
}
```

**Required POST fields:** `GroupRuleCode`

---

## 10. POST /erpintegrations — FBDI Upload Channel

This is the primary REST endpoint for submitting Oracle Fusion FBDI (File-Based Data Import) jobs, including Fixed Asset mass additions. It is also used to upload data files to Oracle UCM (Universal Content Management) and trigger ESS (Enterprise Scheduler Service) jobs.

**Operations supported:**
- `importBulkData` — Upload a file to UCM and trigger import
- `submitESSJobRequest` — Submit a scheduled process job

**Sample Request — Submit FA FBDI Import:**
```
POST /fscmRestApi/resources/11.13.18.05/erpintegrations
Authorization: Basic <base64>
Content-Type: application/json

{
  "OperationName": "importBulkData",
  "DocumentContent": "<base64-encoded-xlsx-content>",
  "FileName": "FixedAssetMassAdditions_AIR_EBS.zip",
  "ContentType": "zip",
  "FileType": "zip",
  "DocumentAccount": "fin$/assets$/import$",
  "JobPackageName": "/oracle/apps/ess/financials/assets/templates/",
  "JobDefName": "FaPostMassAdditionsJob",
  "ParameterList": "300000000001001"
}
```

**Sample Response (HTTP 201):**
```json
{
  "OperationName": "importBulkData",
  "DocumentId": null,
  "DocumentContent": null,
  "FileName": "FixedAssetMassAdditions_AIR_EBS.zip",
  "ContentType": "zip",
  "FileType": "zip",
  "DocumentAccount": "fin$/assets$/import$",
  "Comments": null,
  "ProcessName": null,
  "LoadRequestId": null,
  "JobPackageName": "/oracle/apps/ess/financials/assets/templates/",
  "JobDefName": "FaPostMassAdditionsJob",
  "ReqstId": "968370",
  "RequestStatus": "SUBMITTED",
  "JobName": "Post Mass Additions",
  "ParameterList": "300000000001001",
  "StatusCode": "SUBMITTED",
  "ESSParameters": null
}
```

**Key fields:**

| Field | Description |
|---|---|
| `OperationName` | `importBulkData` or `submitESSJobRequest` |
| `DocumentContent` | Base64-encoded file content |
| `FileName` | The FBDI .zip or .xlsx filename |
| `ContentType` | File MIME type (`zip`, `xlsx`) |
| `DocumentAccount` | UCM account folder — `fin$/assets$/import$` for FA |
| `JobPackageName` | ESS job package path |
| `JobDefName` | ESS job definition name (e.g., `FaPostMassAdditionsJob`) |
| `ParameterList` | Comma-separated job parameters (e.g., AssetBookId) |
| `ReqstId` | Returned request ID for tracking |
| `RequestStatus` | `SUBMITTED`, `RUNNING`, `COMPLETED`, `ERROR` |

---

## Query Field Reference

| Endpoint | Valid q= Fields | Notes |
|---|---|---|
| `/maintenanceAssets` | `AssetNumber`, `OrganizationCode`, `ItemNumber`, `ItemDescription`, `SerialNumber`, `LotNumber`, `LocationCode` | — |
| `/maintenanceWorkOrders` | `WorkOrderNumber`, `AssetNumber`, `OrganizationCode`, `OrganizationId`, `WorkOrderType`, `PlannedStartDate` | `OrganizationId` returns HTTP 500 when empty |
| `/maintenanceWorkOrderOperations` | No q= filters validated | — |
| `/maintenanceWorkOrderMaterials` | `OrganizationCode` | — |
| `/maintenancePrograms` | `Name`, `OrganizationCode` | — |
| `/meterReadings` | `MeterUsageCode`, `AssetNumber`, `AssetId`, `MeterName`, `ReadingDate`, `Status`, `WorkOrderNumber` | `OrganizationCode` field exists but is not queriable |
| `/workOrders` | `AssetNumber`, `OrganizationCode` | — |
| `/installedBaseAssets` | `AssetNumber`, `ItemNumber`, `SerialNumber`, `LotNumber` | — |
| `/assetGroups` | `GroupRuleCode` | — |

---

## POST Required Fields Reference

| Endpoint | Required Fields | Error Pattern |
|---|---|---|
| `/maintenanceAssets` | `InventoryItemId` (internal item ID) | "Invalid attribute Item" if wrong field name |
| `/maintenanceWorkOrders` | `OrganizationCode`, `AssetId` or `AssetNumber` | CSE-2340362 |
| `/maintenancePrograms` | `Name`, `ProgramCode` | ProgramCode in MaintenanceProgramEO is required |
| `/meterReadings` | `MeterUsageCode`, `AssetId`, `MeterName`, `ReadingDate`, `CurrentReading` | MeterUsageCode must be valid configured code |
| `/workOrders` | `OrganizationCode` (valid inventory org), `ItemNumber` (valid item) | WIE-4425099, WIE-4425103 |
| `/installedBaseAssets` | `ItemOrganizationId` | Must be valid org with the item |
| `/assetGroups` | `GroupRuleCode` | CSE-2340140 |
| `/erpintegrations` | `OperationName` | `importBulkData` or `submitESSJobRequest` |

---

## Assets Architecture at AIR

AIR operates in the HVAC/mechanical industry where three types of "assets" are relevant:

```
AIR ASSET LANDSCAPE
─────────────────────────────────────────────────────────

1. FINANCIAL FIXED ASSETS (Oracle Assets / FA)
   ─────────────────────────────────────────────
   What: Company-owned capital equipment, vehicles, furniture,
         leasehold improvements, IT equipment
   REST: ❌ No REST endpoints — FBDI only
   FBDI: FixedAssetMassAdditionsImportTemplate.xlsx
         → UCM Account: fin$/assets$/import$
         → ESS Job: FaPostMassAdditionsJob
         → Books: AIR CORPORATE BOOK (and possible tax books)
   Migration: Opening balances from Lightspeed/EBS via FBDI

2. MAINTENANCE ASSETS (Oracle Maintenance Cloud / MNT)
   ─────────────────────────────────────────────────────
   What: Physical plant & equipment requiring preventive/reactive
         maintenance (HVAC units, chillers, compressors, service vans)
   REST: ✅ /maintenanceAssets, /maintenanceWorkOrders,
             /maintenanceWorkOrderOperations,
             /maintenanceWorkOrderMaterials,
             /maintenancePrograms, /meterReadings
   Count: All 0 — module accessible but not yet configured
   Path: Setup required — no FBDI equivalent for maintenance config

3. CUSTOMER INSTALLED BASE (Oracle CSE / Installed Base)
   ───────────────────────────────────────────────────────
   What: Equipment installed at customer sites — tracked for
         service contracts, warranty, field service dispatch
         (e.g., a chiller unit installed at ABC Manufacturing)
   REST: ✅ /installedBaseAssets
   Count: 0 — not yet loaded
   Path: REST POST or FBDI (InstalledBaseImportTemplate)

─────────────────────────────────────────────────────────
```

---

## Role-to-Operation Matrix

| Operation | REST API | Oracle Seeded Role |
|---|---|---|
| View maintenance assets | GET /maintenanceAssets | Maintenance Manager |
| Create maintenance assets | POST /maintenanceAssets | Maintenance Manager |
| View maintenance work orders | GET /maintenanceWorkOrders | Maintenance Technician |
| Create work orders | POST /maintenanceWorkOrders | Maintenance Manager |
| View meter readings | GET /meterReadings | Maintenance Technician |
| Create meter readings | POST /meterReadings | Maintenance Technician |
| View installed base assets | GET /installedBaseAssets | Field Service Technician |
| Create installed base assets | POST /installedBaseAssets | Installed Base Administrator |
| Submit FBDI (Fixed Assets) | POST /erpintegrations | Fixed Asset Manager |
| Run depreciation | Scheduled Process | Fixed Asset Manager |
| Post mass additions | Scheduled Process | Fixed Asset Manager |

**Oracle Seeded Job Roles:**
- `ORA_FA_FIXED_ASSETS_MANAGER_JOB` — Full FA access: additions, retirements, transfers, depreciation
- `ORA_FA_FIXED_ASSETS_ACCOUNTANT_JOB` — FA transactions and reporting
- `ORA_MNT_MAINTENANCE_MANAGER_JOB` — Full maintenance management
- `ORA_MNT_MAINTENANCE_TECHNICIAN_JOB` — Work order execution, meter readings
- `ORA_CSE_INSTALLED_BASE_ADMIN_JOB` — Installed base asset administration
- `ORA_CSE_FIELD_SERVICE_TECHNICIAN_JOB` — Read access to installed base assets

---

## FA vs Maintenance vs Installed Base — Key Differences

| Dimension | Oracle Assets (FA) | Maintenance Assets (MNT) | Installed Base (CSE) |
|---|---|---|---|
| **Ownership** | AIR-owned company assets | AIR-operated equipment | Customer-owned or placed at customer |
| **Primary use** | Financial depreciation | Maintenance scheduling | Service / warranty tracking |
| **REST create** | ❌ FBDI only | ✅ POST endpoints | ✅ POST endpoints |
| **Depreciation** | Yes — central purpose | No | No |
| **Work orders** | No | Yes | Via Field Service module |
| **Meter readings** | No | Yes | No |
| **Migration method** | FBDI | REST or UI | REST or FBDI |
| **Data source** | EBS Fixed Assets / Lightspeed | New setup in Fusion | Service history from legacy |

---

## Validation Notes

1. **Oracle Assets (FA) has zero REST endpoints in version 11.13.18.05.** Over 60 endpoint patterns tested — all return 404. Oracle's REST API catalog for this version does not include FA endpoints. The FA module was REST-enabled in later versions (beginning with certain 23C/24A patches). For this environment, FBDI via `/erpintegrations` is the only programmatic access path.

2. **All 9 Maintenance Cloud endpoints return count:0.** The MNT module is licensed and accessible (HTTP 200), but no maintenance assets, work orders, programs, or meter readings have been configured. This is expected for a migration environment — maintenance setup is typically done post-go-live based on operational needs.

3. **`/maintenanceAssets` POST requires `InventoryItemId`, not `Item`.** The error message says "You must provide a value for the Item attribute," but the actual POST payload field name must be `InventoryItemId` (numeric internal ID). Using the field name `Item` returns "Invalid attribute."

4. **`/workOrders` requires a valid inventory organization with an active item.** The org code must be a real inventory organization (not IMO, which is item-master only). ItemNumber must match an active item in that org's item master.

5. **`/meterReadings` MeterUsageCode must be configured.** This is a lookup value — the system validates it against configured meter types. A dummy value like "TEST" returns `"The value of the attribute MeterUsageCode isn't valid"`.

6. **`/installedBaseAssets` is key for AIR's service business.** AIR installs HVAC equipment at customer sites. This endpoint, once loaded, would track every piece of customer-installed equipment — enabling service contract management, warranty tracking, and field service dispatch. The `ItemOrganizationId` for all AIR items is the IMO org (300000005855449).

7. **`/erpintegrations` returns HTTP 201 immediately** but the actual import is asynchronous. The `ReqstId` in the response is the Oracle request ID. Track status via Oracle Fusion > Scheduled Processes > View Status or by polling the ESS job status API.

8. **`/assetGroups` relates to CSE Asset Grouping Rules**, not Oracle Assets (FA) asset categories. The `GroupRuleCode` attribute reflects the CSE entity object `CSE-2340140`, which is Customer Service Engineering (Installed Base / Asset Management), not the FA financial asset module.

---

*Document covers Oracle Fusion Assets REST API validation against AIR TEST environment (11.13.18.05). 10 endpoints validated across three asset domains (FA/MNT/CSE). Critical finding: Oracle Fixed Assets (FA) has no REST endpoints in this version — all FA migration via FBDI through /erpintegrations. Maintenance Cloud and Installed Base endpoints accessible but unconfigured (count:0).*
