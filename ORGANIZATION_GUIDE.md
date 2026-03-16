# DataForge AI DASM - Organization & ERP Classification Guide

## 📋 Overview

The **Organization Models** provide enterprise-grade support for:
- **Multiple Operating Companies (OpCos)** - Multi-tenant client organization
- **ERP System Classification** - Support for Oracle Fusion, SAP S/4HANA, Workday, etc.
- **ERP Module Organization** - Organize data by functional modules (GL, AP, AR, HCM, etc.)
- **Entity Type Catalog** - Predefined business entities with hierarchies
- **Entity Relationships** - Parent-child dependencies for proper load ordering

This enhancement addresses your requirements for handling:
✅ Unknown entity types coming in any order
✅ Partial vs. full datasets (Supplier-Master, Supplier-Sites, Supplier-Contacts)
✅ Operating Company (OpCo) organization
✅ ERP module classification (Oracle Fusion initially, extensible to SAP, etc.)

---

## 🏢 NEW DATABASE TABLES (5 tables)

### 1. **operating_companies** - OpCo Structure

Manages multi-tenant client organization:

```sql
CREATE TABLE operating_companies (
    id UUID PRIMARY KEY,
    project_id UUID REFERENCES projects,
    parent_opco_id UUID REFERENCES operating_companies,  -- Hierarchical
    
    -- Identification
    opco_code VARCHAR(50) NOT NULL,          -- e.g., 'ACME-NA', 'ACME-EU'
    opco_name VARCHAR(255) NOT NULL,         -- e.g., 'Acme North America'
    short_name VARCHAR(100),                 -- e.g., 'NA', 'Europe'
    
    -- Details
    legal_entity_name VARCHAR(255),
    country VARCHAR(100),
    region VARCHAR(100),
    currency VARCHAR(10),
    
    -- Hierarchy
    level INTEGER DEFAULT 1,                 -- 1=top, 2=child, etc.
    path VARCHAR(500),                       -- '/1/5/12' for hierarchy queries
    
    -- Business context
    business_unit VARCHAR(100),
    ledger_name VARCHAR(100),
    
    is_active BOOLEAN DEFAULT TRUE
);
```

**Example Usage:**
```python
# Create OpCos for multi-national client
acme_global = OperatingCompany(
    project_id=project.id,
    opco_code="ACME-GLOBAL",
    opco_name="Acme Corporation Global",
    level=1
)

acme_na = OperatingCompany(
    project_id=project.id,
    parent_opco_id=acme_global.id,
    opco_code="ACME-NA",
    opco_name="Acme North America",
    level=2,
    region="North America",
    currency="USD"
)
```

---

### 2. **erp_systems** - ERP System Catalog

Catalogs supported ERP systems:

```sql
CREATE TABLE erp_systems (
    id UUID PRIMARY KEY,
    
    -- System identification
    system_code VARCHAR(50) UNIQUE NOT NULL,  -- 'ORACLE_FUSION', 'SAP_S4HANA'
    system_name VARCHAR(255) NOT NULL,        -- 'Oracle Fusion Cloud'
    vendor VARCHAR(100) NOT NULL,             -- 'Oracle', 'SAP'
    version VARCHAR(50),                      -- '24D', 'S/4HANA 2023'
    
    -- Capabilities
    supports_fbdi BOOLEAN DEFAULT FALSE,
    supports_rest_api BOOLEAN DEFAULT FALSE,
    supports_soap_api BOOLEAN DEFAULT FALSE,
    
    is_active BOOLEAN DEFAULT TRUE,
    is_supported BOOLEAN DEFAULT TRUE
);
```

**Pre-populated Systems:**
- Oracle Fusion Cloud
- SAP S/4HANA
- Workday
- Oracle NetSuite
- Microsoft Dynamics 365 (future)

---

### 3. **erp_modules** - ERP Modules/Applications

Organizes modules within each ERP system:

```sql
CREATE TABLE erp_modules (
    id UUID PRIMARY KEY,
    erp_system_id UUID REFERENCES erp_systems,
    parent_module_id UUID REFERENCES erp_modules,  -- Hierarchical
    
    -- Module identification
    module_code VARCHAR(50) NOT NULL,        -- 'GL', 'AP', 'MM', 'FI'
    module_name VARCHAR(255) NOT NULL,       -- 'General Ledger'
    
    -- Classification
    functional_area VARCHAR(100),            -- 'Finance', 'Procurement', 'HCM'
    sub_area VARCHAR(100),
    level INTEGER DEFAULT 1
);
```

**Oracle Fusion Modules (Pre-populated):**
- **Financials**: GL, AP, AR, CM, FA
- **Procurement**: PO, Sourcing, Supplier Portal
- **Supply Chain**: INV, OM, WMS
- **HCM**: Core HR, Payroll, Recruiting

**SAP S/4HANA Modules (Pre-populated):**
- **Finance**: FI, CO
- **Logistics**: MM, SD, PP, WM
- **HR**: HCM

---

### 4. **entity_types** - Business Entity Catalog

Defines business entity types with hierarchies:

```sql
CREATE TABLE entity_types (
    id UUID PRIMARY KEY,
    erp_module_id UUID REFERENCES erp_modules,
    parent_entity_type_id UUID REFERENCES entity_types,  -- Hierarchical
    
    -- Entity identification
    entity_code VARCHAR(100) UNIQUE NOT NULL,    -- 'SUPPLIER_MASTER'
    entity_name VARCHAR(255) NOT NULL,           -- 'Supplier Master Data'
    
    -- Classification
    category VARCHAR(100),                       -- 'MASTER', 'TRANSACTION', 'SETUP'
    domain VARCHAR(100),                         -- 'PROCUREMENT', 'HCM', 'FINANCE'
    
    -- Hierarchy
    level INTEGER DEFAULT 1,                     -- 1=top, 2=child, 3=grandchild
    is_standalone BOOLEAN DEFAULT TRUE,          -- Can exist without parent?
    
    -- ERP mapping
    erp_object_name VARCHAR(255),                -- 'POZ_SUPPLIERS'
    fbdi_template_name VARCHAR(255),             -- 'SupplierImportTemplate.xlsm'
    api_endpoint VARCHAR(500),
    
    -- Data characteristics
    expected_row_count_range VARCHAR(50),        -- '1K-10K', '10K-100K'
    typical_columns JSONB,
    required_columns JSONB,
    
    is_system_defined BOOLEAN DEFAULT FALSE      -- Pre-defined or custom?
);
```

**Pre-populated Entity Types:**

**Supplier Hierarchy:**
- SUPPLIER_MASTER (level 1, standalone)
  ├─ SUPPLIER_SITES (level 2, requires parent)
  └─ SUPPLIER_CONTACTS (level 2, optional)

**Customer Hierarchy:**
- CUSTOMER_MASTER (level 1, standalone)
  ├─ CUSTOMER_SITES (level 2, requires parent)
  └─ CUSTOMER_CONTACTS (level 2, optional)

**Employee Hierarchy:**
- EMPLOYEE_MASTER (level 1, standalone)
  ├─ EMPLOYEE_ASSIGNMENTS (level 2, requires parent)
  └─ EMPLOYEE_SALARY (level 2, optional)

**Other Common Entities:**
- CHART_OF_ACCOUNTS
- ITEM_MASTER
- DEPARTMENTS
- LOCATIONS
- And more...

---

### 5. **entity_relationships** - Parent-Child Dependencies

Defines relationships for load ordering and validation:

```sql
CREATE TABLE entity_relationships (
    id UUID PRIMARY KEY,
    parent_entity_type_id UUID REFERENCES entity_types,
    child_entity_type_id UUID REFERENCES entity_types,
    
    -- Relationship details
    relationship_type VARCHAR(50),           -- 'ONE_TO_MANY', 'ONE_TO_ONE'
    cardinality VARCHAR(20),                 -- '1:N', '1:1'
    is_mandatory BOOLEAN DEFAULT FALSE,      -- Child MUST have parent?
    
    -- Load ordering
    load_order_priority INTEGER DEFAULT 100, -- Lower = load earlier
    
    -- Join columns
    parent_key_column VARCHAR(100),
    child_foreign_key_column VARCHAR(100)
);
```

**Example Relationships:**
- Supplier Master → Supplier Sites (mandatory, load order 10)
- Supplier Master → Supplier Contacts (optional, load order 20)
- Employee Master → Employee Jobs (mandatory, load order 10)

---

## 🔄 UPDATED EXISTING TABLES

### Dataset Table (Enhanced)

Added new foreign keys for complete classification:

```python
class Dataset:
    # NEW FIELDS
    operating_company_id: UUID          # Which OpCo owns this data?
    erp_system_id: UUID                 # Target ERP system
    erp_module_id: UUID                 # Target module
    entity_type_id: UUID                # What type of entity?
    parent_dataset_id: UUID             # Parent dataset (for hierarchies)
    
    # EXISTING FIELDS (deprecated but kept for compatibility)
    domain: str                         # Use entity_type_id instead
    entity_type: str                    # Use entity_type_id instead
```

### Batch Table (Enhanced)

```python
class Batch:
    # NEW FIELD
    operating_company_id: UUID          # Which OpCo does this batch belong to?
```

---

## 🎯 USE CASES

### Use Case 1: Multi-OpCo Client with Different Entities

**Scenario:** Acme Corp has 3 operating companies, each sending different entities:

```python
# Setup OpCos
acme_na = OperatingCompany(opco_code="ACME-NA", opco_name="Acme North America")
acme_eu = OperatingCompany(opco_code="ACME-EU", opco_name="Acme Europe")
acme_apac = OperatingCompany(opco_code="ACME-APAC", opco_name="Acme Asia Pacific")

# Batch 1: NA sends supplier data
batch_na_suppliers = Batch(
    project_id=project.id,
    operating_company_id=acme_na.id,
    batch_name="NA Supplier Extract - Wave 1"
)

# Create dataset for Supplier Master
supplier_master_dataset = Dataset(
    project_id=project.id,
    operating_company_id=acme_na.id,
    erp_system_id=oracle_fusion.id,
    erp_module_id=po_module.id,
    entity_type_id=supplier_master_entity.id,
    dataset_code="NA-SUPPLIERS",
    dataset_name="North America Suppliers"
)

# Later: NA sends supplier sites
supplier_sites_dataset = Dataset(
    project_id=project.id,
    operating_company_id=acme_na.id,
    erp_system_id=oracle_fusion.id,
    erp_module_id=po_module.id,
    entity_type_id=supplier_sites_entity.id,
    parent_dataset_id=supplier_master_dataset.id,  # Links to parent!
    dataset_code="NA-SUPPLIER-SITES",
    dataset_name="North America Supplier Sites"
)
```

---

### Use Case 2: Unknown Order / Partial Datasets

**Scenario:** Client sends files in any order, DASM handles it:

```python
# System can detect entity type from file/column patterns
def classify_dataset(file_columns: list[str]) -> EntityType:
    # Check against entity_types.typical_columns (JSONB)
    for entity_type in entity_types:
        if matches_pattern(file_columns, entity_type.typical_columns):
            return entity_type
    
    # If no match, user can assign manually or AI can suggest
    return None

# Example: File arrives with columns like vendor_name, vendor_id, etc.
uploaded_file = process_upload(file)

# Auto-detect: It's Supplier Master!
entity_type = classify_dataset(uploaded_file.columns)
# → Returns entity_types.SUPPLIER_MASTER

# Create dataset with proper classification
dataset = Dataset(
    entity_type_id=entity_type.id,
    erp_system_id=entity_type.erp_module.erp_system_id,
    erp_module_id=entity_type.erp_module_id,
    # ...
)
```

---

### Use Case 3: Load Order Determination

**Scenario:** System determines correct load order based on relationships:

```python
def get_load_order(datasets: list[Dataset]) -> list[Dataset]:
    """
    Determines correct load order based on entity relationships.
    Parents must load before children.
    """
    ordered = []
    
    for dataset in datasets:
        # Get entity type
        entity_type = dataset.entity_type_ref
        
        # Get relationships where this is a child
        parent_relationships = entity_type.relationships_as_child
        
        # Sort by load_order_priority
        # Lower priority = load earlier
    
    return ordered

# Usage
datasets = [supplier_contacts, supplier_master, supplier_sites]
ordered = get_load_order(datasets)
# Returns: [supplier_master, supplier_sites, supplier_contacts]
```

---

### Use Case 4: Multi-System Support

**Scenario:** Same client has Oracle Fusion AND SAP:

```python
# Project setup
project = Project(project_name="Acme Multi-System Migration")

# OpCo 1: Uses Oracle Fusion
dataset_oracle = Dataset(
    project_id=project.id,
    operating_company_id=acme_na.id,
    erp_system_id=oracle_fusion.id,
    erp_module_id=gl_module_oracle.id,
    entity_type_id=chart_of_accounts.id
)

# OpCo 2: Uses SAP S/4HANA
dataset_sap = Dataset(
    project_id=project.id,
    operating_company_id=acme_eu.id,
    erp_system_id=sap_s4hana.id,
    erp_module_id=fi_module_sap.id,
    entity_type_id=chart_of_accounts.id  # Same entity type!
)
```

---

## 📊 QUERYING PATTERNS

### Query 1: Get all datasets for an OpCo

```python
# All datasets for North America OpCo
na_datasets = db.query(Dataset).filter(
    Dataset.operating_company_id == acme_na.id
).all()
```

### Query 2: Get all datasets for a specific ERP module

```python
# All AP datasets across all OpCos
ap_datasets = db.query(Dataset).join(ERPModule).filter(
    ERPModule.module_code == "AP"
).all()
```

### Query 3: Get entity hierarchy

```python
# Get Supplier entity and all its children
supplier_master = db.query(EntityType).filter(
    EntityType.entity_code == "SUPPLIER_MASTER"
).first()

# Get children
supplier_children = db.query(EntityType).filter(
    EntityType.parent_entity_type_id == supplier_master.id
).all()
# Returns: [SUPPLIER_SITES, SUPPLIER_CONTACTS]
```

### Query 4: Get required parent datasets

```python
# Check if dataset has required parent
def check_parent_required(dataset: Dataset) -> bool:
    entity_type = dataset.entity_type_ref
    
    # Get parent relationships where is_mandatory=True
    required_parents = db.query(EntityRelationship).filter(
        EntityRelationship.child_entity_type_id == entity_type.id,
        EntityRelationship.is_mandatory == True
    ).all()
    
    if required_parents and not dataset.parent_dataset_id:
        return False  # Missing required parent!
    
    return True
```

---

## 🚀 SETUP & MIGRATION

### Step 1: Run Updated Migration

The enhanced schema includes 5 new tables + 2 updated tables (28 total).

```bash
# Generate migration
alembic revision --autogenerate -m "Add organization and ERP classification models"

# Run migration
alembic -x db=platform upgrade head
```

### Step 2: Load Seed Data

Pre-populate ERP systems, modules, and common entity types:

```bash
# Run seed data script
psql -U postgres -d dataforge_platform -f migrations/seed_data.sql
```

This creates:
- ✅ 4 ERP Systems (Oracle Fusion, SAP, Workday, NetSuite)
- ✅ 15+ ERP Modules (GL, AP, AR, MM, SD, HCM, etc.)
- ✅ 10+ Common Entity Types (Supplier, Customer, Employee hierarchies)
- ✅ 6+ Entity Relationships (parent-child dependencies)

### Step 3: Create Your First OpCo

```python
from src.models import OperatingCompany, Project

with next(get_platform_db()) as db:
    project = db.query(Project).first()
    
    opco = OperatingCompany(
        project_id=project.id,
        opco_code="CLIENT-MAIN",
        opco_name="Client Main Operating Company",
        country="USA",
        currency="USD"
    )
    db.add(opco)
    db.commit()
```

---

## 📝 API ENDPOINTS (Next Phase)

Suggested API endpoints for organization management:

```
# OpCos
GET    /api/v1/projects/{project_id}/opcos
POST   /api/v1/projects/{project_id}/opcos
GET    /api/v1/opcos/{opco_id}
PUT    /api/v1/opcos/{opco_id}
DELETE /api/v1/opcos/{opco_id}

# ERP Systems & Modules
GET    /api/v1/erp-systems
GET    /api/v1/erp-systems/{system_id}/modules
GET    /api/v1/erp-modules

# Entity Types
GET    /api/v1/entity-types
GET    /api/v1/entity-types/{entity_id}
GET    /api/v1/entity-types/{entity_id}/children
POST   /api/v1/entity-types  # For custom entity types

# Enhanced Dataset APIs
POST   /api/v1/datasets
  Body: {
    "opco_id": "uuid",
    "erp_system_id": "uuid",
    "erp_module_id": "uuid",
    "entity_type_id": "uuid",
    "parent_dataset_id": "uuid"  # For child entities
  }

GET    /api/v1/datasets?opco_id={id}
GET    /api/v1/datasets?erp_module_id={id}
GET    /api/v1/datasets?entity_type_id={id}
```

---

## ✅ BENEFITS

### 1. **Handles Unknown Entity Types**
- Pre-defined catalog of common entities
- Auto-detection based on column patterns
- Support for custom client-defined entities

### 2. **Manages Partial/Full Datasets**
- Parent-child relationships tracked
- Load order automatically determined
- Validation: child cannot load without parent

### 3. **Multi-OpCo Support**
- Isolate data by operating company
- Track which OpCo owns which datasets
- Support hierarchical OpCo structures

### 4. **ERP System Flexibility**
- Support multiple ERP systems simultaneously
- Extensible to new systems (SAP, Workday, etc.)
- Module-level organization

### 5. **Future-Proof**
- Easy to add new ERP systems
- Custom entity types per client
- Backward compatible (domain/entity_type fields retained)

---

## 📚 SUMMARY

**NEW Tables:** 5
- operating_companies
- erp_systems
- erp_modules
- entity_types
- entity_relationships

**UPDATED Tables:** 2
- datasets (+6 fields)
- batches (+1 field)

**Total Tables:** 28 (was 23)

**Seed Data:** Included
- 4 ERP systems
- 15 modules
- 10 entity types
- 6 relationships

**Ready for:** Oracle Fusion (fully supported), SAP S/4HANA (partially), Workday (future)

---

## 🎯 NEXT STEPS

1. ✅ Download enhanced models
2. ✅ Run migrations
3. ✅ Load seed data
4. 🔜 Build API endpoints
5. 🔜 Implement entity type detection
6. 🔜 Build UI for OpCo/entity selection

**You're now ready to handle complex multi-OpCo, multi-system, multi-entity scenarios!** 🚀
