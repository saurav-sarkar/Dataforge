// ═══════════════════════════════════════════════════════════
// Mapping Toolbar — Top bar with all mapping actions
// ═══════════════════════════════════════════════════════════

import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { useRef } from 'react'
import {
  Wand2, Sparkles, Save, CheckCircle, Eye, Play, Lock, Unlock,
  GitBranch, ShieldCheck, Download, Upload, Maximize2, Minimize2,
} from 'lucide-react'
import { mappingApi } from '@/lib/mapping-api'
import { useExecuteMapping } from '@/hooks/useMappingExecution'
import type { FieldMappingBulkItem } from '@/lib/schema-mapping-types'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import { Tooltip, TooltipContent, TooltipTrigger, TooltipProvider } from '@/components/ui/tooltip'
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import MappingSelector from './MappingSelector'

interface MappingToolbarProps {
  projectId: string
  entityTypeId?: string | null
  selectedMappingId: string | null
  onSelectMapping: (id: string | null) => void
  localFields: FieldMappingBulkItem[] | null
  isDirty: boolean
  onSaveSuccess: () => void
  onAutoMapSuccess: () => void
  onSetBottomTab: (tab: string) => void
  mappingStatus?: string
  versionNumber?: number
  versionStatus?: string
  pendingApprovals?: number
  isFullscreen?: boolean
  onToggleFullscreen?: () => void
}

export default function MappingToolbar({
  projectId, entityTypeId, selectedMappingId, onSelectMapping,
  localFields, isDirty, onSaveSuccess, onAutoMapSuccess,
  onSetBottomTab, mappingStatus,
  versionNumber, versionStatus, pendingApprovals,
  isFullscreen, onToggleFullscreen,
}: MappingToolbarProps) {
  const qc = useQueryClient()
  const mappingId = selectedMappingId

  // ── Save mutation ──
  const saveMutation = useMutation({
    mutationFn: () => {
      if (!mappingId || !localFields) throw new Error('No mapping selected')
      return mappingApi.saveFieldMappings(mappingId, localFields)
    },
    onSuccess: (data) => {
      toast.success(`Saved ${data.mapped_fields}/${data.total_fields} fields (${data.mapping_percentage}%)`)
      void qc.invalidateQueries({ queryKey: ['mappings'] })
      void qc.invalidateQueries({ queryKey: ['field-mappings', mappingId] })
      onSaveSuccess()
    },
    onError: (e: Error) => toast.error(e.message),
  })

  // ── Auto-map mutation ──
  const autoMapMutation = useMutation({
    mutationFn: () => {
      if (!mappingId) throw new Error('No mapping selected')
      return mappingApi.autoMap(mappingId)
    },
    onSuccess: (data) => {
      toast.success(`Auto-mapped ${data.auto_mapped}/${data.total_fields} fields (${data.mapping_percentage}%)`)
      void qc.invalidateQueries({ queryKey: ['field-mappings', mappingId] })
      void qc.invalidateQueries({ queryKey: ['mappings'] })
      onAutoMapSuccess()
    },
    onError: (e: Error) => toast.error(e.message),
  })

  // ── Validate mutation ──
  const validateMutation = useMutation({
    mutationFn: () => {
      if (!mappingId) throw new Error('No mapping selected')
      return mappingApi.validate(mappingId)
    },
    onSuccess: (data) => {
      if (data.is_valid) {
        toast.success(`Validation passed — ${data.mapping_coverage_percent}% coverage`)
      } else {
        toast.warning(`${data.errors.length} errors, ${data.warnings.length} warnings`)
      }
      onSetBottomTab('validation')
    },
    onError: (e: Error) => toast.error(e.message),
  })

  // ── Lock/unlock mutations ──
  const lockMutation = useMutation({
    mutationFn: () => mappingApi.lock(mappingId!),
    onSuccess: () => {
      toast.success('Mapping locked')
      void qc.invalidateQueries({ queryKey: ['mappings'] })
    },
    onError: (e: Error) => toast.error(e.message),
  })

  const unlockMutation = useMutation({
    mutationFn: () => mappingApi.unlock(mappingId!),
    onSuccess: () => {
      toast.success('Mapping unlocked')
      void qc.invalidateQueries({ queryKey: ['mappings'] })
    },
    onError: (e: Error) => toast.error(e.message),
  })

  // ── Export mutation ──
  const exportMutation = useMutation({
    mutationFn: (format: 'xlsx' | 'csv') => {
      if (!mappingId) throw new Error('No mapping selected')
      return mappingApi.exportMapping(mappingId, format)
    },
    onSuccess: ({ blob, filename }) => {
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = filename
      a.click()
      URL.revokeObjectURL(url)
      toast.success(`Exported: ${filename}`)
    },
    onError: (e: Error) => toast.error(e.message),
  })

  // ── Import mutation ──
  const importFileRef = useRef<HTMLInputElement>(null)
  const importMutation = useMutation({
    mutationFn: (file: File) => {
      if (!mappingId) throw new Error('No mapping selected')
      return mappingApi.importMapping(mappingId, file)
    },
    onSuccess: (data) => {
      toast.success(`Imported: ${data.updated} updated, ${data.skipped} skipped`)
      if (data.errors.length > 0) {
        toast.warning(`${data.errors.length} import warnings`)
      }
      void qc.invalidateQueries({ queryKey: ['field-mappings', mappingId] })
      void qc.invalidateQueries({ queryKey: ['mappings'] })
      onAutoMapSuccess() // reset dirty state + refetch
    },
    onError: (e: Error) => toast.error(e.message),
  })

  const handleImportFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) importMutation.mutate(file)
    e.target.value = '' // reset for same file re-upload
  }

  // ── Execute mutation ──
  const executeMutation = useExecuteMapping()

  const isLocked = mappingStatus === 'locked'
  const hasMapping = !!mappingId

  return (
    <TooltipProvider delayDuration={200}>
    <div className="flex items-center gap-2 px-3 py-2 border-b bg-card/50 backdrop-blur-sm">
      {/* Mapping selector */}
      <MappingSelector
        projectId={projectId}
        entityTypeId={entityTypeId}
        selectedMappingId={selectedMappingId}
        onSelect={onSelectMapping}
      />

      <Separator orientation="vertical" className="h-6" />

      {/* Auto Map */}
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            variant="outline"
            size="sm"
            onClick={() => autoMapMutation.mutate()}
            disabled={!hasMapping || autoMapMutation.isPending}
          >
            <Wand2 className="h-4 w-4 mr-1" />
            Auto Map
          </Button>
        </TooltipTrigger>
        <TooltipContent>Auto-map fields using name matching &amp; synonyms</TooltipContent>
      </Tooltip>

      {/* AI Suggest */}
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            variant="outline"
            size="sm"
            onClick={() => onSetBottomTab('ai')}
            disabled={!hasMapping}
          >
            <Sparkles className="h-4 w-4 mr-1" />
            AI Suggest
          </Button>
        </TooltipTrigger>
        <TooltipContent>AI-powered field mapping suggestions</TooltipContent>
      </Tooltip>

      {/* Save */}
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            variant={isDirty ? 'default' : 'outline'}
            size="sm"
            onClick={() => saveMutation.mutate()}
            disabled={!hasMapping || !isDirty || saveMutation.isPending || isLocked}
          >
            <Save className="h-4 w-4 mr-1" />
            Save
          </Button>
        </TooltipTrigger>
        <TooltipContent>{isLocked ? 'Mapping is locked' : 'Save field mappings'}</TooltipContent>
      </Tooltip>

      {/* Validate */}
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            variant="outline"
            size="sm"
            onClick={() => validateMutation.mutate()}
            disabled={!hasMapping || validateMutation.isPending}
          >
            <CheckCircle className="h-4 w-4 mr-1" />
            Validate
          </Button>
        </TooltipTrigger>
        <TooltipContent>Validate mapping completeness &amp; correctness</TooltipContent>
      </Tooltip>

      {/* Preview */}
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            variant="outline"
            size="sm"
            onClick={() => onSetBottomTab('preview')}
            disabled={!hasMapping}
          >
            <Eye className="h-4 w-4 mr-1" />
            Preview
          </Button>
        </TooltipTrigger>
        <TooltipContent>Preview mapping transformation on sample data</TooltipContent>
      </Tooltip>

      {/* Execute */}
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            variant="outline"
            size="sm"
            disabled={!hasMapping || executeMutation.isPending}
            onClick={() => {
              if (!mappingId) return
              executeMutation.mutate(
                { mapping_id: mappingId, execution_mode: 'full' },
                {
                  onSuccess: (r) => toast.success(r.message || 'Execution started'),
                  onError: (e: Error) => toast.error(e.message),
                },
              )
            }}
          >
            <Play className="h-4 w-4 mr-1" />
            Execute
          </Button>
        </TooltipTrigger>
        <TooltipContent>Execute mapping transformation</TooltipContent>
      </Tooltip>

      <Separator orientation="vertical" className="h-6" />

      {/* Export */}
      <DropdownMenu>
        <Tooltip>
          <TooltipTrigger asChild>
            <DropdownMenuTrigger asChild>
              <Button
                variant="outline"
                size="sm"
                disabled={!hasMapping || exportMutation.isPending}
              >
                <Download className="h-4 w-4 mr-1" />
                Export
              </Button>
            </DropdownMenuTrigger>
          </TooltipTrigger>
          <TooltipContent>Export mapping to file</TooltipContent>
        </Tooltip>
        <DropdownMenuContent align="start">
          <DropdownMenuItem onClick={() => exportMutation.mutate('xlsx')}>
            Export as Excel (.xlsx)
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => exportMutation.mutate('csv')}>
            Export as CSV (.csv)
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      {/* Import */}
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            variant="outline"
            size="sm"
            disabled={!hasMapping || importMutation.isPending || isLocked}
            onClick={() => importFileRef.current?.click()}
          >
            <Upload className="h-4 w-4 mr-1" />
            Import
          </Button>
        </TooltipTrigger>
        <TooltipContent>{isLocked ? 'Mapping is locked' : 'Import reviewed mapping file'}</TooltipContent>
      </Tooltip>
      <input
        ref={importFileRef}
        type="file"
        accept=".xlsx,.csv"
        className="hidden"
        onChange={handleImportFile}
      />

      <Separator orientation="vertical" className="h-6" />

      {/* Version badge */}
      {versionNumber != null && (
        <Tooltip>
          <TooltipTrigger asChild>
            <Badge
              variant={versionStatus === 'baselined' ? 'default' : 'secondary'}
              className="cursor-pointer text-xs"
              onClick={() => onSetBottomTab('versions')}
            >
              <GitBranch className="h-3 w-3 mr-1" />
              v{versionNumber}
            </Badge>
          </TooltipTrigger>
          <TooltipContent>
            Version {versionNumber} ({versionStatus || 'draft'})
          </TooltipContent>
        </Tooltip>
      )}

      {/* Approval badge */}
      {pendingApprovals != null && pendingApprovals > 0 && (
        <Tooltip>
          <TooltipTrigger asChild>
            <Badge
              variant="outline"
              className="cursor-pointer text-xs border-amber-400 text-amber-600"
              onClick={() => onSetBottomTab('approval')}
            >
              <ShieldCheck className="h-3 w-3 mr-1" />
              {pendingApprovals} pending
            </Badge>
          </TooltipTrigger>
          <TooltipContent>Pending approval steps</TooltipContent>
        </Tooltip>
      )}

      {/* Right-aligned: Lock/Unlock + Fullscreen */}
      <div className="ml-auto flex items-center gap-1">
        {hasMapping && (
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                className="h-7 w-7"
                onClick={() => isLocked ? unlockMutation.mutate() : lockMutation.mutate()}
                disabled={lockMutation.isPending || unlockMutation.isPending}
              >
                {isLocked ? (
                  <Lock className="h-4 w-4 text-amber-500" />
                ) : (
                  <Unlock className="h-4 w-4 text-muted-foreground" />
                )}
              </Button>
            </TooltipTrigger>
            <TooltipContent>{isLocked ? 'Unlock mapping' : 'Lock mapping'}</TooltipContent>
          </Tooltip>
        )}

        {onToggleFullscreen && (
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                className="h-7 w-7"
                onClick={onToggleFullscreen}
                aria-label={isFullscreen ? 'Exit fullscreen' : 'Fullscreen'}
              >
                {isFullscreen
                  ? <Minimize2 className="h-4 w-4" />
                  : <Maximize2 className="h-4 w-4" />}
              </Button>
            </TooltipTrigger>
            <TooltipContent>{isFullscreen ? 'Exit fullscreen (Esc)' : 'Fullscreen'}</TooltipContent>
          </Tooltip>
        )}
      </div>
    </div>
    </TooltipProvider>
  )
}
