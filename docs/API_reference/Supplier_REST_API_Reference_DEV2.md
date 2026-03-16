# Supplier REST APIs – DEV2 Environment

## Overview

- **Application:** Oracle Fusion Cloud ERP
- **Module:** Procurement – Supplier Entity
- **Environment:** DEV2
- **Base URL:** `https://air-ibyqjb-test.fa.ocs.oraclecloud.com/fscmRestApi/resources/11.13.18.05`

---

## Authentication

All endpoints require Basic Auth or OAuth 2.0 token. Credentials must be passed with every request.

---

## 1. GET /suppliers

Retrieves a list of suppliers.

**Endpoint:**

```
GET {BASE_URL}/suppliers
```

**Key Response Fields:**

| Field | Type | Description |
|---|---|---|
| `SupplierId` | Integer | Unique supplier ID (primary key) |
| `SupplierPartyId` | Integer | Party ID linked to the supplier |
| `Supplier` | String | Supplier name |
| `SupplierNumber` | String | Supplier number identifier |
| `TaxOrganizationType` | String | e.g., `Corporation`, `Partnership`, `Individual` |
| `Status` | String | `ACTIVE` or `INACTIVE` |
| `BusinessRelationship` | String | e.g., `Spend Authorized` |
| `CreationDate` | DateTime | Record creation timestamp (ISO 8601) |
| `LastUpdateDate` | DateTime | Last modification timestamp (ISO 8601) |
| `CreatedBy` | String | User who created the record |
| `LastUpdatedBy` | String | User who last updated the record |
| `TaxRegistrationCountry` | String | Country of tax registration |
| `TaxpayerCountry` | String | Taxpayer country |

**Sample Response:**

```json
{
  "items": [
    {
      "SupplierId": 300000006278650,
      "SupplierPartyId": 300000006278648,
      "Supplier": "test1",
      "SupplierNumber": "10006",
      "TaxOrganizationType": "Corporation",
      "Status": "INACTIVE",
      "BusinessRelationship": "Spend Authorized",
      "CreationDate": "2025-12-19T12:55:23.869+00:00",
      "LastUpdateDate": "2026-02-16T14:48:21.651+00:00",
      "CreatedBy": "CONVERSION",
      "LastUpdatedBy": "kartik.pahad@aircontrolconcepts.com",
      "TaxRegistrationCountry": "United States",
      "TaxpayerCountry": "United States"
    }
  ],
  "count": 1,
  "hasMore": false,
  "limit": 25,
  "offset": 0
}
```

**Pagination Fields:**

| Field | Description |
|---|---|
| `count` | Number of items in current response |
| `hasMore` | `true` if more pages exist |
| `limit` | Max items per page (default 25) |
| `offset` | Current page offset |

**Pagination Usage:**

```
GET {BASE_URL}/suppliers?offset=0&limit=100
```

---

## 2. GET /suppliers/{SupplierId}/child/addresses

Retrieves addresses associated with a supplier.

**Endpoint:**

```
GET {BASE_URL}/suppliers/{SupplierId}/child/addresses
```

**Path Parameter:**

| Parameter | Type | Description |
|---|---|---|
| `SupplierId` | Integer | The supplier's unique ID |

**Key Response Fields:**

| Field | Type | Description |
|---|---|---|
| `SupplierAddressId` | Integer | Unique address ID |
| `AddressName` | String | Address label/name |
| `Country` | String | Country name |
| `AddressLine1` | String | Street address line 1 |
| `City` | String | City |
| `State` | String | State/province code |
| `PostalCode` | String | ZIP / postal code |
| `FormattedAddress` | String | Full formatted address string |
| `AddressPurposeOrderingFlag` | Boolean | Address used for ordering |
| `AddressPurposeRemitToFlag` | Boolean | Address used for remittance |
| `Status` | String | `ACTIVE` or `INACTIVE` |

**Sample Response:**

```json
{
  "items": [
    {
      "SupplierAddressId": 300000007332898,
      "AddressName": "BELLEVUE8",
      "Country": "United States",
      "AddressLine1": "3150 RICHARDS RD STE 150",
      "City": "BELLEVUE",
      "State": "WA",
      "PostalCode": "98005",
      "FormattedAddress": "3150 RICHARDS RD STE 150,BELLEVUE, WA 98005",
      "AddressPurposeOrderingFlag": true,
      "AddressPurposeRemitToFlag": true,
      "Status": "ACTIVE"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

## 3. GET /suppliers/{SupplierId}/child/sites

Retrieves procurement sites linked to a supplier.

**Endpoint:**

```
GET {BASE_URL}/suppliers/{SupplierId}/child/sites
```

**Path Parameter:**

| Parameter | Type | Description |
|---|---|---|
| `SupplierId` | Integer | The supplier's unique ID |

**Key Response Fields:**

| Field | Type | Description |
|---|---|---|
| `SupplierSiteId` | Integer | Unique site ID |
| `SupplierSite` | String | Site name |
| `ProcurementBU` | String | Procurement Business Unit (e.g., `Dorse`) |
| `Status` | String | `ACTIVE` or `INACTIVE` |
| `SitePurposePurchasingFlag` | Boolean | Site used for purchasing |
| `SitePurposePayFlag` | Boolean | Site used for payments |
| `PaymentTerms` | String | Payment terms (e.g., `Immediate`, `Net 30`) |
| `Email` | String | Contact email for the site |
| `CreationDate` | DateTime | Record creation timestamp (ISO 8601) |

**Sample Response:**

```json
{
  "items": [
    {
      "SupplierSiteId": 300000010300046,
      "SupplierSite": "BELLEVUE8",
      "ProcurementBU": "Dorse",
      "Status": "ACTIVE",
      "SitePurposePurchasingFlag": true,
      "SitePurposePayFlag": true,
      "PaymentTerms": "Immediate",
      "Email": "accounting@cfoselections.com",
      "CreationDate": "2026-01-08T20:10:11.099+00:00"
    }
  ],
  "count": 1,
  "hasMore": false
}
```

---

## 4. GET /suppliers/{SupplierId}/child/contacts

Retrieves contacts associated with a supplier.

**Endpoint:**

```
GET {BASE_URL}/suppliers/{SupplierId}/child/contacts
```

**Path Parameter:**

| Parameter | Type | Description |
|---|---|---|
| `SupplierId` | Integer | The supplier's unique ID |

**Key Response Fields:**

| Field | Type | Description |
|---|---|---|
| `SupplierContactId` | Integer | Unique contact ID |
| `FirstName` | String | Contact first name |
| `LastName` | String | Contact last name |
| `Email` | String | Contact email address |
| `AdministrativeContactFlag` | Boolean | Is administrative contact |
| `Status` | String | `ACTIVE` or `INACTIVE` |

**Sample Response:**

```json
{
  "items": [
    {
      "SupplierContactId": 100000011547058,
      "FirstName": "Henry",
      "LastName": "Jones",
      "Email": "sendmail-test-discard@example.com",
      "AdministrativeContactFlag": true,
      "Status": "ACTIVE"
    },
    {
      "SupplierContactId": 100000011552266,
      "FirstName": "Emily",
      "LastName": "Jones",
      "Email": "sendmail-test-discard@example.com",
      "AdministrativeContactFlag": true,
      "Status": "ACTIVE"
    }
  ],
  "count": 2,
  "hasMore": false
}
```

---

## Entity Relationship Summary

```
Supplier (SupplierId)
├── Addresses  (SupplierAddressId)   — Physical locations
├── Sites      (SupplierSiteId)      — Procurement BU-specific configurations
└── Contacts   (SupplierContactId)   — People associated with the supplier
```

**Key Relationships:**

- `SupplierId` is the parent key for all child endpoints (addresses, sites, contacts).
- `SupplierSite` name typically matches an `AddressName`, linking a site to its physical address.
- Sites are scoped to a `ProcurementBU` — a single supplier can have multiple sites across different business units.

---

## Common Query Parameters

| Parameter | Description | Example |
|---|---|---|
| `limit` | Max records per page | `?limit=100` |
| `offset` | Pagination offset | `?offset=100` |
| `q` | Filter expression | `?q=Status='ACTIVE'` |
| `fields` | Select specific fields | `?fields=SupplierId,Supplier,Status` |
| `orderBy` | Sort results | `?orderBy=Supplier:asc` |
| `onlyData` | Omit links/metadata | `?onlyData=true` |
| `expand` | Include child resources inline | `?expand=addresses,sites,contacts` |

**Filter Examples:**

```
# Active suppliers only
GET {BASE_URL}/suppliers?q=Status='ACTIVE'

# Suppliers by number
GET {BASE_URL}/suppliers?q=SupplierNumber='10006'

# Active sites for a specific BU
GET {BASE_URL}/suppliers/{SupplierId}/child/sites?q=ProcurementBU='Dorse' AND Status='ACTIVE'
```

---

## Notes for Implementation

1. **ID Types:** All IDs (`SupplierId`, `SupplierAddressId`, `SupplierSiteId`, `SupplierContactId`) are large integers (15+ digits). Use `int64` / `long` in code.
2. **Pagination:** Always check `hasMore` and loop with `offset` increments to retrieve full datasets.
3. **Date Format:** All timestamps are ISO 8601 with timezone offset (`+00:00`).
4. **Status Values:** Consistently `ACTIVE` or `INACTIVE` across all entities.
5. **Business Units:** Sites are BU-specific. When migrating, ensure site-to-BU mapping is preserved.
6. **Expand Parameter:** Use `?expand=all` or specific child names to fetch supplier + children in a single call where supported.
