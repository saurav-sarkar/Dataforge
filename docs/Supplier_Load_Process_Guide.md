# DataForgeAI — Supplier Load Process Guide

## Complete Step-by-Step Data Pipeline: Source File to Oracle Fusion

**Entity:** Supplier Master (FIN_SUPPLIER_REST_CREATE)
**Oracle REST API Version:** 11.13.18.05
**Target Environment:** Oracle Fusion Cloud Procurement — TEST Instance

---

## Table of Contents

1. [Process Overview](#1-process-overview)
2. [Source Data Structure](#2-source-data-structure)
3. [Step-by-Step Process](#3-step-by-step-process)
4. [Oracle REST API Field Catalog](#4-oracle-rest-api-field-catalog)
5. [Field Mapping: Source to Load Table](#5-field-mapping-source-to-load-table)
6. [Oracle POST Payload Structure](#6-oracle-post-payload-structure)
7. [Oracle GET Verification](#7-oracle-get-verification)
8. [Data Quality Rules (Pre-Load)](#8-data-quality-rules-pre-load)
9. [Run Counter & Idempotency](#9-run-counter--idempotency)
10. [Troubleshooting](#10-troubleshooting)

---

## 1. Process Overview

The DataForgeAI Supplier Load Process transforms client source data into Oracle Fusion-compatible payloads and loads them via REST API. The pipeline follows a 17-step golden path:

```
Source File (.xlsx)
    |
    v
[1] Project Setup (Project, Waves, BUs, Entity Assignments)
    |
    v
[2] Oracle Credential Configuration & Connection Test
    |
    v
[3] File Upload → Qualification → Promotion to Source Table
    |
    v
[4] Rule Execution (63 rules, 11 groups, 18 columns)
    |
    v
[5] Issue Auto-Creation & Governance Review
    |
    v
[6] Schema Extraction from Oracle (/describe endpoint)
    |
    v
[7] Load Table Generation (80 Oracle columns)
    |
    v
[8] Source-to-Load Mapping + AI Auto-Map + Lock
    |
    v
[9] Mapping Execution (Celery async — source → load table)
    |
    v
[10] Payload Preview & Load Orchestration
    |
    v
[11] Oracle REST POST (3-step: Header → Address → Site)
    |
    v
[12] Oracle REST GET Verification (expand=sites,addresses)
```

---

## 2. Source Data Structure

### File: `SUPPLIER_Source_Data.xlsx`

| # | Column Name | Data Type | Sample Value | Description |
|---|-------------|-----------|-------------|-------------|
| 1 | `SUPPLIER_NUMBER` | Text | `10043` | Legacy/source supplier number |
| 2 | `SUPPLIER_NAME` | Text | `MECHNICL TEST` | Supplier legal/trading name |
| 3 | `BU` | Text | `EP` | Procurement Business Unit code |
| 4 | `ADDRESS1` | Text | `1001 E ROSE GARDEN LN` | Primary street address |
| 5 | `ADDRESS2` | Text | `STE 1` | Secondary address (suite, unit, floor) |
| 6 | `CITY` | Text | `PHOENIX` | City name |
| 7 | `STATE` | Text | `AZ` | State/province code |
| 8 | `POSTAL_CODE` | Text | `85050-4620` | ZIP/postal code (may contain hyphen) |
| 9 | `COUNTRY` | Text | `US` | ISO country code |

**Notes:**
- All columns are stored as TEXT in the source table (raw data preserved as-is)
- Type inference is stored in `column_definitions` metadata but NOT enforced at DDL level
- Postal codes can contain hyphens, spaces, and alpha characters — never cast to numeric

### Source Table Naming Convention

After promotion, the source table is created in the **Client Data DB** with the pattern:

```
src_{YYMMDD}_{project_code_short}_{random}_{entity}_batch_{YYYYMMDD_HHMMSS}_v{N}
```

Example: `src_260301_acd_5hh_supplier_batch_20260301_103705_v1`

### Source Table Standard Columns (auto-added)

| Column | Type | Description |
|--------|------|-------------|
| `_src_id` | UUID (PK) | Unique row identifier |
| `_file_id` | UUID | Source file reference |
| `_row_number` | INTEGER | Original Excel row number |
| `_created_at` | TIMESTAMP | Row creation timestamp |
| `_updated_at` | TIMESTAMP | Last update timestamp |

---

## 3. Step-by-Step Process

### Phase 1: Project Infrastructure (Steps 1-5b)

#### Step 1: Create Project

```
API: POST /api/v1/projects
```

| Field | Value | Description |
|-------|-------|-------------|
| `project_name` | AIR Control DC | Project display name |
| `project_code` | E2E-GOV | Unique project code |
| `client_name` | Air Control Concepts | Client organization |
| `status` | **active** | Must be Active for pipeline |

**Important:** Project must be set to `active` status before data operations.

#### Step 2: Create Waves

```
API: POST /api/v1/waves
```

| Wave | Code | Instance | Description |
|------|------|----------|-------------|
| Wave 1 | WAVE-01 | TEST | Primary migration wave |
| Wave 2 | WAVE-02 | DEV2 | Secondary wave (dev/test) |

#### Step 3: Create Business Units (OpCos)

```
API: POST /api/v1/operating-companies
```

| BU Code | BU Name | Assigned To |
|---------|---------|-------------|
| EP | Enterprise Procurement | Wave 1, Wave 2 |
| NAM | North America | Wave 2 |
| EMEA | Europe, Middle East & Africa | Wave 2 |
| All-OpCos | All Operating Companies | Wave 1 |

#### Step 4: Assign BUs to Wave Scope

```
API: POST /api/v1/waves/{waveId}/operating-companies
```

Links BUs to the wave they participate in.

#### Step 5: Assign Entity Types to Wave

```
API: POST /api/v1/waves/{waveId}/entity-types
```

| Entity Type | Level | Description |
|-------------|-------|-------------|
| SUPPLIER | 1 (Root) | Supplier Master Data |
| EMPLOYEE_MASTER | 1 (Root) | Employee Master Data |

---

### Phase 2: Oracle Connection (Steps 6-6b)

#### Step 6: Add Oracle Fusion Credential

```
API: POST /api/v1/oracle-fusion/configs
```

| Field | Value |
|-------|-------|
| `config_name` | AIR TEST Instance |
| `environment_type` | TEST |
| `instance_url` | `https://air-ibyqjb-test.fa.ocs.oraclecloud.com` |
| `auth_type` | basic |
| `username` | (service account email) |
| `password` | (encrypted) |
| `rest_base_path` | `/fscmRestApi/resources` |
| `rest_version` | `11.13.18.05` |

#### Step 6 (cont): Test Connection

```
API: POST /api/v1/oracle-fusion/configs/{configId}/test-connection
```

Verifies connectivity to Oracle Fusion by hitting the REST API health endpoint. Must return success before proceeding.

---

### Phase 3: Source Data Pipeline (Steps 7-11)

#### Step 7: Upload Source File

```
API: POST /api/v1/files/upload (multipart/form-data)
```

| Field | Value |
|-------|-------|
| `file` | `SUPPLIER_Source_Data.xlsx` |
| `project_id` | (project UUID) |
| `wave_id` | (wave UUID) |
| `entity_type` | SUPPLIER |
| `batch_label` | batch_20260301 |

#### Step 8: Qualify & Promote to Source Table

**Qualification** (async Celery task):
```
API: POST /api/v1/qualification/{fileId}/qualify
```

Returns 8 data quality dimensions:

| Dimension | Score | Description |
|-----------|-------|-------------|
| D1: Structural Integrity | 100 | File format, column count, data types |
| D2: Mandatory Completeness | 100 | Required Oracle fields populated |
| D3: Domain Validity | 100 | Values conform to business rules |
| D4: Referential Integrity | 100 | (Stub — unconfigured) |
| D5: Uniqueness | 100 | No duplicate records detected |
| D6: Timeliness | 100 | (Stub — unconfigured) |
| D7: Consistency | null | (Stub — unconfigured) |
| D8: Accuracy | 100 | (Stub — unconfigured) |

**Decision:** `READY_FOR_LOAD` (readiness >= threshold)

**Promotion** (creates source table):
```
API: POST /api/v1/qualification/{fileId}/promote
```

Result: Source table `src_260301_acd_5hh_supplier_batch_20260301_103705_v1` with 1 row, 9 columns.

#### Step 9: Rule Execution

```
API: POST /api/v1/transformations/source-table/apply
```

Triggers Celery task that applies **63 rules** across **11 groups** and **18 target columns**:

| Column Group | Rules | Sample Rule | Pass Rate |
|-------------|-------|-------------|-----------|
| `address1_clean` | 5 | DC_ADDR_002: Extract Suite/Unit to Address2 | 0% |
| `bank_separation` | 1 | Separate bank details from supplier | 0% |
| `consolidated_key` | 1 | Generate consolidated key | 100% |
| `country_clean` | 2 | Validate ISO country code | 0% |
| `dedup_status` | 3 | Duplicate detection rules | 100% |
| `email_clean` | 3 | Validate email format | 0% |
| `entity_name_clean` | 5 | Standardize supplier name | 0% |
| `formatting_status` | 2 | General format validation | 0% |
| `fusion_number` | 1 | Validate Fusion number format | 100% |
| `geocoding_status` | 1 | Address geocoding check | 100% |
| `legacy_supplier_number` | 1 | Legacy number preservation | 100% |
| `missing_field` | 6 | Missing required field detection | 0% |
| `opco_supplier_code` | 1 | OpCo-specific supplier code | 100% |
| `phone_clean` | 3 | Phone number standardization | 0% |
| `state_clean` | 3 | State/province validation | 0% |
| `tax_registration_number` | 1 | Tax ID format validation | 0% |
| `text_normalization` | 2 | Text standardization (case, trim) | 0% |
| `validation_status` | 18 | Cross-field validation | 5.6% |

**Health Summary:** 6 healthy, 0 warning, 12 critical

#### Step 10: Verify Rule Results (API)

```
API: GET /api/v1/transformations/source-tables/{sourceTableId}/runs
API: GET /api/v1/transformations/runs/{runId}/column-health
API: GET /api/v1/transformations/runs/{runId}/rule-details?column={column}
```

#### Step 11: Auto-Create Issues from Rule Failures

```
API: POST /api/v1/governance/auto-create-issues
```

Creates **12 governance issues** (one per failing column) for review in the Governance UI.

---

### Phase 4: Load Table & Mapping (Steps 12-14)

#### Step 12: Schema Extraction + Load Table Generation + Mapping

##### 12a. Schema Extraction from Oracle `/describe`

```
API: POST /api/v1/oracle-fusion/schemas/extract
```

| Field | Value |
|-------|-------|
| `endpoint_url` | `https://.../fscmRestApi/resources/11.13.18.05/suppliers` |
| `protocol` | REST |
| `endpoint_code` | FIN_SUPPLIER_REST_CREATE |
| `project_id` | (project UUID) |

**Result:** 80 fields extracted from Oracle Suppliers REST API `/describe` endpoint.

##### 12b. Generate Load Table

```
API: POST /api/v1/oracle-fusion/table-registry/load-tables/generate
```

| Field | Value |
|-------|-------|
| `endpoint_id` | FIN_SUPPLIER_REST_CREATE UUID |
| `project_id` | (project UUID) |

**Result:** Load table `load_fin_supplier_rest_create_v{N}` created in Client Data DB with 80 columns + 4 standard tracking columns.

**Load Table Naming Convention:**
```
load_{endpoint_code_lowercase}_v{version}
```

##### 12c. Create Source-to-Load Mapping

```
API: POST /api/v1/oracle-fusion/table-registry/mappings
```

| Field | Value |
|-------|-------|
| `mapping_name` | Supplier Source → Load (E2E) |
| `source_table_id` | (source table UUID) |
| `load_table_id` | (load table UUID) |
| `project_id` | (project UUID) |

##### 12d. AI Auto-Map Fields

```
API: POST /api/v1/oracle-fusion/table-registry/mappings/{mappingId}/auto-map
```

**Auto-Map Results (2 of 80 fields mapped):**

| Source Column | Load Column | Confidence | Match Type |
|---------------|-------------|------------|------------|
| `supplier_name` | `supplier` | 95% | Thesaurus match (same alias group) |
| `supplier_number` | `supplierid` | 93% | Thesaurus match to API field (SupplierNumber ↔ SupplierId) |

##### 12e. Lock Mapping

```
API: POST /api/v1/oracle-fusion/table-registry/mappings/{mappingId}/lock
```

Prevents further field changes until explicitly unlocked.

#### Step 13: Mapping Execution (Celery Async)

```
API: POST /api/v1/mapping-executions
```

**Request:**

| Field | Value |
|-------|-------|
| `mapping_id` | (mapping UUID) |
| `execution_mode` | `full` |
| `batch_size` | 1000 |
| `max_errors_before_abort` | 100 |

**Execution Flow:**
1. Read rows from source table (`src_*`)
2. Apply field mappings (source column → load column)
3. Apply transforms, reference lookups, validations
4. Write transformed rows to load table (`load_*`)
5. Track per-record status in `mapping_execution_records`

**Progress Polling:**
```
API: GET /api/v1/mapping-executions/{executionId}/progress
```

| Field | Value |
|-------|-------|
| `status` | completed |
| `records_processed` | 1 |
| `records_transformed` | 1 |
| `records_failed` | 0 |
| `progress_percent` | 100.0 |
| `duration_seconds` | 0.1 |

#### Step 14: Payload Preview & Load Orchestration

```
API: POST /api/v1/load-executions/preview-payload
```

Preview the Oracle REST payload that will be generated from load table data. Navigate to Load Orchestration UI to see endpoint sequence and status.

---

### Phase 5: Oracle Fusion Load (Steps 15-16)

#### Step 15: POST Supplier to Oracle TEST

Oracle Fusion Suppliers REST API requires a **3-step creation** process:

##### Step 15a: Create Supplier Header

```
POST /fscmRestApi/resources/11.13.18.05/suppliers
Authorization: Basic {base64(username:password)}
Content-Type: application/json
```

**Payload:**

| Field | Value | Required | Description |
|-------|-------|----------|-------------|
| `Supplier` | `MECHNICL TEST - 10` | Yes | Supplier name |
| `SupplierNumber` | `90010` | Yes | Unique supplier number |
| `BusinessRelationship` | `Spend Authorized` | Yes | Relationship type |
| `TaxOrganizationType` | `Corporation` | Yes | Tax entity classification |

**Response: HTTP 201 Created**

```json
{
  "SupplierId": 300000012903250,
  "Supplier": "MECHNICL TEST - 10",
  "SupplierNumber": "90010",
  "BusinessRelationship": "Spend Authorized",
  "TaxOrganizationType": "Corporation",
  "Status": "Active"
}
```

##### Step 15b: Add Supplier Address (Child Resource)

```
POST /fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/addresses
```

**Payload:**

| Field | Value | Required | Description |
|-------|-------|----------|-------------|
| `AddressName` | `MECHNICL TEST - 10` | Yes | Address label/identifier |
| `Country` | `United States` | Yes | **Full country name** (NOT ISO code) |
| `AddressLine1` | `1001 E ROSE GARDEN LN STE 010` | Yes | Street address |
| `AddressLine2` | (empty) | No | Secondary address line |
| `City` | `PHOENIX` | Yes | City |
| `State` | `AZ` | Yes | State code |
| `PostalCode` | `85050-4620` | Yes | ZIP/postal code |
| `AddressPurposeOrderingFlag` | `true` | No | Use for ordering (purchasing) |
| `AddressPurposeRemitToFlag` | `true` | No | Use for remittance (payment) |

**Response: HTTP 201 Created**

> **CRITICAL:** The `Country` field requires the **full English name** (`United States`) not the ISO code (`US`). Oracle validates against its LOV (List of Values) and rejects codes.

##### Step 15c: Add Supplier Site with BILL_TO + SHIP_TO (Child Resource)

```
POST /fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/sites
```

**Payload:**

| Field | Value | Required | Description |
|-------|-------|----------|-------------|
| `SupplierSite` | `MECHNICL TEST - 10` | Yes | Site name |
| `ProcurementBU` | `EP` | Yes | Procurement Business Unit |
| `AddressName` | `MECHNICL TEST - 10` | Conditional | Links to address (by name) |
| `PurchasingSiteFlag` | `true` | No | **BILL_TO** — site accepts purchase orders |
| `PaySiteFlag` | `true` | No | **SHIP_TO** — site accepts payments |

**Flag Semantics:**

| Oracle Flag | Purpose | FBDI Equivalent |
|-------------|---------|-----------------|
| `PurchasingSiteFlag: true` | This site is used for purchasing/ordering | BILL_TO |
| `PaySiteFlag: true` | This site is used for payment/invoicing | SHIP_TO |

> **Known Issue:** The sites child VO may reject `AddressName` with error: `"Definition PartySiteId, Address Name of type Attribute is not found"`. This is an Oracle Fusion version-specific limitation — the site-address link may need to be established via `PartySiteId` instead of `AddressName` depending on your Fusion version.

#### Step 16: GET Verification from Oracle

```
GET /fscmRestApi/resources/11.13.18.05/suppliers
    ?q=SupplierNumber={supplierNumber}
    &expand=sites,addresses
    &onlyData=true
Authorization: Basic {base64(username:password)}
Accept: application/json
```

**Response Structure:**

```json
{
  "items": [
    {
      "Supplier": "MECHNICL TEST - 10",
      "SupplierNumber": "90010",
      "SupplierId": 300000012903250,
      "addresses": {
        "items": [
          {
            "AddressName": "MECHNICL TEST - 10",
            "AddressLine1": "1001 E ROSE GARDEN LN STE 010",
            "City": "PHOENIX",
            "State": "AZ",
            "PostalCode": "85050-4620",
            "Country": "United States"
          }
        ]
      },
      "sites": {
        "items": [
          {
            "SupplierSite": "MECHNICL TEST - 10",
            "ProcurementBU": "EP",
            "PurchasingSiteFlag": true,
            "PaySiteFlag": true
          }
        ]
      }
    }
  ]
}
```

**Verification Assertions:**
- Supplier name contains expected value
- Address `AddressLine1`, `City`, `Country` match source data
- Site `PurchasingSiteFlag` = true (BILL_TO)
- Site `PaySiteFlag` = true (SHIP_TO)

---

## 4. Oracle REST API Field Catalog

### Supplier Header — 80 Fields from `/describe`

| # | Oracle Field | Description |
|---|-------------|-------------|
| 1 | `Alias` | Supplier alias/alternate code |
| 2 | `AlternateName` | Alternate supplier name |
| 3 | `BusinessClassificationNotApplicableFlag` | Skip business classification |
| 4 | `BusinessRelationship` | Relationship type display value |
| 5 | `BusinessRelationshipCode` | Relationship type code |
| 6 | `ChiefExecutiveName` | CEO/principal name |
| 7 | `ChiefExecutiveTitle` | CEO/principal title |
| 8 | `CorporateWebsite` | Company website URL |
| 9 | `CreatedBy` | Record creator (system) |
| 10 | `CreationDate` | Record creation date (system) |
| 11 | `CreationSource` | Where record originated |
| 12 | `CreationSourceCode` | Source code |
| 13 | `CurrentFiscalYearPotentialRevenue` | Estimated revenue |
| 14 | `CustomerNumber` | If supplier is also a customer |
| 15 | `DUNSNumber` | Dun & Bradstreet number |
| 16 | `DataFoxCompanyName` | DataFox enrichment: company name |
| 17 | `DataFoxCompanyPrimaryURL` | DataFox: primary URL |
| 18 | `DataFoxCountry` | DataFox: country |
| 19 | `DataFoxEIN` | DataFox: employer ID |
| 20 | `DataFoxId` | DataFox: unique identifier |
| 21 | `DataFoxLastSyncDate` | DataFox: last sync |
| 22 | `DataFoxLegalName` | DataFox: legal entity name |
| 23 | `DataFoxNAICSCode` | DataFox: NAICS industry code |
| 24 | `DataFoxScore` | DataFox: risk/quality score |
| 25 | `DataFoxScoringCriteria` | DataFox: scoring methodology |
| 26 | `FederalIncomeTaxType` | US federal tax type display |
| 27 | `FederalIncomeTaxTypeCode` | US federal tax type code |
| 28 | `FederalReportableFlag` | US 1099 reportable |
| 29 | `FiscalYearEndMonth` | Fiscal year end month display |
| 30 | `FiscalYearEndMonthCode` | Fiscal year end month code |
| 31 | `InactiveDate` | Date supplier became inactive |
| 32 | `IndustryCategory` | Primary industry |
| 33 | `IndustrySubcategory` | Sub-industry |
| 34 | `LastUpdateDate` | Last modified date (system) |
| 35 | `LastUpdatedBy` | Last modifier (system) |
| 36 | `MissionStatement` | Company mission statement |
| 37 | `NameControl` | IRS name control |
| 38 | `NationalInsuranceNumber` | UK NI number |
| 39 | `NationalInsuranceNumberExistsFlag` | Has NI number |
| 40 | `OBNEnabledFlag` | Oracle Business Network enabled |
| 41 | `OFACSources` | OFAC screening sources |
| 42 | `OnOFACListFlag` | On OFAC sanctions list |
| 43 | `OneTimeSupplierFlag` | One-time/ad-hoc supplier |
| 44 | `ParentSupplier` | Parent supplier name |
| 45 | `ParentSupplierId` | Parent supplier ID |
| 46 | `ParentSupplierNumber` | Parent supplier number |
| 47 | `PreferredFunctionalCurrency` | Preferred currency display |
| 48 | `PreferredFunctionalCurrencyCode` | Currency code (e.g., USD) |
| 49 | `PrincipalName` | Primary contact name |
| 50 | `PrincipalTitle` | Primary contact title |
| 51 | `RegistryId` | Trading community registry ID |
| 52 | `RelationshipDisplay` | Relationship display text |
| 53 | `RequestNumber` | Registration request number |
| 54 | `SpendAuthReviewStatus` | Spend authorization status |
| 55 | `SpendAuthReviewStatusDisplay` | Spend auth display text |
| 56 | `StandardIndustryClass` | SIC code |
| 57 | `StateReportableFlag` | State tax reportable |
| 58 | `Status` | Supplier status (Active/Inactive) |
| 59 | **`Supplier`** | **Supplier name (primary)** |
| 60 | **`SupplierId`** | **System-generated unique ID** |
| 61 | **`SupplierNumber`** | **User-assigned supplier number** |
| 62 | `SupplierPartyId` | TCA party ID |
| 63 | `SupplierType` | Supplier type display |
| 64 | `SupplierTypeCode` | Supplier type code |
| 65 | **`TaxOrganizationType`** | **Tax org type (required)** |
| 66 | `TaxOrganizationTypeCode` | Tax org type code |
| 67 | `TaxRegistrationCountry` | Tax registration country |
| 68 | `TaxRegistrationCountryCode` | Tax registration country code |
| 69 | `TaxRegistrationNumber` | Tax ID (EIN, VAT, etc.) |
| 70 | `TaxReportingName` | Name for tax reporting |
| 71 | `TaxpayerCountry` | Taxpayer country |
| 72 | `TaxpayerCountryCode` | Taxpayer country code |
| 73 | `TaxpayerId` | Taxpayer identification number |
| 74 | `TaxpayerIdExistsFlag` | Has taxpayer ID |
| 75 | `UseWithholdingTaxFlag` | Subject to withholding |
| 76 | `VerificationDate` | Supplier verification date |
| 77 | `WithholdingTaxGroup` | Withholding tax group |
| 78 | `WithholdingTaxGroupId` | Withholding tax group ID |
| 79 | `YearEstablished` | Year company was established |
| 80 | `YearIncorporated` | Year company was incorporated |

**Bold fields** are required/key for supplier creation.

### Supplier Address Child — Key Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `AddressName` | String | Yes | Unique address label |
| `Country` | String | Yes | **Full country name** (not ISO) |
| `AddressLine1` | String | Yes | Street address |
| `AddressLine2` | String | No | Suite, unit, floor |
| `AddressLine3` | String | No | Additional address line |
| `AddressLine4` | String | No | Additional address line |
| `City` | String | Yes | City name |
| `State` | String | Yes | State/province code |
| `PostalCode` | String | Yes | ZIP/postal code |
| `County` | String | No | County name |
| `AddressPurposeOrderingFlag` | Boolean | No | Ordering address |
| `AddressPurposeRemitToFlag` | Boolean | No | Remit-to address |
| `AddressPurposeRFQOrBiddingFlag` | Boolean | No | RFQ/bidding address |

### Supplier Site Child — Key Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `SupplierSite` | String | Yes | Site name/identifier |
| `ProcurementBU` | String | Yes | Business unit code |
| `AddressName` | String | Conditional | Links to address |
| `PurchasingSiteFlag` | Boolean | No | BILL_TO site |
| `PaySiteFlag` | Boolean | No | SHIP_TO / payment site |
| `RFQOnlySiteFlag` | Boolean | No | RFQ-only site |
| `InactiveDate` | Date | No | Site inactivation date |

---

## 5. Field Mapping: Source to Load Table

### Auto-Mapped Fields (AI Thesaurus Engine)

| Source Column | Load Column | Oracle API Field | Confidence | Match Type |
|---------------|-------------|-----------------|------------|------------|
| `supplier_name` | `supplier` | `Supplier` | 95% | Thesaurus: same alias group |
| `supplier_number` | `supplierid` | `SupplierId` | 93% | Thesaurus: SupplierNumber ↔ SupplierId |

### Manual Mapping Required (Unmapped)

These source columns require manual mapping in the DataForgeAI Mapping UI:

| Source Column | Recommended Load Column | Oracle API Field | Notes |
|---------------|------------------------|-----------------|-------|
| `bu` | `procurementbu` (site) | `ProcurementBU` | Site-level, not header |
| `address1` | `addressline1` (address) | `AddressLine1` | Address child resource |
| `address2` | `addressline2` (address) | `AddressLine2` | Address child resource |
| `city` | `city` (address) | `City` | Address child resource |
| `state` | `state` (address) | `State` | Address child resource |
| `postal_code` | `postalcode` (address) | `PostalCode` | Address child resource |
| `country` | `country` (address) | `Country` | Needs ISO → full name transform |

### Load Table Structure

**Table Name:** `load_fin_supplier_rest_create_v{N}`
**Database:** Client Data DB
**Columns:** 80 Oracle fields + 4 standard tracking columns

**Standard Tracking Columns:**

| Column | Type | Description |
|--------|------|-------------|
| `_loaded_at` | TIMESTAMP | When row was written to load table |
| `_load_id` | UUID | Load execution reference |
| `_source_row_id` | UUID | Source table `_src_id` reference |
| `_transformation_id` | UUID | Transformation iteration reference |

---

## 6. Oracle POST Payload Structure

### Complete 3-Step POST Sequence

```
Step 1: POST /suppliers
        → Returns SupplierId

Step 2: POST /suppliers/{SupplierId}/child/addresses
        → Returns AddressId

Step 3: POST /suppliers/{SupplierId}/child/sites
        → Returns SupplierSiteId
```

### Minimum Viable Payload (4 required header fields + address + site)

```json
// Step 1: Supplier Header
{
  "Supplier": "MECHNICL TEST - 10",
  "SupplierNumber": "90010",
  "BusinessRelationship": "Spend Authorized",
  "TaxOrganizationType": "Corporation"
}

// Step 2: Address (after SupplierId returned)
{
  "AddressName": "MECHNICL TEST - 10",
  "Country": "United States",
  "AddressLine1": "1001 E ROSE GARDEN LN STE 010",
  "City": "PHOENIX",
  "State": "AZ",
  "PostalCode": "85050-4620",
  "AddressPurposeOrderingFlag": true,
  "AddressPurposeRemitToFlag": true
}

// Step 3: Site (after address created)
{
  "SupplierSite": "MECHNICL TEST - 10",
  "ProcurementBU": "EP",
  "AddressName": "MECHNICL TEST - 10",
  "PurchasingSiteFlag": true,
  "PaySiteFlag": true
}
```

### Authentication

```
Authorization: Basic {base64encode(username:password)}
Content-Type: application/json
Accept: application/json
```

---

## 7. Oracle GET Verification

### Query Pattern

```
GET /fscmRestApi/resources/11.13.18.05/suppliers
    ?q=SupplierNumber={number}
    &expand=sites,addresses
    &onlyData=true
```

### Verification Checklist

| # | Assertion | Expected |
|---|-----------|----------|
| 1 | Supplier exists | `items.length > 0` |
| 2 | Supplier name matches | Contains "MECHNICL TEST" |
| 3 | Supplier number matches | Exact match with source |
| 4 | Address exists | `addresses.items.length > 0` |
| 5 | AddressLine1 matches | Exact match with source |
| 6 | City matches | Exact match with source |
| 7 | Country matches | Full name ("United States") |
| 8 | Site exists | `sites.items.length > 0` |
| 9 | PurchasingSiteFlag (BILL_TO) | `true` |
| 10 | PaySiteFlag (SHIP_TO) | `true` |

---

## 8. Data Quality Rules (Pre-Load)

### Supplier Entity — 63 Rules, 11 Groups, 18 Columns

| Group | Column Target | Rule Count | Purpose |
|-------|--------------|------------|---------|
| 1 | `address1_clean` | 5 | Address parsing, standardization, suite extraction |
| 2 | `bank_separation` | 1 | Separate bank details from supplier record |
| 3 | `consolidated_key` | 1 | Generate dedup/matching key |
| 4 | `country_clean` | 2 | Country code validation and standardization |
| 5 | `dedup_status` | 3 | Duplicate record detection |
| 6 | `email_clean` | 3 | Email format validation |
| 7 | `entity_name_clean` | 5 | Supplier name normalization |
| 8 | `formatting_status` | 2 | General data format validation |
| 9 | `fusion_number` | 1 | Oracle Fusion number format check |
| 10 | `missing_field` | 6 | Required field completeness |
| 11 | `validation_status` | 18 | Cross-field business rule validation |

Plus individual rules for: `geocoding_status` (1), `legacy_supplier_number` (1), `opco_supplier_code` (1), `phone_clean` (3), `state_clean` (3), `tax_registration_number` (1), `text_normalization` (2).

### Rule Execution Architecture

```
RuleExecutionRun (parent)
  └── RuleExecution (per-rule, 63 records)
       └── RuleExecutionDetail (per-row, 63 records for 1-row file)
```

- Group-level checkpointing: each completed group is committed immediately
- Retry resumes from first incomplete group
- Execution time: ~500ms for 1 row, 63 rules

---

## 9. Run Counter & Idempotency

### Counter Mechanism

Each E2E test run increments a local counter file to generate unique supplier data:

**Counter File:** `frontend/e2e/.e2e-run-counter`

| Run # | Supplier Name | Supplier Number | Address STE |
|-------|--------------|-----------------|-------------|
| 1 | MECHNICL TEST - 01 | 90001 | STE 001 |
| 2 | MECHNICL TEST - 02 | 90002 | STE 002 |
| 3 | MECHNICL TEST - 03 | 90003 | STE 003 |
| ... | ... | ... | ... |
| 99 | MECHNICL TEST - 99 | 90099 | STE 099 |

**Purpose:** Oracle Fusion rejects duplicate `SupplierNumber` values. The counter ensures each test run creates a unique supplier in the TEST environment.

### Cleanup Behavior

The E2E test cleanup:
- Removes DataForgeAI-scoped data (source tables, files, configs, waves, OpCos)
- **DOES NOT** delete global seed endpoints (73 Oracle discovery endpoints with `project_id = null`)
- **DOES NOT** delete suppliers from Oracle TEST (they persist for defect investigation)

---

## 10. Troubleshooting

### Common Oracle POST Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `POZ-2130054: Supplier Number already exists` | Duplicate supplier number | Increment counter or use unique number |
| `POZ-2130496: BusinessRelationship required` | Missing required header field | Add `BusinessRelationship: "Spend Authorized"` |
| `POZ-2130496: TaxOrganizationType required` | Missing required header field | Add `TaxOrganizationType: "Corporation"` |
| `LOV_Country: no matching row` | Country ISO code instead of name | Use `"United States"` not `"US"` |
| `PartySiteId, Address Name not found` | AddressName not supported on sites VO | Link via PartySiteId or use separate site creation |
| `SupplierSite attribute required` | Missing site name | Add `SupplierSite` field to site payload |

### Common DataForgeAI Pipeline Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `required_fields validation: dict_type` | DB stores `[]` but Pydantic expects Dict | Schema type set to `Optional[Any]` |
| `UUID not JSON serializable` | Source data JSONB has UUID values | `_jsonify()` helper converts UUID→str |
| `datetime not JSON serializable` | Source data JSONB has datetime values | `_jsonify()` helper converts datetime→isoformat |
| `offset-naive and offset-aware datetimes` | Mixing timezone-aware and naive | Use `datetime.utcnow()` consistently |
| `execution_id field required` | Model uses `id` but schema expects `execution_id` | Manual response construction |
| `load_table_definitions not found` | Querying wrong database | Use `clientdata_db` not `platform_db` |

---

## Appendix: API Endpoint Reference

### DataForgeAI Backend APIs Used

| Step | Method | Endpoint | Purpose |
|------|--------|----------|---------|
| 1 | POST | `/api/v1/projects` | Create project |
| 1 | PUT | `/api/v1/projects/{id}` | Set status to Active |
| 2 | POST | `/api/v1/waves` | Create wave |
| 3 | POST | `/api/v1/operating-companies` | Create business unit |
| 4 | POST | `/api/v1/waves/{id}/operating-companies` | Assign BU to wave |
| 5 | POST | `/api/v1/waves/{id}/entity-types` | Assign entity type |
| 6 | POST | `/api/v1/oracle-fusion/configs` | Add Oracle credential |
| 6 | POST | `/api/v1/oracle-fusion/configs/{id}/test-connection` | Test connection |
| 7 | POST | `/api/v1/files/upload` | Upload source file |
| 8 | POST | `/api/v1/qualification/{id}/qualify` | Qualify file |
| 8 | POST | `/api/v1/qualification/{id}/promote` | Promote to source table |
| 9 | POST | `/api/v1/transformations/source-table/apply` | Execute rules |
| 10 | GET | `/api/v1/transformations/runs/{id}/column-health` | Get rule results |
| 11 | POST | `/api/v1/governance/auto-create-issues` | Auto-create issues |
| 12 | POST | `/api/v1/oracle-fusion/schemas/extract` | Extract Oracle schema |
| 12 | POST | `/api/v1/oracle-fusion/table-registry/load-tables/generate` | Generate load table |
| 12 | POST | `/api/v1/oracle-fusion/table-registry/mappings` | Create mapping |
| 12 | POST | `/api/v1/oracle-fusion/table-registry/mappings/{id}/auto-map` | AI auto-map |
| 12 | POST | `/api/v1/oracle-fusion/table-registry/mappings/{id}/lock` | Lock mapping |
| 13 | POST | `/api/v1/mapping-executions` | Start mapping execution |
| 13 | GET | `/api/v1/mapping-executions/{id}/progress` | Poll progress |
| 14 | POST | `/api/v1/load-executions/preview-payload` | Preview Oracle payload |

### Oracle Fusion REST APIs Used

| Step | Method | Endpoint | Purpose |
|------|--------|----------|---------|
| 12 | GET | `/suppliers/describe` | Schema extraction |
| 15a | POST | `/suppliers` | Create supplier header |
| 15b | POST | `/suppliers/{id}/child/addresses` | Add address |
| 15c | POST | `/suppliers/{id}/child/sites` | Add site |
| 16 | GET | `/suppliers?q=SupplierNumber=...&expand=sites,addresses` | Verify supplier |

---

*Document generated from DataForgeAI E2E golden path test — Run #10, 22/22 tests passed (3.1 minutes)*
*Oracle TEST Instance: air-ibyqjb-test.fa.ocs.oraclecloud.com, API Version: 11.13.18.05*
