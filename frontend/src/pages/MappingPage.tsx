import { useState, useCallback, useMemo, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import {
  ArrowLeft, ArrowRight, Plus, Save, Play, Trash2,
  CheckCircle2, AlertTriangle, CircleDot, Loader2,
  Wand2, Lock, Unlock, Sparkles, ListChecks, Brain,
  ShieldCheck, Eye, History,
} from 'lucide-react'
import { toast } from 'sonner'
import { projectsApi } from '@/lib/project-api'
import type { ProjectResponse } from '@/lib/project-types'
import {
  mappingApi,
  type MappingListItem,
  type FieldMappingBulkItem,
  type ColumnDef,
} from '@/lib/mapping-api'
import { MAPPING_TYPES, STATUS_COLORS } from '@/lib/mapping-constants'
import {
  useGenerateSuggestions,
  useAISuggestions,
  useBulkSuggestAll,
} from '@/hooks/useAIMappingSuggestions'
import QualityScoreCard from '@/components/mapping/QualityScoreCard'
import BulkSuggestProgress from '@/components/mapping/BulkSuggestProgress'
import AISuggestionPanel from '@/components/mapping/AISuggestionPanel'
import MappingPreviewDialog from '@/components/mapping/MappingPreviewDialog'
import MappingValidationCard from '@/components/mapping/MappingValidationCard'
import MappingExecutionPanel from '@/components/mapping/MappingExecutionPanel'
import {
  useValidateMapping,
  useExecuteMapping,
  useMappingExecutions,
} from '@/hooks/useMappingExecution'
import type { ValidateMappingResponse } from '@/lib/mapping-execution-types'
import { usePipelineFilters } from '@/hooks/usePipelineFilters'

const STANDARD_PREFIXES = ['_load_', '_src_', '_oracle_']

// ─── Helper: extract usable source columns from column_definitions ──────────

function extractSourceColumns(colDefs: ColumnDef[] | null | undefined): string[] {
  if (!colDefs || !Array.isArray(colDefs)) return []
  return colDefs
    .map(c => c.name)
    .filter(n => !STANDARD_PREFIXES.some(p => n.startsWith(p)))
    .sort()
}

// ─── Main Component ─────────────────────────────────────────────────────────

export default function MappingPage() {
  const queryClient = useQueryClient()
  const { projectId: pipelineProjectId, entityTypeId: pipelineEntityTypeId } = usePipelineFilters()
  const [projectId, setProjectId] = useState<string>(pipelineProjectId ?? '')
  const [selectedMappingId, setSelectedMappingId] = useState<string | null>(null)
  const [showCreate, setShowCreate] = useState(false)

  // Sync project from pipeline context when it changes
  useEffect(() => {
    if (pipelineProjectId && pipelineProjectId !== projectId) {
      setProjectId(pipelineProjectId)
      setSelectedMappingId(null)
    }
  }, [pipelineProjectId]) // eslint-disable-line react-hooks/exhaustive-deps

  // ── Project list ──────────────────────────────────────────────────────────
  const { data: projects } = useQuery({
    queryKey: ['projects-for-mapping'],
    queryFn: () => projectsApi.list({ skip: 0, limit: 100 }),
  })

  // ── Mapping list ──────────────────────────────────────────────────────────
  const { data: mappings, isLoading: loadingMappings } = useQuery({
    queryKey: ['mappings', projectId, pipelineEntityTypeId],
    queryFn: () => mappingApi.list({
      project_id: projectId,
      ...(pipelineEntityTypeId ? { entity_type_id: pipelineEntityTypeId } : {}),
    }),
    enabled: !!projectId,
  })

  if (selectedMappingId) {
    return (
      <MappingDetailView
        mappingId={selectedMappingId}
        onBack={() => {
          setSelectedMappingId(null)
          queryClient.invalidateQueries({ queryKey: ['mappings'] })
        }}
      />
    )
  }

  return (
    <div className="space-y-5 max-w-[1400px]">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-foreground">Schema Mapping</h2>
          <p className="text-xs text-muted-foreground mt-0.5">
            Map source fields to Oracle Fusion load table columns
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Select value={projectId} onValueChange={setProjectId}>
            <SelectTrigger className="w-[280px] h-9 text-xs">
              <SelectValue placeholder="Select project..." />
            </SelectTrigger>
            <SelectContent>
              {projects?.items?.map((p: ProjectResponse) => (
                <SelectItem key={p.id} value={p.id}>{p.project_name}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Button
            size="sm"
            className="gap-1.5 text-xs"
            disabled={!projectId}
            onClick={() => setShowCreate(true)}
          >
            <Plus className="w-3.5 h-3.5" /> New Mapping
          </Button>
        </div>
      </div>

      {/* Mapping list */}
      {!projectId ? (
        <Card className="bg-card border-border">
          <CardContent className="py-16 text-center text-sm text-muted-foreground">
            Select a project to view its source-to-load mappings
          </CardContent>
        </Card>
      ) : loadingMappings ? (
        <Card className="bg-card border-border">
          <CardContent className="py-16 flex items-center justify-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="w-4 h-4 animate-spin" /> Loading mappings...
          </CardContent>
        </Card>
      ) : !mappings?.length ? (
        <Card className="bg-card border-border">
          <CardContent className="py-16 text-center text-sm text-muted-foreground">
            No mappings found for this project. Click "New Mapping" to create one.
          </CardContent>
        </Card>
      ) : (
        <Card className="bg-card border-border">
          <CardContent className="p-0">
            {/* Table header */}
            <div className="grid grid-cols-[1fr_1fr_1fr_100px_140px_80px] gap-0 text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-4 py-3 border-b border-border bg-muted/30">
              <div>Mapping Name</div>
              <div>Source Table</div>
              <div>Load Table</div>
              <div className="text-center">Status</div>
              <div className="text-center">Progress</div>
              <div className="text-center">Actions</div>
            </div>
            {/* Table rows */}
            {mappings.map(m => (
              <MappingRow
                key={m.id}
                mapping={m}
                onClick={() => setSelectedMappingId(m.id)}
                onDelete={() => {
                  mappingApi.delete(m.id).then(() => {
                    toast.success('Mapping deleted')
                    queryClient.invalidateQueries({ queryKey: ['mappings'] })
                  }).catch(e => toast.error(e.message))
                }}
              />
            ))}
          </CardContent>
        </Card>
      )}

      {/* Create dialog */}
      {showCreate && (
        <CreateMappingDialog
          projectId={projectId}
          onClose={() => setShowCreate(false)}
          onCreated={(id) => {
            setShowCreate(false)
            queryClient.invalidateQueries({ queryKey: ['mappings'] })
            setSelectedMappingId(id)
          }}
        />
      )}
    </div>
  )
}

// ─── Mapping Row ────────────────────────────────────────────────────────────

function MappingRow({ mapping: m, onClick, onDelete }: {
  mapping: MappingListItem
  onClick: () => void
  onDelete: () => void
}) {
  return (
    <div
      onClick={onClick}
      className="grid grid-cols-[1fr_1fr_1fr_100px_140px_80px] gap-0 items-center px-4 py-3 border-b border-border/50 cursor-pointer hover:bg-muted/30 transition-colors"
    >
      <div>
        <div className="text-xs font-medium text-foreground">{m.mapping_name}</div>
        {m.description && <div className="text-[11px] text-muted-foreground truncate">{m.description}</div>}
      </div>
      <div className="text-xs font-mono text-muted-foreground">{m.source_table_name}</div>
      <div className="text-xs font-mono text-muted-foreground">{m.load_table_name}</div>
      <div className="text-center">
        <Badge variant="outline" className={`text-[10px] ${STATUS_COLORS[m.status] ?? ''}`}>
          {m.status}
        </Badge>
      </div>
      <div className="flex items-center gap-2 px-2">
        <Progress value={m.mapping_percentage} className="h-1.5 flex-1" />
        <span className="text-[11px] font-mono text-muted-foreground w-10 text-right">
          {m.mapping_percentage}%
        </span>
      </div>
      <div className="flex justify-center">
        <Button
          variant="ghost"
          size="sm"
          className="h-7 w-7 p-0 text-muted-foreground hover:text-red-400"
          onClick={e => { e.stopPropagation(); onDelete() }}
        >
          <Trash2 className="w-3.5 h-3.5" />
        </Button>
      </div>
    </div>
  )
}

// ─── Create Mapping Dialog ──────────────────────────────────────────────────

function CreateMappingDialog({ projectId, onClose, onCreated }: {
  projectId: string
  onClose: () => void
  onCreated: (id: string) => void
}) {
  const [sourceTableId, setSourceTableId] = useState('')
  const [loadTableId, setLoadTableId] = useState('')
  const [mappingName, setMappingName] = useState('')

  const { data: sourceTables } = useQuery({
    queryKey: ['source-tables-for-mapping', projectId],
    queryFn: () => mappingApi.listSourceTables(projectId),
    enabled: !!projectId,
  })

  const { data: loadTables } = useQuery({
    queryKey: ['load-tables-for-mapping', projectId],
    queryFn: () => mappingApi.listLoadTables(projectId),
    enabled: !!projectId,
  })

  const createMutation = useMutation({
    mutationFn: () => mappingApi.create({
      project_id: projectId,
      source_table_id: sourceTableId,
      load_table_id: loadTableId,
      mapping_name: mappingName,
    }),
    onSuccess: (data) => {
      toast.success('Mapping created')
      onCreated(data.id)
    },
    onError: (e: Error) => toast.error(e.message),
  })

  // Auto-generate name when both tables selected
  const autoName = useMemo(() => {
    if (!sourceTableId || !loadTableId) return ''
    const src = sourceTables?.find(t => t.id === sourceTableId)
    const load = loadTables?.find(t => t.id === loadTableId)
    if (src && load) return `${src.table_name} → ${load.table_name}`
    return ''
  }, [sourceTableId, loadTableId, sourceTables, loadTables])

  return (
    <Dialog open onOpenChange={() => onClose()}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Create Source → Load Mapping</DialogTitle>
        </DialogHeader>
        <div className="space-y-4 py-2">
          <div>
            <label className="text-xs font-medium text-muted-foreground block mb-1.5">Source Table</label>
            <Select value={sourceTableId} onValueChange={setSourceTableId}>
              <SelectTrigger className="h-9 text-xs">
                <SelectValue placeholder="Select source table..." />
              </SelectTrigger>
              <SelectContent>
                {sourceTables?.map(t => (
                  <SelectItem key={t.id} value={t.id}>
                    {t.display_name || t.table_name}
                    <span className="text-muted-foreground ml-2">
                      ({t.row_count ?? 0} rows, {t.total_columns ?? t.column_count ?? 0} cols)
                    </span>
                    {t.transform_table_name && (
                      <span className="text-emerald-500 ml-1 text-[10px]">
                        ✓ Transformed v{t.transform_iteration}
                      </span>
                    )}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground block mb-1.5">Load Table</label>
            <Select value={loadTableId} onValueChange={setLoadTableId}>
              <SelectTrigger className="h-9 text-xs">
                <SelectValue placeholder="Select load table..." />
              </SelectTrigger>
              <SelectContent>
                {loadTables?.map(t => (
                  <SelectItem key={t.id} value={t.id}>
                    {t.display_name || t.table_name}
                    <span className="text-muted-foreground ml-2">
                      ({t.column_count} cols)
                    </span>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground block mb-1.5">Mapping Name</label>
            <Input
              className="h-9 text-xs"
              placeholder={autoName || 'Enter mapping name...'}
              value={mappingName}
              onChange={e => setMappingName(e.target.value)}
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Cancel</Button>
          <Button
            size="sm"
            disabled={!sourceTableId || !loadTableId || createMutation.isPending}
            onClick={() => {
              if (!mappingName && autoName) setMappingName(autoName)
              createMutation.mutate()
            }}
          >
            {createMutation.isPending && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
            Create
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

// ─── Mapping Detail View ────────────────────────────────────────────────────

function MappingDetailView({ mappingId, onBack }: {
  mappingId: string
  onBack: () => void
}) {
  const queryClient = useQueryClient()

  // AI state
  const [showSuggestionPanel, setShowSuggestionPanel] = useState(false)
  const [bulkTaskId, setBulkTaskId] = useState<string | null>(null)

  // Execution state
  const [showExecutionPanel, setShowExecutionPanel] = useState(false)
  const [showPreviewDialog, setShowPreviewDialog] = useState(false)
  const [validationResult, setValidationResult] = useState<ValidateMappingResponse | null>(null)
  const execValidateMutation = useValidateMapping()
  const executeMapping = useExecuteMapping()
  const { data: executions } = useMappingExecutions(mappingId)
  const executionCount = executions?.total ?? 0

  // AI hooks
  const generateSuggestions = useGenerateSuggestions(mappingId)
  const { data: pendingSuggestions } = useAISuggestions(mappingId, { status: 'pending' })
  const bulkSuggestAll = useBulkSuggestAll(mappingId)

  const pendingCount = pendingSuggestions?.total ?? 0

  // Fetch mapping header
  const { data: mapping, isLoading: loadingMapping } = useQuery({
    queryKey: ['mapping-detail', mappingId],
    queryFn: () => mappingApi.get(mappingId),
  })

  // Fetch field mappings
  const { data: fieldMappings, isLoading: loadingFields } = useQuery({
    queryKey: ['field-mappings', mappingId],
    queryFn: () => mappingApi.getFieldMappings(mappingId),
  })

  // Local editable state (initialized from server data)
  const [localFields, setLocalFields] = useState<FieldMappingBulkItem[] | null>(null)
  const [isDirty, setIsDirty] = useState(false)

  // Initialize local fields from server data
  const editableFields = useMemo(() => {
    if (localFields) return localFields
    if (!fieldMappings) return []
    return fieldMappings.map(fm => ({
      id: fm.id,
      target_field_name: fm.target_field_name,
      target_field_type: fm.target_field_type,
      source_field_name: fm.source_field_name,
      mapping_type: fm.mapping_type,
      is_required: fm.is_required,
      constant_value: fm.constant_value,
      default_value: fm.default_value,
      lookup_config: fm.lookup_config,
      transformation_rule: fm.transformation_rule,
      reference_table_id: fm.reference_table_id,
    }))
  }, [localFields, fieldMappings])

  // Source column names for dropdowns
  const sourceColumns = useMemo(
    () => extractSourceColumns(mapping?.source_columns),
    [mapping?.source_columns]
  )

  // Update a single field mapping
  const updateField = useCallback((idx: number, updates: Partial<FieldMappingBulkItem>) => {
    setLocalFields(prev => {
      const fields = prev ?? editableFields
      const next = [...fields]
      next[idx] = { ...next[idx], ...updates }
      // Auto-set mapping_type when source is selected
      if (updates.source_field_name !== undefined) {
        if (updates.source_field_name && next[idx].mapping_type === 'unmapped') {
          next[idx].mapping_type = 'direct'
        } else if (!updates.source_field_name && next[idx].mapping_type === 'direct') {
          next[idx].mapping_type = 'unmapped'
        }
      }
      return next
    })
    setIsDirty(true)
  }, [editableFields])

  // Save mutation
  const saveMutation = useMutation({
    mutationFn: () => mappingApi.saveFieldMappings(mappingId, localFields ?? editableFields),
    onSuccess: (result) => {
      toast.success(`Saved: ${result.mapped_fields}/${result.total_fields} fields mapped (${result.mapping_percentage}%)`)
      setIsDirty(false)
      queryClient.invalidateQueries({ queryKey: ['field-mappings', mappingId] })
      queryClient.invalidateQueries({ queryKey: ['mapping-detail', mappingId] })
    },
    onError: (e: Error) => toast.error(e.message),
  })

  // Validate mutation
  const validateMutation = useMutation({
    mutationFn: () => mappingApi.validate(mappingId),
    onSuccess: (result) => {
      if (result.is_valid) {
        toast.success(`Valid! ${result.mapping_coverage_percent}% coverage`)
      } else {
        toast.error(`${result.errors.length} error(s): ${result.unmapped_required_fields.join(', ')}`)
      }
    },
    onError: (e: Error) => toast.error(e.message),
  })

  // Auto Map mutation
  const autoMapMutation = useMutation({
    mutationFn: () => mappingApi.autoMap(mappingId),
    onSuccess: (result) => {
      toast.success(`Auto-mapped ${result.auto_mapped}/${result.total_fields} fields (${result.mapping_percentage}%)`)
      setLocalFields(null)
      setIsDirty(false)
      queryClient.invalidateQueries({ queryKey: ['field-mappings', mappingId] })
      queryClient.invalidateQueries({ queryKey: ['mapping-detail', mappingId] })
    },
    onError: (e: Error) => toast.error(e.message),
  })

  // Lock mutation
  const lockMutation = useMutation({
    mutationFn: () => mappingApi.lock(mappingId),
    onSuccess: (result) => {
      toast.success(result.message || 'Mapping locked')
      queryClient.invalidateQueries({ queryKey: ['mapping-detail', mappingId] })
    },
    onError: (e: Error) => toast.error(e.message),
  })

  // Unlock mutation
  const unlockMutation = useMutation({
    mutationFn: () => mappingApi.unlock(mappingId),
    onSuccess: (result) => {
      toast.success(result.message || 'Mapping unlocked')
      queryClient.invalidateQueries({ queryKey: ['mapping-detail', mappingId] })
    },
    onError: (e: Error) => toast.error(e.message),
  })

  const isLocked = mapping?.status === 'locked'

  // Build AI metadata lookup from server field mappings
  const aiMeta = useMemo(() => {
    const map: Record<string, { confidence: number | null; reasoning: string | null; suggested: boolean }> = {}
    if (fieldMappings) {
      for (const fm of fieldMappings) {
        map[fm.target_field_name] = {
          confidence: fm.ai_confidence,
          reasoning: fm.ai_reasoning,
          suggested: fm.ai_suggested,
        }
      }
    }
    return map
  }, [fieldMappings])

  // Computed stats
  const stats = useMemo(() => {
    const fields = localFields ?? editableFields
    const total = fields.length
    const mapped = fields.filter(f =>
      f.mapping_type !== 'unmapped' && (f.source_field_name || f.constant_value || f.default_value)
    ).length
    const required = fields.filter(f => f.is_required).length
    const unmappedRequired = fields.filter(f =>
      f.is_required && f.mapping_type === 'unmapped' && !f.source_field_name
    ).length
    return { total, mapped, required, unmappedRequired, pct: total ? Math.round(mapped / total * 100) : 0 }
  }, [localFields, editableFields])

  if (loadingMapping || loadingFields) {
    return (
      <div className="flex items-center justify-center py-20 text-sm text-muted-foreground gap-2">
        <Loader2 className="w-4 h-4 animate-spin" /> Loading mapping...
      </div>
    )
  }

  if (!mapping) {
    return (
      <div className="text-center py-20 text-sm text-muted-foreground">Mapping not found</div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="sm" className="h-8 w-8 p-0" onClick={onBack}>
            <ArrowLeft className="w-4 h-4" />
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-semibold text-foreground">{mapping.mapping_name}</h2>
              <Badge variant="outline" className={`text-[10px] ${STATUS_COLORS[mapping.status] ?? ''}`}>
                {mapping.status}
              </Badge>
            </div>
            <p className="text-xs text-muted-foreground mt-0.5">
              {mapping.source_table_name}
              <ArrowRight className="w-3 h-3 inline mx-1.5 text-muted-foreground/50" />
              {mapping.load_table_name}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {!isLocked && (
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5 text-xs"
              disabled={autoMapMutation.isPending}
              onClick={() => autoMapMutation.mutate()}
            >
              {autoMapMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Wand2 className="w-3.5 h-3.5" />}
              Auto Map
            </Button>
          )}
          {!isLocked && (
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5 text-xs border-purple-500/30 text-purple-400 hover:text-purple-300"
              disabled={generateSuggestions.isPending}
              onClick={() => {
                generateSuggestions.mutate(undefined, {
                  onSuccess: () => setShowSuggestionPanel(true),
                })
              }}
            >
              {generateSuggestions.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
              AI Suggest
            </Button>
          )}
          <Button
            variant="outline"
            size="sm"
            className="gap-1.5 text-xs"
            onClick={() => setShowSuggestionPanel(true)}
          >
            <ListChecks className="w-3.5 h-3.5" />
            Review
            {pendingCount > 0 && (
              <Badge variant="destructive" className="text-[9px] px-1 h-4 ml-0.5">
                {pendingCount}
              </Badge>
            )}
          </Button>
          {!isLocked && (
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5 text-xs border-purple-500/30 text-purple-400 hover:text-purple-300"
              disabled={bulkSuggestAll.isPending}
              onClick={() => {
                bulkSuggestAll.mutate(undefined, {
                  onSuccess: (data) => setBulkTaskId(data.task_id),
                })
              }}
            >
              {bulkSuggestAll.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Brain className="w-3.5 h-3.5" />}
              Suggest All
            </Button>
          )}
          {!isLocked && (
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5 text-xs"
              disabled={validateMutation.isPending}
              onClick={() => {
                if (isDirty) {
                  saveMutation.mutate(undefined, { onSuccess: () => validateMutation.mutate() })
                } else {
                  validateMutation.mutate()
                }
              }}
            >
              {validateMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
              Validate
            </Button>
          )}
          {!isLocked && (
            <Button
              size="sm"
              className="gap-1.5 text-xs"
              disabled={!isDirty || saveMutation.isPending}
              onClick={() => saveMutation.mutate()}
            >
              {saveMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
              Save
            </Button>
          )}
          <div className="w-px h-6 bg-border mx-1" />
          {isLocked ? (
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5 text-xs border-violet-500/30 text-violet-400 hover:text-violet-300"
              disabled={unlockMutation.isPending}
              onClick={() => unlockMutation.mutate()}
            >
              {unlockMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Unlock className="w-3.5 h-3.5" />}
              Unlock
            </Button>
          ) : (
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5 text-xs border-violet-500/30 text-violet-400 hover:text-violet-300"
              disabled={lockMutation.isPending || isDirty}
              onClick={() => lockMutation.mutate()}
              title={isDirty ? 'Save changes before locking' : 'Lock mapping to prevent further edits'}
            >
              {lockMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Lock className="w-3.5 h-3.5" />}
              Lock
            </Button>
          )}
          <div className="w-px h-6 bg-border mx-1" />
          {/* Execution buttons */}
          <Button
            variant="outline"
            size="sm"
            className="gap-1.5 text-xs"
            disabled={execValidateMutation.isPending}
            onClick={() => {
              execValidateMutation.mutate(
                { mapping_id: mappingId },
                { onSuccess: (data) => setValidationResult(data) },
              )
            }}
          >
            {execValidateMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <ShieldCheck className="w-3.5 h-3.5" />}
            Validate
          </Button>
          <Button
            variant="outline"
            size="sm"
            className="gap-1.5 text-xs"
            onClick={() => setShowPreviewDialog(true)}
          >
            <Eye className="w-3.5 h-3.5" /> Preview
          </Button>
          <Button
            size="sm"
            className="gap-1.5 text-xs"
            disabled={executeMapping.isPending}
            onClick={() => {
              executeMapping.mutate(
                { mapping_id: mappingId, execution_mode: 'full' },
                {
                  onSuccess: (r) => {
                    toast.success(r.message || 'Execution started')
                    setShowExecutionPanel(true)
                  },
                  onError: (e) => toast.error(e.message),
                },
              )
            }}
          >
            {executeMapping.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            Execute
          </Button>
          <Button
            variant="outline"
            size="sm"
            className="gap-1.5 text-xs"
            onClick={() => setShowExecutionPanel(true)}
          >
            <History className="w-3.5 h-3.5" />
            History
            {executionCount > 0 && (
              <Badge variant="secondary" className="text-[9px] px-1 h-4 ml-0.5">
                {executionCount}
              </Badge>
            )}
          </Button>
        </div>
      </div>

      {/* Execution Validation Result */}
      {validationResult && (
        <MappingValidationCard result={validationResult} />
      )}

      {/* Summary stats */}
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          <span className="text-xs text-muted-foreground">
            <strong className="text-foreground">{stats.mapped}</strong>/{stats.total} mapped
          </span>
        </div>
        <div className="flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-400" />
          <span className="text-xs text-muted-foreground">
            <strong className="text-foreground">{stats.required}</strong> required
          </span>
        </div>
        {stats.unmappedRequired > 0 && (
          <div className="flex items-center gap-2">
            <CircleDot className="w-4 h-4 text-red-400" />
            <span className="text-xs text-red-400">
              <strong>{stats.unmappedRequired}</strong> required unmapped
            </span>
          </div>
        )}
        <div className="flex items-center gap-2 ml-auto">
          <Progress value={stats.pct} className="h-2 w-32" />
          <span className="text-xs font-mono text-muted-foreground">{stats.pct}%</span>
        </div>
      </div>

      {/* Bulk suggest progress */}
      {bulkTaskId && (
        <BulkSuggestProgress
          mappingId={mappingId}
          taskId={bulkTaskId}
          onComplete={() => {
            setBulkTaskId(null)
            queryClient.invalidateQueries({ queryKey: ['ai-mapping', 'suggestions', mappingId] })
            queryClient.invalidateQueries({ queryKey: ['ai-mapping', 'quality', mappingId] })
          }}
          onError={(err) => {
            setBulkTaskId(null)
            toast.error(err)
          }}
        />
      )}

      {/* Quality score */}
      <QualityScoreCard mappingId={mappingId} />

      {/* Field mapping grid */}
      <Card className="bg-card border-border">
        <CardContent className="p-0">
          <div className="overflow-auto" style={{ maxHeight: 'calc(100vh - var(--pipeline-chrome-offset, 0px) - 380px)' }}>
            <div className="min-w-[900px]">
              {/* Grid header */}
              <div className="grid grid-cols-[1fr_40px_1fr_120px_140px_60px] gap-0 text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-4 py-3 border-b border-border bg-muted/30 sticky top-0 z-10">
                <div>Target Field (Load)</div>
                <div />
                <div>Source Field</div>
                <div className="text-center">Mapping Type</div>
                <div>Constant / Default</div>
                <div className="text-center">AI</div>
              </div>
              {/* Grid rows */}
              {editableFields.map((field, idx) => (
                <FieldMappingRow
                  key={field.target_field_name}
                  field={field}
                  sourceColumns={sourceColumns}
                  onChange={(updates) => updateField(idx, updates)}
                  disabled={isLocked}
                  aiInfo={aiMeta[field.target_field_name]}
                />
              ))}
              {editableFields.length === 0 && (
                <div className="px-4 py-8 text-center text-xs text-muted-foreground">
                  No field mappings. Verify the load table has column definitions.
                </div>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* AI Suggestion Panel */}
      <AISuggestionPanel
        mappingId={mappingId}
        sourceColumns={sourceColumns}
        open={showSuggestionPanel}
        onOpenChange={setShowSuggestionPanel}
      />

      {/* Mapping Preview Dialog */}
      <MappingPreviewDialog
        mappingId={mappingId}
        open={showPreviewDialog}
        onOpenChange={setShowPreviewDialog}
      />

      {/* Mapping Execution Panel */}
      <MappingExecutionPanel
        mappingId={mappingId}
        open={showExecutionPanel}
        onOpenChange={setShowExecutionPanel}
      />
    </div>
  )
}

// ─── Field Mapping Row ──────────────────────────────────────────────────────

function FieldMappingRow({ field, sourceColumns, onChange, disabled, aiInfo }: {
  field: FieldMappingBulkItem
  sourceColumns: string[]
  onChange: (updates: Partial<FieldMappingBulkItem>) => void
  disabled?: boolean
  aiInfo?: { confidence: number | null; reasoning: string | null; suggested: boolean }
}) {
  const isMapped = field.mapping_type !== 'unmapped' && (field.source_field_name || field.constant_value || field.default_value)
  const showConstant = field.mapping_type === 'constant' || field.mapping_type === 'expression'
  const confidence = aiInfo?.confidence ?? null

  return (
    <div className={`grid grid-cols-[1fr_40px_1fr_120px_140px_60px] gap-0 items-center px-4 py-2.5 border-b border-border/50 transition-colors ${
      !isMapped && field.is_required ? 'bg-red-500/5' : isMapped ? '' : 'bg-muted/10'
    } ${disabled ? 'opacity-75' : ''}`}>
      {/* Target field */}
      <div>
        <span className="text-xs font-mono font-medium text-foreground">{field.target_field_name}</span>
        <span className="text-[11px] text-muted-foreground ml-2">{field.target_field_type}</span>
        {field.is_required && <span className="text-[10px] text-red-400 ml-1.5">*REQ</span>}
      </div>

      {/* Arrow */}
      <div className="flex justify-center">
        <div className={`w-6 h-6 rounded-full flex items-center justify-center ${
          isMapped ? 'bg-emerald-500/15' : 'bg-muted'
        }`}>
          <ArrowRight className={`w-3 h-3 ${isMapped ? 'text-emerald-400' : 'text-muted-foreground/40'}`} />
        </div>
      </div>

      {/* Source field selector */}
      <div>
        {showConstant ? (
          <Input
            className="h-7 text-xs font-mono"
            placeholder="Enter constant value..."
            value={field.constant_value ?? ''}
            onChange={e => onChange({ constant_value: e.target.value || null })}
            disabled={disabled}
          />
        ) : (
          <Select
            value={field.source_field_name ?? '__none__'}
            onValueChange={v => onChange({ source_field_name: v === '__none__' ? null : v })}
            disabled={disabled}
          >
            <SelectTrigger className="h-7 text-xs font-mono">
              <SelectValue placeholder="— unmapped —" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="__none__">
                <span className="text-muted-foreground">— unmapped —</span>
              </SelectItem>
              {sourceColumns.map(col => (
                <SelectItem key={col} value={col}>{col}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        )}
      </div>

      {/* Mapping type */}
      <div className="px-1">
        <Select
          value={field.mapping_type}
          onValueChange={v => onChange({ mapping_type: v })}
          disabled={disabled}
        >
          <SelectTrigger className="h-7 text-[11px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {MAPPING_TYPES.map(t => (
              <SelectItem key={t.value} value={t.value}>{t.label}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Default value */}
      <div>
        {!showConstant && (
          <Input
            className="h-7 text-[11px] font-mono"
            placeholder="default..."
            value={field.default_value ?? ''}
            onChange={e => onChange({ default_value: e.target.value || null })}
            disabled={disabled}
          />
        )}
      </div>

      {/* AI confidence */}
      <div className="flex justify-center" title={aiInfo?.reasoning ?? ''}>
        {aiInfo?.suggested && confidence !== null ? (
          <div className={`flex items-center gap-1 text-[10px] font-mono ${
            confidence >= 90 ? 'text-emerald-400' :
            confidence >= 70 ? 'text-amber-400' :
            confidence >= 40 ? 'text-orange-400' :
            'text-muted-foreground'
          }`}>
            <Sparkles className="w-3 h-3" />
            {confidence}%
          </div>
        ) : (
          <span className="text-[10px] text-muted-foreground/30">—</span>
        )}
      </div>
    </div>
  )
}
