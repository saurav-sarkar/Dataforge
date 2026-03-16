# Schema Mapping Page — Enterprise Redesign Implementation Plan

**Status**: Implementation Complete (Phase 1-7)
**Date**: 2026-03-05
**Module**: df-DASM Frontend + Backend

---

## Overview

Redesigned the Schema Mapping page from a basic list-detail view (old MappingPage.tsx, 969 lines) into a modern 3-panel visual mapping canvas that rivals Oracle Integration Cloud (OIC), Informatica, and Talend ETL tools. Integrated with PipelineContext (no separate project selector), supports complex mapping operations (concatenate, replace, lookup, multi-source), and surfaces the existing governance system (versions, approvals, tags, deployments).

---

## Phase 1: Foundation [COMPLETE]

**Files Created:**
| File | Purpose | Lines |
|------|---------|-------|
| `frontend/src/lib/schema-mapping-types.ts` | Canvas types (CanvasConnection, DragFieldRef, MappingType, governance types) | ~180 |
| `frontend/src/hooks/useSchemaMappingState.ts` | useReducer for canvas interaction state (selection, drag, dialogs, dirty tracking) | ~130 |
| `frontend/src/hooks/useReferenceTables.ts` | React Query hooks for reference table list + detail + columns | ~60 |
| `frontend/src/lib/mapping-governance-api.ts` | API client for governance endpoints (versions, approvals, tags, deployments) | ~170 |
| `frontend/src/hooks/useMappingGovernance.ts` | React Query hooks for all governance operations | ~180 |
| `frontend/src/pages/SchemaMappingPage.tsx` | Top-level page (reads from PipelineContext, no project selector) | ~35 |
| `frontend/src/components/schema-mapping/MappingSelector.tsx` | Mapping picker dropdown + create mapping dialog | ~180 |
| `frontend/src/components/schema-mapping/MappingToolbar.tsx` | Top toolbar: Auto Map, AI Suggest, Save, Validate, Preview, Execute, Version, Approval, Lock | ~170 |
| `frontend/src/components/schema-mapping/SchemaMappingCanvas.tsx` | Main layout controller (3-panel + bottom) with all interaction handlers | ~280 |

**Files Modified:**
| File | Change |
|------|--------|
| `frontend/src/components/pipeline/PipelineContent.tsx` | Wired `schema-mappings` sub-activity to `SchemaMappingPage` (replaced LazyMappingPage) |
| `frontend/src/lib/mapping-api.ts` | Added `source_fields` to `FieldMappingBulkItem`, added `getSourceTable()`, `getLoadTable()`, `listReferenceTables()` helpers |

---

## Phase 2: Source & Target Panels + Backend [COMPLETE]

**Files Created:**
| File | Purpose | Lines |
|------|---------|-------|
| `frontend/src/components/schema-mapping/panels/FieldItem.tsx` | Draggable/clickable source or reference field chip with hover/select states | ~80 |
| `frontend/src/components/schema-mapping/panels/SourceTableNode.tsx` | Expandable source table accordion with column field list | ~80 |
| `frontend/src/components/schema-mapping/panels/ReferenceTableNode.tsx` | Expandable reference table accordion with column field list | ~65 |
| `frontend/src/components/schema-mapping/panels/SourcePanel.tsx` | Left panel: Source + Reference table tree with search filtering | ~120 |
| `frontend/src/components/schema-mapping/panels/TargetFieldItem.tsx` | Drop-target field with mapping status indicator, type chip, right-click context menu | ~140 |
| `frontend/src/components/schema-mapping/panels/LoadTablePanel.tsx` | Right panel: Target fields with progress bar, filter chips, search | ~140 |

**Backend Changes:**
| File | Change |
|------|--------|
| `schemas/table_registry_schemas.py` | Added `source_fields: Optional[Dict[str, Any]]` to `FieldMappingBulkItem` |
| `api/v1/endpoints/table_registry.py` | Added `source_fields` to `save_field_mappings` INSERT + CAST to jsonb; fixed JSONB serialization for `lookup_config` and `transformation_rule`; updated `is_mapped` check to include `source_fields` |

---

## Phase 3: Canvas SVG Lines + Interactions [COMPLETE]

**Files Created:**
| File | Purpose | Lines |
|------|---------|-------|
| `frontend/src/components/schema-mapping/panels/MappingLinesCanvas.tsx` | SVG overlay with cubic Bezier curves, ResizeObserver position tracking, color-coded lines by mapping type | ~150 |

**Interaction Model:**
- **Click-to-Map (primary)**: Click source field → highlights blue → click target field → creates direct mapping. Ctrl+click multiple sources → click target → opens ConcatenateConfigDialog.
- **Drag-and-Drop (secondary)**: Drag source field to target → creates direct mapping. Drag reference field to target → opens LookupConfigDialog.
- **Right-click context menu** on target fields: Edit, Delete, Change Type (Direct, Concatenate, Lookup, Constant).

**Line Styles:**
| Type | Color | Style |
|------|-------|-------|
| Direct | Emerald (#10b981) | Solid |
| Concatenate | Purple (#a855f7) | Dashed 6-3 |
| Lookup | Blue (#3b82f6) | Dotted 2-4 |
| Transform | Amber (#f59e0b) | Solid |
| Constant | Gray (#6b7280) | Solid |

---

## Phase 4: Configuration Dialogs [COMPLETE]

**Files Created:**
| File | Purpose | Lines |
|------|---------|-------|
| `frontend/src/components/schema-mapping/dialogs/ConcatenateConfigDialog.tsx` | Reorderable field list, separator picker, prefix/suffix, live preview | ~150 |
| `frontend/src/components/schema-mapping/dialogs/LookupConfigDialog.tsx` | Reference table dropdown, source/ref key columns, value column, fallback, preview | ~170 |
| `frontend/src/components/schema-mapping/dialogs/ReplaceConfigDialog.tsx` | Find/replace with regex toggle, case-sensitive toggle, live before/after preview | ~175 |

---

## Phase 5: Bottom Panel (6 Tabs) [COMPLETE]

**Files Created:**
| File | Purpose | Lines |
|------|---------|-------|
| `frontend/src/components/schema-mapping/bottom/BottomPanel.tsx` | Tab bar + lazy-loaded tab content | ~100 |
| `frontend/src/components/schema-mapping/bottom/TransformConfigTab.tsx` | Inline editor: type selector, source field dropdown, constant input, transformation rule JSON editor, dialog trigger buttons | ~190 |
| `frontend/src/components/schema-mapping/bottom/DataPreviewTab.tsx` | "Run Preview" button + OracleDataGrid for source vs transformed data | ~140 |
| `frontend/src/components/schema-mapping/bottom/ValidationResultsTab.tsx` | Quality score card (6-dimension), validation results list, recommendations | ~200 |
| `frontend/src/components/schema-mapping/bottom/AISuggestionsTab.tsx` | Generate/suggest-all buttons, suggestion list with accept/reject/modify, bulk accept by threshold, progress polling | ~230 |
| `frontend/src/components/schema-mapping/bottom/VersionHistoryTab.tsx` | Version list, create, compare diff, rollback, baseline with status badges | ~230 |
| `frontend/src/components/schema-mapping/bottom/ApprovalStatusTab.tsx` | Visual stepper (approved/pending/rejected), initiate approval, approve/reject per step | ~225 |

---

## Phase 6: Governance UI [COMPLETE]

Already created in Phase 1 (API client + hooks) and Phase 5 (VersionHistoryTab + ApprovalStatusTab). Toolbar governance indicators:

- **Version badge**: `v3` with status color (green=baselined, yellow=pending, gray=draft)
- **Lock indicator**: padlock icon (amber when locked, gray when unlocked)
- **Approval badge**: pending count with amber border

---

## Phase 7: Backend Execution Fixes [COMPLETE]

**Files Modified:**
| File | Change |
|------|--------|
| `services/mapping_execution_service.py` | Updated `_apply_transformations()` to handle multi-source concatenate (dict with `fields`, `separator`, `prefix`, `suffix`). Updated `_serialize_field_mappings()` to pass `source_fields` dict directly for concatenate type. |

---

## File Inventory (27 files)

### New Files (25)
```
frontend/src/pages/SchemaMappingPage.tsx
frontend/src/components/schema-mapping/SchemaMappingCanvas.tsx
frontend/src/components/schema-mapping/MappingToolbar.tsx
frontend/src/components/schema-mapping/MappingSelector.tsx
frontend/src/components/schema-mapping/panels/SourcePanel.tsx
frontend/src/components/schema-mapping/panels/SourceTableNode.tsx
frontend/src/components/schema-mapping/panels/ReferenceTableNode.tsx
frontend/src/components/schema-mapping/panels/FieldItem.tsx
frontend/src/components/schema-mapping/panels/LoadTablePanel.tsx
frontend/src/components/schema-mapping/panels/TargetFieldItem.tsx
frontend/src/components/schema-mapping/panels/MappingLinesCanvas.tsx
frontend/src/components/schema-mapping/bottom/BottomPanel.tsx
frontend/src/components/schema-mapping/bottom/TransformConfigTab.tsx
frontend/src/components/schema-mapping/bottom/DataPreviewTab.tsx
frontend/src/components/schema-mapping/bottom/ValidationResultsTab.tsx
frontend/src/components/schema-mapping/bottom/AISuggestionsTab.tsx
frontend/src/components/schema-mapping/bottom/VersionHistoryTab.tsx
frontend/src/components/schema-mapping/bottom/ApprovalStatusTab.tsx
frontend/src/components/schema-mapping/dialogs/ConcatenateConfigDialog.tsx
frontend/src/components/schema-mapping/dialogs/LookupConfigDialog.tsx
frontend/src/components/schema-mapping/dialogs/ReplaceConfigDialog.tsx
frontend/src/hooks/useSchemaMappingState.ts
frontend/src/hooks/useReferenceTables.ts
frontend/src/hooks/useMappingGovernance.ts
frontend/src/lib/schema-mapping-types.ts
frontend/src/lib/mapping-governance-api.ts
```

### Modified Files (5)
```
frontend/src/components/pipeline/PipelineContent.tsx
frontend/src/lib/mapping-api.ts
schemas/table_registry_schemas.py
api/v1/endpoints/table_registry.py
services/mapping_execution_service.py
```

### Reused Without Changes
```
frontend/src/lib/mapping-api.ts (existing CRUD + field mapping APIs)
frontend/src/lib/ai-mapping-api.ts (AI suggestion APIs)
frontend/src/lib/mapping-execution-api.ts (execute/preview/validate APIs)
frontend/src/hooks/useMappingExecution.ts (execution hooks)
frontend/src/hooks/useAIMappingSuggestions.ts (AI hooks)
frontend/src/components/ui/resizable.tsx (ResizablePanelGroup/Panel/Handle)
frontend/src/components/OracleDataGrid.tsx (data preview grid)
frontend/src/contexts/PipelineContext.tsx (pipeline state)
```

---

## Build Verification

- `tsc -b` (Docker-strict mode): **PASSED** — zero errors
- All imports resolve correctly
- No unused variables or imports (noUnusedLocals enforced)
- No new DB migrations needed (source_fields JSONB column already exists)

---

## UX Design: Auto-Mapping & User Review Flow

1. **Auto Map** (toolbar button) — Uses thesaurus/synonym matching to auto-map fields by name similarity. Shows results immediately on the canvas with connection lines.
2. **AI Suggest** — Generates AI-powered suggestions using Claude for unmapped fields. Shows confidence scores (0-100) with color-coded bars.
3. **User Review** — Each suggestion can be individually accepted, rejected, or modified. Bulk accept above a confidence threshold.
4. **Edit & Save** — Users can edit any mapping: change type, source field, add transforms, configure lookups. All edits are tracked locally (dirty state) and saved atomically.
5. **Version Control** — Save a version snapshot before making changes. Compare versions side-by-side. Rollback to any previous version.
6. **Approval Workflow** — Initiate approval → sequential step review → approve/reject per step → baseline on completion.

---

## Testing Checklist

- [ ] Navigate to Data Pipeline → Schema Mappings → page loads with pipeline context
- [ ] Select/create a mapping → 3-panel canvas renders
- [ ] Click source field → click target → direct mapping line appears
- [ ] Ctrl+click multiple sources → click target → ConcatenateConfigDialog opens
- [ ] Drag reference field to target → LookupConfigDialog opens
- [ ] Right-click target → context menu works
- [ ] Bottom panel: Transform Config shows selected field config
- [ ] Bottom panel: Data Preview → Run Preview → OracleDataGrid renders
- [ ] Bottom panel: Validation → Run Validation → results display
- [ ] Bottom panel: AI Suggestions → Generate → accept/reject per field
- [ ] Bottom panel: Version History → create version → compare two versions
- [ ] Bottom panel: Approval → initiate → step indicators → approve/reject
- [ ] Save → persists field mappings including source_fields for concatenate
- [ ] Lock/Unlock toggle works
- [ ] Resizable panels drag correctly
