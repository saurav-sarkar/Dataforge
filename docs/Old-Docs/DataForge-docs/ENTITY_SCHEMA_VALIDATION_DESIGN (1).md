# 🎯 **Entity Schema Validation Module - Design Document**

## 1. Overview

This module implements **source file schema validation** against target entity schemas to qualify files for data conversion processing.

---

## 2. Business Requirements

### **2.1 File Upload & Tagging**
When a CSV/Excel file is uploaded:
1. Create Dataset record
2. Tag with: Project, Wave, Entity, Sub-Entity
3. Store file in object storage (MinIO)
4. Trigger schema profiling

### **2.2 Schema Discovery (Auto-Profiling)**
Automatically analyze uploaded file:
- Extract column names
- Detect data types
- Identify nullable columns
- Capture sample values
- Count total rows
- Detect encoding

### **2.3 Schema Validation**
Compare source schema against target entity schema:
- **Required Fields Check**: All mandatory fields present?
- **Field Matching**: Map source columns to target fields
- **Data Type Validation**: Types compatible?
- **Extra Fields**: What additional columns exist?
- **Missing Fields**: What required fields are missing?

### **2.4 Qualification Decision**
Based on validation results, qualify file as:
- ✅ **QUALIFIED** - All required fields present, ready for processing
- ⚠️ **QUALIFIED_WITH_WARNINGS** - Missing optional fields but can proceed
- ❌ **FAILED** - Missing required fields, cannot proceed

---

## 3. Database Schema

### **3.1 New Tables (6 tables)**

#### **Table 1: entity_definitions**
```sql
CREATE TABLE entity_definitions (
    id UUID PRIMARY KEY,
    entity_code VARCHAR(50) UNIQUE NOT NULL,  -- "CUSTOMER", "VENDOR", "GL_ACCOUNT"
    entity_name VARCHAR(200) NOT NULL,
    description TEXT,
    oracle_object VARCHAR(100),  -- "HZ_PARTIES", "AP_SUPPLIERS", etc.
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    created_by VARCHAR(100)
);
```

**Seed Data:**
- CUSTOMER, VENDOR, SUPPLIER, GL_ACCOUNT, JOURNAL, INVOICE, etc.

#### **Table 2: sub_entity_definitions**
```sql
CREATE TABLE sub_entity_definitions (
    id UUID PRIMARY KEY,
    entity_id UUID REFERENCES entity_definitions(id),
    sub_entity_code VARCHAR(50) NOT NULL,  -- "ADDRESSES", "CONTACTS", "BANK_ACCOUNTS"
    sub_entity_name VARCHAR(200) NOT NULL,
    description TEXT,
    oracle_object VARCHAR(100),  -- "HZ_LOCATIONS", "HZ_CONTACT_POINTS"
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    
    UNIQUE(entity_id, sub_entity_code)
);
```

**Example:**
- Entity: CUSTOMER → Sub-Entities: ADDRESSES, CONTACTS, SITES, BANK_ACCOUNTS
- Entity: VENDOR → Sub-Entities: ADDRESSES, CONTACTS, SITES, PAYMENT_TERMS

#### **Table 3: entity_schema_fields**
```sql
CREATE TABLE entity_schema_fields (
    id UUID PRIMARY KEY,
    entity_id UUID REFERENCES entity_definitions(id),
    sub_entity_id UUID REFERENCES sub_entity_definitions(id),
    
    -- Field Definition
    field_name VARCHAR(100) NOT NULL,
    field_label VARCHAR(200),
    data_type VARCHAR(50),  -- "STRING", "INTEGER", "DECIMAL", "DATE", "BOOLEAN"
    max_length INTEGER,
    is_required BOOLEAN DEFAULT FALSE,
    is_unique BOOLEAN DEFAULT FALSE,
    
    -- Oracle Fusion Mapping
    oracle_column VARCHAR(100),
    oracle_table VARCHAR(100),
    
    -- Validation Rules
    validation_rules JSONB,  -- {"min": 0, "max": 999999, "pattern": "^[A-Z]+$"}
    allowed_values JSONB,  -- ["ACTIVE", "INACTIVE", "PENDING"]
    
    -- Metadata
    description TEXT,
    example_values JSONB,
    seq_order INTEGER,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    
    UNIQUE(entity_id, sub_entity_id, field_name)
);
```

#### **Table 4: dataset_schema_profiles**
```sql
CREATE TABLE dataset_schema_profiles (
    id UUID PRIMARY KEY,
    dataset_id UUID REFERENCES datasets(id) ON DELETE CASCADE,
    
    -- Source File Info
    total_rows INTEGER,
    total_columns INTEGER,
    file_encoding VARCHAR(50),
    delimiter VARCHAR(10),  -- For CSV files
    has_header BOOLEAN DEFAULT TRUE,
    
    -- Schema Discovery
    discovered_schema JSONB,  -- Array of column definitions
    /*
    [
        {
            "column_name": "customer_name",
            "column_index": 0,
            "data_type": "STRING",
            "nullable": false,
            "unique_values": 1250,
            "sample_values": ["ABC Corp", "XYZ Inc", ...],
            "max_length": 100
        }
    ]
    */
    
    -- Profiling Stats
    profiled_at TIMESTAMP DEFAULT NOW(),
    profiled_by VARCHAR(100),
    profiling_duration_ms INTEGER,
    
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### **Table 5: schema_validation_results**
```sql
CREATE TABLE schema_validation_results (
    id UUID PRIMARY KEY,
    dataset_id UUID REFERENCES datasets(id) ON DELETE CASCADE,
    entity_id UUID REFERENCES entity_definitions(id),
    sub_entity_id UUID REFERENCES sub_entity_definitions(id),
    
    -- Validation Status
    validation_status VARCHAR(50) NOT NULL,  -- "QUALIFIED", "QUALIFIED_WITH_WARNINGS", "FAILED"
    is_qualified BOOLEAN DEFAULT FALSE,
    
    -- Validation Results
    required_fields_check JSONB,  -- {"total": 15, "present": 15, "missing": 0}
    field_mappings JSONB,  -- [{source: "cust_name", target: "customer_name", confidence: 0.95}]
    missing_fields JSONB,  -- ["customer_tax_id", "customer_email"]
    extra_fields JSONB,  -- ["legacy_id", "old_system_ref"]
    data_type_mismatches JSONB,  -- [{"field": "age", "expected": "INTEGER", "found": "STRING"}]
    
    -- Validation Summary
    total_checks INTEGER,
    passed_checks INTEGER,
    failed_checks INTEGER,
    warning_checks INTEGER,
    
    validation_messages JSONB,  -- [{"level": "ERROR", "message": "Missing required field: customer_name"}]
    
    -- Metadata
    validated_at TIMESTAMP DEFAULT NOW(),
    validated_by VARCHAR(100),
    validation_duration_ms INTEGER,
    
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### **Table 6: field_mapping_suggestions**
```sql
CREATE TABLE field_mapping_suggestions (
    id UUID PRIMARY KEY,
    validation_result_id UUID REFERENCES schema_validation_results(id) ON DELETE CASCADE,
    
    source_column VARCHAR(100) NOT NULL,
    target_field VARCHAR(100) NOT NULL,
    confidence_score DECIMAL(5,2),  -- 0.00 to 1.00
    
    mapping_reason VARCHAR(50),  -- "EXACT_MATCH", "FUZZY_MATCH", "ALIAS_MATCH", "SEMANTIC_MATCH"
    similarity_score DECIMAL(5,2),
    
    -- Suggestions
    is_accepted BOOLEAN,
    accepted_by VARCHAR(100),
    accepted_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT NOW()
);
```

---

## 4. API Endpoints (New)

### **4.1 Entity Management**

#### **GET /api/v1/entities**
List all entity definitions
```json
{
  "items": [
    {
      "id": "uuid",
      "entity_code": "CUSTOMER",
      "entity_name": "Customer Master",
      "oracle_object": "HZ_PARTIES",
      "sub_entity_count": 4
    }
  ]
}
```

#### **GET /api/v1/entities/{entity_id}/schema**
Get entity schema definition
```json
{
  "entity": {...},
  "fields": [
    {
      "field_name": "customer_name",
      "data_type": "STRING",
      "max_length": 200,
      "is_required": true,
      "oracle_column": "PARTY_NAME"
    }
  ]
}
```

### **4.2 Dataset Schema Profiling**

#### **POST /api/v1/datasets/{dataset_id}/profile**
Trigger schema profiling for uploaded file
```json
Request: {}

Response: {
  "profile_id": "uuid",
  "dataset_id": "uuid",
  "total_rows": 1500,
  "total_columns": 25,
  "discovered_schema": [...]
}
```

#### **GET /api/v1/datasets/{dataset_id}/schema-profile**
Get schema profile
```json
{
  "profile_id": "uuid",
  "total_rows": 1500,
  "total_columns": 25,
  "discovered_schema": [
    {
      "column_name": "customer_name",
      "data_type": "STRING",
      "nullable": false,
      "sample_values": ["ABC Corp", "XYZ Inc"]
    }
  ]
}
```

### **4.3 Schema Validation**

#### **POST /api/v1/datasets/{dataset_id}/validate-schema**
Validate dataset schema against entity
```json
Request: {
  "entity_id": "uuid",
  "sub_entity_id": "uuid"  // optional
}

Response: {
  "validation_id": "uuid",
  "validation_status": "QUALIFIED_WITH_WARNINGS",
  "is_qualified": true,
  "required_fields_check": {
    "total": 15,
    "present": 14,
    "missing": 1
  },
  "missing_fields": ["customer_tax_id"],
  "extra_fields": ["legacy_customer_id"],
  "field_mappings": [
    {
      "source": "cust_name",
      "target": "customer_name",
      "confidence": 0.95,
      "reason": "FUZZY_MATCH"
    }
  ],
  "validation_messages": [
    {
      "level": "WARNING",
      "message": "Missing optional field: customer_tax_id"
    }
  ]
}
```

#### **GET /api/v1/datasets/{dataset_id}/validation-results**
Get validation results
```json
{
  "validation_status": "QUALIFIED",
  "is_qualified": true,
  "validated_at": "2025-12-29T10:00:00Z",
  "summary": {...}
}
```

### **4.4 Field Mapping**

#### **GET /api/v1/validation-results/{validation_id}/mapping-suggestions**
Get AI-suggested field mappings
```json
{
  "suggestions": [
    {
      "source_column": "cust_name",
      "target_field": "customer_name",
      "confidence": 0.95,
      "reason": "FUZZY_MATCH"
    }
  ]
}
```

#### **POST /api/v1/validation-results/{validation_id}/accept-mapping**
Accept suggested field mapping
```json
Request: {
  "source_column": "cust_name",
  "target_field": "customer_name"
}

Response: {
  "mapping_id": "uuid",
  "is_accepted": true
}
```

---

## 5. Services

### **5.1 EntitySchemaService**
```python
class EntitySchemaService:
    def get_entity_schema(entity_id, sub_entity_id=None)
    def get_required_fields(entity_id, sub_entity_id=None)
    def validate_field_value(field_def, value)
```

### **5.2 DatasetProfilingService**
```python
class DatasetProfilingService:
    def profile_dataset(dataset_id)
    def discover_schema(file_path)
    def detect_data_types(dataframe)
    def extract_samples(dataframe, column)
```

### **5.3 SchemaValidationService**
```python
class SchemaValidationService:
    def validate_schema(dataset_id, entity_id, sub_entity_id=None)
    def check_required_fields(source_schema, target_schema)
    def suggest_field_mappings(source_schema, target_schema)
    def calculate_similarity(source_col, target_field)
```

---

## 6. Implementation Workflow

### **6.1 Upload & Tag Workflow**

```
1. User uploads CSV/Excel
   ↓
2. Create Dataset record
   POST /api/v1/datasets
   {
     "project_id": "uuid",
     "wave_id": "uuid",
     "entity_code": "CUSTOMER",
     "sub_entity_code": "ADDRESSES",
     "file_name": "customers.csv"
   }
   ↓
3. File stored in MinIO
   ↓
4. Auto-trigger schema profiling
   POST /api/v1/datasets/{id}/profile
   ↓
5. Return Dataset with status "PROFILING"
```

### **6.2 Schema Profiling Workflow**

```
1. Read file (pandas)
   ↓
2. Discover schema:
   - Column names
   - Data types (inferred)
   - Nullable columns
   - Sample values
   - Row count
   ↓
3. Store in dataset_schema_profiles
   ↓
4. Update Dataset status to "PROFILED"
   ↓
5. Auto-trigger validation
```

### **6.3 Schema Validation Workflow**

```
1. Get target entity schema
   entity_schema_fields WHERE entity_id = X
   ↓
2. Get source schema profile
   dataset_schema_profiles WHERE dataset_id = Y
   ↓
3. Compare:
   a. Check required fields
   b. Suggest field mappings (fuzzy matching)
   c. Identify missing fields
   d. Identify extra fields
   e. Check data type compatibility
   ↓
4. Calculate validation status:
   - All required present? → QUALIFIED
   - Some required missing? → FAILED
   - Optional missing? → QUALIFIED_WITH_WARNINGS
   ↓
5. Store validation_results
   ↓
6. Update Dataset:
   - validation_status = "QUALIFIED"
   - is_ready_for_processing = TRUE
```

---

## 7. Field Mapping Algorithm

### **7.1 Matching Strategies**

```python
def suggest_field_mapping(source_column, target_fields):
    """
    Returns list of suggestions with confidence scores
    """
    suggestions = []
    
    for target_field in target_fields:
        # 1. Exact match (case-insensitive)
        if source_column.lower() == target_field.lower():
            suggestions.append({
                "target": target_field,
                "confidence": 1.0,
                "reason": "EXACT_MATCH"
            })
        
        # 2. Alias match (common variations)
        elif source_column in get_aliases(target_field):
            suggestions.append({
                "target": target_field,
                "confidence": 0.95,
                "reason": "ALIAS_MATCH"
            })
        
        # 3. Fuzzy match (Levenshtein distance)
        similarity = calculate_similarity(source_column, target_field)
        if similarity > 0.8:
            suggestions.append({
                "target": target_field,
                "confidence": similarity,
                "reason": "FUZZY_MATCH"
            })
        
        # 4. Semantic match (using embeddings - future)
        # semantic_score = calculate_semantic_similarity(source, target)
    
    return sorted(suggestions, key=lambda x: x['confidence'], reverse=True)
```

### **7.2 Common Aliases**

```python
FIELD_ALIASES = {
    "customer_name": ["cust_name", "custname", "customer", "party_name"],
    "customer_number": ["cust_num", "cust_no", "customer_id", "account_number"],
    "email": ["email_address", "e_mail", "contact_email"],
    "phone": ["phone_number", "telephone", "contact_phone", "mobile"],
}
```

---

## 8. Validation Rules Examples

### **8.1 Required Field Validation**

```json
{
  "field_name": "customer_name",
  "is_required": true,
  "validation_rules": {
    "min_length": 1,
    "max_length": 200,
    "pattern": "^[A-Za-z0-9\\s\\-\\.]+$"
  }
}
```

### **8.2 Data Type Validation**

```json
{
  "field_name": "customer_age",
  "data_type": "INTEGER",
  "validation_rules": {
    "min": 0,
    "max": 150
  }
}
```

### **8.3 Allowed Values Validation**

```json
{
  "field_name": "customer_status",
  "data_type": "STRING",
  "allowed_values": ["ACTIVE", "INACTIVE", "PENDING", "SUSPENDED"]
}
```

---

## 9. UI/UX Flow

### **9.1 Upload Screen**

```
┌─────────────────────────────────────┐
│ Upload Dataset                      │
├─────────────────────────────────────┤
│ Project:     [ERP Migration  ▼]     │
│ Wave:        [Wave 1         ▼]     │
│ Entity:      [Customer       ▼]     │
│ Sub-Entity:  [Addresses      ▼]     │
│                                     │
│ File:        [Choose File]          │
│              customers.csv          │
│                                     │
│           [Upload & Validate]       │
└─────────────────────────────────────┘
```

### **9.2 Validation Results Screen**

```
┌─────────────────────────────────────────────────────┐
│ Schema Validation Results                           │
├─────────────────────────────────────────────────────┤
│ Status: ✅ QUALIFIED WITH WARNINGS                  │
│                                                     │
│ Required Fields:    14/15 ✅                        │
│ Optional Fields:    20/25 ⚠️                        │
│ Extra Fields:       3                               │
│                                                     │
│ ┌─ Missing Required Fields ────────────────────┐  │
│ │ ❌ customer_tax_id (required)                 │  │
│ └───────────────────────────────────────────────┘  │
│                                                     │
│ ┌─ Field Mappings (Auto-suggested) ────────────┐  │
│ │ Source Column      →  Target Field  (Conf.)  │  │
│ │ cust_name          →  customer_name  (95%)   │  │
│ │ cust_num           →  customer_number (98%)  │  │
│ │ email_addr         →  email          (90%)   │  │
│ └───────────────────────────────────────────────┘  │
│                                                     │
│ ┌─ Extra Fields (Not in Schema) ───────────────┐  │
│ │ ℹ️  legacy_customer_id                        │  │
│ │ ℹ️  old_system_ref                            │  │
│ │ ℹ️  import_date                               │  │
│ └───────────────────────────────────────────────┘  │
│                                                     │
│     [Proceed to Processing]  [Fix Issues]         │
└─────────────────────────────────────────────────────┘
```

---

## 10. Sample Entity Schemas

### **10.1 Customer Entity**

```json
{
  "entity_code": "CUSTOMER",
  "entity_name": "Customer Master",
  "oracle_object": "HZ_PARTIES",
  "required_fields": [
    {
      "field_name": "customer_name",
      "data_type": "STRING",
      "max_length": 200,
      "is_required": true,
      "oracle_column": "PARTY_NAME"
    },
    {
      "field_name": "customer_number",
      "data_type": "STRING",
      "max_length": 30,
      "is_required": true,
      "oracle_column": "PARTY_NUMBER"
    }
  ]
}
```

### **10.2 Customer Addresses Sub-Entity**

```json
{
  "entity_code": "CUSTOMER",
  "sub_entity_code": "ADDRESSES",
  "oracle_object": "HZ_LOCATIONS",
  "required_fields": [
    {
      "field_name": "address_line1",
      "data_type": "STRING",
      "is_required": true
    },
    {
      "field_name": "city",
      "data_type": "STRING",
      "is_required": true
    },
    {
      "field_name": "country",
      "data_type": "STRING",
      "is_required": true
    }
  ]
}
```

---

## 11. Implementation Phases

### **Phase 1: Foundation (Week 1)**
- [ ] Create 6 new database tables
- [ ] Seed entity definitions (10-15 common entities)
- [ ] Seed sub-entity definitions
- [ ] Basic entity schema CRUD APIs

### **Phase 2: Schema Profiling (Week 2)**
- [ ] Implement DatasetProfilingService
- [ ] Auto-discover schema from CSV/Excel
- [ ] Store discovered schema
- [ ] Profile API endpoints

### **Phase 3: Schema Validation (Week 3)**
- [ ] Implement SchemaValidationService
- [ ] Required field checking
- [ ] Field mapping suggestions (basic)
- [ ] Validation result storage
- [ ] Validation API endpoints

### **Phase 4: Field Mapping (Week 4)**
- [ ] Fuzzy matching algorithm
- [ ] Alias dictionary
- [ ] Confidence scoring
- [ ] Accept/reject mappings
- [ ] Mapping suggestions API

### **Phase 5: Integration (Week 5)**
- [ ] Integrate with existing Dataset workflow
- [ ] Auto-trigger profiling on upload
- [ ] Auto-trigger validation after profiling
- [ ] Update Dataset status based on validation
- [ ] UI screens

---

## 12. Next Steps

### **Immediate Actions:**
1. Review this design
2. Confirm requirements
3. Prioritize features
4. Create database migration
5. Implement entity schema management

### **Questions to Answer:**
1. Which entities/sub-entities to support initially?
2. What validation rules are most critical?
3. Should field mapping be manual or auto-suggested?
4. How to handle data type mismatches?
5. Should we support custom entity definitions?

---

**This module will qualify files before processing, ensuring only valid, well-formed data enters the conversion pipeline!** 🎯
