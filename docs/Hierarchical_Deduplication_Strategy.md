# Hierarchical Deduplication Strategy - Advanced Enterprise Approach

**Version:** 2.5 - Intelligent Hierarchical Deduplication  
**Status:** 🔮 FUTURE RELEASE - Phase 3 / Q2 2025  
**Last Updated:** December 29, 2025

---

## 🎯 Core Principle: Not All Duplicates Should Merge

### The Problem

Traditional deduplication assumes: **Duplicate = Merge**

But in hierarchical data structures:
- **Duplicate Parent ≠ Always Merge**
- **Duplicate Child ≠ Always Duplicate**
- **Same Name + Different Details = Could Be Legitimate Multiple Records**

### The Solution: Intelligent Hierarchical Deduplication

DataForge AI implements **context-aware deduplication** that understands:
1. **Entity hierarchy** (Header → Sites → Contacts → Bank Accounts)
2. **Parent-child relationships**
3. **When to merge** vs **when to link**
4. **When to keep separate** records

---

## 📊 Deduplication Action Types

### 1. MERGE (Combine into Golden Record)

**When:** True duplicate entities that represent the same logical record

**Example:**
```
Record 1: Supplier "Acme Corporation", Address "123 Main St, NY"
Record 2: Supplier "ACME CORP", Address "123 Main Street, New York"

Action: MERGE → Create golden record "Acme Corporation"
Reason: Same supplier, same location, just different formatting
```

### 2. LINK (Consolidate Parent, Keep Children)

**When:** Duplicate parent records with legitimate different child records

**Example:**
```
Record 1: Supplier "Acme Corporation"
  └─ Site 1: "123 Main St, New York, NY"

Record 2: Supplier "ACME CORP"
  └─ Site 2: "456 Oak Ave, Los Angeles, CA"

Action: LINK
  1. Merge parent: Create golden supplier "Acme Corporation"
  2. Keep both sites: Reassign both to golden supplier
  3. Result: ONE supplier with TWO legitimate sites
```

### 3. FLAG_FOR_REVIEW (Uncertain Case)

**When:** Similarity exists but confidence < threshold

**Example:**
```
Record 1: Supplier "Acme Corporation", Tax ID "12-3456789"
Record 2: Supplier "Acme Corp", Tax ID "98-7654321"

Action: FLAG_FOR_REVIEW
Reason: Similar name but different tax IDs - could be:
  - Same company (tax ID error)
  - Different legal entities (subsidiaries)
  - Completely different companies
→ Needs human review
```

### 4. KEEP_SEPARATE (Not a Duplicate)

**When:** Similar but legitimately different records

**Example:**
```
Record 1: Supplier "Acme Corporation - East Coast"
Record 2: Supplier "Acme Corporation - West Coast"

Action: KEEP_SEPARATE
Reason: Different divisions/operating units, should remain separate
```

---

## 🏗️ Hierarchical Entity Structure

### Supplier Entity Hierarchy

```
SUPPLIER (Entity Type)
│
├── SUPPLIER_HEADER (Sub-Type)
│   ├── Dedupe Strategy: MERGE or LINK
│   ├── Match Keys: supplier_number, tax_id, d_u_n_s_number
│   └── Fuzzy Keys: supplier_name, legal_entity_name
│
├── SUPPLIER_SITES (Sub-Type) ← Child of HEADER
│   ├── Dedupe Strategy: LINK_TO_PARENT (usually NOT merge)
│   ├── Match Keys: parent_supplier + address
│   └── Rule: Different addresses = Different sites (NOT duplicates)
│
├── SUPPLIER_CONTACTS (Sub-Type) ← Child of HEADER/SITE
│   ├── Dedupe Strategy: MERGE_WITHIN_PARENT
│   ├── Match Keys: parent_supplier + email
│   └── Rule: Same contact across sites → Keep separate per site
│
├── SUPPLIER_BANK_ACCOUNTS (Sub-Type) ← Child of HEADER
│   ├── Dedupe Strategy: MERGE_WITHIN_PARENT
│   ├── Match Keys: parent_supplier + account_number
│   └── Rule: Same account = Merge, Different accounts = Keep separate
│
└── SUPPLIER_SITE_ASSIGNMENTS (Sub-Type) ← Child of SITE
    ├── Dedupe Strategy: MERGE_WITHIN_SITE
    ├── Match Keys: parent_site + operating_unit
    └── Rule: Same OU assignment = Merge, Different OU = Keep separate
```

---

## 📋 Deduplication Strategy Matrix

### By Entity Sub-Type

| Sub-Type | Primary Strategy | Secondary Strategy | Keep Separate When |
|----------|------------------|--------------------|--------------------|
| **SUPPLIER_HEADER** | MERGE | LINK | Different legal entities |
| **SUPPLIER_SITES** | LINK_TO_PARENT | KEEP_SEPARATE | Different addresses (legitimate sites) |
| **SUPPLIER_CONTACTS** | LINK_TO_SITE | MERGE_WITHIN_PARENT | Different roles at same site |
| **SUPPLIER_BANK_ACCOUNTS** | MERGE_WITHIN_PARENT | KEEP_SEPARATE | Different banks/accounts |
| **SUPPLIER_SITE_ASSIGNMENTS** | MERGE_WITHIN_SITE | KEEP_SEPARATE | Different operating units |

### By Match Confidence

| Confidence Score | Action | Approval Required |
|------------------|--------|-------------------|
| **95-100%** | Auto-MERGE | No (logged) |
| **85-94%** | LINK (consolidate parent) | Yes (data steward) |
| **70-84%** | FLAG_FOR_REVIEW | Yes (manual review) |
| **< 70%** | KEEP_SEPARATE | No (not duplicates) |

---

## 🔍 Real-World Scenarios

### Scenario 1: Duplicate Supplier, Multiple Legitimate Sites

**Input Data:**
```
Record 1:
  supplier_number: "SUPP-001"
  supplier_name: "Acme Corporation"
  tax_id: "12-3456789"
  site_address: "123 Main St, New York, NY 10001"
  site_code: "NY-MAIN"

Record 2:
  supplier_number: "ACME-01"
  supplier_name: "ACME CORP"
  tax_id: "12-3456789"
  site_address: "456 Oak Ave, Los Angeles, CA 90001"
  site_code: "CA-WEST"
```

**Analysis:**
- ✅ Supplier headers are duplicates (same tax_id, similar names)
- ❌ Sites are NOT duplicates (different addresses, different locations)

**Action: LINK**

**Process:**
1. **Identify duplicate supplier headers:**
   - Match confidence: 98%
   - Match reason: Exact tax_id + fuzzy name match

2. **Create golden supplier header:**
   ```
   golden_supplier_id: "SUPP-GOLD-001"
   supplier_number: "SUPP-001"  (from Record 1 - most validated)
   supplier_name: "Acme Corporation"  (from Record 1 - most complete)
   tax_id: "12-3456789"
   ```

3. **Link both sites to golden supplier:**
   ```
   Site 1:
     site_id: "SITE-001"
     parent_supplier_id: "SUPP-GOLD-001"  ← Linked
     site_address: "123 Main St, New York, NY 10001"
     site_code: "NY-MAIN"
     
   Site 2:
     site_id: "SITE-002"
     parent_supplier_id: "SUPP-GOLD-001"  ← Linked
     site_address: "456 Oak Ave, Los Angeles, CA 90001"
     site_code: "CA-WEST"
   ```

**Result:**
```
✓ 1 Golden Supplier Record (merged from 2)
✓ 2 Site Records (kept separate, linked to golden supplier)
```

**Database State:**
```sql
-- Suppliers table
INSERT INTO suppliers VALUES 
('SUPP-GOLD-001', 'SUPP-001', 'Acme Corporation', '12-3456789', ...);

-- Supplier Sites table
INSERT INTO supplier_sites VALUES
('SITE-001', 'SUPP-GOLD-001', 'NY-MAIN', '123 Main St, New York, NY 10001', ...),
('SITE-002', 'SUPP-GOLD-001', 'CA-WEST', '456 Oak Ave, Los Angeles, CA 90001', ...);

-- Deduplication Audit
INSERT INTO duplicate_groups VALUES
('DUP-GRP-001', 'SUPPLIER_HEADER', 'LINK', 
 '["REC-001", "REC-002"]', 'SUPP-GOLD-001', ...);
```

---

### Scenario 2: Duplicate Supplier, Duplicate Site

**Input Data:**
```
Record 1:
  supplier_name: "Acme Corporation"
  site_address: "123 Main Street, New York, NY 10001"
  site_phone: "(212) 555-1234"

Record 2:
  supplier_name: "ACME CORP"
  site_address: "123 Main St, NY, NY 10001"
  site_phone: "212-555-1234"
```

**Analysis:**
- ✅ Supplier headers are duplicates
- ✅ Sites are duplicates (same address, just formatted differently)

**Action: MERGE (Both Levels)**

**Process:**
1. **Merge supplier headers** → Create golden supplier
2. **Merge sites** → Create golden site
3. **Link golden site to golden supplier**

**Result:**
```
✓ 1 Golden Supplier Record
✓ 1 Golden Site Record
```

---

### Scenario 3: Same Supplier Name, Different Entities

**Input Data:**
```
Record 1:
  supplier_name: "Acme Corporation"
  tax_id: "12-3456789"
  d_u_n_s: "001234567"
  legal_entity: "Acme Corp Delaware"
  country: "US"

Record 2:
  supplier_name: "Acme Corporation"
  tax_id: "GB-987654321"
  d_u_n_s: "009876543"
  legal_entity: "Acme Corp UK Ltd"
  country: "GB"
```

**Analysis:**
- ⚠️ Same supplier name BUT:
  - Different tax IDs
  - Different D-U-N-S numbers
  - Different legal entities
  - Different countries

**Action: KEEP_SEPARATE**

**Reason:** These are two distinct legal entities, not duplicates

**Result:**
```
✓ 2 Separate Supplier Records (US entity, UK entity)
✓ No merge, no link
```

---

### Scenario 4: Duplicate Supplier, Some Duplicate Contacts

**Input Data:**
```
Record 1:
  supplier_name: "Acme Corporation"
  contact_name: "John Smith"
  contact_email: "john.smith@acme.com"
  contact_role: "Primary Contact"

Record 2:
  supplier_name: "ACME CORP"
  contact_name: "John Smith"
  contact_email: "john.smith@acme.com"
  contact_role: "Billing Contact"

Record 3:
  supplier_name: "ACME CORP"
  contact_name: "Jane Doe"
  contact_email: "jane.doe@acme.com"
  contact_role: "Technical Contact"
```

**Analysis:**
- ✅ Supplier headers are duplicates
- ✅ Contacts 1 & 2 are same person (same email)
- ❌ Contact 3 is different person

**Action: LINK + MERGE_CONTACTS**

**Process:**
1. **Merge supplier headers** → Golden supplier
2. **Merge duplicate contacts** (John Smith appears twice)
3. **Keep separate contact** (Jane Doe is unique)

**Result:**
```
✓ 1 Golden Supplier Record
✓ 2 Contact Records:
  - John Smith (merged from 2 records, roles combined)
  - Jane Doe (kept as-is)
```

---

## 🎯 Deduplication Rules Engine

### Rule Definition Structure

```json
{
  "dedupe_ruleset_id": "SUPP-DEDUPE-V1",
  "entity_type": "SUPPLIER",
  "rules": [
    {
      "rule_id": "SUPP-HEADER-001",
      "sub_type": "SUPPLIER_HEADER",
      "strategy": "MERGE",
      "match_criteria": {
        "deterministic": [
          {
            "fields": ["supplier_number"],
            "condition": "exact_match",
            "weight": 1.0,
            "action_if_match": "auto_merge"
          },
          {
            "fields": ["tax_id"],
            "condition": "exact_match",
            "weight": 0.95,
            "action_if_match": "high_confidence_merge"
          }
        ],
        "fuzzy": [
          {
            "fields": ["supplier_name", "address"],
            "algorithm": "levenshtein",
            "threshold": 0.85,
            "weight": 0.75,
            "action_if_match": "flag_for_review"
          }
        ]
      },
      "survivorship": {
        "supplier_number": "most_validated",
        "supplier_name": "most_complete",
        "tax_id": "most_validated",
        "address": "most_recent"
      }
    },
    {
      "rule_id": "SUPP-SITE-001",
      "sub_type": "SUPPLIER_SITES",
      "strategy": "LINK_TO_PARENT",
      "match_criteria": {
        "parent_first": true,
        "parent_match_required": true,
        "child_matching": {
          "fields": ["address_line1", "city", "postal_code"],
          "condition": "fuzzy_match",
          "threshold": 0.90,
          "action_if_match": "merge_sites",
          "action_if_no_match": "keep_separate_link_to_golden_parent"
        }
      },
      "rules": [
        "If parent suppliers are duplicates → Merge parents",
        "If sites have same address → Merge sites",
        "If sites have different addresses → Keep separate, link to golden parent",
        "NEVER merge sites with different addresses"
      ]
    },
    {
      "rule_id": "SUPP-CONTACT-001",
      "sub_type": "SUPPLIER_CONTACTS",
      "strategy": "LINK_TO_SITE",
      "match_criteria": {
        "parent_first": true,
        "site_context_aware": true,
        "child_matching": {
          "fields": ["email"],
          "condition": "exact_match",
          "action_if_match": "merge_contacts_combine_roles",
          "action_if_no_match": "keep_separate"
        }
      },
      "survivorship": {
        "contact_name": "most_recent",
        "phone": "most_complete",
        "email": "most_validated",
        "roles": "combine_all_unique"
      }
    }
  ]
}
```

---

## 📊 Deduplication Process Flow (Hierarchical)

```
╔═══════════════════════════════════════════════════════════════════════════╗
║            HIERARCHICAL DEDUPLICATION PROCESS FLOW                        ║
╚═══════════════════════════════════════════════════════════════════════════╝

STEP 1: DEDUPE PARENT ENTITIES (SUPPLIER_HEADER)
┌─────────────────────────────────────────────────────────────────────────┐
│  Input: 5,000 supplier header records                                   │
│                                                                          │
│  Process:                                                                │
│  • Apply deterministic matching (supplier_number, tax_id)               │
│  • Apply fuzzy matching (supplier_name, address)                        │
│  • Calculate confidence scores                                           │
│                                                                          │
│  Output:                                                                 │
│  • 150 duplicate groups identified                                      │
│  • 120 auto-merge (confidence > 95%)                                    │
│  • 30 flag for review (confidence 70-95%)                               │
│  • Golden records: 4,880 (5,000 - 120 merged)                          │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
STEP 2: RESOLVE PARENT-CHILD RELATIONSHIPS
┌─────────────────────────────────────────────────────────────────────────┐
│  For each golden supplier header:                                       │
│                                                                          │
│  • Find all child records (sites, contacts, bank accounts)              │
│  • Reassign children to golden parent                                   │
│  • Update foreign keys: parent_supplier_id → golden_supplier_id         │
│                                                                          │
│  Example:                                                                │
│    Original Supplier 1 (merged) → 3 sites                               │
│    Original Supplier 2 (merged) → 2 sites                               │
│    Golden Supplier → 5 sites (all reassigned)                           │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
STEP 3: DEDUPE CHILD ENTITIES (SUPPLIER_SITES)
┌─────────────────────────────────────────────────────────────────────────┐
│  Input: All sites now linked to golden suppliers                        │
│                                                                          │
│  Process:                                                                │
│  • Group sites by parent_supplier_id (context-aware)                    │
│  • Within each supplier, check for duplicate sites                      │
│  • Match criteria: address, postal_code                                 │
│                                                                          │
│  Decision Logic:                                                         │
│    IF same_address AND same_parent → MERGE sites                        │
│    IF different_address AND same_parent → KEEP SEPARATE (legitimate)    │
│                                                                          │
│  Output:                                                                 │
│  • 50 duplicate sites identified and merged                             │
│  • 8,000+ sites kept separate (different addresses)                     │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
STEP 4: DEDUPE CONTACTS (WITHIN CONTEXT)
┌─────────────────────────────────────────────────────────────────────────┐
│  Input: Contacts linked to sites/suppliers                              │
│                                                                          │
│  Process:                                                                │
│  • Group contacts by parent_supplier_id + parent_site_id                │
│  • Match on email within same parent context                            │
│  • If same email, different roles → Combine roles                       │
│                                                                          │
│  Example:                                                                │
│    Contact 1: john.smith@acme.com, role: "Primary Contact"             │
│    Contact 2: john.smith@acme.com, role: "Billing Contact"             │
│    Result: john.smith@acme.com, roles: ["Primary", "Billing"]          │
│                                                                          │
│  Output:                                                                 │
│  • 80 duplicate contacts merged (same person, multiple roles)           │
│  • 3,000+ contacts kept separate (different people)                     │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
STEP 5: VALIDATE HIERARCHY INTEGRITY
┌─────────────────────────────────────────────────────────────────────────┐
│  Verification:                                                           │
│  • All child records have valid parent references                       │
│  • No orphaned records                                                   │
│  • Foreign key constraints satisfied                                     │
│  • Load sequence maintained (header → site → contact → bank)            │
│                                                                          │
│  Audit Trail:                                                            │
│  • Log all merge decisions                                               │
│  • Store original record IDs                                             │
│  • Capture reason for each merge/keep decision                          │
│  • Enable rollback if needed                                             │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
STEP 6: GENERATE LOAD FILES (HIERARCHICAL)
┌─────────────────────────────────────────────────────────────────────────┐
│  Output Files (in correct sequence):                                     │
│                                                                          │
│  1. SupplierHeader.csv       → 4,880 records (golden suppliers)         │
│  2. SupplierSite.csv         → 8,000 records (unique sites)             │
│  3. SupplierContact.csv      → 3,000 records (unique contacts)          │
│  4. SupplierBankAccount.csv  → 2,500 records (unique bank accounts)     │
│                                                                          │
│  All files maintain parent-child relationships via keys                  │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 🎯 Decision Matrix: Merge vs Link vs Keep Separate

### Quick Reference Table

| Scenario | Parent Status | Child Status | Action | Result |
|----------|---------------|--------------|--------|--------|
| **1** | Duplicate | N/A | MERGE | 1 golden parent |
| **2** | Duplicate | Same children | MERGE + MERGE | 1 golden parent + merged children |
| **3** | Duplicate | Different children | LINK | 1 golden parent + all children |
| **4** | Duplicate | Some same, some different | LINK + MERGE | 1 golden parent + merged + kept children |
| **5** | Not duplicate | N/A | KEEP_SEPARATE | 2 separate parents |
| **6** | Same parent | Duplicate children | N/A | MERGE children |
| **7** | Same parent | Different children | N/A | KEEP_SEPARATE children |

---

## 📋 Database Schema for Hierarchical Deduplication

### New Tables (Future Phase 3)

```sql
-- Duplicate Groups (Enhanced with Hierarchy)
CREATE TABLE duplicate_groups (
    id UUID PRIMARY KEY,
    entity_type_id UUID REFERENCES entity_types(id),
    entity_sub_type_id UUID REFERENCES entity_sub_types(id),
    
    -- Deduplication action
    dedupe_action VARCHAR(50),  -- MERGE, LINK, KEEP_SEPARATE, FLAG_FOR_REVIEW
    
    -- Golden record
    golden_record_id UUID,
    golden_record_table VARCHAR(200),  -- Which table has the golden record
    
    -- Original records
    original_record_ids JSONB,  -- Array of original record IDs
    
    -- Hierarchy context
    parent_golden_record_id UUID,  -- If child entity, link to parent golden record
    child_dedupe_strategy VARCHAR(50),  -- How to handle children
    
    -- Match details
    match_confidence DECIMAL(5,2),
    match_algorithm VARCHAR(100),
    match_keys JSONB,
    
    -- Audit
    created_at TIMESTAMP DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    reviewed_at TIMESTAMP,
    reviewed_by UUID REFERENCES users(id),
    review_decision VARCHAR(50),
    review_notes TEXT
);

-- Parent-Child Link Tracking
CREATE TABLE dedupe_hierarchy_links (
    id UUID PRIMARY KEY,
    
    -- Parent entity
    parent_duplicate_group_id UUID REFERENCES duplicate_groups(id),
    parent_golden_record_id UUID,
    
    -- Child entity
    child_entity_sub_type_id UUID REFERENCES entity_sub_types(id),
    child_record_id UUID,
    child_record_table VARCHAR(200),
    
    -- Link action
    link_action VARCHAR(50),  -- REASSIGN_TO_GOLDEN_PARENT, MERGE_WITH_SIBLING, KEEP_SEPARATE
    
    -- Audit
    linked_at TIMESTAMP DEFAULT NOW(),
    linked_by VARCHAR(100)
);
```

---

## ✅ Benefits of Hierarchical Deduplication

### Business Benefits
- ✅ **Prevents over-merging** - Keeps legitimate multiple records
- ✅ **Maintains data integrity** - Preserves parent-child relationships
- ✅ **Reduces manual review** - Smart rules handle most cases automatically
- ✅ **Supports complex structures** - Works with multi-level hierarchies
- ✅ **Audit-ready** - Complete log of all decisions

### Technical Benefits
- ✅ **Context-aware matching** - Considers parent context when deduping children
- ✅ **Relationship preservation** - Foreign keys remain valid after deduplication
- ✅ **Load sequence maintained** - Parent → Child order preserved
- ✅ **Reversible operations** - Can unmerge if needed
- ✅ **Configurable rules** - Different strategies per entity sub-type

### Data Quality Benefits
- ✅ **Higher accuracy** - Fewer false positives (incorrect merges)
- ✅ **Better completeness** - All sites/contacts retained
- ✅ **Improved consistency** - One supplier, multiple sites (correct structure)
- ✅ **Reduced errors** - Prevents ERP constraint violations
- ✅ **Quality progression** - 97% → 99% with intelligent dedup

---

## 🔮 Implementation Phases

### Phase 3A: Parent-Level Deduplication (Q2 2025)
- SUPPLIER_HEADER, CUSTOMER_HEADER deduplication
- MERGE strategy implementation
- Golden record creation
- Basic hierarchy awareness

### Phase 3B: Hierarchical Link Strategy (Q2 2025)
- LINK action implementation
- Parent-child reassignment
- Foreign key update automation
- Hierarchy validation

### Phase 3C: Child-Level Context-Aware Dedup (Q3 2025)
- Site, Contact, Bank Account deduplication
- Within-parent-context matching
- Multi-level hierarchy support
- Complex survivorship rules

### Phase 3D: Review & Rollback UI (Q3 2025)
- Manual review interface
- Side-by-side comparison
- Merge/unmerge capabilities
- Audit trail visualization

---

**Document Version:** 2.5  
**Status:** 🔮 FUTURE RELEASE - Comprehensive Hierarchical Dedup Strategy  
**Priority:** HIGH - Critical for enterprise data quality  
**Last Updated:** December 29, 2025
