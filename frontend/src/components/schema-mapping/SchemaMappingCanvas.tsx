// ═══════════════════════════════════════════════════════════
// SchemaMappingCanvas — 2-panel + bottom layout
// SourcePanel | LoadTablePanel  (SVG lines overlay)
//           BottomPanel (6 tabs)
// ═══════════════════════════════════════════════════════════

import { useCallback, useRef, useMemo, useState, useEffect } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { mappingApi, type FieldMappingBulkItem, type AdditionalSourceTable } from '@/lib/mapping-api'
import type { DragFieldRef, MappingType, ColumnDef } from '@/lib/schema-mapping-types'
import { useSchemaMappingState } from '@/hooks/useSchemaMappingState'
import { useMappingVersions } from '@/hooks/useMappingGovernance'

import { ResizablePanelGroup, ResizablePanel, ResizableHandle } from '@/components/ui/resizable'
import MappingToolbar from './MappingToolbar'
import SourcePanel from './panels/SourcePanel'
import LoadTablePanel from './panels/LoadTablePanel'
import MappingLinesCanvas from './panels/MappingLinesCanvas'
import BottomPanel from './bottom/BottomPanel'

// Lazy dialogs
import { lazy, Suspense } from 'react'
const ConcatenateConfigDialog = lazy(() => import('./dialogs/ConcatenateConfigDialog'))
const LookupConfigDialog = lazy(() => import('./dialogs/LookupConfigDialog'))
const ReplaceConfigDialog = lazy(() => import('./dialogs/ReplaceConfigDialog'))

interface SchemaMappingCanvasProps {
  projectId: string
  entityTypeId?: string | null
}

export default function SchemaMappingCanvas({ projectId, entityTypeId }: SchemaMappingCanvasProps) {
  const qc = useQueryClient()
  const canvasContainerRef = useRef<HTMLDivElement>(null)
  const [dragOverTargetIndex, setDragOverTargetIndex] = useState<number | null>(null)
  const [isFullscreen, setIsFullscreen] = useState(false)

  // CSS-based fullscreen: toggle fixed overlay (keeps Radix portals working)
  const toggleFullscreen = useCallback(() => setIsFullscreen((p) => !p), [])

  // Escape key exits fullscreen
  useEffect(() => {
    if (!isFullscreen) return
    const handler = (e: globalThis.KeyboardEvent) => {
      if (e.key === 'Escape') setIsFullscreen(false)
    }
    document.addEventListener('keydown', handler)
    return () => document.removeEventListener('keydown', handler)
  }, [isFullscreen])

  const {
    state, selectMapping, selectField, hoverField,
    setDragSource, clickSourceField, clearClickSelection,
    setLocalFields, updateLocalField, setDirty,
    setBottomTab, toggleBottom, openDialog, closeDialog,
  } = useSchemaMappingState()

  const {
    selectedMappingId, selectedFieldId, hoveredFieldId,
    clickSelectedSources, localFields, isDirty,
    bottomTab, bottomCollapsed, activeDialog, dialogFieldIndex,
  } = state

  // ── Fetch mapping detail ────────────────────────────────
  const { data: mappingDetail } = useQuery({
    queryKey: ['mapping-detail', selectedMappingId],
    queryFn: () => mappingApi.get(selectedMappingId!),
    enabled: !!selectedMappingId,
  })

  // ── Fetch field mappings ────────────────────────────────
  const { data: serverFields } = useQuery({
    queryKey: ['field-mappings', selectedMappingId],
    queryFn: () => mappingApi.getFieldMappings(selectedMappingId!),
    enabled: !!selectedMappingId,
  })

  // ── Sync server fields → local state ────────────────────
  useEffect(() => {
    if (serverFields && !isDirty) {
      const bulk: FieldMappingBulkItem[] = serverFields.map((f) => ({
        id: f.id,
        target_field_name: f.target_field_name,
        target_field_type: f.target_field_type,
        source_field_name: f.source_field_name,
        mapping_type: f.mapping_type,
        is_required: f.is_required,
        constant_value: f.constant_value,
        default_value: f.default_value,
        lookup_config: f.lookup_config,
        transformation_rule: f.transformation_rule,
        reference_table_id: f.reference_table_id,
        source_fields: f.source_fields,
      }))
      setLocalFields(bulk)
    }
  }, [serverFields, isDirty, setLocalFields])

  // ── Versions for toolbar badge ──────────────────────────
  const { data: versions } = useMappingVersions(selectedMappingId)
  const latestVersion = versions?.[0]

  // Fetch additional source tables
  const { data: additionalSources = [] } = useQuery({
    queryKey: ['additional-sources', selectedMappingId],
    queryFn: () => mappingApi.getAdditionalSources(selectedMappingId!),
    enabled: !!selectedMappingId,
  })

  // All source columns (primary + additional) for dialogs
  const sourceColumns: ColumnDef[] = useMemo(() => {
    const primary = mappingDetail?.source_columns ?? []
    const additional = additionalSources.flatMap((t: AdditionalSourceTable) =>
      Array.isArray(t.column_definitions)
        ? t.column_definitions.map((c: ColumnDef) => ({
            ...c,
            name: c.name,
            _sourceTable: t.display_name || t.table_name,
          }))
        : []
    )
    return [...primary, ...additional]
  }, [mappingDetail, additionalSources])

  // ── Click-to-map: when clicking a target field ──────────
  const handleClickMapTarget = useCallback(
    (targetIndex: number) => {
      if (clickSelectedSources.length === 0) return

      if (clickSelectedSources.length === 1) {
        const src = clickSelectedSources[0]
        if (src.tableType === 'reference') {
          // Reference field → open lookup dialog
          openDialog('lookup', targetIndex)
        } else {
          // Single source → direct mapping
          updateLocalField(targetIndex, {
            source_field_name: src.fieldName,
            mapping_type: 'direct',
          })
        }
      } else {
        // Multiple sources → open concatenate dialog
        openDialog('concatenate', targetIndex)
      }
      clearClickSelection()
    },
    [clickSelectedSources, updateLocalField, openDialog, clearClickSelection]
  )

  // ── Drag-and-drop handler ───────────────────────────────
  const handleDrop = useCallback(
    (_target: FieldMappingBulkItem, targetIndex: number, source: DragFieldRef) => {
      if (source.tableType === 'reference') {
        openDialog('lookup', targetIndex)
      } else {
        updateLocalField(targetIndex, {
          source_field_name: source.fieldName,
          mapping_type: 'direct',
        })
      }
      setDragSource(null)
      setDragOverTargetIndex(null)
    },
    [updateLocalField, openDialog, setDragSource]
  )

  // ── Field edit/clear/type-change handlers ───────────────
  const handleEditField = useCallback(
    (fieldIndex: number) => {
      if (!localFields) return
      const field = localFields[fieldIndex]
      selectField(field.target_field_name)
      setBottomTab('transform')
    },
    [localFields, selectField, setBottomTab]
  )

  const handleClearField = useCallback(
    (fieldIndex: number) => {
      updateLocalField(fieldIndex, {
        source_field_name: null,
        mapping_type: 'unmapped',
        constant_value: null,
        lookup_config: null,
        transformation_rule: null,
        reference_table_id: null,
      })
    },
    [updateLocalField]
  )

  const handleChangeFieldType = useCallback(
    (fieldIndex: number, type: MappingType) => {
      if (type === 'concatenate') {
        openDialog('concatenate', fieldIndex)
      } else if (type === 'lookup') {
        openDialog('lookup', fieldIndex)
      } else {
        updateLocalField(fieldIndex, { mapping_type: type })
      }
    },
    [updateLocalField, openDialog]
  )

  // ── Line click → select target field ────────────────────
  const handleLineClick = useCallback(
    (targetFieldName: string) => {
      selectField(targetFieldName)
      setBottomTab('transform')
    },
    [selectField, setBottomTab]
  )

  // ── Save success handler ────────────────────────────────
  const handleSaveSuccess = useCallback(() => {
    setDirty(false)
    void qc.invalidateQueries({ queryKey: ['field-mappings', selectedMappingId] })
  }, [setDirty, qc, selectedMappingId])

  // ── Auto-map success handler ────────────────────────────
  const handleAutoMapSuccess = useCallback(() => {
    setDirty(false)
    void qc.invalidateQueries({ queryKey: ['field-mappings', selectedMappingId] })
  }, [setDirty, qc, selectedMappingId])

  // ── Dialog save handlers ────────────────────────────────
  const handleConcatenateSave = useCallback(
    (config: { fields: string[]; separator: string; prefix?: string; suffix?: string }) => {
      if (dialogFieldIndex == null) return
      updateLocalField(dialogFieldIndex, {
        mapping_type: 'concatenate',
        source_field_name: config.fields[0] || null,
        source_fields: config as any,
      })
      closeDialog()
    },
    [dialogFieldIndex, updateLocalField, closeDialog]
  )

  const handleLookupSave = useCallback(
    (config: {
      reference_table_id: string
      source_key_field: string
      reference_key_column: string
      reference_value_column: string
      fallback_value?: string
    }) => {
      if (dialogFieldIndex == null) return
      updateLocalField(dialogFieldIndex, {
        mapping_type: 'lookup',
        source_field_name: config.source_key_field,
        reference_table_id: config.reference_table_id,
        lookup_config: config as any,
      })
      closeDialog()
    },
    [dialogFieldIndex, updateLocalField, closeDialog]
  )

  const handleReplaceSave = useCallback(
    (rule: { type: string; find: string; replace: string; regex?: boolean; case_sensitive?: boolean }) => {
      if (dialogFieldIndex == null) return
      updateLocalField(dialogFieldIndex, {
        mapping_type: 'transform',
        transformation_rule: { rules: [rule] },
      })
      closeDialog()
    },
    [dialogFieldIndex, updateLocalField, closeDialog]
  )

  return (
    <div className={isFullscreen ? 'fixed inset-0 z-50 bg-background flex flex-col' : 'flex flex-col h-full'}>
      {/* Toolbar */}
      <MappingToolbar
        projectId={projectId}
        entityTypeId={entityTypeId}
        selectedMappingId={selectedMappingId}
        onSelectMapping={selectMapping}
        localFields={localFields}
        isDirty={isDirty}
        onSaveSuccess={handleSaveSuccess}
        onAutoMapSuccess={handleAutoMapSuccess}
        onSetBottomTab={(tab) => setBottomTab(tab as any)}
        mappingStatus={mappingDetail?.status}
        versionNumber={latestVersion?.version_number}
        versionStatus={latestVersion?.baseline_status}
        pendingApprovals={0}
        isFullscreen={isFullscreen}
        onToggleFullscreen={toggleFullscreen}
      />

      {/* Main content: 2-panel + bottom */}
      <ResizablePanelGroup orientation="vertical" className="flex-1 min-h-0">
        {/* Top: Source | Target with SVG overlay */}
        <ResizablePanel defaultSize={65} minSize={30}>
          <div ref={canvasContainerRef} className="relative h-full">
            {/* SVG Lines overlay — spans both panels */}
            <MappingLinesCanvas
              localFields={localFields}
              sourceTableId={mappingDetail?.source_table_id ?? null}
              selectedFieldId={selectedFieldId}
              hoveredFieldId={hoveredFieldId}
              onLineClick={handleLineClick}
              containerRef={canvasContainerRef}
            />

            {!selectedMappingId && (
              <div className="absolute inset-0 flex items-center justify-center z-0 pointer-events-none">
                <div className="text-center text-muted-foreground">
                  <p className="text-sm font-medium">Select a mapping to start</p>
                  <p className="text-xs mt-1">Choose from the dropdown in the toolbar above</p>
                </div>
              </div>
            )}

            <ResizablePanelGroup orientation="horizontal" className="h-full">
              {/* Source Panel (Left) */}
              <ResizablePanel defaultSize={35} minSize={20} maxSize={50}>
                <SourcePanel
                  projectId={projectId}
                  mappingDetail={mappingDetail ?? null}
                  localFields={localFields}
                  clickSelectedSources={clickSelectedSources}
                  hoveredFieldId={hoveredFieldId}
                  onFieldClick={clickSourceField}
                  onFieldHover={hoverField}
                  onDragStart={setDragSource}
                  onDragEnd={() => setDragSource(null)}
                />
              </ResizablePanel>

              <ResizableHandle withHandle />

              {/* Load Table Panel (Right) */}
              <ResizablePanel defaultSize={65} minSize={30} maxSize={80}>
                <LoadTablePanel
                  mappingDetail={mappingDetail ?? null}
                  loadColumns={mappingDetail?.load_columns ?? []}
                  localFields={localFields}
                  selectedFieldId={selectedFieldId}
                  hoveredFieldId={hoveredFieldId}
                  dragOverTargetIndex={dragOverTargetIndex}
                  onSelectField={selectField}
                  onHoverField={hoverField}
                  onDrop={handleDrop}
                  onClickMap={handleClickMapTarget}
                  onEditField={handleEditField}
                  onClearField={handleClearField}
                  onChangeFieldType={handleChangeFieldType}
                  onSetDragOverIndex={setDragOverTargetIndex}
                />
              </ResizablePanel>
            </ResizablePanelGroup>
          </div>
        </ResizablePanel>

        <ResizableHandle withHandle vertical />

        {/* Bottom panel */}
        <ResizablePanel
          defaultSize={35}
          minSize={bottomCollapsed ? 4 : 15}
          maxSize={60}
          collapsible
        >
          <BottomPanel
            activeTab={bottomTab}
            collapsed={bottomCollapsed}
            mappingId={selectedMappingId}
            latestVersionId={latestVersion?.id ?? null}
            selectedFieldId={selectedFieldId}
            localFields={localFields}
            sourceColumns={sourceColumns}
            onTabChange={setBottomTab}
            onToggleCollapse={() => toggleBottom()}
            onUpdateField={updateLocalField}
            onOpenDialog={openDialog}
          />
        </ResizablePanel>
      </ResizablePanelGroup>

      {/* Dialogs */}
      <Suspense fallback={null}>
        {activeDialog === 'concatenate' && (
          <ConcatenateConfigDialog
            open
            onClose={closeDialog}
            sourceColumns={sourceColumns}
            currentFields={
              dialogFieldIndex != null && localFields?.[dialogFieldIndex]
                ? (localFields[dialogFieldIndex].source_fields as any)?.fields
                : clickSelectedSources.map((s) => s.fieldName)
            }
            currentSeparator={
              dialogFieldIndex != null && localFields?.[dialogFieldIndex]
                ? (localFields[dialogFieldIndex].source_fields as any)?.separator
                : undefined
            }
            onSave={handleConcatenateSave}
          />
        )}
        {activeDialog === 'lookup' && (
          <LookupConfigDialog
            open
            onClose={closeDialog}
            projectId={projectId}
            sourceColumns={sourceColumns}
            currentConfig={
              dialogFieldIndex != null && localFields?.[dialogFieldIndex]
                ? (localFields[dialogFieldIndex].lookup_config as any)
                : undefined
            }
            onSave={handleLookupSave}
          />
        )}
        {activeDialog === 'replace' && (
          <ReplaceConfigDialog
            open
            onClose={closeDialog}
            sourceFieldName={
              dialogFieldIndex != null && localFields?.[dialogFieldIndex]?.source_field_name
                ? localFields[dialogFieldIndex].source_field_name!
                : ''
            }
            currentRule={
              dialogFieldIndex != null && localFields?.[dialogFieldIndex]?.transformation_rule
                ? (localFields[dialogFieldIndex].transformation_rule as any)?.rules?.[0]
                : undefined
            }
            onSave={handleReplaceSave}
          />
        )}
      </Suspense>
    </div>
  )
}
