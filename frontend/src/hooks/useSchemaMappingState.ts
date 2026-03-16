// ═══════════════════════════════════════════════════════════
// Schema Mapping Canvas — State Management (useReducer)
// Manages canvas interaction state: selection, drag, dialogs
// ═══════════════════════════════════════════════════════════

import { useReducer, useCallback } from 'react'
import type {
  SchemaMappingState,
  SchemaMappingAction,
  BottomTabId,
  DialogType,
  DragFieldRef,
  FieldMappingBulkItem,
} from '@/lib/schema-mapping-types'

// ─── Initial State ─────────────────────────────────────────

const initialState: SchemaMappingState = {
  selectedMappingId: null,
  selectedFieldId: null,
  hoveredFieldId: null,
  dragSource: null,
  clickSelectedSources: [],
  localFields: null,
  isDirty: false,
  bottomTab: 'transform',
  activeDialog: null,
  dialogFieldIndex: null,
  bottomCollapsed: false,
}

// ─── Reducer ───────────────────────────────────────────────

function reducer(state: SchemaMappingState, action: SchemaMappingAction): SchemaMappingState {
  switch (action.type) {
    case 'SELECT_MAPPING':
      return {
        ...initialState,
        selectedMappingId: action.mappingId,
        bottomTab: state.bottomTab,
      }

    case 'SELECT_FIELD':
      return { ...state, selectedFieldId: action.fieldId }

    case 'HOVER_FIELD':
      return { ...state, hoveredFieldId: action.fieldId }

    case 'SET_DRAG_SOURCE':
      return { ...state, dragSource: action.source }

    case 'CLICK_SOURCE_FIELD': {
      if (action.ctrlKey) {
        // Ctrl+click: toggle field in multi-select
        const exists = state.clickSelectedSources.some(
          (s) => s.tableId === action.source.tableId && s.fieldName === action.source.fieldName
        )
        return {
          ...state,
          clickSelectedSources: exists
            ? state.clickSelectedSources.filter(
                (s) => !(s.tableId === action.source.tableId && s.fieldName === action.source.fieldName)
              )
            : [...state.clickSelectedSources, action.source],
        }
      }
      // Single click: replace selection
      return { ...state, clickSelectedSources: [action.source] }
    }

    case 'CLEAR_CLICK_SELECTION':
      return { ...state, clickSelectedSources: [] }

    case 'SET_LOCAL_FIELDS':
      return { ...state, localFields: action.fields, isDirty: false }

    case 'UPDATE_LOCAL_FIELD': {
      if (!state.localFields) return state
      const updated = [...state.localFields]
      updated[action.index] = { ...updated[action.index], ...action.field }
      return { ...state, localFields: updated, isDirty: true }
    }

    case 'SET_DIRTY':
      return { ...state, isDirty: action.dirty }

    case 'SET_BOTTOM_TAB':
      return { ...state, bottomTab: action.tab, bottomCollapsed: false }

    case 'TOGGLE_BOTTOM':
      return {
        ...state,
        bottomCollapsed: action.collapsed !== undefined ? action.collapsed : !state.bottomCollapsed,
      }

    case 'OPEN_DIALOG':
      return { ...state, activeDialog: action.dialog, dialogFieldIndex: action.fieldIndex }

    case 'CLOSE_DIALOG':
      return { ...state, activeDialog: null, dialogFieldIndex: null }

    default:
      return state
  }
}

// ─── Hook ──────────────────────────────────────────────────

export function useSchemaMappingState() {
  const [state, dispatch] = useReducer(reducer, initialState)

  const selectMapping = useCallback((id: string | null) => {
    dispatch({ type: 'SELECT_MAPPING', mappingId: id })
  }, [])

  const selectField = useCallback((id: string | null) => {
    dispatch({ type: 'SELECT_FIELD', fieldId: id })
  }, [])

  const hoverField = useCallback((id: string | null) => {
    dispatch({ type: 'HOVER_FIELD', fieldId: id })
  }, [])

  const setDragSource = useCallback((source: DragFieldRef | null) => {
    dispatch({ type: 'SET_DRAG_SOURCE', source })
  }, [])

  const clickSourceField = useCallback((source: DragFieldRef, ctrlKey: boolean) => {
    dispatch({ type: 'CLICK_SOURCE_FIELD', source, ctrlKey })
  }, [])

  const clearClickSelection = useCallback(() => {
    dispatch({ type: 'CLEAR_CLICK_SELECTION' })
  }, [])

  const setLocalFields = useCallback((fields: FieldMappingBulkItem[] | null) => {
    dispatch({ type: 'SET_LOCAL_FIELDS', fields })
  }, [])

  const updateLocalField = useCallback((index: number, field: Partial<FieldMappingBulkItem>) => {
    dispatch({ type: 'UPDATE_LOCAL_FIELD', index, field })
  }, [])

  const setDirty = useCallback((dirty: boolean) => {
    dispatch({ type: 'SET_DIRTY', dirty })
  }, [])

  const setBottomTab = useCallback((tab: BottomTabId) => {
    dispatch({ type: 'SET_BOTTOM_TAB', tab })
  }, [])

  const toggleBottom = useCallback((collapsed?: boolean) => {
    dispatch({ type: 'TOGGLE_BOTTOM', collapsed })
  }, [])

  const openDialog = useCallback((dialog: DialogType, fieldIndex: number | null) => {
    dispatch({ type: 'OPEN_DIALOG', dialog, fieldIndex })
  }, [])

  const closeDialog = useCallback(() => {
    dispatch({ type: 'CLOSE_DIALOG' })
  }, [])

  return {
    state,
    dispatch,
    selectMapping,
    selectField,
    hoverField,
    setDragSource,
    clickSourceField,
    clearClickSelection,
    setLocalFields,
    updateLocalField,
    setDirty,
    setBottomTab,
    toggleBottom,
    openDialog,
    closeDialog,
  }
}
