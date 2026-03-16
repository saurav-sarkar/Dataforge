# 🚀 **Entity Schema Validation - Implementation Roadmap**

## 📋 **Quick Summary**

You need a **Schema Validation & Profiling Module** that:
1. ✅ Tags uploaded files with Project/Wave/Entity/Sub-Entity
2. ✅ Auto-discovers the schema of uploaded files
3. ✅ Compares source schema vs target entity schema
4. ✅ Reports missing/extra fields
5. ✅ Qualifies file as ready for processing or failed

---

## 🎯 **Key Decisions Needed**

### **1. Which Entities to Support Initially?**

**Oracle Fusion Cloud Common Entities:**
- [ ] **Customer** (HZ_PARTIES, HZ_CUST_ACCOUNTS)
  - Sub-Entities: Addresses, Contacts, Sites, Bank Accounts
- [ ] **Supplier/Vendor** (AP_SUPPLIERS)
  - Sub-Entities: Sites, Contacts, Bank Accounts
- [ ] **GL Account** (GL_CODE_COMBINATIONS)
- [ ] **Journal** (GL_INTERFACE)
- [ ] **Invoice** (AP_INVOICES_INTERFACE)
- [ ] **Item** (EGP_SYSTEM_ITEMS_B)
- [ ] **Employee** (PER_ALL_PEOPLE_F)

**Your Priority?** (Pick 3-5 for Phase 1)

---

### **2. Validation Strictness Level?**

**Option A: Strict (Recommended for Production)**
```
❌ FAIL if ANY required field missing
⚠️ WARN if optional field missing
✅ PASS only if all required fields present
```

**Option B: Flexible (Recommended for Development)**
```
⚠️ WARN if required field missing (still allow processing)
ℹ️ INFO if optional field missing
✅ PASS even with missing fields (user decides)
```

**Your Preference?**

---

### **3. Field Mapping Strategy?**

**Option A: Fully Automated (AI-Assisted)**
```
✅ Auto-suggest mappings based on fuzzy matching
✅ User reviews and accepts/rejects
✅ Learn from user corrections
```

**Option B: Semi-Automated**
```
✅ Suggest exact matches only
⚠️ User manually maps fuzzy matches
```

**Option C: Manual Only**
```
ℹ️ User creates all mappings manually
```

**Your Preference?** Recommend **Option A**

---

### **4. Data Type Handling?**

**How to handle data type mismatches?**

Example: Source has "123" (string), Target expects INTEGER

**Option A: Auto-Convert**
```
✅ Attempt automatic conversion
⚠️ Warn if conversion might fail
```

**Option B: Strict**
```
❌ FAIL on type mismatch
↳ User must fix source file
```

**Your Preference?** Recommend **Option A with validation**

---

### **5. Schema Storage Strategy?**

**Where to store Entity/Sub-Entity schemas?**

**Option A: Database Tables (Recommended)**
```
✅ Dynamic - can be updated without code changes
✅ UI for schema management
✅ Versioned schemas
```

**Option B: JSON/YAML Files**
```
✅ Version controlled
✅ Easy to review in Git
⚠️ Less dynamic
```

**Your Preference?** Recommend **Option A**

---

## 📊 **Implementation Impact**

### **New Components**

| Component | Count | Effort |
|-----------|-------|--------|
| **Database Tables** | +6 | 1 day |
| **Pydantic Schemas** | +15 | 1 day |
| **Services** | +3 | 2 days |
| **API Endpoints** | +12 | 2 days |
| **Utilities** | +2 | 1 day |
| **Tests** | +20 | 2 days |
| **Documentation** | - | 1 day |

**Total Effort: ~10 days (2 weeks)**

### **Updated Platform Stats**

| Metric | Before | After | Change |
|--------|--------|-------|--------|
| API Endpoints | 83 | **95** | +12 |
| Database Tables | 15 | **21** | +6 |
| Services | 15 | **18** | +3 |
| Lines of Code | ~15,130 | **~18,500** | +3,370 |

---

## 🏗️ **Phased Implementation Plan**

### **Phase 1: Foundation (Days 1-3)**

**Goal:** Setup entity schema infrastructure

**Tasks:**
1. Create 6 database tables
2. Create migration file
3. Seed 5 core entities (Customer, Vendor, GL, Journal, Item)
4. Create entity/sub-entity CRUD APIs (6 endpoints)

**Deliverables:**
- ✅ Migration file
- ✅ Entity definition models
- ✅ Basic CRUD endpoints
- ✅ Seed data script

---

### **Phase 2: Schema Profiling (Days 4-6)**

**Goal:** Auto-discover schema from uploaded files

**Tasks:**
1. Create DatasetProfilingService
2. Implement pandas-based schema discovery
3. Store discovered schema in database
4. Create profiling API endpoints (3 endpoints)

**Deliverables:**
- ✅ ProfilingService
- ✅ Schema discovery logic
- ✅ Profiling endpoints
- ✅ Dataset schema model

**Sample Code:**
```python
def discover_schema(file_path: str) -> Dict:
    df = pd.read_csv(file_path)
    schema = []
    
    for column in df.columns:
        schema.append({
            "column_name": column,
            "data_type": infer_type(df[column]),
            "nullable": df[column].isnull().any(),
            "unique_values": df[column].nunique(),
            "sample_values": df[column].head(5).tolist()
        })
    
    return schema
```

---

### **Phase 3: Schema Validation (Days 7-9)**

**Goal:** Compare source vs target schema and validate

**Tasks:**
1. Create SchemaValidationService
2. Implement required field checking
3. Implement field mapping suggestions (fuzzy matching)
4. Create validation API endpoints (3 endpoints)
5. Store validation results

**Deliverables:**
- ✅ ValidationService
- ✅ Field mapping algorithm
- ✅ Validation endpoints
- ✅ Validation result model

**Sample Code:**
```python
def validate_schema(source_schema, target_schema):
    results = {
        "required_fields_check": check_required_fields(),
        "missing_fields": find_missing_fields(),
        "extra_fields": find_extra_fields(),
        "field_mappings": suggest_mappings(),
        "validation_status": determine_status()
    }
    return results
```

---

### **Phase 4: Integration & UI (Day 10)**

**Goal:** Integrate with existing workflow

**Tasks:**
1. Update Dataset upload to trigger profiling
2. Auto-validate after profiling
3. Update Dataset status based on validation
4. Create UI screens (optional - can be later)

**Deliverables:**
- ✅ Integrated workflow
- ✅ Auto-trigger profiling
- ✅ Auto-trigger validation
- ✅ Dataset status updates

---

## 📝 **Updated Happy Path (with Schema Validation)**

### **Current Happy Path (18 steps):**
```
1. Create Project → 2. Create Wave → 3. Create Batch → 
4. Upload Dataset → 5. Create Oracle Config → ... → 18. Sign-off
```

### **New Happy Path (21 steps):**
```
1. Create Project
2. Create Wave
3. Create Batch
4. Upload Dataset + Tag (Entity/Sub-Entity) ⬅️ NEW
5. Auto-Profile Schema ⬅️ NEW
6. Validate Schema ⬅️ NEW
7. Review Validation Results ⬅️ NEW (if failed)
8. Accept Field Mappings ⬅️ NEW
9. Mark as Qualified ⬅️ NEW
10. Create Oracle Config
11. Create Template
... (rest same)
```

---

## 🎯 **Recommended Approach**

### **Week 1: Quick Win**

**Focus:** Get basic validation working

**Deliverables:**
1. ✅ Database tables + migration
2. ✅ Seed 3 entities (Customer, Vendor, GL)
3. ✅ Basic profiling (column names + types)
4. ✅ Simple validation (required fields check)

**Result:** Can validate if file has required columns

---

### **Week 2: Enhanced Features**

**Focus:** Add intelligent features

**Deliverables:**
1. ✅ Field mapping suggestions (fuzzy match)
2. ✅ Data type validation
3. ✅ Accept/reject mappings
4. ✅ Qualification decision

**Result:** Full schema validation with AI-assisted mapping

---

## 🔧 **Sample Entity Schema**

### **Customer Entity Definition**

```json
{
  "entity_code": "CUSTOMER",
  "entity_name": "Customer Master",
  "oracle_object": "HZ_PARTIES",
  "required_fields": [
    {
      "field_name": "party_name",
      "field_label": "Customer Name",
      "data_type": "STRING",
      "max_length": 360,
      "is_required": true,
      "oracle_column": "PARTY_NAME",
      "oracle_table": "HZ_PARTIES",
      "validation_rules": {
        "min_length": 1,
        "pattern": "^[A-Za-z0-9\\s\\-\\.,'&]+$"
      },
      "example_values": ["ABC Corporation", "XYZ Ltd"],
      "aliases": ["customer_name", "cust_name", "party_name", "company_name"]
    },
    {
      "field_name": "party_number",
      "field_label": "Customer Number",
      "data_type": "STRING",
      "max_length": 30,
      "is_required": true,
      "is_unique": true,
      "oracle_column": "PARTY_NUMBER",
      "validation_rules": {
        "pattern": "^[A-Z0-9\\-]+$"
      },
      "example_values": ["CUST-001", "C12345"],
      "aliases": ["customer_number", "cust_num", "account_number"]
    },
    {
      "field_name": "party_type",
      "field_label": "Party Type",
      "data_type": "STRING",
      "is_required": true,
      "allowed_values": ["ORGANIZATION", "PERSON"],
      "oracle_column": "PARTY_TYPE",
      "example_values": ["ORGANIZATION"]
    }
  ],
  "optional_fields": [
    {
      "field_name": "tax_reference",
      "field_label": "Tax ID",
      "data_type": "STRING",
      "max_length": 50,
      "aliases": ["tax_id", "vat_number", "ein"]
    }
  ]
}
```

---

## 📚 **API Examples**

### **1. Upload & Tag Dataset**

```bash
POST /api/v1/datasets

{
  "project_id": "uuid",
  "wave_id": "uuid",
  "entity_code": "CUSTOMER",
  "sub_entity_code": "ADDRESSES",
  "file_name": "customer_addresses.csv",
  "file_content": "base64..."
}

Response:
{
  "dataset_id": "uuid",
  "status": "PROFILING",
  "message": "File uploaded, schema profiling started"
}
```

### **2. Get Validation Results**

```bash
GET /api/v1/datasets/{dataset_id}/validation-results

Response:
{
  "validation_status": "QUALIFIED_WITH_WARNINGS",
  "is_qualified": true,
  "required_fields_check": {
    "total": 5,
    "present": 5,
    "missing": 0
  },
  "missing_fields": [],
  "extra_fields": ["legacy_id"],
  "field_mappings": [
    {
      "source": "addr_line1",
      "target": "address_line1",
      "confidence": 0.92,
      "reason": "FUZZY_MATCH",
      "is_accepted": false
    }
  ],
  "validation_messages": [
    {
      "level": "INFO",
      "message": "Extra field 'legacy_id' will be ignored"
    }
  ]
}
```

### **3. Accept Field Mapping**

```bash
POST /api/v1/validation-results/{validation_id}/accept-mapping

{
  "source_column": "addr_line1",
  "target_field": "address_line1"
}

Response:
{
  "mapping_id": "uuid",
  "is_accepted": true,
  "message": "Mapping accepted"
}
```

---

## 🎯 **Success Criteria**

After implementation, you should be able to:

1. ✅ Upload a file and auto-tag with Entity/Sub-Entity
2. ✅ Auto-discover file schema (columns, types)
3. ✅ Compare against target entity schema
4. ✅ Get validation report showing:
   - Required fields: present/missing
   - Extra fields identified
   - Field mapping suggestions
5. ✅ Accept/reject suggested mappings
6. ✅ Qualify file as:
   - ✅ QUALIFIED (ready to process)
   - ⚠️ QUALIFIED_WITH_WARNINGS (can process with warnings)
   - ❌ FAILED (cannot process - missing required fields)

---

## 🤔 **Questions for You**

Before we start implementation, please confirm:

1. **Entities Priority:** Which 3-5 entities to support first?
   - Suggestion: Customer, Vendor, GL Account, Item, Journal

2. **Validation Strictness:** Strict or Flexible?
   - Suggestion: Flexible for Phase 1, then add Strict mode

3. **Field Mapping:** Automated, Semi-Automated, or Manual?
   - Suggestion: Automated with user review

4. **Timeline:** 2 weeks for full implementation OK?
   - Week 1: Foundation + Profiling
   - Week 2: Validation + Integration

5. **Integration:** Should this be Day 10, or separate module?
   - Suggestion: Separate module, integrate later

---

## 📦 **Next Steps**

**Once you confirm decisions above:**

1. I'll create the database migration (6 tables)
2. I'll create the models and schemas
3. I'll implement the profiling service
4. I'll implement the validation service
5. I'll create the API endpoints
6. I'll create seed data for common entities

**Estimated Time: 2 weeks for complete implementation**

---

**This will transform your data conversion from "hope it works" to "guaranteed valid data"!** 🎯
