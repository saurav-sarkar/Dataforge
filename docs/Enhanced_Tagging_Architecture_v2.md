# Enhanced Tagging Architecture - Complete Enterprise Lineage System

## 🏗️ Enhanced Data Model Architecture

### Overview
This design supports complete end-to-end lineage tracking from source file upload to ERP reconciliation.

---

## 📊 Enhanced Database Schema

### New Tables Required

#### 1. entity_sub_types
```sql
CREATE TABLE entity_sub_types (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_type_id UUID NOT NULL REFERENCES entity_types(id) ON DELETE CASCADE,
    sub_type_code VARCHAR(50) NOT NULL,
    sub_type_name VARCHAR(200) NOT NULL,
    description TEXT,
    
    -- Schema definition for this sub-type
    expected_schema JSONB,  -- Column definitions
    validation_rules JSONB, -- Sub-type specific validation
    
    -- Target system details
    target_table_name VARCHAR(100),
    target_api_endpoint VARCHAR(200),
    
    -- Load characteristics
    is_child_entity BOOLEAN DEFAULT false,
    parent_sub_type_id UUID REFERENCES entity_sub_types(id),
    load_sequence INTEGER,
    
    -- Status
    is_active BOOLEAN DEFAULT true,
    
    -- Audit
    created_by VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    updated_by VARCHAR(100),
    
    CONSTRAINT uq_entity_sub_type UNIQUE(entity_type_id, sub_type_code)
);

CREATE INDEX idx_entity_sub_types_entity_type ON entity_sub_types(entity_type_id);
CREATE INDEX idx_entity_sub_types_parent ON entity_sub_types(parent_sub_type_id);

-- Example data:
-- entity_type: SUPPLIER
--   sub_types: SUPPLIER_HEADER, SUPPLIER_SITES, SUPPLIER_CONTACTS, SUPPLIER_BANK_ACCOUNTS
-- entity_type: CUSTOMER  
--   sub_types: CUSTOMER_HEADER, CUSTOMER_SITES, CUSTOMER_CONTACTS, CUSTOMER_PROFILES
```

#### 2. source_files (MinIO File Tracking)
```sql
CREATE TABLE source_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Project context
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    wave_id UUID REFERENCES waves(id) ON DELETE CASCADE,
    batch_id UUID REFERENCES batches(id) ON DELETE CASCADE,
    
    -- File identification
    file_name VARCHAR(500) NOT NULL,
    original_file_name VARCHAR(500),
    file_code VARCHAR(100),  -- Unique code for reference
    
    -- MinIO storage
    minio_bucket VARCHAR(100) NOT NULL,
    minio_object_key VARCHAR(500) NOT NULL,
    file_size_bytes BIGINT,
    file_hash VARCHAR(100),  -- MD5/SHA256 for integrity
    
    -- File metadata
    file_format VARCHAR(50),  -- csv, xlsx, xml, json
    file_encoding VARCHAR(50) DEFAULT 'UTF-8',
    delimiter VARCHAR(10),
    has_header BOOLEAN DEFAULT true,
    sheet_name VARCHAR(100),  -- For Excel files
    
    -- Tagging - What this file contains
    erp_system_id UUID REFERENCES erp_systems(id),
    erp_module_id UUID REFERENCES erp_modules(id),
    entity_type_id UUID REFERENCES entity_types(id),
    entity_sub_type_id UUID REFERENCES entity_sub_types(id),
    
    -- Source system info
    source_system_name VARCHAR(200),
    source_extraction_date TIMESTAMP,
    source_record_count INTEGER,
    
    -- Schema information
    detected_schema JSONB,  -- Auto-detected columns
    expected_schema_id UUID REFERENCES schema_templates(id),
    schema_validation_status VARCHAR(50),  -- pending, valid, invalid, warning
    schema_validation_results JSONB,
    
    -- Processing status
    upload_status VARCHAR(50) DEFAULT 'uploaded',  -- uploaded, validated, processed, failed
    processing_started_at TIMESTAMP,
    processing_completed_at TIMESTAMP,
    processing_error TEXT,
    
    -- Audit
    uploaded_by UUID REFERENCES users(id),
    uploaded_at TIMESTAMP DEFAULT NOW(),
    validated_by UUID REFERENCES users(id),
    validated_at TIMESTAMP,
    
    CONSTRAINT uq_source_file_code UNIQUE(project_id, file_code)
);

CREATE INDEX idx_source_files_project ON source_files(project_id);
CREATE INDEX idx_source_files_batch ON source_files(batch_id);
CREATE INDEX idx_source_files_entity_type ON source_files(entity_type_id);
CREATE INDEX idx_source_files_entity_sub_type ON source_files(entity_sub_type_id);
CREATE INDEX idx_source_files_upload_status ON source_files(upload_status);
```

#### 3. schema_templates (Expected Schemas by Entity)
```sql
CREATE TABLE schema_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- What this schema is for
    erp_system_id UUID NOT NULL REFERENCES erp_systems(id),
    erp_module_id UUID REFERENCES erp_modules(id),
    entity_type_id UUID NOT NULL REFERENCES entity_types(id),
    entity_sub_type_id UUID REFERENCES entity_sub_types(id),
    load_method_id UUID REFERENCES load_methods(id),
    
    -- Template identification
    template_code VARCHAR(100) NOT NULL,
    template_name VARCHAR(200) NOT NULL,
    template_version VARCHAR(20) DEFAULT '1.0',
    description TEXT,
    
    -- Schema definition
    schema_definition JSONB NOT NULL,
    -- {
    --   "columns": [
    --     {
    --       "name": "supplier_name",
    --       "data_type": "string",
    --       "max_length": 240,
    --       "required": true,
    --       "position": 1,
    --       "default_value": null,
    --       "validation_rules": {...}
    --     }
    --   ]
    -- }
    
    -- Sample data
    sample_file_url VARCHAR(500),
    sample_data JSONB,
    
    -- Mapping information
    source_to_target_mapping JSONB,
    transformation_rules JSONB,
    
    -- Characteristics
    is_active BOOLEAN DEFAULT true,
    is_default BOOLEAN DEFAULT false,
    
    -- Audit
    created_by VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    CONSTRAINT uq_schema_template UNIQUE(erp_system_id, entity_type_id, entity_sub_type_id, template_code)
);

CREATE INDEX idx_schema_templates_entity_type ON schema_templates(entity_type_id);
CREATE INDEX idx_schema_templates_entity_sub_type ON schema_templates(entity_sub_type_id);
```

#### 4. dataset_versions (Multiple Versions per Dataset)
```sql
CREATE TABLE dataset_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Parent dataset
    dataset_id UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    
    -- Version info
    version_number INTEGER NOT NULL,
    version_code VARCHAR(50),  -- v1_raw, v2_transformed, v3_enriched
    version_type VARCHAR(50) NOT NULL,  -- raw, transformed, enriched, delta, corrected, final
    version_description TEXT,
    
    -- Lineage - what created this version
    source_file_id UUID REFERENCES source_files(id),  -- If from file
    parent_version_id UUID REFERENCES dataset_versions(id),  -- If from another version
    transformation_applied VARCHAR(100),  -- cleansing, enrichment, deduplication
    
    -- Storage in client data DB
    clientdata_table_name VARCHAR(200) NOT NULL,  -- Actual table in dataforge_clientdata
    clientdata_schema_name VARCHAR(100) DEFAULT 'public',
    
    -- Data characteristics
    record_count INTEGER,
    column_count INTEGER,
    actual_schema JSONB,  -- Current schema
    data_quality_score DECIMAL(5,2),
    
    -- Processing info
    processing_script VARCHAR(500),  -- Python/SQL script that created this
    processing_parameters JSONB,
    processing_duration_seconds INTEGER,
    
    -- Validation results
    validation_status VARCHAR(50),  -- pending, passed, failed, warning
    validation_results JSONB,
    validation_errors_count INTEGER DEFAULT 0,
    validation_warnings_count INTEGER DEFAULT 0,
    
    -- Status
    status VARCHAR(50) DEFAULT 'draft',  -- draft, active, archived, superseded
    is_current BOOLEAN DEFAULT true,
    superseded_by_version_id UUID REFERENCES dataset_versions(id),
    
    -- Audit
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW(),
    approved_by UUID REFERENCES users(id),
    approved_at TIMESTAMP,
    
    CONSTRAINT uq_dataset_version UNIQUE(dataset_id, version_number)
);

CREATE INDEX idx_dataset_versions_dataset ON dataset_versions(dataset_id);
CREATE INDEX idx_dataset_versions_type ON dataset_versions(version_type);
CREATE INDEX idx_dataset_versions_source_file ON dataset_versions(source_file_id);
CREATE INDEX idx_dataset_versions_parent ON dataset_versions(parent_version_id);
CREATE INDEX idx_dataset_versions_current ON dataset_versions(is_current) WHERE is_current = true;
```

#### 5. load_files (ERP Load Files - FBDI/Sample)
```sql
CREATE TABLE load_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- What dataset version this load file is from
    dataset_version_id UUID NOT NULL REFERENCES dataset_versions(id),
    
    -- Load file details
    file_name VARCHAR(500) NOT NULL,
    file_type VARCHAR(50),  -- fbdi_zip, sample_csv, rest_json, soap_xml
    load_purpose VARCHAR(50),  -- sample, production, retest, delta
    
    -- MinIO storage
    minio_bucket VARCHAR(100),
    minio_object_key VARCHAR(500),
    file_size_bytes BIGINT,
    
    -- Tagging (inherited from dataset but can be overridden)
    erp_system_id UUID REFERENCES erp_systems(id),
    erp_module_id UUID REFERENCES erp_modules(id),
    entity_type_id UUID REFERENCES entity_types(id),
    entity_sub_type_id UUID REFERENCES entity_sub_types(id),
    load_method_id UUID REFERENCES load_methods(id),
    
    -- Load characteristics
    record_count INTEGER,
    batch_size INTEGER,
    expected_duration_minutes INTEGER,
    
    -- Status
    generation_status VARCHAR(50) DEFAULT 'generated',  -- generated, validated, approved, uploaded
    
    -- Audit
    generated_by UUID REFERENCES users(id),
    generated_at TIMESTAMP DEFAULT NOW(),
    approved_by UUID REFERENCES users(id),
    approved_at TIMESTAMP
);

CREATE INDEX idx_load_files_dataset_version ON load_files(dataset_version_id);
CREATE INDEX idx_load_files_entity_sub_type ON load_files(entity_sub_type_id);
```

#### 6. erp_load_results (What happened in ERP)
```sql
CREATE TABLE erp_load_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- What was loaded
    load_file_id UUID NOT NULL REFERENCES load_files(id),
    oracle_load_job_id UUID REFERENCES oracle_load_jobs(id),  -- If using oracle loads table
    
    -- ERP response
    erp_job_id VARCHAR(200),
    erp_job_status VARCHAR(50),
    erp_process_id VARCHAR(200),
    
    -- Results
    records_submitted INTEGER,
    records_processed INTEGER,
    records_succeeded INTEGER,
    records_failed INTEGER,
    records_warned INTEGER,
    
    -- Error details
    error_summary JSONB,
    error_file_url VARCHAR(500),
    
    -- Timing
    load_started_at TIMESTAMP,
    load_completed_at TIMESTAMP,
    load_duration_seconds INTEGER,
    
    -- Audit
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_erp_load_results_load_file ON erp_load_results(load_file_id);
CREATE INDEX idx_erp_load_results_oracle_job ON erp_load_results(oracle_load_job_id);
```

#### 7. reconciliation_results (Verification Data)
```sql
CREATE TABLE reconciliation_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- What we're reconciling
    dataset_version_id UUID NOT NULL REFERENCES dataset_versions(id),
    load_file_id UUID REFERENCES load_files(id),
    erp_load_result_id UUID REFERENCES erp_load_results(id),
    
    -- Reconciliation details
    recon_type VARCHAR(50),  -- count, attribute, balance, relationship
    recon_level VARCHAR(50),  -- header, line, detail
    
    -- Tagging
    entity_type_id UUID REFERENCES entity_types(id),
    entity_sub_type_id UUID REFERENCES entity_sub_types(id),
    
    -- Results
    source_count INTEGER,
    target_count INTEGER,
    matched_count INTEGER,
    unmatched_source_count INTEGER,
    unmatched_target_count INTEGER,
    
    -- Discrepancy details
    discrepancies JSONB,
    -- [
    --   {
    --     "source_id": "SUPP-001",
    --     "target_id": "300000123456789",
    --     "field": "supplier_name",
    --     "source_value": "Acme Corp",
    --     "target_value": "ACME CORP",
    --     "discrepancy_type": "case_mismatch"
    --   }
    -- ]
    
    -- Status
    recon_status VARCHAR(50),  -- matched, partial_match, failed, investigating
    recon_score DECIMAL(5,2),  -- 0-100 match percentage
    
    -- Audit
    reconciled_by UUID REFERENCES users(id),
    reconciled_at TIMESTAMP DEFAULT NOW(),
    approved_by UUID REFERENCES users(id),
    approved_at TIMESTAMP
);

CREATE INDEX idx_recon_results_dataset_version ON reconciliation_results(dataset_version_id);
CREATE INDEX idx_recon_results_load_file ON reconciliation_results(load_file_id);
CREATE INDEX idx_recon_results_entity_sub_type ON reconciliation_results(entity_sub_type_id);
```

#### 8. complete_lineage (Materialized View for Quick Queries)
```sql
CREATE TABLE lineage_trace (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Keys to trace full path
    project_id UUID NOT NULL REFERENCES projects(id),
    source_file_id UUID REFERENCES source_files(id),
    dataset_id UUID REFERENCES datasets(id),
    dataset_version_id UUID REFERENCES dataset_versions(id),
    load_file_id UUID REFERENCES load_files(id),
    erp_load_result_id UUID REFERENCES erp_load_results(id),
    reconciliation_result_id UUID REFERENCES reconciliation_results(id),
    
    -- Record-level tracking (for specific records)
    source_record_id VARCHAR(200),
    target_record_id VARCHAR(200),
    
    -- Tagging propagated throughout
    erp_system_id UUID REFERENCES erp_systems(id),
    erp_module_id UUID REFERENCES erp_modules(id),
    entity_type_id UUID REFERENCES entity_types(id),
    entity_sub_type_id UUID REFERENCES entity_sub_types(id),
    load_method_id UUID REFERENCES load_methods(id),
    
    -- Journey milestones
    source_uploaded_at TIMESTAMP,
    dataset_created_at TIMESTAMP,
    dataset_transformed_at TIMESTAMP,
    load_file_generated_at TIMESTAMP,
    erp_loaded_at TIMESTAMP,
    reconciled_at TIMESTAMP,
    
    -- Status at each stage
    source_status VARCHAR(50),
    dataset_status VARCHAR(50),
    load_status VARCHAR(50),
    recon_status VARCHAR(50),
    overall_status VARCHAR(50),
    
    -- Quick stats
    transformation_count INTEGER DEFAULT 0,
    quality_checks_passed INTEGER DEFAULT 0,
    quality_checks_failed INTEGER DEFAULT 0,
    
    -- Audit
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_lineage_trace_project ON lineage_trace(project_id);
CREATE INDEX idx_lineage_trace_source_file ON lineage_trace(source_file_id);
CREATE INDEX idx_lineage_trace_dataset ON lineage_trace(dataset_id);
CREATE INDEX idx_lineage_trace_entity_sub_type ON lineage_trace(entity_sub_type_id);
CREATE INDEX idx_lineage_trace_source_record ON lineage_trace(source_record_id);
CREATE INDEX idx_lineage_trace_target_record ON lineage_trace(target_record_id);
```

---

## 🔄 Complete Data Flow

### Flow Diagram
```
┌─────────────────┐
│  Source File    │ → Upload to MinIO
│  (Excel/CSV)    │ → Tag: ERP/Module/Entity/SubEntity
└────────┬────────┘
         │
         ↓ Schema Validation
         ↓ Column Mapping
         │
┌────────┴────────┐
│  source_files   │ → Metadata stored
│  (MinIO bucket) │ → Schema detected
└────────┬────────┘
         │
         ↓ Load to ClientData DB
         │
┌────────┴────────────┐
│ Dataset Version 1   │ → Table: proj001_supp_v1_raw
│ (Raw Data)          │ → Status: draft
└────────┬────────────┘
         │
         ↓ Apply Cleansing Rules
         │
┌────────┴────────────┐
│ Dataset Version 2   │ → Table: proj001_supp_v2_clean
│ (Cleansed)          │ → Transformations logged
└────────┬────────────┘
         │
         ↓ Apply Enrichment
         │
┌────────┴────────────┐
│ Dataset Version 3   │ → Table: proj001_supp_v3_enriched
│ (Enriched)          │ → Addresses validated
└────────┬────────────┘
         │
         ↓ Generate FBDI/Load Files
         │
┌────────┴────────────┐
│   Load Files        │ → MinIO: load-files/
│   (FBDI/REST)       │ → Ready for ERP
└────────┬────────────┘
         │
         ↓ Upload to ERP
         │
┌────────┴────────────┐
│ ERP Load Results    │ → Job ID captured
│ (Success/Failure)   │ → Errors tracked
└────────┬────────────┘
         │
         ↓ Extract from ERP
         │
┌────────┴────────────┐
│ Reconciliation      │ → Source vs Target
│ (Verification)      │ → Discrepancies logged
└────────┬────────────┘
         │
         ↓
┌────────┴────────────┐
│ Complete Lineage    │ → Full trace stored
│ (Audit Trail)       │ → Source → Target ID mapping
└─────────────────────┘
```

---

## 🏷️ Tagging Propagation

### How Tags Flow Through the System

```python
# 1. Source File Upload (Tags Applied)
source_file = {
    "file_name": "suppliers_jan2025.xlsx",
    "erp_system_id": oracle_fusion_id,
    "erp_module_id": fin_ap_id,
    "entity_type_id": supplier_id,
    "entity_sub_type_id": supplier_header_id,  # NEW!
    "source_system": "Legacy SAP"
}

# 2. Dataset Created (Tags Inherited + Version Info)
dataset = {
    "dataset_name": "Supplier Master",
    "source_file_id": source_file.id,  # Lineage link
    "erp_system_id": source_file.erp_system_id,  # Inherited
    "entity_sub_type_id": source_file.entity_sub_type_id,  # Inherited
}

# 3. Dataset Version 1 (Raw)
version_1 = {
    "dataset_id": dataset.id,
    "version_number": 1,
    "version_type": "raw",
    "source_file_id": source_file.id,
    "clientdata_table_name": "proj001_supp_v1_raw"
}

# 4. Dataset Version 2 (Transformed)
version_2 = {
    "dataset_id": dataset.id,
    "version_number": 2,
    "version_type": "transformed",
    "parent_version_id": version_1.id,  # Lineage
    "transformation_applied": "cleansing_rules_applied",
    "clientdata_table_name": "proj001_supp_v2_clean"
}

# 5. Dataset Version 3 (Enriched)
version_3 = {
    "dataset_id": dataset.id,
    "version_number": 3,
    "version_type": "enriched",
    "parent_version_id": version_2.id,
    "transformation_applied": "address_validation_osm",
    "clientdata_table_name": "proj001_supp_v3_enriched"
}

# 6. Load File Generated (Tags Inherited)
load_file = {
    "dataset_version_id": version_3.id,
    "entity_sub_type_id": dataset.entity_sub_type_id,  # Inherited
    "load_method_id": fbdi_id,
    "file_type": "fbdi_zip",
    "load_purpose": "production"
}

# 7. ERP Load Executed
erp_result = {
    "load_file_id": load_file.id,
    "erp_job_id": "12345",
    "records_succeeded": 4850,
    "records_failed": 150
}

# 8. Reconciliation Performed
recon = {
    "dataset_version_id": version_3.id,
    "load_file_id": load_file.id,
    "erp_load_result_id": erp_result.id,
    "entity_sub_type_id": dataset.entity_sub_type_id,  # Inherited
    "source_count": 5000,
    "target_count": 4850,
    "matched_count": 4850
}

# 9. Complete Lineage Recorded
lineage = {
    "source_file_id": source_file.id,
    "dataset_id": dataset.id,
    "dataset_version_id": version_3.id,
    "load_file_id": load_file.id,
    "erp_load_result_id": erp_result.id,
    "reconciliation_result_id": recon.id,
    "entity_sub_type_id": dataset.entity_sub_type_id,  # Propagated throughout
    "overall_status": "completed"
}
```

---

## 📝 Example Entity Sub-Types

### Supplier Entity Hierarchy
```
SUPPLIER (Entity Type)
├── SUPPLIER_HEADER (Sub-Type)
│   ├── Columns: supplier_number, supplier_name, tax_id, status
│   └── Target: hz_parties, ap_suppliers
│
├── SUPPLIER_SITES (Sub-Type)
│   ├── Columns: site_code, address_line1, city, state, country
│   └── Target: ap_supplier_sites, hz_locations
│
├── SUPPLIER_CONTACTS (Sub-Type)
│   ├── Columns: contact_name, email, phone, role
│   └── Target: hz_contact_points
│
├── SUPPLIER_BANK_ACCOUNTS (Sub-Type)
│   ├── Columns: bank_name, account_number, routing_number
│   └── Target: iby_external_payees_all
│
└── SUPPLIER_PRODUCTS (Sub-Type)
    ├── Columns: product_category, price_list
    └── Target: po_supplier_catalog
```

### Customer Entity Hierarchy
```
CUSTOMER (Entity Type)
├── CUSTOMER_HEADER
├── CUSTOMER_SITES
├── CUSTOMER_CONTACTS
├── CUSTOMER_PROFILES
└── CUSTOMER_PAYMENT_TERMS
```

### Employee Entity Hierarchy
```
EMPLOYEE (Entity Type)
├── EMPLOYEE_PERSON
├── EMPLOYEE_ASSIGNMENT
├── EMPLOYEE_SALARY
├── EMPLOYEE_BENEFITS
└── EMPLOYEE_TAX_INFO
```

---

## 🔧 Dynamic Schema Management

### Schema Template Example
```json
{
  "erp_system": "ORACLE_FUSION",
  "entity_type": "SUPPLIER",
  "entity_sub_type": "SUPPLIER_HEADER",
  "load_method": "FBDI",
  "schema_definition": {
    "columns": [
      {
        "name": "supplier_number",
        "data_type": "VARCHAR",
        "max_length": 30,
        "required": true,
        "position": 1,
        "fbdi_column": "VENDOR_NUM",
        "validation": {
          "pattern": "^[A-Z0-9]{1,30}$",
          "unique": true
        }
      },
      {
        "name": "supplier_name",
        "data_type": "VARCHAR",
        "max_length": 240,
        "required": true,
        "position": 2,
        "fbdi_column": "VENDOR_NAME",
        "validation": {
          "not_null": true,
          "min_length": 2
        }
      },
      {
        "name": "tax_registration_number",
        "data_type": "VARCHAR",
        "max_length": 50,
        "required": false,
        "position": 3,
        "fbdi_column": "TAX_ORGANIZATION_TYPE"
      }
    ]
  },
  "target_mapping": {
    "target_table": "ap_suppliers",
    "target_object": "Suppliers",
    "fbdi_template": "SupplierImportTemplate.xlsm"
  }
}
```

---

## 📊 ClientData Database Table Naming Convention

### Naming Pattern
```
{project_code}_{entity_code}_{sub_type}_v{version}_{type}

Examples:
- ofm001_supp_header_v1_raw
- ofm001_supp_header_v2_clean
- ofm001_supp_header_v3_enriched
- ofm001_supp_header_v4_final
- ofm001_supp_sites_v1_raw
- ofm001_cust_contacts_v2_clean
```

### Dynamic Table Creation
```sql
-- Based on entity sub-type schema template
CREATE TABLE dataforge_clientdata.ofm001_supp_header_v1_raw (
    -- System columns
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_row_number INTEGER,
    import_batch_id UUID,
    import_timestamp TIMESTAMP DEFAULT NOW(),
    
    -- Data columns (from schema template)
    supplier_number VARCHAR(30),
    supplier_name VARCHAR(240),
    tax_registration_number VARCHAR(50),
    supplier_type VARCHAR(50),
    payment_terms VARCHAR(30),
    payment_priority VARCHAR(10),
    ...
    
    -- Quality columns
    data_quality_score DECIMAL(5,2),
    validation_status VARCHAR(50),
    validation_errors JSONB,
    
    -- Audit columns
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_ofm001_supp_v1_supplier_number ON ofm001_supp_header_v1_raw(supplier_number);
```

---

## 🎯 Implementation Priority

### Phase 2A: Entity Sub-Types
1. Create entity_sub_types table
2. Seed sub-types for major entities
3. Update API to support sub-type queries
4. Update dataset creation to accept sub-type

### Phase 2B: Source File Tracking
1. Create source_files table
2. Implement MinIO upload API
3. Schema detection and validation
4. Link source files to datasets

### Phase 2C: Dataset Versioning
1. Create dataset_versions table
2. Implement version creation workflow
3. Dynamic table creation in clientdata DB
4. Version comparison APIs

### Phase 2D: Load File & Results
1. Create load_files table
2. Create erp_load_results table
3. Link load files to dataset versions
4. Capture ERP responses

### Phase 2E: Reconciliation
1. Create reconciliation_results table
2. Implement recon workflows
3. Discrepancy tracking
4. Match source to target records

### Phase 2F: Complete Lineage
1. Create lineage_trace table
2. Build lineage tracking service
3. Implement lineage query APIs
4. Create lineage visualization

---

## ✅ Success Criteria

- [ ] Entity sub-types created for 5+ major entities
- [ ] Source files tracked in MinIO with full metadata
- [ ] Dataset versions created with lineage links
- [ ] Dynamic tables created in clientdata DB
- [ ] Load files generated and tracked
- [ ] ERP load results captured
- [ ] Reconciliation results stored with discrepancies
- [ ] Complete lineage traceable from source to target
- [ ] Record-level lineage (source ID → target ID)

---

**Document Version:** 2.0 - Enhanced Enterprise Architecture  
**Last Updated:** December 29, 2025
