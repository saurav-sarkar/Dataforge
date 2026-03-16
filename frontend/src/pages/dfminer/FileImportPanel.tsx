// ============================================================================
// DFMiner — File Import Panel (Sidebar)
// Upload csv/xlsx/xls → parse → preview → export to ref/source tables.
// ============================================================================

import { useState, useCallback, useRef, useMemo } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import {
  Upload, FileSpreadsheet, Trash2, Loader2, Eye,
  TableProperties, Database, FolderOpen, Globe, CheckCircle2,
} from 'lucide-react'
import { toast } from 'sonner'
import OracleDataGrid from '@/components/OracleDataGrid'
import {
  useDFMinerFileImports,
  useUploadFileImport,
  useFileImportPreview,
  useCreateRefTableFromFile,
  useCreateSourceTableFromFile,
  useDeleteFileImport,
  useDASMProjects,
} from '@/hooks/useDFMiner'
import type {
  FileImportListItem,
  DASMProjectSummary,
} from '@/lib/dfminer-types'


export default function FileImportPanel() {
  // ─── Upload state ─────────────────────────────────────────────────────────
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [saveToMinio, setSaveToMinio] = useState(false)
  const [isDragging, setIsDragging] = useState(false)

  // ─── List ─────────────────────────────────────────────────────────────────
  const { data: importsList, isLoading: listLoading } = useDFMinerFileImports()
  const imports = importsList?.items ?? []

  // ─── Preview dialog ───────────────────────────────────────────────────────
  const [previewId, setPreviewId] = useState<string | null>(null)
  const [previewOpen, setPreviewOpen] = useState(false)
  const { data: previewData, isLoading: previewLoading } = useFileImportPreview(
    previewOpen ? previewId : null, 500,
  )

  // ─── Ref table dialog ────────────────────────────────────────────────────
  const [refDialogOpen, setRefDialogOpen] = useState(false)
  const [refImportId, setRefImportId] = useState('')
  const [refTableName, setRefTableName] = useState('')
  const [refDisplayName, setRefDisplayName] = useState('')
  const [refDescription, setRefDescription] = useState('')
  const [refIsGlobal, setRefIsGlobal] = useState(true)
  const [refProjectId, setRefProjectId] = useState('')

  // ─── Source table dialog ──────────────────────────────────────────────────
  const [srcDialogOpen, setSrcDialogOpen] = useState(false)
  const [srcImportId, setSrcImportId] = useState('')
  const [srcEntityCode, setSrcEntityCode] = useState('')
  const [srcDisplayName, setSrcDisplayName] = useState('')
  const [srcDescription, setSrcDescription] = useState('')
  const [srcProjectId, setSrcProjectId] = useState('')

  // ─── Projects ─────────────────────────────────────────────────────────────
  const { data: dasmProjects, isLoading: projectsLoading } = useDASMProjects()

  // ─── Mutations ────────────────────────────────────────────────────────────
  const uploadMutation = useUploadFileImport()
  const refTableMutation = useCreateRefTableFromFile()
  const srcTableMutation = useCreateSourceTableFromFile()
  const deleteMutation = useDeleteFileImport()

  // ─── Handlers ─────────────────────────────────────────────────────────────

  const handleFileSelect = useCallback((files: FileList | null) => {
    if (!files?.length) return
    const file = files[0]
    uploadMutation.mutate(
      { file, save_to_minio: saveToMinio },
      {
        onSuccess: (data) => {
          toast.success(data.message)
        },
        onError: (err) => {
          toast.error(err.message)
        },
      },
    )
    if (fileInputRef.current) fileInputRef.current.value = ''
  }, [saveToMinio, uploadMutation])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
    handleFileSelect(e.dataTransfer.files)
  }, [handleFileSelect])

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }, [])

  const handleDragLeave = useCallback(() => setIsDragging(false), [])

  const openRefDialog = (item: FileImportListItem) => {
    const safeName = item.original_filename
      .replace(/\.[^.]+$/, '')
      .replace(/[^a-zA-Z0-9_]/g, '_')
      .toLowerCase()
      .slice(0, 40)
    setRefImportId(item.id)
    setRefTableName(safeName)
    setRefDisplayName(item.display_name || item.original_filename.replace(/\.[^.]+$/, ''))
    setRefDescription('')
    setRefIsGlobal(true)
    setRefProjectId('')
    setRefDialogOpen(true)
  }

  const openSrcDialog = (item: FileImportListItem) => {
    setSrcImportId(item.id)
    setSrcEntityCode('')
    setSrcDisplayName(item.display_name || item.original_filename.replace(/\.[^.]+$/, ''))
    setSrcDescription('')
    setSrcProjectId('')
    setSrcDialogOpen(true)
  }

  const handleRefConfirm = () => {
    if (!refTableName.trim()) return
    if (!refIsGlobal && !refProjectId) return

    refTableMutation.mutate(
      {
        importId: refImportId,
        data: {
          table_name: refTableName.trim(),
          project_id: refIsGlobal ? undefined : refProjectId,
          display_name: refDisplayName || undefined,
          description: refDescription || undefined,
        },
      },
      {
        onSuccess: (data) => {
          toast.success(data.message)
          setRefDialogOpen(false)
        },
        onError: (err) => toast.error(err.message),
      },
    )
  }

  const handleSrcConfirm = () => {
    if (!srcProjectId || !srcEntityCode.trim()) return

    srcTableMutation.mutate(
      {
        importId: srcImportId,
        data: {
          project_id: srcProjectId,
          entity_code: srcEntityCode.trim(),
          display_name: srcDisplayName || undefined,
          description: srcDescription || undefined,
        },
      },
      {
        onSuccess: (data) => {
          toast.success(data.message)
          setSrcDialogOpen(false)
        },
        onError: (err) => toast.error(err.message),
      },
    )
  }

  const handleDelete = (id: string) => {
    deleteMutation.mutate(id, {
      onSuccess: () => toast.success('Import deleted'),
      onError: (err) => toast.error(err.message),
    })
  }

  // ─── Preview grid data transform ─────────────────────────────────────────
  const previewGridRows = useMemo(() =>
    previewData?.rows?.map(row =>
      Object.fromEntries((previewData.columns ?? []).map((col, i) => [col, row[i]]))
    ) ?? [],
    [previewData],
  )

  // ─── Format helpers ───────────────────────────────────────────────────────
  const formatSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  const statusColor = (s: string) => {
    if (s === 'parsed') return 'bg-blue-500/10 text-blue-600 border-blue-200'
    if (s === 'exported') return 'bg-green-500/10 text-green-600 border-green-200'
    if (s === 'failed') return 'bg-red-500/10 text-red-600 border-red-200'
    return 'bg-muted text-muted-foreground'
  }

  // ─── Render ───────────────────────────────────────────────────────────────

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-3 space-y-2 border-b">
        <div className="flex items-center gap-2 text-sm font-medium">
          <FileSpreadsheet className="h-4 w-4" />
          File Import
        </div>

        {/* Drop zone */}
        <div
          className={`border-2 border-dashed rounded-md p-3 text-center cursor-pointer transition-colors ${
            isDragging
              ? 'border-primary bg-primary/5'
              : 'border-muted-foreground/25 hover:border-primary/50'
          }`}
          onDrop={handleDrop}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onClick={() => fileInputRef.current?.click()}
        >
          {uploadMutation.isPending ? (
            <div className="flex items-center justify-center gap-2 text-xs text-muted-foreground">
              <Loader2 className="w-4 h-4 animate-spin" />
              Parsing...
            </div>
          ) : (
            <>
              <Upload className="w-5 h-5 mx-auto text-muted-foreground mb-1" />
              <p className="text-[11px] text-muted-foreground">
                Drop <span className="font-medium">.csv .xlsx .xls</span> here
              </p>
            </>
          )}
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,.xlsx,.xls"
            className="hidden"
            onChange={e => handleFileSelect(e.target.files)}
          />
        </div>

        {/* Save to MinIO toggle */}
        <div className="flex items-center gap-2">
          <Switch
            id="save-minio"
            checked={saveToMinio}
            onCheckedChange={setSaveToMinio}
            className="scale-75"
          />
          <Label htmlFor="save-minio" className="text-[11px] text-muted-foreground cursor-pointer">
            Save file to MinIO
          </Label>
        </div>
      </div>

      {/* Import list */}
      <ScrollArea className="flex-1">
        <div className="p-2 space-y-1.5">
          {listLoading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-4 h-4 animate-spin text-muted-foreground" />
            </div>
          ) : imports.length === 0 ? (
            <p className="text-center text-[11px] text-muted-foreground py-8">
              No files imported yet
            </p>
          ) : (
            imports.map(item => (
              <div
                key={item.id}
                className="border rounded-md p-2 space-y-1.5 bg-card hover:border-primary/30 transition-colors"
              >
                <div className="flex items-start justify-between gap-1">
                  <div className="min-w-0 flex-1">
                    <p className="text-[11px] font-medium truncate" title={item.original_filename}>
                      {item.original_filename}
                    </p>
                    <div className="flex items-center gap-1.5 mt-0.5">
                      <Badge variant="outline" className={`text-[9px] px-1 py-0 h-4 ${statusColor(item.status)}`}>
                        {item.status}
                      </Badge>
                      <span className="text-[10px] text-muted-foreground">
                        {item.row_count.toLocaleString()} rows, {item.column_count} cols
                      </span>
                      <span className="text-[10px] text-muted-foreground">
                        {formatSize(item.file_size_bytes)}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Actions */}
                <div className="flex items-center gap-1">
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-6 text-[10px] px-1.5 gap-1"
                    onClick={() => { setPreviewId(item.id); setPreviewOpen(true) }}
                  >
                    <Eye className="w-3 h-3" />
                    Preview
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-6 text-[10px] px-1.5 gap-1"
                    onClick={() => openRefDialog(item)}
                    disabled={item.status === 'failed'}
                  >
                    <TableProperties className="w-3 h-3" />
                    Ref Table
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-6 text-[10px] px-1.5 gap-1"
                    onClick={() => openSrcDialog(item)}
                    disabled={item.status === 'failed'}
                  >
                    <Database className="w-3 h-3" />
                    Source
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-6 text-[10px] px-1.5 gap-1 text-destructive hover:text-destructive"
                    onClick={() => handleDelete(item.id)}
                    disabled={deleteMutation.isPending}
                  >
                    <Trash2 className="w-3 h-3" />
                  </Button>
                </div>
              </div>
            ))
          )}
        </div>
      </ScrollArea>

      {/* ─── Preview Dialog ──────────────────────────────────────────────────── */}
      <Dialog open={previewOpen} onOpenChange={setPreviewOpen}>
        <DialogContent className="max-w-[90vw] max-h-[85vh] flex flex-col">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-sm">
              <Eye className="w-4 h-4" />
              Preview: {previewData?.original_filename ?? '...'}
              {previewData && (
                <Badge variant="outline" className="text-[10px] ml-2">
                  {previewData.total_rows.toLocaleString()} rows total, showing {previewData.preview_rows}
                </Badge>
              )}
            </DialogTitle>
          </DialogHeader>
          <div className="flex-1 min-h-0">
            {previewLoading ? (
              <div className="flex items-center justify-center h-48">
                <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
              </div>
            ) : previewData ? (
              <OracleDataGrid
                rows={previewGridRows}
                columns={previewData.columns}
                totalRows={previewData.total_rows}
              />
            ) : (
              <p className="text-center text-sm text-muted-foreground py-12">No data</p>
            )}
          </div>
        </DialogContent>
      </Dialog>

      {/* ─── Create Ref Table Dialog ─────────────────────────────────────────── */}
      <Dialog open={refDialogOpen} onOpenChange={setRefDialogOpen}>
        <DialogContent className="sm:max-w-[460px]">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <TableProperties className="w-4 h-4" />
              Create Reference Table
            </DialogTitle>
          </DialogHeader>
          <div className="space-y-3 py-2">
            <div className="space-y-1.5">
              <Label className="text-xs">Table Name <span className="text-destructive">*</span></Label>
              <div className="flex items-center gap-1.5">
                <span className="text-xs text-muted-foreground whitespace-nowrap">ref_dfm_</span>
                <Input
                  value={refTableName}
                  onChange={e => setRefTableName(e.target.value.replace(/[^a-zA-Z0-9_]/g, '_').toLowerCase())}
                  placeholder="country_codes"
                  className="h-8 text-xs"
                  maxLength={40}
                />
              </div>
              <p className="text-[10px] text-muted-foreground">Lowercase, underscores only.</p>
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Display Name</Label>
              <Input
                value={refDisplayName}
                onChange={e => setRefDisplayName(e.target.value)}
                placeholder="Country Codes"
                className="h-8 text-xs"
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Description</Label>
              <Textarea
                value={refDescription}
                onChange={e => setRefDescription(e.target.value)}
                placeholder="What is this reference data for?"
                className="text-xs min-h-[50px] resize-none"
                rows={2}
              />
            </div>

            {/* Global toggle */}
            <div className="flex items-center justify-between rounded-md border p-2.5">
              <div className="flex items-center gap-2">
                <Globe className="w-4 h-4 text-muted-foreground" />
                <div>
                  <p className="text-xs font-medium">Global (cross-project)</p>
                  <p className="text-[10px] text-muted-foreground">Available to all projects for transformation rules</p>
                </div>
              </div>
              <Switch
                checked={refIsGlobal}
                onCheckedChange={setRefIsGlobal}
              />
            </div>

            {/* Project selector (hidden when global) */}
            {!refIsGlobal && (
              <div className="space-y-1.5">
                <Label className="text-xs">Project <span className="text-destructive">*</span></Label>
                {projectsLoading ? (
                  <p className="text-xs text-muted-foreground flex items-center gap-1.5">
                    <Loader2 className="w-3 h-3 animate-spin" /> Loading...
                  </p>
                ) : (
                  <Select value={refProjectId} onValueChange={setRefProjectId}>
                    <SelectTrigger className="h-8 text-xs">
                      <SelectValue placeholder="Select a project" />
                    </SelectTrigger>
                    <SelectContent>
                      {(dasmProjects ?? []).map((p: DASMProjectSummary) => (
                        <SelectItem key={p.id} value={p.id}>
                          <span className="flex items-center gap-2">
                            <FolderOpen className="w-3 h-3" />
                            {p.project_code} — {p.project_name}
                          </span>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              </div>
            )}
          </div>
          <DialogFooter>
            <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => setRefDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              size="sm"
              className="h-8 text-xs gap-1.5"
              onClick={handleRefConfirm}
              disabled={
                !refTableName.trim() ||
                (!refIsGlobal && !refProjectId) ||
                refTableMutation.isPending
              }
            >
              {refTableMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <CheckCircle2 className="w-3 h-3" />}
              {refTableMutation.isPending ? 'Creating...' : 'Create Table'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* ─── Create Source Table Dialog ───────────────────────────────────────── */}
      <Dialog open={srcDialogOpen} onOpenChange={setSrcDialogOpen}>
        <DialogContent className="sm:max-w-[460px]">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Database className="w-4 h-4" />
              Create Source Table
            </DialogTitle>
          </DialogHeader>
          <div className="space-y-3 py-2">
            <div className="space-y-1.5">
              <Label className="text-xs">Project <span className="text-destructive">*</span></Label>
              {projectsLoading ? (
                <p className="text-xs text-muted-foreground flex items-center gap-1.5">
                  <Loader2 className="w-3 h-3 animate-spin" /> Loading...
                </p>
              ) : (
                <Select value={srcProjectId} onValueChange={setSrcProjectId}>
                  <SelectTrigger className="h-8 text-xs">
                    <SelectValue placeholder="Select a project" />
                  </SelectTrigger>
                  <SelectContent>
                    {(dasmProjects ?? []).map((p: DASMProjectSummary) => (
                      <SelectItem key={p.id} value={p.id}>
                        <span className="flex items-center gap-2">
                          <FolderOpen className="w-3 h-3" />
                          {p.project_code} — {p.project_name}
                        </span>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              )}
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Entity Code <span className="text-destructive">*</span></Label>
              <Input
                value={srcEntityCode}
                onChange={e => setSrcEntityCode(e.target.value.toUpperCase().replace(/[^A-Z0-9_]/g, '_'))}
                placeholder="SUPPLIER_MASTER"
                className="h-8 text-xs"
                maxLength={100}
              />
              <p className="text-[10px] text-muted-foreground">Uppercase, underscores only (e.g., COUNTRY_CODES).</p>
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Display Name</Label>
              <Input
                value={srcDisplayName}
                onChange={e => setSrcDisplayName(e.target.value)}
                placeholder="Country Codes"
                className="h-8 text-xs"
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Description</Label>
              <Textarea
                value={srcDescription}
                onChange={e => setSrcDescription(e.target.value)}
                placeholder="Describe this source data"
                className="text-xs min-h-[50px] resize-none"
                rows={2}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => setSrcDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              size="sm"
              className="h-8 text-xs gap-1.5"
              onClick={handleSrcConfirm}
              disabled={!srcProjectId || !srcEntityCode.trim() || srcTableMutation.isPending}
            >
              {srcTableMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <CheckCircle2 className="w-3 h-3" />}
              {srcTableMutation.isPending ? 'Creating...' : 'Create Table'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
