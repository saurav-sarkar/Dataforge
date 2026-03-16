# 📊 **Data Lineage & Quality - Visual Architecture**

## 1. Complete Data Flow with Lineage Tracking

```
┌─────────────────────────────────────────────────────────────────────┐
│                         SOURCE FILE UPLOAD                          │
│                                                                     │
│  CSV/Excel File                                                     │
│      ↓                                                              │
│  Tag with Complete Metadata:                                        │
│  ├── Project                                                        │
│  ├── Wave                                                           │
│  ├── Batch                                                          │
│  ├── Operating Company                                              │
│  ├── ERP System + Version (e.g., Oracle Fusion 24D)                │
│  ├── ERP Module + Load Method (e.g., GL + FBDI)                    │
│  ├── Entity Type + Sub-Entity (e.g., Customer + Addresses)         │
│  └── Dataset Version (e.g., v1.0)                                  │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    STAGE 1: SOURCE QUALITY CHECK                    │
│                                                                     │
│  📊 Data Quality Profile #1: SOURCE                                │
│  ├── Total Records: 1,500                                          │
│  ├── Quality Score: 87/100 (B+)                                    │
│  ├── Issues Found: 247                                             │
│  │   ├── CRITICAL: 12 (missing required fields)                    │
│  │   ├── HIGH: 35 (invalid formats)                                │
│  │   ├── MEDIUM: 100 (inconsistent data)                           │
│  │   └── LOW: 100 (optional fields missing)                        │
│  └── Report Generated: source_quality_report.pdf                   │
│                                                                     │
│  🔍 Row Lineage Started: Track each row                            │
│  🔍 Field Lineage Started: Track each field                        │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    STAGE 2: SCHEMA VALIDATION                       │
│                                                                     │
│  ✅ Compare Source Schema vs Target Entity Schema                  │
│  ├── Required Fields: 15/15 present ✅                             │
│  ├── Field Mappings Auto-Suggested:                                │
│  │   └── "cust_name" → "customer_name" (95% confidence)           │
│  ├── Extra Fields: 3 (will be ignored)                             │
│  └── Status: QUALIFIED                                             │
│                                                                     │
│  🔍 Field Lineage: Record field mappings                           │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    STAGE 3: DATA CLEANSING                          │
│                                                                     │
│  🧹 Apply Cleansing Rules:                                         │
│  ├── Trim whitespace: 247 fields cleaned                           │
│  ├── Standardize case: 180 fields updated                          │
│  ├── Remove special characters: 45 fields cleaned                  │
│  └── Fix date formats: 30 fields corrected                         │
│                                                                     │
│  📊 Data Quality Profile #2: POST_CLEANSING                        │
│  ├── Quality Score: 92/100 (+5 points improvement) ⬆️              │
│  ├── Issues Resolved: 150                                          │
│  └── Issues Remaining: 97                                          │
│                                                                     │
│  🔍 Row Lineage: Record cleansing changes for each row             │
│  🔍 Field Lineage: Track cleansing transformations                 │
│     Example:                                                        │
│     Row 1, Field "cust_name":                                      │
│       Before: " ABC corp "                                         │
│       Cleansing: TRIM + PROPER_CASE                                │
│       After: "ABC Corp"                                            │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    STAGE 4: DATA TRANSFORMATION                     │
│                                                                     │
│  🔄 Apply Transformations:                                         │
│  ├── Direct Mapping: 15 fields                                     │
│  ├── Transformed Fields: 8 fields                                  │
│  │   └── "customer_name" = UPPER(cust_name)                       │
│  ├── Derived Fields: 2 fields                                      │
│  │   └── "full_name" = CONCAT(first_name, ' ', last_name)        │
│  └── Lookup Fields: 3 fields                                       │
│      └── "country_code" = LOOKUP(country_name)                    │
│                                                                     │
│  📊 Data Quality Profile #3: POST_TRANSFORMATION                   │
│  ├── Quality Score: 94/100 (+2 points improvement) ⬆️              │
│  ├── Transformation Success Rate: 98.7%                            │
│  └── Failed Transformations: 20 rows                               │
│                                                                     │
│  🔍 Row Lineage: Track transformation for each row                 │
│  🔍 Field Lineage: Record all transformations                      │
│     Example:                                                        │
│     Source Field: "cust_name" = "ABC Corp"                        │
│       Transformation 1: UPPER → "ABC CORP"                         │
│       Transformation 2: VALIDATE_LENGTH(1,360) → PASS              │
│     Target Field: "PARTY_NAME" = "ABC CORP" ✅                     │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    STAGE 5: DATA ENRICHMENT                         │
│                                                                     │
│  ✨ Enrich Data:                                                   │
│  ├── Address Standardization: 500 addresses normalized             │
│  ├── Tax ID Validation: 300 tax IDs verified                       │
│  ├── Country/State Inference: 450 records enriched                 │
│  └── Duplicate Detection: 75 duplicates flagged                    │
│                                                                     │
│  📊 Data Quality Profile #4: POST_ENRICHMENT                       │
│  ├── Quality Score: 94/100 (maintained)                            │
│  └── Enrichment Applied: 1,250 records                             │
│                                                                     │
│  🔍 Row Lineage: Track enrichment for each row                     │
│  🔍 Field Lineage: Record enriched fields                          │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    STAGE 6: PRE-LOAD VALIDATION                     │
│                                                                     │
│  ✅ Final Validation Before Oracle Load:                          │
│  ├── Business Rules: All passed                                    │
│  ├── Oracle Validation Rules: All passed                           │
│  ├── Cross-field Validation: All passed                            │
│  └── Ready for Load: 1,480/1,500 records (98.7%)                  │
│                                                                     │
│  📊 Data Quality Profile #5: PRE_LOAD                              │
│  ├── Quality Score: 94/100                                         │
│  └── Load-Ready Records: 1,480                                     │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    STAGE 7: ORACLE FUSION LOAD                      │
│                                                                     │
│  📤 Load to Oracle Fusion Cloud:                                   │
│  ├── Module: General Ledger (GL)                                   │
│  ├── Load Method: FBDI                                             │
│  ├── Template: GL_CHART_OF_ACCOUNTS_FBDI.xlsm                     │
│  ├── Records Submitted: 1,480                                      │
│  │                                                                 │
│  └── Load Results:                                                 │
│      ├── SUCCESS: 1,450 (98.0%)                                    │
│      ├── WARNING: 30 (2.0%)                                        │
│      └── ERROR: 0 (0%)                                             │
│                                                                     │
│  🔍 Row Lineage: Update with Oracle load status                    │
│     Row 1: SOURCE → ORACLE_PARTIES.300000123456789 ✅              │
│     Row 2: SOURCE → ORACLE_PARTIES.300000123456790 ✅              │
│     Row 3: SOURCE → ERROR: "Duplicate party number" ❌             │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    STAGE 8: POST-LOAD QUALITY CHECK                 │
│                                                                     │
│  📊 Data Quality Profile #6: POST_LOAD                             │
│  ├── Quality Score: 96/100 (+2 points improvement) ⬆️              │
│  ├── Records in Oracle: 1,450                                      │
│  ├── Oracle Validations:                                           │
│  │   ├── Passed All: 1,420 (97.9%)                                │
│  │   ├── Passed with Warnings: 30 (2.1%)                           │
│  │   └── Failed: 0 (0%)                                            │
│  └── Final Status: ✅ SUCCESS                                      │
│                                                                     │
│  🎯 FINAL LINEAGE COMPLETE:                                        │
│     Every field traced: Source → Transformations → Oracle          │
│     Every row traced: Source → Processing → Oracle Record ID       │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    FINAL REPORTS GENERATED                          │
│                                                                     │
│  📊 End-to-End Quality Report:                                     │
│  ├── Source Quality: 87/100                                        │
│  ├── Final Quality: 96/100                                         │
│  ├── Total Improvement: +9 points                                  │
│  └── Success Rate: 96.7%                                           │
│                                                                     │
│  📈 Quality Progression Chart:                                     │
│      87 → 89 → 92 → 94 → 94 → 96                                  │
│      SOURCE → VALIDATION → CLEANSING → TRANSFORM → LOAD → ORACLE   │
│                                                                     │
│  🔍 Complete Lineage Report Available:                             │
│  ├── Field-level lineage for all 25 fields                         │
│  ├── Row-level lineage for all 1,500 rows                          │
│  └── Transformation details for every change                       │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 2. Field Lineage Example

```
Field: customer_name
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SOURCE FILE (customers.csv)
Column: "cust_name"
Row 1 Value: " ABC corp "
Data Type: STRING
Sample Values: [" ABC corp ", "xyz Inc. ", " DEF company"]

↓ TRANSFORMATION STEP 1: CLEANSING
Function: TRIM
Input: " ABC corp "
Output: "ABC corp"
Success: ✅

↓ TRANSFORMATION STEP 2: STANDARDIZATION
Function: PROPER_CASE
Input: "ABC corp"
Output: "ABC Corp"
Success: ✅

↓ TRANSFORMATION STEP 3: VALIDATION
Rule: LENGTH(1, 360)
Input: "ABC Corp"
Result: PASS ✅

↓ TRANSFORMATION STEP 4: ORACLE MAPPING
Function: UPPER (Oracle requirement)
Input: "ABC Corp"
Output: "ABC CORP"
Success: ✅

↓ TARGET (Oracle Fusion)
Entity: HZ_PARTIES
Column: PARTY_NAME
Row 1 Value: "ABC CORP"
Oracle Record ID: 300000123456789
Status: LOADED ✅

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
QUALITY METRICS:
├── Source Completeness: 98.5% (15 nulls out of 1,000)
├── Transformation Success: 99.2% (8 failures out of 1,000)
├── Oracle Load Success: 98.7% (13 failures out of 1,000)
└── Overall Success: 96.5%
```

---

## 3. Row Lineage Example

```
Row #100
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SOURCE DATA (customers.csv, Row 100)
{
  "cust_name": " ABC corp ",
  "cust_num": "C-12345",
  "email": "info@abc.com",
  "phone": "(555) 123-4567",
  "address": "123 Main St",
  "city": "New York",
  "state": "ny",
  "zip": "10001"
}

↓ PROCESSING JOURNEY

┌─ STAGE 1: VALIDATION ─────────────────────────┐
│ Checks Run: 8                                  │
│ Checks Passed: 7                               │
│ Checks Failed: 1                               │
│   └── WARNING: Optional field 'tax_id' missing │
│ Status: PASSED WITH WARNINGS ⚠️                │
└────────────────────────────────────────────────┘

┌─ STAGE 2: CLEANSING ──────────────────────────┐
│ Fields Cleaned: 5                              │
│ Changes Made:                                  │
│   • cust_name: " ABC corp " → "ABC Corp"      │
│   • phone: "(555) 123-4567" → "5551234567"    │
│   • state: "ny" → "NY"                        │
│   • zip: "10001" → "10001"                    │
│ Status: SUCCESS ✅                             │
└────────────────────────────────────────────────┘

┌─ STAGE 3: TRANSFORMATION ─────────────────────┐
│ Fields Transformed: 8                          │
│ Transformations Applied:                       │
│   • customer_name = UPPER("ABC Corp")          │
│     Result: "ABC CORP"                        │
│   • party_number = CONCAT("CUST-", cust_num)  │
│     Result: "CUST-C-12345"                    │
│   • country = LOOKUP(state)                   │
│     Result: "USA"                             │
│ New Fields Derived: 2                          │
│   • full_address = address + city + state     │
│   • display_name = "ABC CORP (C-12345)"       │
│ Status: SUCCESS ✅                             │
└────────────────────────────────────────────────┘

┌─ STAGE 4: ENRICHMENT ─────────────────────────┐
│ Enrichment Applied:                            │
│   • Address validated via USPS API             │
│   • Latitude/Longitude added: 40.7128, -74.006│
│   • County added: "New York County"            │
│ Status: SUCCESS ✅                             │
└────────────────────────────────────────────────┘

┌─ STAGE 5: ORACLE LOAD ────────────────────────┐
│ Target Entity: HZ_PARTIES                      │
│ Load Method: FBDI                              │
│ Load ID: OL-2025-12-29-001                    │
│ Oracle Validation: PASSED                      │
│ Oracle Record Created:                         │
│   └── PARTY_ID: 300000123456789               │
│ Load Status: SUCCESS ✅                        │
│ Load Timestamp: 2025-12-29 10:15:23 UTC       │
└────────────────────────────────────────────────┘

TARGET RECORDS CREATED (1 record)
┌────────────────────────────────────────────────┐
│ Entity: HZ_PARTIES                             │
│ Record ID: 300000123456789                     │
│ Fields Created: 15                             │
│ Status: ACTIVE                                 │
│ Oracle Validation: ALL PASSED ✅               │
└────────────────────────────────────────────────┘

FINAL ROW STATUS: ✅ SUCCESSFULLY LOADED
Quality Score: 98/100
Processing Time: 245ms
```

---

## 4. Complete Dataset Tagging Structure

```json
{
  "dataset_id": "uuid-12345",
  "file_name": "customers_batch_001.csv",
  
  "tags": {
    "project": {
      "id": "uuid",
      "name": "ERP Cloud Migration 2025",
      "code": "ERP-2025"
    },
    "wave": {
      "id": "uuid",
      "name": "Wave 1 - Financials & Master Data",
      "number": 1
    },
    "batch": {
      "id": "uuid",
      "name": "Batch-001-Customers",
      "sequence": 1
    },
    "operating_company": {
      "id": "uuid",
      "name": "US Operations",
      "code": "US-OPS"
    },
    "erp_target": {
      "system_id": "uuid",
      "system_name": "Oracle Fusion Cloud",
      "version": {
        "id": "uuid",
        "code": "24D",
        "name": "Oracle Fusion 24D",
        "instance_url": "https://mycompany.fa.us2.oraclecloud.com"
      }
    },
    "erp_module": {
      "id": "uuid",
      "code": "GL",
      "name": "General Ledger",
      "oracle_product": "FND"
    },
    "load_method": {
      "id": "uuid",
      "code": "FBDI",
      "name": "File-Based Data Import",
      "is_batch": true,
      "file_format": "ZIP"
    },
    "entity": {
      "id": "uuid",
      "code": "CUSTOMER",
      "name": "Customer Master",
      "oracle_object": "HZ_PARTIES"
    },
    "sub_entity": {
      "id": "uuid",
      "code": "ADDRESSES",
      "name": "Customer Addresses",
      "oracle_object": "HZ_LOCATIONS"
    },
    "version": {
      "id": "uuid",
      "number": "1.0",
      "previous_version": null,
      "notes": "Initial upload"
    }
  },
  
  "statistics": {
    "total_rows": 1500,
    "processed_rows": 1480,
    "loaded_rows": 1450,
    "failed_rows": 50
  },
  
  "quality_summary": {
    "source_quality_score": 87,
    "final_quality_score": 96,
    "improvement": 9,
    "grade": "A"
  }
}
```

---

## 5. Quick Reference - API Calls

### **Upload & Tag Dataset**
```bash
POST /api/v1/datasets

{
  "project_id": "uuid",
  "wave_id": "uuid",
  "batch_id": "uuid",
  "operating_company_id": "uuid",
  "erp_system_version_id": "uuid",
  "erp_module_id": "uuid",
  "load_method_id": "uuid",
  "entity_type_id": "uuid",
  "sub_entity_id": "uuid",
  "file_name": "customers.csv",
  "file_content": "base64..."
}
```

### **Get Field Lineage**
```bash
GET /api/v1/datasets/{id}/field-lineage/customer_name

Response:
{
  "source_field": "cust_name",
  "target_field": "PARTY_NAME",
  "transformations": [
    {"step": 1, "type": "TRIM"},
    {"step": 2, "type": "UPPER"}
  ],
  "quality_metrics": {
    "success_rate": 98.5
  }
}
```

### **Get Row Lineage**
```bash
GET /api/v1/datasets/{id}/row-lineage/100

Response:
{
  "source_row_number": 100,
  "source_data": {...},
  "processing_journey": [...],
  "target_records": [
    {
      "entity": "HZ_PARTIES",
      "record_id": "300000123456789",
      "status": "SUCCESS"
    }
  ]
}
```

### **Get Quality Report**
```bash
GET /api/v1/datasets/{id}/quality-report

Response:
{
  "source_quality": 87,
  "final_quality": 96,
  "improvement": 9,
  "quality_progression": [87, 89, 92, 94, 94, 96],
  "issues_resolved": 150,
  "success_rate": 96.7
}
```

---

## 6. Database Tables Summary

**Total New Tables: 18**

| Category | Tables | Purpose |
|----------|--------|---------|
| **Tagging** | 5 | ERP systems, versions, modules, load methods, dataset versions |
| **Field Lineage** | 3 | Field mapping, transformations, history |
| **Row Lineage** | 2 | Row tracking, transformation steps |
| **Quality** | 3 | Quality profiles, rules, issues |
| **Schema** | 5 | Entity definitions, schema fields, validation |

**Total Platform Tables: 15 + 18 = 33 tables**

---

## 7. Benefits Summary

✅ **Complete Traceability**
- Every field: Source → Transformations → Target
- Every row: Source → Processing → Oracle Record ID
- Full audit trail for compliance

✅ **Quality Assurance**
- 6-stage quality scoring
- Issue tracking and resolution
- Quality improvement measurement

✅ **Impact Analysis**
- "What depends on this field?"
- "What happens if I change this transformation?"
- "Which rows will be affected?"

✅ **Debugging Made Easy**
- "Why did row 100 fail?"
- "What transformations were applied?"
- "Where did this value come from?"

✅ **Compliance Ready**
- SOX audit trails
- GDPR data provenance
- Regulatory reporting
- Data governance evidence

---

**This is the gold standard for enterprise data conversion!** 🏆
