// ═══════════════════════════════════════════════════════════
// Schema Mapping Canvas — Type Definitions
// ═══════════════════════════════════════════════════════════

import type { FieldMappingDetail, FieldMappingBulkItem, ColumnDef } from './mapping-api'

// ─── Mapping Types ─────────────────────────────────────────

export type MappingType =
  | 'direct'
  | 'concatenate'
  | 'lookup'
  | 'transform'
  | 'constant'
  | 'default'
  | 'unmapped'

export type MappingLineColor = {
  stroke: string
  dashArray?: string
}

export const MAPPING_LINE_STYLES: Record<MappingType, MappingLineColor> = {
  direct:      { stroke: '#10b981' },               // emerald-500
  concatenate: { stroke: '#a855f7', dashArray: '6 3' }, // purple-500 dashed
  lookup:      { stroke: '#3b82f6', dashArray: '2 4' }, // blue-500 dotted
  transform:   { stroke: '#f59e0b' },               // amber-500
  constant:    { stroke: '#6b7280' },                // gray-500
  default:     { stroke: '#6b7280' },                // gray-500
  unmapped:    { stroke: '#ef4444' },                // red-500
}

// ─── Drag & Drop ───────────────────────────────────────────

export interface DragFieldRef {
  tableId: string
  tableName: string
  fieldName: string
  fieldType?: string
  tableType: 'source' | 'reference'
}

// ─── Canvas Connection (rendered line) ─────────────────────

export interface CanvasConnection {
  id: string                    // field_mapping_detail.id or temp ID
  sourceTableId: string
  sourceFieldName: string
  targetFieldName: string
  mappingType: MappingType
  /** For concatenate: multiple source refs */
  sourceFields?: { tableId: string; fieldName: string }[]
  /** For lookup: reference table info */
  referenceTableId?: string
  referenceFieldName?: string
}

// ─── Field Position Tracking (for SVG lines) ──────────────

export interface FieldPosition {
  fieldId: string               // `${tableId}::${fieldName}`
  x: number
  y: number
  width: number
  height: number
  side: 'left' | 'right'       // source=left, target=right
}

// ─── Source/Reference Table for Panel ──────────────────────

export interface SourceTableInfo {
  id: string
  table_name: string
  display_name: string | null
  row_count: number
  column_count?: number | null
  columns: ColumnDef[]
}

export interface ReferenceTableInfo {
  id: string
  table_name: string
  display_name: string | null
  reference_type?: string
  columns: ColumnDef[]
}

// ─── Canvas State ──────────────────────────────────────────

export type BottomTabId =
  | 'transform'
  | 'preview'
  | 'validation'
  | 'ai'
  | 'versions'
  | 'approval'

export type DialogType = 'concatenate' | 'lookup' | 'replace' | null

export interface SchemaMappingState {
  selectedMappingId: string | null
  selectedFieldId: string | null
  hoveredFieldId: string | null
  dragSource: DragFieldRef | null
  /** Click-to-map: selected source fields (Ctrl+click for multi) */
  clickSelectedSources: DragFieldRef[]
  localFields: FieldMappingBulkItem[] | null
  isDirty: boolean
  bottomTab: BottomTabId
  activeDialog: DialogType
  dialogFieldIndex: number | null
  /** Bottom panel collapsed state */
  bottomCollapsed: boolean
}

export type SchemaMappingAction =
  | { type: 'SELECT_MAPPING'; mappingId: string | null }
  | { type: 'SELECT_FIELD'; fieldId: string | null }
  | { type: 'HOVER_FIELD'; fieldId: string | null }
  | { type: 'SET_DRAG_SOURCE'; source: DragFieldRef | null }
  | { type: 'CLICK_SOURCE_FIELD'; source: DragFieldRef; ctrlKey: boolean }
  | { type: 'CLEAR_CLICK_SELECTION' }
  | { type: 'SET_LOCAL_FIELDS'; fields: FieldMappingBulkItem[] | null }
  | { type: 'UPDATE_LOCAL_FIELD'; index: number; field: Partial<FieldMappingBulkItem> }
  | { type: 'SET_DIRTY'; dirty: boolean }
  | { type: 'SET_BOTTOM_TAB'; tab: BottomTabId }
  | { type: 'TOGGLE_BOTTOM'; collapsed?: boolean }
  | { type: 'OPEN_DIALOG'; dialog: DialogType; fieldIndex: number | null }
  | { type: 'CLOSE_DIALOG' }

// ─── Governance Types ──────────────────────────────────────

export interface MappingVersionInfo {
  id: string
  mapping_id: string
  version_number: number
  version_label: string | null
  version_description: string | null
  baseline_status: 'draft' | 'pending_approval' | 'approved' | 'baselined' | 'superseded'
  mapped_field_count: number
  total_field_count: number
  mapping_percentage: number
  change_summary: string | null
  breaking_changes: boolean
  created_by: string | null
  created_at: string
}

export interface VersionCompareResult {
  version_1: MappingVersionInfo
  version_2: MappingVersionInfo
  added_fields: string[]
  removed_fields: string[]
  modified_fields: {
    field_name: string
    changes: Record<string, { old: unknown; new: unknown }>
  }[]
  summary: string
}

export interface ApprovalStepInfo {
  id: string
  step_number: number
  approval_type: string
  required_role_code: string
  approval_status: 'pending' | 'approved' | 'rejected'
  approver_username: string | null
  decision_at: string | null
  decision_notes: string | null
  rejection_reason: string | null
}

export interface ApprovalStatusInfo {
  version_id: string
  overall_status: 'not_started' | 'in_progress' | 'approved' | 'rejected'
  total_steps: number
  completed_steps: number
  pending_steps: number
  steps: ApprovalStepInfo[]
  can_initiate: boolean
}

export interface MappingTagInfo {
  id: string
  mapping_id: string
  tag_key: string
  tag_value: string
  tag_type: 'system' | 'custom' | 'metadata'
  created_at: string
}

// ─── Re-exports for convenience ────────────────────────────
export type { FieldMappingDetail, FieldMappingBulkItem, ColumnDef }
