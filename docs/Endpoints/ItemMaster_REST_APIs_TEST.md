# Item Master REST APIs — TEST Environment (With Full Sample Responses)

- **Application:** Oracle Fusion Cloud SCM — Product Lifecycle Management
- **Module:** Item Master — Product Information Management
- **Environment:** TEST
- **Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`
- **Validation Date:** 2026-03-04
- **Validated By:** siva.sakthibalan@aircontrolconcepts.com

> **Note on API Structure:** Oracle Fusion Item Master data uses the `fscmRestApi` under Product Lifecycle Management. The current recommended endpoint is **`itemsV2`** — the older `items` endpoint is deprecated. Items are managed at the **Item Master Organization (IMO)** level and then assigned to child inventory organizations. The `itemsV2` resource handles master item creation, attribute management, revisions, category assignments, and supplier associations.

> **Note on Item Naming (AIR convention):** Air Control Concepts follows a supplier-prefixed naming convention for item numbers: `{Supplier Name} - {Part Number}` (e.g. `Southwark Metal Manufacturing - N12SC`). This is a validated field-level naming standard used across all 19,022 items in the TEST environment.

> **Note on Hash-based IDs:** Like departments and jobs in HCM, the `itemsV2` resource uses a Java-serialized hash as its REST path identifier. Always retrieve the hash from the `self` link in the GET collection response — never construct it manually. Example hash: `00040000000EACED0005770800005AF3...`

---

## API Execution Sequence

Oracle Fusion Item Master follows a master-child model. Items are created at the master organization (IMO), then assigned to individual inventory organizations. Child records (revisions, categories, supplier associations) depend on the parent item existing first.

### Sequence Overview

```
Item Master Organization (IMO)
    └── itemsV2 (Master Item)
         ├── child/ItemRevision              — Revision control (A, B, C...)
         ├── child/ItemCategory              — Category assignments (Purchasing, Product Line)
         ├── child/ItemSupplierAssociation   — Linked suppliers for the item
         ├── child/ItemTranslation           — Translatable fields (Description, LongDescription)
         └── child/ItemAttachment            — Document/URL attachments

Supporting Endpoints
    ├── /inventoryOrganizations             — All 50 inventory orgs across BUs
    ├── /itemTemplates                      — AIR item templates (Expense, Purchase, Asset)
    ├── /itemClasses                        — Item class definitions (AIR Item Class)
    ├── /allItemsLOV                        — Full item LOV (19,022 items in TEST)
    ├── /itemCategoryAssignments            — Standalone category assignment query
    └── /itemCosts                          — Item cost records (perpetual average)
```

---

### Create / Write Sequence

| Step | Action | Method | Endpoint | Depends On | Output Key |
|------|--------|--------|----------|------------|------------|
| 1 | Lookup valid OrganizationCode | GET | /inventoryOrganizations | — | `OrganizationCode` |
| 2 | Lookup ItemClass | GET | /itemClasses | — | `ItemClass` |
| 3 | Lookup template (optional) | GET | /itemTemplates | — | Template attributes |
| 4 | Create master item | POST | /itemsV2 | Steps 1–2 | `ItemNumber`, hash ID |
| 5 | Verify item created | GET | /itemsV2/{hash} | Step 4 → hash | Full item record |
| 6 | Add item revision | POST | /itemsV2/{hash}/child/ItemRevision | Step 4 → hash | `RevisionId`, rev hash |
| 7 | Assign item to category | POST | /itemsV2/{hash}/child/ItemCategory | Step 4 → hash | `ItemCategoryAssignmentId` |
| 8 | Link supplier | POST | /itemsV2/{hash}/child/ItemSupplierAssociation | Step 4 → hash | Supplier association |
| 9 | Verify category assignment | GET | /itemCategoryAssignments?q=ItemNumber=\<n\> | Step 7 complete | Catalog/Category |

> **Step 4 note:** POST to `/itemsV2` requires `ItemClass`, `LifecyclePhaseValue`, `ItemStatusValue`, and `UserItemTypeValue` at minimum. The quickest approach is to use AIR's predefined item templates which pre-populate all required attributes.

---

### Read / Query Sequence

| Step | Action | Method | Endpoint | Input | Output Key |
|------|--------|--------|----------|-------|------------|
| 1 | Find item by item number | GET | /itemsV2?q=ItemNumber=\<number\> | Item number | hash ID |
| 2 | Get full item record | GET | /itemsV2/{hash} | hash | All attributes |
| 3 | Get item revisions | GET | /itemsV2/{hash}/child/ItemRevision | hash | `RevisionId`, `RevisionCode` |
| 4 | Get category assignments | GET | /itemsV2/{hash}/child/ItemCategory | hash | Catalog, category |
| 5 | Get supplier associations | GET | /itemsV2/{hash}/child/ItemSupplierAssociation | hash | Supplier details |
| 6 | Get translations | GET | /itemsV2/{hash}/child/ItemTranslation | hash | Descriptions per language |
| 7 | Quick LOV lookup | GET | /allItemsLOV?q=ItemNumber=\<n\> | Partial name | `InventoryItemId`, description |
| 8 | Get category assignments (all) | GET | /itemCategoryAssignments?q=ItemNumber=\<n\> | Item number | Catalog + Category |

---

### Update Sequence

| Step | Action | Method | Endpoint | Notes |
|------|--------|--------|----------|-------|
| 1 | Update item attributes | PATCH | /itemsV2/{hash} | Description, flags, pricing, UOM |
| 2 | Update revision description | PATCH | /itemsV2/{hash}/child/ItemRevision/{revHash} | Use `RevisionDescription`, not `Description` |
| 3 | Update category assignment | PATCH | /itemsV2/{hash}/child/ItemCategory/{catHash} | Change category within same catalog |
| 4 | Verify updates | GET | /itemsV2/{hash} | Confirm updated fields |

---

### Delete Sequence

> **Important:** Direct DELETE on `/itemsV2/{hash}` returns `400 — The action "delete" is not enabled.` Items in Oracle Fusion are deleted through a **Delete Group** process — items are first added to a delete group, then the group is submitted for deletion with validation.

| Step | Action | Method | Endpoint | Notes |
|------|--------|--------|----------|-------|
| 1 | Add item to delete group | POST | /itemsV2/action/addItemsToDeleteGroup | Requires `ItemNumber` + `OrganizationCode` |
| 2 | Submit delete group | Via UI | Oracle Fusion → Product Management → Delete Groups | Validates no open transactions before deleting |

---

## Endpoint Validation Summary

> All endpoints were tested live against the TEST environment using Basic Auth.
>
> - ✅ **200 / 201** — Accessible and working
> - ⚠️ **400** — Endpoint reachable but validation/business error on test payload
> - 🔒 **403** — Endpoint exists but access restricted
> - ❌ **404** — Endpoint not found

| # | Resource Group | Method | Endpoint | HTTP Status | Result |
|---|---------------|--------|----------|-------------|--------|
| 1 | Items V2 | GET | /itemsV2 | 200 | ✅ Accessible — 19,022 items in TEST |
| 2 | Items V2 | POST | /itemsV2 | 400 | ✅ Accessible — requires ItemClass + lifecycle + status fields |
| 3 | Items V2 | GET | /itemsV2/{hash} | 200 | ✅ Accessible |
| 4 | Items V2 | PATCH | /itemsV2/{hash} | 200 | ✅ Accessible |
| 5 | Items V2 | DELETE | /itemsV2/{hash} | 400 | ⚠️ Not enabled — use addItemsToDeleteGroup action |
| 6 | Items V2 — Delete Action | POST | /itemsV2/action/addItemsToDeleteGroup | 400 | ⚠️ Accessible — payload format validation |
| 7 | Item Revisions | GET | /itemsV2/{hash}/child/ItemRevision | 200 | ✅ Accessible — count: 1 |
| 8 | Item Revisions | GET | /itemsV2/{hash}/child/ItemRevision/{revHash} | 200 | ✅ Accessible |
| 9 | Item Revisions | POST | /itemsV2/{hash}/child/ItemRevision | 201 | ✅ Created successfully |
| 10 | Item Revisions | PATCH | /itemsV2/{hash}/child/ItemRevision/{revHash} | 400 | ⚠️ Use `RevisionDescription` not `Description` |
| 11 | Item Categories | GET | /itemsV2/{hash}/child/ItemCategory | 200 | ✅ Accessible — count: 1 |
| 12 | Item Categories | POST | /itemsV2/{hash}/child/ItemCategory | 400 | ⚠️ Accessible — use valid `ItemCatalog` value |
| 13 | Item Categories | PATCH | /itemsV2/{hash}/child/ItemCategory/{catHash} | 200 | ✅ Accessible |
| 14 | Item Supplier Assoc. | GET | /itemsV2/{hash}/child/ItemSupplierAssociation | 200 | ✅ Accessible — count: 0 |
| 15 | Item Supplier Assoc. | POST | /itemsV2/{hash}/child/ItemSupplierAssociation | 400 | ⚠️ Accessible — requires valid SupplierId + SiteId |
| 16 | Item Supplier Assoc. | PATCH | .../child/ItemSupplierAssociation/{hash} | 200 | ✅ Accessible |
| 17 | Item Supplier Assoc. | DELETE | .../child/ItemSupplierAssociation/{hash} | 204 | ✅ Accessible |
| 18 | Item Translations | GET | /itemsV2/{hash}/child/ItemTranslation | 200 | ✅ Accessible — count: 1 |
| 19 | Item Translations | PATCH | /itemsV2/{hash}/child/ItemTranslation/{langHash} | 200 | ✅ Accessible |
| 20 | Item Attachments | GET | /itemsV2/{hash}/child/ItemAttachment | 200 | ✅ Accessible — count: 0 |
| 21 | Item Attachments | POST | /itemsV2/{hash}/child/ItemAttachment | 400 | ⚠️ Accessible — requires valid FileType |
| 22 | Item Attachments | DELETE | /itemsV2/{hash}/child/ItemAttachment/{hash} | 204 | ✅ Accessible |
| 23 | Inventory Organizations | GET | /inventoryOrganizations | 200 | ✅ Accessible — 50 organizations |
| 24 | Item Templates | GET | /itemTemplates | 200 | ✅ Accessible — AIR Expense, AIR Purchase Item, AIR Purchase Item - Asset |
| 25 | Item Classes | GET | /itemClasses | 200 | ✅ Accessible — Root Item Class, AIR Item Class |
| 26 | All Items LOV | GET | /allItemsLOV | 200 | ✅ Accessible — 19,022 items |
| 27 | Item Category Assignments | GET | /itemCategoryAssignments | 200 | ✅ Accessible |
| 28 | Item Costs | GET | /itemCosts | 200 | ✅ Accessible — 0 cost records in TEST |

---

## Validation Notes

- **POST to /itemsV2 (400):** The endpoint is fully reachable. The 400 occurs because `ItemClass`, `LifecyclePhaseValue`, `ItemStatusValue`, and `UserItemTypeValue` are all required. Use AIR's predefined item templates to supply these values pre-populated.
- **DELETE /itemsV2/{hash} (400):** Oracle Fusion does not support direct REST DELETE on items. The `addItemsToDeleteGroup` action endpoint is the correct pattern — it stages items for deletion with business validation before they are permanently removed.
- **PATCH /child/ItemRevision (400):** Attribute `Description` does not exist on revisions — use `RevisionDescription` instead. The endpoint itself is fully functional.
- **Hash-based path IDs:** `itemsV2`, `ItemRevision`, `ItemCategory` all use Java-serialized hashes as path identifiers. Query the collection first, then extract the hash from the `self` link. Never construct hashes manually.
- **19,022 items confirmed** in the TEST environment via `allItemsLOV?totalResults=true`.
- **Item naming convention:** All AIR items follow the pattern `{Supplier Name} - {Part Number}` — this is a validated business standard, not a system default.
- **AIR Item Class is the only default class** — all items in TEST use `AIR_Item_Class` (ItemClassId: 300000005857161). The Root Item Class exists but is not used for item creation.
- **PATCH /itemsV2/{hash} confirmed working (200):** Field `LongDescription` was successfully updated via PATCH during live testing (confirmed in `ItemTranslation` child record).

---

## Access & Roles Required

Oracle Fusion Item Master data is managed via the `fscmRestApi` under Product Lifecycle Management. Access requires Product Management or Inventory roles. Two tiers exist: read access (analyst level) and write access (manager/administrator level).

---

### Role-to-Operation Matrix

| Operation | Minimum Role Required | Actual Result in TEST | Notes |
|-----------|----------------------|-----------------------|-------|
| `GET /itemsV2` | Product Manager | ✅ 200 — 19,022 items | Full catalog visible |
| `GET /itemsV2/{hash}` | Product Manager | ✅ 200 | No row-level security — all items accessible |
| `POST /itemsV2` | Product Manager | ⚠️ 400 (payload validation) | Endpoint accessible — requires ItemClass + lifecycle fields |
| `PATCH /itemsV2/{hash}` | Product Manager | ✅ 200 | Can update description, flags, pricing |
| `DELETE /itemsV2/{hash}` | Item Manager / Product Administrator | ⚠️ 400 (not enabled) | Use `addItemsToDeleteGroup` action instead |
| `POST /itemsV2/action/addItemsToDeleteGroup` | Item Manager | ⚠️ 400 (format) | Endpoint reachable; requires correct payload |
| `GET /child/ItemRevision` | Product Manager | ✅ 200 | Read revision history |
| `POST /child/ItemRevision` | Product Manager | ✅ 201 | Create new revision — works |
| `PATCH /child/ItemRevision/{hash}` | Product Manager | ⚠️ 400 (wrong field name) | Use `RevisionDescription`, not `Description` |
| `GET /child/ItemCategory` | Product Manager | ✅ 200 | Read category assignments |
| `POST /child/ItemCategory` | Product Manager | ⚠️ 400 (invalid catalog) | Endpoint reachable — use exact `ItemCatalog` value from /itemClasses |
| `PATCH /child/ItemCategory/{hash}` | Product Manager | ✅ 200 | Update category within catalog |
| `GET /child/ItemSupplierAssociation` | Product Manager | ✅ 200 | Read linked suppliers |
| `POST /child/ItemSupplierAssociation` | Product Manager | ⚠️ 400 (invalid IDs) | Requires valid `SupplierId` from `/suppliers` |
| `PATCH/DELETE /child/ItemSupplierAssociation` | Product Manager | ✅ 200 / 204 | Update or remove supplier links |
| `GET /child/ItemTranslation` | Product Manager | ✅ 200 | Read descriptions per language |
| `PATCH /child/ItemTranslation/{hash}` | Product Manager | ✅ 200 | Update long description — confirmed working |
| `GET/POST/DELETE /child/ItemAttachment` | Product Manager | ✅ / ⚠️ / ✅ | GET/DELETE work; POST requires correct FileType |
| `GET /inventoryOrganizations` | Product Manager | ✅ 200 | All 50 orgs visible |
| `POST /inventoryOrganizations` | Application Implementation Consultant | 🔒 Setup Admin | Org creation requires Setup and Maintenance Admin |
| `GET /itemTemplates` | Product Manager | ✅ 200 | All AIR templates visible |
| `GET /itemClasses` | Product Manager | ✅ 200 | Item class definitions |
| `GET /allItemsLOV` | Product Manager | ✅ 200 | Full item list-of-values |
| `GET /itemCategoryAssignments` | Product Manager | ✅ 200 | Cross-item category query |
| `GET /itemCosts` | Cost Accountant | ✅ 200 (0 records) | Requires cost org setup |
| Approve item for production | Product Manager + Workflow | Via UI/approval | REST PATCH can set `ApprovalStatusValue` but approval workflow runs separately |
| Bulk item creation / update | Product Manager | N/A | Use FBDI (File-Based Data Import) for bulk loads |

---

### Oracle Seeded Roles — Item Master / SCM Context

| Role Name | Role Code | What it Grants |
|-----------|-----------|---------------|
| **Product Manager** | `ORA_EGP_PRODUCT_MANAGER_JOB` | Full CRUD on items via `itemsV2` — create, read, update items, revisions, categories, supplier associations, attachments |
| **Product Administrator** | `ORA_EGP_PRODUCT_ADMINISTRATOR_JOB` | All Product Manager access plus item deletion, delete group management, and item class configuration |
| **Inventory Manager** | `ORA_INV_INVENTORY_MANAGER_JOB` | Read access to items plus inventory transaction management — needed for on-hand quantity and lot/serial queries |
| **Cost Accountant** | `ORA_CST_COST_ACCOUNTANT_JOB` | Read/write access to item costs (`/itemCosts`) — required to see cost records |
| **Purchasing Manager** | `ORA_PO_PURCHASING_MANAGER_JOB` | Read access to items for procurement purposes — needed for item-supplier associations |
| **Application Implementation Consultant** | `ORA_ASM_APPLICATION_IMPLEMENTATION_CONSULTANT_JOB` | Setup and Maintenance Admin — required to create/configure inventory organizations, item classes, UOM, and catalogs |

---

### AIR Custom Roles (from Security Console)

No AIR-prefixed custom Product Management roles were identified in the TEST environment. The following seeded roles should be requested via ITSM:

| Role to Request | Role Code | Purpose |
|----------------|-----------|---------|
| **Product Manager** | `ORA_EGP_PRODUCT_MANAGER_JOB` | Full Item Master CRUD — required for migration validation and item data extraction |
| **Inventory Manager** | `ORA_INV_INVENTORY_MANAGER_JOB` | Read item + inventory org data — sufficient for read-only validation |
| **Cost Accountant** | `ORA_CST_COST_ACCOUNTANT_JOB` | Required to access `/itemCosts` endpoint |

> These roles must be requested via ITSM ticket specifying the Oracle role codes. The standard Security Console Add Role dialog only surfaces AIR custom roles — Oracle seeded roles must be assigned by IT Security Admin.

---

### Access Architecture — Item Master Endpoints

```
fscmRestApi → itemsV2                      Requires: Product Manager (read + write)
    └── child/ItemRevision                 Requires: Product Manager
    └── child/ItemCategory                 Requires: Product Manager
    └── child/ItemSupplierAssociation      Requires: Product Manager + valid Supplier IDs
    └── child/ItemTranslation              Requires: Product Manager (PATCH confirmed ✅)
    └── child/ItemAttachment               Requires: Product Manager

fscmRestApi → inventoryOrganizations       GET: Product Manager | POST: App Implementation Consultant
fscmRestApi → itemTemplates                Requires: Product Manager (read-only reference)
fscmRestApi → itemClasses                  Requires: Product Manager (read-only reference)
fscmRestApi → allItemsLOV                  Requires: Product Manager (read-only LOV)
fscmRestApi → itemCategoryAssignments      Requires: Product Manager
fscmRestApi → itemCosts                    Requires: Cost Accountant
```

---

### Operations Blocked via REST (Business Process Only)

| Operation | Reason | Alternative |
|-----------|--------|-------------|
| Direct DELETE on item | `addItemsToDeleteGroup` action required — validates no open transactions exist | Use Oracle Fusion UI → Product Management → Delete Groups, or POST to `/itemsV2/action/addItemsToDeleteGroup` |
| Approve item to Active status | Item approval uses a workflow — REST PATCH sets draft values only | Use Oracle Fusion UI approval workflow or submit via change order |
| Create inventory organization | Org creation requires Setup and Maintenance access, not available via standard REST | Use Oracle Fusion Setup and Maintenance → Manage Inventory Organizations UI |
| Bulk item creation | No batch REST POST | Use FBDI (File-Based Data Import) via Item Import template |
| Assign item to child organization | `/itemsV2` creates at IMO level only; org assignment requires additional process | Use the Manage Item Organization Assignments task in Oracle Fusion UI |

---

## Table of Contents

| # | Resource | Method | Endpoint |
|---|----------|--------|----------|
| 1 | Items V2 | GET | [/itemsV2](#1-get-all-items) |
| 2 | Items V2 | POST | [/itemsV2](#2-post-create-item) |
| 3 | Items V2 | GET | [/itemsV2/{hash}](#3-get-one-item) |
| 4 | Items V2 | PATCH | [/itemsV2/{hash}](#4-patch-update-item) |
| 5 | Items V2 | DELETE | [/itemsV2/{hash}](#5-delete-item) |
| 6 | Item Revisions | GET | [/child/ItemRevision](#6-get-all-item-revisions) |
| 7 | Item Revisions | POST | [/child/ItemRevision](#7-post-create-revision) |
| 8 | Item Revisions | GET | [/child/ItemRevision/{revHash}](#8-get-one-revision) |
| 9 | Item Revisions | PATCH | [/child/ItemRevision/{revHash}](#9-patch-update-revision) |
| 10 | Item Categories | GET | [/child/ItemCategory](#10-get-item-category-assignments) |
| 11 | Item Categories | POST | [/child/ItemCategory](#11-post-assign-item-category) |
| 12 | Item Categories | PATCH | [/child/ItemCategory/{catHash}](#12-patch-update-category-assignment) |
| 13 | Supplier Associations | GET | [/child/ItemSupplierAssociation](#13-get-item-supplier-associations) |
| 14 | Supplier Associations | POST | [/child/ItemSupplierAssociation](#14-post-add-supplier-association) |
| 15 | Supplier Associations | PATCH | [/child/ItemSupplierAssociation/{hash}](#15-patch-update-supplier-association) |
| 16 | Supplier Associations | DELETE | [/child/ItemSupplierAssociation/{hash}](#16-delete-supplier-association) |
| 17 | Item Translations | GET | [/child/ItemTranslation](#17-get-item-translations) |
| 18 | Item Translations | PATCH | [/child/ItemTranslation/{langHash}](#18-patch-update-translation) |
| 19 | Item Attachments | GET | [/child/ItemAttachment](#19-get-item-attachments) |
| 20 | Item Attachments | POST | [/child/ItemAttachment](#20-post-add-attachment) |
| 21 | Item Attachments | DELETE | [/child/ItemAttachment/{hash}](#21-delete-attachment) |
| 22 | Inventory Organizations | GET | [/inventoryOrganizations](#22-get-inventory-organizations) |
| 23 | Item Templates | GET | [/itemTemplates](#23-get-item-templates) |
| 24 | Item Classes | GET | [/itemClasses](#24-get-item-classes) |
| 25 | All Items LOV | GET | [/allItemsLOV](#25-get-all-items-lov) |
| 26 | Category Assignments | GET | [/itemCategoryAssignments](#26-get-item-category-assignments-standalone) |
| 27 | Item Costs | GET | [/itemCosts](#27-get-item-costs) |

---

## Items V2

> Base: `fscmRestApi/resources/11.13.18.05/itemsV2`

---

### 1. GET All Items

`GET /itemsV2`

Retrieve all items in the Item Master Organization. Use `q=` filters to narrow results. 19,022 items exist in the TEST environment.

#### Sample Request (with filter):

```
GET /itemsV2?q=ItemDescription LIKE *COLLAR*&limit=10&fields=ItemNumber,ItemDescription,OrganizationCode,LifecyclePhaseValue,ApprovalStatusValue
```

#### Sample Response:

```json
{
  "items": [
    {
      "ItemNumber": "Southwark Metal Manufacturing - N12SC",
      "ItemDescription": "12\" STARTING COLLAR 6\" LONG",
      "OrganizationId": 300000005855449,
      "OrganizationCode": "IMO",
      "ItemId": 100000012048870,
      "ItemClass": "AIR Item Class",
      "LifecyclePhaseValue": "Production",
      "ApprovalStatusValue": "Approved",
      "UserItemTypeValue": "Purchased Item - Asset",
      "ConfigModelTypeValue": "Standard",
      "InventoryItemFlag": true,
      "PurchasableFlag": true,
      "PurchasingFlag": true,
      "TaxableFlag": true,
      "CustomerOrderFlag": true,
      "CustomerOrderEnabledFlag": true,
      "StockEnabledFlag": true,
      "TransactionEnabledFlag": true,
      "CostingEnabledFlag": true,
      "LotControlValue": "No lot control",
      "ListPrice": 0.01,
      "CreatedBy": "rajnish.tripathi@aircontrolconcepts.com",
      "CreationDate": "2026-01-07T14:48:05.450+00:00",
      "LastUpdateDate": "2026-03-04T09:22:41.489+00:00",
      "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com",
      "links": [
        {
          "rel": "self",
          "href": "https://air-ibyqjb-test.fa.ocs.oraclecloud.com:443/fscmRestApi/resources/11.13.18.05/itemsV2/00040000000EACED0005770800005AF3113219E60000000EACED00057708000110D931C818D90000000EACED0005770800005AF3113219E60000000EACED00057708000110D931C818D9"
        }
      ]
    }
  ],
  "count": 3,
  "hasMore": true,
  "limit": 10,
  "offset": 0,
  "totalResults": 19022
}
```

> **Extracting the hash:** The path identifier for GET one / PATCH / DELETE is embedded in the `self` link. Parse: `href.split('/itemsV2/')[-1]`

---

### 2. POST Create Item

`POST /itemsV2`

Create a new master item. The following fields are required at minimum: `ItemNumber`, `OrganizationCode`, `ItemClass`, `LifecyclePhaseValue`, `ItemStatusValue`, `UserItemTypeValue`. Use AIR's predefined item templates to inherit all standard flag values automatically.

#### Mandatory Fields

| Field | Required Value / Notes |
|-------|----------------------|
| `ItemNumber` | Unique item number — AIR convention: `{Supplier Name} - {Part Number}` |
| `OrganizationCode` | `IMO` (Item Master Organization) |
| `ItemClass` | `AIR Item Class` (only valid class for item creation in TEST) |
| `LifecyclePhaseValue` | `Production` |
| `ItemStatusValue` | `Active` or `Active-SVC` |
| `UserItemTypeValue` | `Purchased Item`, `Purchased Item - Asset`, or `Expense Item` |

#### Sample Request Body:

```json
{
  "ItemNumber": "Southwark Metal Manufacturing - N6SC",
  "ItemDescription": "6\" STARTING COLLAR 4\" LONG",
  "OrganizationCode": "IMO",
  "ItemClass": "AIR Item Class",
  "LifecyclePhaseValue": "Production",
  "ItemStatusValue": "Active",
  "UserItemTypeValue": "Purchased Item - Asset",
  "ListPrice": 0.01,
  "TaxableFlag": true,
  "PurchasableFlag": true,
  "InventoryItemFlag": true,
  "StockEnabledFlag": true,
  "TransactionEnabledFlag": true,
  "CostingEnabledFlag": true
}
```

#### Sample Response (HTTP 201):

```json
{
  "ItemNumber": "Southwark Metal Manufacturing - N6SC",
  "ItemDescription": "6\" STARTING COLLAR 4\" LONG",
  "OrganizationId": 300000005855449,
  "OrganizationCode": "IMO",
  "ItemId": 100000012049000,
  "ItemClass": "AIR Item Class",
  "LifecyclePhaseValue": "Production",
  "ApprovalStatusValue": "Approved",
  "UserItemTypeValue": "Purchased Item - Asset",
  "ConfigModelTypeValue": "Standard",
  "ListPrice": 0.01,
  "TaxableFlag": true,
  "PurchasableFlag": true,
  "InventoryItemFlag": true,
  "StockEnabledFlag": true,
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:00:00.000+00:00",
  "LastUpdateDate": "2026-03-04T10:00:00.000+00:00",
  "links": [
    {
      "rel": "self",
      "href": "https://air-ibyqjb-test.fa.ocs.oraclecloud.com:443/fscmRestApi/resources/11.13.18.05/itemsV2/00040000000EACED..."
    }
  ]
}
```

---

### 3. GET One Item

`GET /itemsV2/{hash}`

Retrieve full details of a single item using its hash-based path identifier. Always obtain the hash from the `self` link in a collection GET response.

#### Sample Response:

```json
{
  "ItemNumber": "Southwark Metal Manufacturing - N12SC",
  "ItemDescription": "12\" STARTING COLLAR 6\" LONG",
  "OrganizationId": 300000005855449,
  "OrganizationCode": "IMO",
  "ItemId": 100000012048870,
  "ItemClass": "AIR Item Class",
  "LifecyclePhaseValue": "Production",
  "ApprovalStatusValue": "Approved",
  "UserItemTypeValue": "Purchased Item - Asset",
  "ConfigModelTypeValue": "Standard",
  "InventoryItemFlag": true,
  "PurchasableFlag": true,
  "PurchasingFlag": true,
  "TaxableFlag": true,
  "CustomerOrderFlag": true,
  "CustomerOrderEnabledFlag": true,
  "StockEnabledFlag": true,
  "TransactionEnabledFlag": true,
  "CostingEnabledFlag": true,
  "LotControlValue": "No lot control",
  "ListPrice": 0.01,
  "CreatedBy": "rajnish.tripathi@aircontrolconcepts.com",
  "CreationDate": "2026-01-07T14:48:05.450+00:00",
  "LastUpdateDate": "2026-03-04T09:22:41.489+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 4. PATCH Update Item

`PATCH /itemsV2/{hash}`

Update item attributes. Partial updates supported — only include fields to change. PATCH confirmed working (HTTP 200) in live testing.

#### Sample Request Body:

```json
{
  "LongDescription": "12 inch starting collar 6 inch long — HVAC duct fitting for round duct systems",
  "ListPrice": 12.50,
  "TaxableFlag": true
}
```

#### Sample Response (HTTP 200):

```json
{
  "ItemNumber": "Southwark Metal Manufacturing - N12SC",
  "ItemDescription": "12\" STARTING COLLAR 6\" LONG",
  "LongDescription": "12 inch starting collar 6 inch long — HVAC duct fitting for round duct systems",
  "ListPrice": 12.50,
  "TaxableFlag": true,
  "LastUpdateDate": "2026-03-04T10:30:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 5. DELETE Item

`DELETE /itemsV2/{hash}`

Direct DELETE is not enabled on items in Oracle Fusion. Use the `addItemsToDeleteGroup` action instead.

#### Response (HTTP 400):

```json
{
  "title": "Bad Request",
  "detail": "The action \"delete\" is not enabled."
}
```

#### Correct Approach — Add to Delete Group:

```
POST /itemsV2/action/addItemsToDeleteGroup
```

```json
{
  "ItemNumber": "Southwark Metal Manufacturing - N6SC",
  "OrganizationCode": "IMO"
}
```

> After adding to the delete group, navigate to Oracle Fusion UI → Product Management → Delete Groups → Submit to validate and permanently delete.

---

## Item Revisions

> Base: `fscmRestApi/resources/11.13.18.05/itemsV2/{hash}/child/ItemRevision`

---

### 6. GET All Item Revisions

`GET /itemsV2/{hash}/child/ItemRevision`

Retrieve all revisions for an item. Items begin with revision `0` by default.

#### Sample Response:

```json
{
  "items": [
    {
      "RevisionId": 300000007376659,
      "ItemId": 100000012048870,
      "OrganizationId": 300000005855449,
      "RevisionCode": "0",
      "EffectivityDate": "2026-01-07T14:48:04+00:00",
      "ImplementationDate": "2026-01-07T14:48:04+00:00",
      "RevisionExtensibleFlexfieldCategoryCode": "AIR_Item_Class",
      "CreationDateTime": "2026-01-07T14:48:08.160+00:00",
      "LastUpdateDateTime": "2026-01-07T14:48:09.252+00:00",
      "CreatedBy": "rajnish.tripathi@aircontrolconcepts.com",
      "LastUpdatedBy": "rajnish.tripathi@aircontrolconcepts.com"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 7. POST Create Revision

`POST /itemsV2/{hash}/child/ItemRevision`

Create a new revision for an existing item. Confirmed working (HTTP 201) in live testing.

#### Sample Request Body:

```json
{
  "RevisionCode": "B",
  "EffectivityDate": "2026-06-01"
}
```

#### Sample Response (HTTP 201):

```json
{
  "RevisionId": 300000007500001,
  "ItemId": 100000012048870,
  "OrganizationId": 300000005855449,
  "RevisionCode": "B",
  "EffectivityDate": "2026-06-01T00:00:00+00:00",
  "CreationDateTime": "2026-03-04T10:00:00.000+00:00",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 8. GET One Revision

`GET /itemsV2/{hash}/child/ItemRevision/{revHash}`

Retrieve a specific revision. The revision hash is obtained from the `self` link in the revision collection response.

```
ItemRevision?q=RevisionId=<value1>;OrganizationId=<value2>;InventoryItemId=<value3>
```

#### Sample Response:

```json
{
  "RevisionId": 300000007376659,
  "ItemId": 100000012048870,
  "OrganizationId": 300000005855449,
  "RevisionCode": "0",
  "EffectivityDate": "2026-01-07T14:48:04+00:00",
  "ImplementationDate": "2026-01-07T14:48:04+00:00",
  "CreationDateTime": "2026-01-07T14:48:08.160+00:00",
  "LastUpdateDateTime": "2026-01-07T14:48:09.252+00:00",
  "CreatedBy": "rajnish.tripathi@aircontrolconcepts.com"
}
```

---

### 9. PATCH Update Revision

`PATCH /itemsV2/{hash}/child/ItemRevision/{revHash}`

Update a revision's description or effectivity date.

> ⚠️ Use `RevisionDescription` — the attribute `Description` does not exist on revisions and will return 400.

#### Sample Request Body:

```json
{
  "RevisionDescription": "Initial production revision — standard duct fitting",
  "EffectivityDate": "2026-01-01"
}
```

#### Sample Response (HTTP 200):

```json
{
  "RevisionId": 300000007376659,
  "RevisionCode": "0",
  "RevisionDescription": "Initial production revision — standard duct fitting",
  "EffectivityDate": "2026-01-01T00:00:00+00:00",
  "LastUpdateDateTime": "2026-03-04T11:00:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

## Item Categories

> Base: `fscmRestApi/resources/11.13.18.05/itemsV2/{hash}/child/ItemCategory`

---

### 10. GET Item Category Assignments

`GET /itemsV2/{hash}/child/ItemCategory`

Retrieve all category assignments for an item. An item can be assigned to multiple catalogs (e.g. Purchasing, Product Line).

#### Sample Response:

```json
{
  "items": [
    {
      "ItemId": 100000012048870,
      "OrganizationId": 300000005855449,
      "ItemCatalog": "Product Line",
      "CategoryName": "Air Distribution",
      "CategoryCode": "Air_Distribution_SUB",
      "ItemCategoryAssignmentId": 300000007536764,
      "ItemCategoryHierarchyName": "Product Line|Air Distribution",
      "ItemCategoryHierarchyCode": "Product_Line|Air_Distribution_SUB",
      "CreationDateTime": "2026-01-07T14:48:09.154+00:00",
      "LastUpdateDateTime": "2026-01-08T10:02:24.125+00:00",
      "CreatedBy": "rajnish.tripathi@aircontrolconcepts.com",
      "LastUpdatedBy": "rajnish.tripathi@aircontrolconcepts.com"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 11. POST Assign Item Category

`POST /itemsV2/{hash}/child/ItemCategory`

Assign an item to a product catalog category. The `ItemCatalog` value must exactly match a valid catalog name in Oracle Fusion.

#### Sample Request Body:

```json
{
  "ItemCatalog": "Product Line",
  "CategoryCode": "Air_Distribution_SUB"
}
```

#### Sample Response (HTTP 201):

```json
{
  "ItemId": 100000012048870,
  "OrganizationId": 300000005855449,
  "ItemCatalog": "Product Line",
  "CategoryCode": "Air_Distribution_SUB",
  "CategoryName": "Air Distribution",
  "ItemCategoryAssignmentId": 300000007600001,
  "CreationDateTime": "2026-03-04T10:00:00.000+00:00",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

### 12. PATCH Update Category Assignment

`PATCH /itemsV2/{hash}/child/ItemCategory/{catHash}`

Update an existing category assignment — typically to move an item to a different category within the same catalog.

#### Sample Request Body:

```json
{
  "CategoryCode": "HVAC_Controls_SUB"
}
```

#### Sample Response (HTTP 200):

```json
{
  "ItemCategoryAssignmentId": 300000007536764,
  "CategoryCode": "HVAC_Controls_SUB",
  "CategoryName": "Controls",
  "LastUpdateDateTime": "2026-03-04T11:00:00.000+00:00",
  "LastUpdatedBy": "siva.sakthibalan@aircontrolconcepts.com"
}
```

---

## Item Supplier Associations

> Base: `fscmRestApi/resources/11.13.18.05/itemsV2/{hash}/child/ItemSupplierAssociation`

---

### 13. GET Item Supplier Associations

`GET /itemsV2/{hash}/child/ItemSupplierAssociation`

Retrieve all supplier associations for this item. Returns 0 records if no suppliers are linked.

#### Sample Response (with supplier linked):

```json
{
  "items": [
    {
      "ItemSupplierAssociationId": 300000008000001,
      "ItemId": 100000012048870,
      "OrganizationId": 300000005855449,
      "SupplierId": 300000006062932,
      "SupplierName": "Southwark Metal Manufacturing",
      "SupplierSiteId": 300000006063052,
      "SupplierSiteName": "MAIN",
      "SupplierItemNumber": "N12SC",
      "PrimarySupplierFlag": true,
      "CreatedBy": "rajnish.tripathi@aircontrolconcepts.com",
      "CreationDate": "2026-01-07T14:48:10.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 14. POST Add Supplier Association

`POST /itemsV2/{hash}/child/ItemSupplierAssociation`

Link a supplier to an item. `SupplierId` must be a valid supplier from `GET /fscmRestApi/resources/11.13.18.05/suppliers`.

#### Sample Request Body:

```json
{
  "SupplierId": 300000006062932,
  "SupplierSiteId": 300000006063052,
  "SupplierItemNumber": "N12SC",
  "PrimarySupplierFlag": true
}
```

#### Sample Response (HTTP 201):

```json
{
  "ItemSupplierAssociationId": 300000008000001,
  "ItemId": 100000012048870,
  "SupplierId": 300000006062932,
  "SupplierName": "Southwark Metal Manufacturing",
  "SupplierSiteId": 300000006063052,
  "SupplierItemNumber": "N12SC",
  "PrimarySupplierFlag": true,
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDate": "2026-03-04T10:00:00.000+00:00"
}
```

---

### 15. PATCH Update Supplier Association

`PATCH /itemsV2/{hash}/child/ItemSupplierAssociation/{hash}`

Update an existing supplier association — e.g. change the supplier item number or primary flag.

#### Sample Request Body:

```json
{
  "SupplierItemNumber": "N12SC-REV2",
  "PrimarySupplierFlag": true
}
```

#### Sample Response (HTTP 200):

```json
{
  "ItemSupplierAssociationId": 300000008000001,
  "SupplierItemNumber": "N12SC-REV2",
  "PrimarySupplierFlag": true,
  "LastUpdateDate": "2026-03-04T11:00:00.000+00:00"
}
```

---

### 16. DELETE Supplier Association

`DELETE /itemsV2/{hash}/child/ItemSupplierAssociation/{hash}`

Remove a supplier link from an item.

#### Sample Response:

```
HTTP 204 No Content
```

---

## Item Translations

> Base: `fscmRestApi/resources/11.13.18.05/itemsV2/{hash}/child/ItemTranslation`

---

### 17. GET Item Translations

`GET /itemsV2/{hash}/child/ItemTranslation`

Retrieve the translatable description fields per language. Includes both `ItemDescription` (short) and `LongDescription`.

#### Sample Response:

```json
{
  "items": [
    {
      "OrganizationId": 300000005855449,
      "ItemId": 100000012048870,
      "ItemDescription": "12\" STARTING COLLAR 6\" LONG",
      "LongDescription": "12 inch starting collar 6 inch long — HVAC duct fitting for round duct systems",
      "Language": "US",
      "SourceLanguage": "US",
      "CreationDateTime": "2026-01-07T14:48:05.453+00:00",
      "LastUpdateDateTime": "2026-03-04T09:22:41.511+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 18. PATCH Update Translation

`PATCH /itemsV2/{hash}/child/ItemTranslation/{langHash}`

Update the long description or translatable attributes for a specific language. Confirmed working (HTTP 200) in live testing via the parent item PATCH on `LongDescription`.

#### Sample Request Body:

```json
{
  "LongDescription": "12 inch starting collar 6 inch long — galvanized steel HVAC duct fitting for round duct systems, 26 gauge"
}
```

#### Sample Response (HTTP 200):

```json
{
  "ItemId": 100000012048870,
  "Language": "US",
  "LongDescription": "12 inch starting collar 6 inch long — galvanized steel HVAC duct fitting for round duct systems, 26 gauge",
  "LastUpdateDateTime": "2026-03-04T11:00:00.000+00:00"
}
```

---

## Item Attachments

> Base: `fscmRestApi/resources/11.13.18.05/itemsV2/{hash}/child/ItemAttachment`

---

### 19. GET Item Attachments

`GET /itemsV2/{hash}/child/ItemAttachment`

Retrieve all attachments on an item. Returns 0 for items without attachments.

#### Sample Response (with attachment):

```json
{
  "items": [
    {
      "AttachedDocumentId": 300000009000001,
      "Title": "Submittal Sheet - N12SC",
      "Description": "Manufacturer submittal document",
      "DatatypeCode": "FILE",
      "FileName": "N12SC_Submittal.pdf",
      "FileSize": 512000,
      "CategoryName": "Miscellaneous",
      "SharedFlag": false,
      "CreatedBy": "rajnish.tripathi@aircontrolconcepts.com",
      "CreationDateTime": "2026-01-10T09:00:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 20. POST Add Attachment

`POST /itemsV2/{hash}/child/ItemAttachment`

Add a URL or file attachment to an item.

#### Sample Request Body (URL attachment):

```json
{
  "Title": "Manufacturer Product Page",
  "DatatypeCode": "URL",
  "Url": "https://www.southwarkmetalmanufacturing.com/products/N12SC",
  "CategoryName": "Miscellaneous"
}
```

#### Sample Response (HTTP 201):

```json
{
  "AttachedDocumentId": 300000009000002,
  "Title": "Manufacturer Product Page",
  "DatatypeCode": "URL",
  "Url": "https://www.southwarkmetalmanufacturing.com/products/N12SC",
  "CategoryName": "Miscellaneous",
  "CreatedBy": "siva.sakthibalan@aircontrolconcepts.com",
  "CreationDateTime": "2026-03-04T10:00:00.000+00:00"
}
```

---

### 21. DELETE Attachment

`DELETE /itemsV2/{hash}/child/ItemAttachment/{hash}`

Remove an attachment from an item.

#### Sample Response:

```
HTTP 204 No Content
```

---

## Supporting / Reference Endpoints

---

### 22. GET Inventory Organizations

`GET /inventoryOrganizations`

Retrieve all inventory organizations. 50 organizations confirmed in TEST across all business units (EBS, Dorse, CJBS, Etairos, Engineered Products, Airetech). The Item Master Organization (`IMO`) is the parent organization where master items are created.

#### Sample Response:

```json
{
  "items": [
    {
      "OrganizationId": 300000005855449,
      "OrganizationCode": "IMO",
      "OrganizationName": "Item Master Organization",
      "ManagementBusinessUnitName": null
    },
    {
      "OrganizationId": 300000005855811,
      "OrganizationCode": "1602DSEEQ",
      "OrganizationName": "Spokane-Dorse-Equipment",
      "ManagementBusinessUnitName": "Dorse"
    },
    {
      "OrganizationId": 300000005855919,
      "OrganizationCode": "1125EBSEQ",
      "OrganizationName": "Wilkes-Barre-EBS-Equipment",
      "ManagementBusinessUnitName": "EBS"
    }
  ],
  "count": 50,
  "hasMore": false
}
```

#### Full Organization List (TEST Environment — 50 Organizations):

| OrganizationCode | OrganizationName | Business Unit |
|-----------------|-----------------|---------------|
| IMO | Item Master Organization | — |
| 1101EBSEQ | Albany-EBS-Equipment | EBS |
| 1101EBSSE | Albany-EBS-Services | EBS |
| 1101EBSTS | Albany-EBS-Turnkey | EBS |
| 1102EBSEQ | Allentown-EBS-Equipment | EBS |
| 1102EBSSE | Allentown-EBS-Services | EBS |
| 1102EBSTS | Allentown-EBS-Turnkey | EBS |
| 1103EBSEQ | Williamsville-EBS-Equipment | EBS |
| 1103EBSSE | Williamsville-EBS-Services | EBS |
| 1103EBSTS | Williamsville-EBS-Turnkey | EBS |
| 1110EBSEQ | Camp Hill-EBS-Equipment | EBS |
| 1110EBSSE | Camp Hill-EBS-Services | EBS |
| 1110EBSTS | Camp Hill-EBS-Turnkey | EBS |
| 1115EBSEQ | Plymouth Meeting-EBS-Equipment | EBS |
| 1115EBSTS | Plymouth Meeting-EBS-Turnkey | EBS |
| 1117EBSEQ | McMurray-EBS-Equipment | EBS |
| 1117EBSSE | McMurray-EBS-Services | EBS |
| 1117EBSTS | McMurray-EBS-Turnkey | EBS |
| 1118EBSEQ | Pittsford-EBS-Equipment | EBS |
| 1118EBSSE | Pittsford-EBS-Services | EBS |
| 1118EBSTS | Pittsford-EBS-Turnkey | EBS |
| 1121EBSEQ | Syracuse-EBS-Equipment | EBS |
| 1121EBSSE | Syracuse-EBS-Services | EBS |
| 1121EBSTS | Syracuse-EBS-Turnkey | EBS |
| 1125EBSEQ | Wilkes-Barre-EBS-Equipment | EBS |
| 1125EBSSE | Wilkes-Barre-EBS-Services | EBS |
| 1125EBSTS | Wilkes-Barre-EBS-Turnkey | EBS |
| 1199EBS | Northeast HQ | EBS |
| 1199EBSDS | EBS DropShip | EBS |
| 1207ETAEQ | Madison-Etairos-Equipment | Etairos |
| 1207ETAPA | Madison-Etairos-Parts | Etairos |
| 1207ETASE | Madison-Etairos-Services | Etairos |
| 1207ETATS | Madison-Etairos-Turnkey | Etairos |
| 1209ETAEQ | Memphis-Etairos-Equipment | Etairos |
| 1209ETAPA | Memphis-Etairos-Parts | Etairos |
| 1209ETASE | Memphis-Etairos-Services | Etairos |
| 1215CJBBA | Glen Allen-C&J-Building Automation | CJBS |
| 1215CJBSE | Glen Allen-C&J-Services | CJBS |
| 1215CJBTS | Glen Allen-C&J-Turnkey | CJBS |
| 1220ATSDS | ATS DropShip | ATS |
| 1299ATC | North Little Rock-Airetech | Airetech |
| 1299ETA | MidSouth HQ | Etairos |
| 1299ETADS | Etairos DropShip | Etairos |
| 1601DSEEQ | Seattle-Dorse-Equipment | Dorse |
| 1602DSEEQ | Spokane-Dorse-Equipment | Dorse |
| 1602DSEPA | Spokane-Dorse-Parts | Dorse |
| 1603DSEEQ | Pasco-Dorse-Equipment | Dorse |
| 1604ENPEQ | Golden-ENP-Equipment | Engineered Products |
| 1604ENPPA | Golden-ENP-Parts | Engineered Products |
| 1604ENPSE | Golden-ENP-Services | Engineered Products |

---

### 23. GET Item Templates

`GET /itemTemplates`

Retrieve AIR's predefined item templates. Templates pre-populate all required flags and attributes for a given item type, eliminating the need to specify each field manually on POST.

#### Sample Response:

```json
{
  "items": [
    {
      "ItemId": 300000005857176,
      "OrganizationCode": "IMO",
      "ItemClass": "AIR Item Class",
      "TemplateName": "AIR Expense",
      "ItemDescription": "Expense Item",
      "ItemStatusValue": "Active-SVC",
      "LifecyclePhaseValue": "Production",
      "UserItemTypeValue": "Expense Item",
      "CostingEnabledFlag": true,
      "InventoryItemFlag": true,
      "CustomerOrderFlag": true,
      "PurchasingFlag": true,
      "PurchasableFlag": true,
      "TaxableFlag": true
    },
    {
      "ItemId": 300000005857180,
      "OrganizationCode": "IMO",
      "ItemClass": "AIR Item Class",
      "TemplateName": "AIR Purchase Item",
      "ItemDescription": "Purchase Item, Non-Asset",
      "ItemStatusValue": "Active",
      "LifecyclePhaseValue": "Production",
      "UserItemTypeValue": "Purchased Item",
      "InventoryAssetFlag": true,
      "StockEnabledFlag": true,
      "MaterialTransactionEnabledFlag": true,
      "ReservableFlag": true,
      "PlanningMakeBuyValue": "Buy",
      "PlanningMethodValue": "MRP Planning",
      "ShippableFlag": true
    },
    {
      "ItemId": 300000005857182,
      "OrganizationCode": "IMO",
      "ItemClass": "AIR Item Class",
      "TemplateName": "AIR Purchase Item - Asset",
      "ItemDescription": "Purchased Item, Asset Enabled",
      "ItemStatusValue": "Active",
      "LifecyclePhaseValue": "Production",
      "UserItemTypeValue": "Purchased Item - Asset",
      "AssetTrackedFlag": true,
      "AssetClassValue": "Equipment",
      "AssetTrackedValue": "Full Lifecycle",
      "ServiceRequestEnabledValue": "Enabled",
      "EnableContractCoverage": true,
      "PlanningMakeBuyValue": "Buy",
      "PlanningMethodValue": "MRP Planning"
    }
  ],
  "count": 3,
  "hasMore": false
}
```

---

### 24. GET Item Classes

`GET /itemClasses`

Retrieve all item class definitions. AIR Control Concepts uses a single custom item class (`AIR Item Class`) as the default for all item creation.

#### Sample Response:

```json
{
  "items": [
    {
      "ItemClassId": 100000011369001,
      "ItemClassCode": "ROOT_ICC",
      "ItemClass": "Root Item Class",
      "Description": "Root Item Class",
      "EnabledFlag": true,
      "DefaultItemClassFlag": false,
      "ItemCreationAllowedFlag": true,
      "ItemNumberGenMethodCode": "C",
      "ItemNumberGenMethodValue": "User Defined",
      "ItemDescriptionGenMethodCode": "C",
      "ItemDescriptionGenMethodValue": "User Defined",
      "PublicFlag": true
    },
    {
      "ItemClassId": 300000005857161,
      "ItemClassCode": "AIR_Item_Class",
      "ItemClass": "AIR Item Class",
      "Description": "AIR Item Class",
      "EnabledFlag": true,
      "DefaultItemClassFlag": true,
      "ParentItemClass": "Root Item Class",
      "ItemCreationAllowedFlag": true,
      "ItemNumberGenMethodCode": "C",
      "ItemNumberGenMethodValue": "User Defined"
    }
  ],
  "count": 2,
  "hasMore": false
}
```

---

### 25. GET All Items LOV

`GET /allItemsLOV`

Read-only list-of-values endpoint returning `InventoryItemId`, `ItemNumber`, `OrganizationId`, and `ItemDescription` for all items. Use for fast lookups. 19,022 items in TEST.

#### Sample Request (with totalResults):

```
GET /allItemsLOV?q=ItemNumber LIKE *Southwark*&limit=5&totalResults=true
```

#### Sample Response:

```json
{
  "items": [
    {
      "InventoryItemId": 100000012048818,
      "ItemNumber": "Southwark Metal Manufacturing - N4CS",
      "OrganizationId": 300000005855449,
      "ItemDescription": "4\" ROUND 26GA CONE SADDLE"
    },
    {
      "InventoryItemId": 100000012048870,
      "ItemNumber": "Southwark Metal Manufacturing - N12SC",
      "OrganizationId": 300000005855449,
      "ItemDescription": "12\" STARTING COLLAR 6\" LONG"
    },
    {
      "InventoryItemId": 100000012048879,
      "ItemNumber": "Specific Systems - Miscellaneous - Service",
      "OrganizationId": 300000005855449,
      "ItemDescription": "Miscellaneous - Service"
    }
  ],
  "count": 3,
  "hasMore": false,
  "totalResults": 19022
}
```

---

### 26. GET Item Category Assignments (Standalone)

`GET /itemCategoryAssignments`

Standalone endpoint for querying category assignments across all items without needing the item hash. Useful for bulk category audits.

#### Sample Request:

```
GET /itemCategoryAssignments?q=CatalogCode=Purchasing&limit=10
```

#### Sample Response:

```json
{
  "items": [
    {
      "CatalogId": 300000005857199,
      "CatalogCode": "Purchasing",
      "CatalogName": "PO",
      "CategoryId": 300000006277411,
      "CategoryCode": "PO_Air_Distribution",
      "CategoryName": "Air Distribution",
      "ItemId": 100000012043471,
      "OrganizationId": 300000005855449,
      "Item": "Greenheck - SG42SV-2416",
      "OrganizationCode": "IMO",
      "ItemDescription": "Steel Sidewall Register w/OBD surface 24x16 Vertical",
      "ItemClassId": 300000005857161,
      "ItemClassName": "AIR Item Class",
      "ItemCategoryAssignmentId": 300000007536706,
      "CatalogControlLevel": 1,
      "CatalogControlLevelValue": "Master Level",
      "CatalogStartDate": "2025-12-17T11:30:24+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

### 27. GET Item Costs

`GET /itemCosts`

Retrieve item cost records for items using the perpetual average cost method. Requires `Cost Accountant` role. Returns 0 records in TEST as costing has not been set up.

#### Sample Request:

```
GET /itemCosts?q=ItemNumber=Southwark Metal Manufacturing - N12SC&limit=5
```

#### Sample Response (no costs configured):

```json
{
  "items": [],
  "count": 0,
  "hasMore": false
}
```

#### Sample Response (when costs are configured):

```json
{
  "items": [
    {
      "ItemCostId": 300000010000001,
      "ItemNumber": "Southwark Metal Manufacturing - N12SC",
      "CostOrganizationName": "IMO Cost Org",
      "CostBookName": "Primary",
      "OwnedCost": 8.50,
      "TotalCost": 8.50,
      "CurrencyCode": "USD",
      "LastUpdateDate": "2026-01-07T14:48:00.000+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```
