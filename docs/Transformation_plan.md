# Transformations Page — Full Rule-Based Transformation Workbench

## Context

The **CleansingPage** handles formatting/cleanup rules (CAPS, date normalization, regex, dedup, etc.) with a preview → apply workflow. The **TransformationsPage** currently shows only an "Iterations Pipeline" viewer (v1, v2, v3 quality progression) with NO rule execution capability.

The TransformationsPage needs to become a full transformation workbench — same preview → apply flow as CleansingPage, but for **data conversion rules**: reference table lookups (Arizona → AZ), mathematical calculations, field concatenation, cross-table joins. These rules are project-specific, created by the Data Conversion team.

### Cleansing vs Transformation: Key Distinctions

| Aspect | Cleansing & Rules | Transformations |
|--------|-------------------|-----------------|
| **Purpose** | Data quality cleanup (formatting, dedup, validation) | Data conversion (value mapping, calculations, cross-table joins) |
| **Rules** | Generic, entity-type-scoped | Project-specific, custom or pre-loaded |
| **Rule Types** | CAPS, date normalization, regex, address parsing, dedup | Reference lookups, math calculations, field concatenation, cross-table joins |
| **Reference Tables** | Not used | Core feature — lookup values from `ref_*` tables |
| **Page** | CleansingPage | TransformationsPage |
| **Pipeline Stage** | `CLEANSING` | `TRANSFORMATION` |

**Key Technical Distinction:** `execution_mode` (QUALIFICATION/TRANSFORMATION) controls *how* rules run (read-only preview vs write-back to trn_* table). The new `pipeline_stage` (CLEANSING/TRANSFORMATION) controls *which* rules appear on *which* page.

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│  TransformationsPage (Frontend)                                  │
│  ┌──────────────────┐  ┌──────────────────────────────────────┐ │
│  │  Source Table     │  │  Data View                          │ │
│  │  List             │  │  ┌──────────────────────────────┐   │ │
│  │                   │  │  │  OracleDataGrid (trn_* data) │   │ │
│  │  [Transform] ──────> │  └──────────────────────────────┘   │ │
│  │                   │  │  ┌──────────────────────────────┐   │ │
│  │                   │  │  │  RuleExecutionPanel          │   │ │
│  │                   │  │  │  (pipelineStage=TRANSFORMATION) │ │
│  │                   │  │  │  [Preview] [Apply] per rule  │   │ │
│  │                   │  │  │  [Ref Table Badge]           │   │ │
│  └──────────────────┘  │  └──────────────────────────────┘   │ │
│                         └──────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────────┐
│  Rule Execution Pipeline (Backend)                               │
│                                                                   │
│  1. Filter rules by pipeline_stage=TRANSFORMATION                │
│  2. Pre-load reference tables into memory                        │
│  3. Execute handlers (ref_table_lookup, field_calculation, etc.) │
│  4. QUALIFICATION: read-only preview with before/after           │
│  5. TRANSFORMATION: write-back to trn_* table                    │
└──────────────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────────────┐
│  Reference Tables (Client Data DB)                               │
│  ref_state_codes, ref_business_units, ref_dfm_*, etc.           │
│  Pre-loaded into memory for O(1) lookups during execution       │
└──────────────────────────────────────────────────────────────────┘
```

---

## Phase 1: Backend — Schema + New Handlers

> **Status:** `[x] COMPLETE` — Migration, model, schemas, service, handlers, executor all done

### 1.1 Alembic Migration: `pipeline_stage` on Rules

**Create:** `migrations/versions/20260303_0058_add_pipeline_stage_to_rules.py`

- Add ENUM `pipeline_stage_enum` with values `CLEANSING`, `TRANSFORMATION`
- Add column `pipeline_stage` to `rules` table (default `CLEANSING` — all existing rules stay as CLEANSING, fully backwards compatible)
- Add index `ix_rules_pipeline_stage`
- Down revision: `20260301_0057_load_execution_tracking_columns`

### 1.2 Update Rule Model + Schemas

**Modify:** `src/models/rule_model.py` — add `pipeline_stage` column (String(20), default "CLEANSING", indexed)

**Modify:** `schemas/rules_engine_schemas.py`:
- Add `pipeline_stage` to `RuleBase`, `RuleUpdate`, `RuleResponse`
- Validation: `^(CLEANSING|TRANSFORMATION)$`, default `CLEANSING`

### 1.3 Update RuleEngineService

**Modify:** `services/rule_engine_service.py`

Current `get_rules_for_cleaning()` filters by `RuleCategory.category_code.like("DC_%")`. This must be updated:
- Add `pipeline_stage` parameter
- When `pipeline_stage='TRANSFORMATION'`: skip the `DC_%` category prefix filter (transformation rules use new category codes like `TRN_*`)
- When `pipeline_stage='CLEANSING'` or None: keep existing `DC_%` filter (backwards compatible)
- Add filter: `Rule.pipeline_stage == pipeline_stage`

### 1.4 Update Rules API

**Modify:** `api/v1/endpoints/rules.py` — add `pipeline_stage` query param to `list_rules()`
**Modify:** `services/rule_service.py` — add `pipeline_stage` filter in list query

### 1.5 Update Execution Pipeline

**Modify:** `schemas/source_table_rule_schemas.py` — add `pipeline_stage` to `SourceTableRuleExecutionRequest`
**Modify:** `src/workers/tasks/rule_execution/rule_execution_tasks.py` — pass `pipeline_stage` through
**Modify:** `services/source_table_rule_executor.py`:
- Accept `pipeline_stage` param, pass to `get_rules_for_cleaning()`
- Add `_preload_reference_tables()` method: scans rules for `ref_table_lookup`/`cross_table_lookup` types, queries each referenced table from Client Data DB once, injects pre-loaded data into each rule's config as `_preloaded_ref_data` (list of row dicts)

### 1.6 New Handler: `RefTableLookupHandler`

**Create:** `services/rule_handlers/ref_table_handlers.py`

Looks up a single value from a pre-loaded reference table. The executor pre-loads the ref table into `config["_preloaded_ref_data"]`. Handler builds an O(1) lookup dict on first call, then does instant lookups per record.

**Example Use Case:** Arizona → AZ (state name to state code)

**Config:**
```json
{
  "type": "ref_table_lookup",
  "config": {
    "reference_table_name": "ref_state_codes",
    "reference_table_id": "550e8400-e29b-41d4-a716-446655440000",
    "lookup_key_column": "state_name",
    "return_column": "state_code",
    "source_field": "state",
    "target_field": "state_code",
    "case_insensitive": true,
    "default_value": null,
    "flag_unmapped": true
  }
}
```

**Preview Output (RulePreviewSheet):**

| Row | Column | Current Value | Proposed Value |
|-----|--------|---------------|----------------|
| Row 1 | state_code | Arizona | AZ |
| Row 2 | state_code | California | CA |
| Row 3 | state_code | Texass | [UNMAPPED] |

### 1.7 New Handler: `CrossTableLookupHandler`

**In same file:** `services/rule_handlers/ref_table_handlers.py`

Copies multiple fields from a matched reference table row into the source record.

**Example Use Case:** Business unit code → copy name, region, country from reference table

**Config:**
```json
{
  "type": "cross_table_lookup",
  "config": {
    "reference_table_name": "ref_business_units",
    "reference_table_id": "550e8400-e29b-41d4-a716-446655440001",
    "lookup_key_column": "bu_code",
    "source_field": "business_unit_code",
    "field_mapping": {
      "bu_name": "business_unit_name",
      "bu_region": "region",
      "bu_country": "country_code"
    },
    "case_insensitive": true
  }
}
```

Uses `metadata={"fields_changed": [...]}` for the executor's multi-field detail path.

### 1.8 New Handler: `FieldConcatenationHandler`

**Create:** `services/rule_handlers/transformation_handlers.py`

Joins multiple fields with a separator. Supports template mode for custom formatting.

**Example Use Case:** Concatenate city + state + zip into full_address

**Config (separator mode):**
```json
{
  "type": "field_concatenation",
  "config": {
    "source_fields": ["city", "state", "zip_code"],
    "target_field": "full_address",
    "separator": ", ",
    "skip_empty": true
  }
}
```

**Config (template mode):**
```json
{
  "type": "field_concatenation",
  "config": {
    "template": "{first_name} {middle_initial}. {last_name}",
    "target_field": "full_name",
    "source_fields": ["first_name", "middle_initial", "last_name"]
  }
}
```

### 1.9 New Handler: `FieldCalculationHandler`

**In same file:** `services/rule_handlers/transformation_handlers.py`

Safe math via Python's `ast.parse()` with a restricted AST node visitor (no `eval()`). Supports `+`, `-`, `*`, `/`, `round()`, `abs()`, `min()`, `max()` and `{field_name}` placeholders.

**Example Use Case:** Calculate line_total = quantity * unit_price

**Config:**
```json
{
  "type": "field_calculation",
  "config": {
    "expression": "{quantity} * {unit_price}",
    "target_field": "line_total",
    "decimal_places": 2,
    "null_handling": "zero"
  }
}
```

**Complex Example (tax calculation):**
```json
{
  "type": "field_calculation",
  "config": {
    "expression": "round({amount} * {tax_rate} / 100, 2)",
    "target_field": "tax_amount",
    "decimal_places": 2,
    "null_handling": "skip"
  }
}
```

**Safety:** Only allows `BinOp`, `UnaryOp`, `Num/Constant`, `Call` (whitelisted functions only) AST nodes. Raises error on attribute access, imports, builtins, or any disallowed node.

### 1.10 Register in HANDLER_REGISTRY

**Modify:** `services/rule_handlers/__init__.py` — import and register all 4 new handlers:

```python
# ── Phase 8: Transformation Pipeline Handlers ──────────
"ref_table_lookup": RefTableLookupHandler,
"cross_table_lookup": CrossTableLookupHandler,
"field_concatenation": FieldConcatenationHandler,
"field_calculation": FieldCalculationHandler,
```

---

## Phase 2: Frontend — TransformationsPage Redesign

> **Status:** `[ ] PENDING` — Backend ready, frontend redesign not started

### 2.1 Frontend Types

**Modify:** `frontend/src/lib/source-table-rules-api.ts` — add `pipeline_stage` to `RuleExecutionRequest`
**Modify rules types** (wherever `RuleResponse` / `RuleListParams` live) — add `pipeline_stage` field

### 2.2 Extend RuleExecutionPanel

**Modify:** `frontend/src/components/source-tables/RuleExecutionPanel.tsx`

- Add `pipelineStage?: 'CLEANSING' | 'TRANSFORMATION'` prop
- When set, pass `pipeline_stage` in execution requests and rule list queries
- Change header label: "Data Transformation Rules" vs "Data Quality Rules"
- Show reference table badge on rule cards when `rule_definition.config.reference_table_name` exists:
  ```
  [Database icon] ref_state_codes.state_code
  ```

### 2.3 Redesign TransformationsPage

**Modify:** `frontend/src/pages/TransformationsPage.tsx`

Follow CleansingPage architecture with two views:

**List View:** Source table grid → click "Transform" to enter data view

**Data View:**
- Back button + table name header with staging info
- `ensureStaging` mutation (reuse `useEnsureStaging` hook from `useTransformations.ts`)
- `OracleDataGrid` showing trn_* data (editable, full-screen mode)
- `RuleExecutionPanel` with `pipelineStage="TRANSFORMATION"`
- `RulePreviewSheet` for before/after preview (reused as-is)
- `ExecutionHistorySheet` for audit trail (reused as-is)
- Column health legend bar

Keep existing iterations quality progression as a secondary "History" tab alongside the "Rules" tab.

---

## Phase 3: Seed Data + Testing

> **Status:** `[ ] PENDING` — Waiting on Phase 2 frontend

### 3.1 Seed transformation rule categories

Create RuleCategory entries with `module='DASM'`:
- `TRN_LOOKUP` — "Reference Table Lookups"
- `TRN_CALCULATION` — "Field Calculations"
- `TRN_CONCAT` — "Field Concatenation"
- `TRN_CROSS_REF` — "Cross-Table Lookups"

### 3.2 Create sample transformation rules

Seed 2-3 sample ACTIVE rules with `pipeline_stage=TRANSFORMATION` to test the workflow:
1. State code lookup (ref_table_lookup against ref_state_codes)
2. Full address concatenation (field_concatenation)
3. Line total calculation (field_calculation)

---

## Files Summary

| Action | File | Change |
|--------|------|--------|
| **Create** | `migrations/versions/20260303_0058_...` | Alembic migration for `pipeline_stage` |
| **Create** | `services/rule_handlers/ref_table_handlers.py` | RefTableLookupHandler, CrossTableLookupHandler |
| **Create** | `services/rule_handlers/transformation_handlers.py` | FieldConcatenationHandler, FieldCalculationHandler |
| Modify | `src/models/rule_model.py` | Add `pipeline_stage` column |
| Modify | `schemas/rules_engine_schemas.py` | Add `pipeline_stage` to all rule schemas |
| Modify | `schemas/source_table_rule_schemas.py` | Add `pipeline_stage` to execution request |
| Modify | `services/rule_engine_service.py` | Filter rules by `pipeline_stage` |
| Modify | `services/rule_service.py` | Add `pipeline_stage` list filter |
| Modify | `services/source_table_rule_executor.py` | Accept `pipeline_stage`, add ref table pre-loading |
| Modify | `services/rule_handlers/__init__.py` | Register 4 new handlers |
| Modify | `src/workers/tasks/rule_execution/rule_execution_tasks.py` | Pass `pipeline_stage` param |
| Modify | `api/v1/endpoints/rules.py` | Add `pipeline_stage` query param |
| Modify | `api/v1/endpoints/source_table_rules.py` | Forward `pipeline_stage` |
| Modify | `frontend/src/lib/source-table-rules-api.ts` | Add `pipeline_stage` type |
| Modify | `frontend/src/components/source-tables/RuleExecutionPanel.tsx` | Add `pipelineStage` prop + ref badges |
| Modify | `frontend/src/pages/TransformationsPage.tsx` | Full redesign to transformation workbench |

---

## Verification Plan

1. Run migration: `docker exec df-dasm-api alembic upgrade head`
2. Seed transformation rule categories + sample rules via API
3. Seed a reference table (e.g., ref_state_codes) with test data
4. Open TransformationsPage → select source table → click "Transform"
5. Verify only TRANSFORMATION rules appear (not cleansing rules)
6. Preview a ref_table_lookup rule → verify before/after values show actual field data
7. Apply the rule → verify trn_* table rows updated correctly
8. Open CleansingPage → verify it still shows only CLEANSING rules (no regression)
9. Run `npx tsc -b` in frontend — zero TypeScript errors
10. Run `python -m py_compile` on all modified Python files — zero syntax errors
