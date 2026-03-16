---
name: dataforge-hierarchy
description: DataForge AI entity hierarchy and wave assignment architecture. Use when working with projects, waves, OpCos, entities, sub-entities, batches, or files. Triggers on "wave", "opco", "entity assignment", "hierarchy", "batch", "project structure", "scope", or "wave_entity_assignments".
---

# DataForge AI Entity Hierarchy

## The Hierarchy (Top → Bottom)
```
Project
  └── Wave
        ├── OpCo (via wave_opco_assignments)
        └── Entity (via wave_entity_assignments)
              └── Sub-Entity (auto-included via parent_entity_type_id)
                    └── Batch (has wave_id + opco_id + entity_type_id)
                          └── File (via batch_id in file_catalog)
```

## Key Tables & Relationships

### Global Tables (no project_id)
- `entity_types` — 11 seeded rows, level=0 (parent) or level=1 (sub-entity)
- `erp_systems` — Oracle Fusion, SAP, Workday
- `erp_modules` — Modules per ERP system

### Project-Scoped Tables
- `projects` — Top-level container
- `waves` — project_id FK
- `operating_companies` — project_id FK
- `batches` — project_id + wave_id + operating_company_id + entity_type_id

### Junction Tables (Wave-Level Assignment)
- `wave_opco_assignments` — UNIQUE(wave_id, operating_company_id)
- `wave_entity_assignments` — UNIQUE(wave_id, entity_type_id, operating_company_id)

## Seeded Entity Types
| Code | Name | Level | Domain |
|------|------|-------|--------|
| CUSTOMER_MASTER | Customer Master | 0 (parent) | RECEIVABLES |
| CUSTOMER_CONTACTS | Customer Contacts | 1 (sub) | RECEIVABLES |
| CUSTOMER_SITES | Customer Sites | 1 (sub) | RECEIVABLES |
| EMPLOYEE_MASTER | Employee Master | 0 (parent) | HCM |
| EMPLOYEE_ASSIGNMENTS | Employee Assignments | 1 (sub) | HCM |
| ... | ... | ... | ... |

## Validation Rules (Service Layer)
1. **Batch creation**: If wave_id set → entity_type_id must be assigned to that wave
2. **Batch creation**: If opco_id + wave_id set → OpCo must be assigned to wave
3. **Entity assignment**: Only active entity_types can be assigned
4. **OpCo assignment**: Only OpCos from the wave's parent project allowed
5. **Parent entity assigned** → all child sub-entities auto-included (no separate rows needed)
6. **Deletion guard**: Cannot remove entity assignment if batches reference it

## API Endpoints

### Wave-OpCo Assignments
```
GET    /api/v1/waves/{wave_id}/opcos              — List assigned OpCos
POST   /api/v1/waves/{wave_id}/opcos              — Assign OpCo to wave
POST   /api/v1/waves/{wave_id}/opcos/bulk          — Bulk assign
DELETE /api/v1/waves/{wave_id}/opcos/{opco_id}     — Remove from wave
GET    /api/v1/waves/{wave_id}/opcos/available      — Unassigned OpCos
```

### Wave-Entity Assignments
```
GET    /api/v1/waves/{wave_id}/entities             — List assigned entities
POST   /api/v1/waves/{wave_id}/entities             — Assign entity to wave
POST   /api/v1/waves/{wave_id}/entities/bulk         — Bulk assign
PUT    /api/v1/waves/{wave_id}/entities/{id}         — Update (status, priority)
DELETE /api/v1/waves/{wave_id}/entities/{id}         — Remove from wave
GET    /api/v1/waves/{wave_id}/entities/available     — Unassigned entities
GET    /api/v1/waves/{wave_id}/entities/tree          — Tree with sub-entities
GET    /api/v1/waves/{wave_id}/scope-summary          — Full scope counts
```

## UI Architecture
- **Global Settings → ERP Configuration**: Entity CRUD (create/edit/delete entity types)
- **Project Page → Waves tab → Wave Detail → Scope tab**: OpCo + Entity assignment panels
- **Entities/Sub-Entities tabs REMOVED from Project page** (moved to Global Settings)

## Example Workflow
1. Global: Entity types already seeded (CUSTOMER_MASTER, etc.)
2. Create project "DORSE Migration"
3. Create OpCo "Dorse" under project
4. Create Wave 1 under project
5. Assign OpCo "Dorse" to Wave 1: `POST /waves/{wave1}/opcos`
6. Assign CUSTOMER_MASTER to Wave 1: `POST /waves/{wave1}/entities/bulk`
   → Sub-entities CUSTOMER_CONTACTS, CUSTOMER_SITES auto-included
7. Create Batch: `POST /batches` with wave_id + opco_id + entity_type_id
   → System validates all three are properly assigned
8. Upload file to batch → inherits full hierarchy context
