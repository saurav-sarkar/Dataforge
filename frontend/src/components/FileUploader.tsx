/**
 * FileUploader — Drag-and-drop upload dialog with cascade selectors
 * ─────────────────────────────────────────────────────────────────────────────
 * Cascade: Wave → OpCo → Entity → Batch
 * Accepts: .xlsx, .xls, .csv, .tsv, .json, .xml (max 100 MB)
 *
 * File: frontend/src/components/FileUploader.tsx
 */

import { useState, useRef, useCallback } from 'react';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Progress } from '@/components/ui/progress';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import {
  CloudUpload, FileSpreadsheet, FileText, X, Plus, Loader2,
} from 'lucide-react';
import { useUploadFile, useBatches, useCreateBatch } from '@/hooks/useFiles';
import { useWaves, useProject, useEntityTypeHierarchy, useEntityTypes } from '@/hooks/useProjectData';
import { useWaveOpCos, useWaveEntityTree } from '@/hooks/useWaveScope';
import type { FileUploadResponse } from '@/lib/files-types';
import type { WaveEntityTreeNode } from '@/lib/wave-scope-api';
import type { EntityTypeTreeNode } from '@/lib/project-types';

// ─── Constants ───────────────────────────────────────────────────────────────

const ACCEPTED_EXTENSIONS = ['.xlsx', '.xls', '.csv', '.tsv', '.json', '.xml'];
const MAX_SIZE_BYTES = 100 * 1024 * 1024; // 100 MB

const FILE_PURPOSES = [
  { value: 'source_data', label: 'Source Data' },
  { value: 'migration', label: 'Migration' },
  { value: 'validation', label: 'Validation' },
  { value: 'test', label: 'Test' },
  { value: 'reference', label: 'Reference' },
  { value: 'template', label: 'Template' },
];

const FILE_CATEGORIES = [
  { value: 'master_data', label: 'Master Data' },
  { value: 'transactions', label: 'Transactions' },
  { value: 'reference', label: 'Reference' },
  { value: 'config', label: 'Configuration' },
];


// ─── Props ───────────────────────────────────────────────────────────────────

interface FileUploaderProps {
  projectId: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onUploadComplete?: (response: FileUploadResponse) => void;
  /** Pre-populate from pipeline context */
  initialWaveId?: string | null;
  initialEntityTypeId?: string | null;
}

// ─── Component ───────────────────────────────────────────────────────────────

export default function FileUploader({
  projectId,
  open,
  onOpenChange,
  onUploadComplete,
  initialWaveId,
  initialEntityTypeId,
}: FileUploaderProps) {
  // ── Local state ─────────────────────────────────────────────────────────
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);

  // Cascade selections — pre-populated from pipeline context when available
  const [waveId, setWaveId] = useState<string>(initialWaveId ?? '');
  const [opcoId, setOpcoId] = useState<string>('');
  const [entityTypeId, setEntityTypeId] = useState<string>(initialEntityTypeId ?? '');
  const [subEntityTypeId, setSubEntityTypeId] = useState<string>('');
  const [batchId, setBatchId] = useState<string>('');
  const [newBatchName, setNewBatchName] = useState('');
  const [showNewBatch, setShowNewBatch] = useState(false);

  // Load method
  const [loadMethod, setLoadMethod] = useState<string>('replace');

  // Optional metadata — default to Source Data / Master Data
  const [filePurpose, setFilePurpose] = useState<string>('source_data');
  const [fileCategory, setFileCategory] = useState<string>('master_data');
  const [fileDescription, setFileDescription] = useState('');

  const fileInputRef = useRef<HTMLInputElement>(null);

  // ── Queries (cascade) ───────────────────────────────────────────────────
  const { data: projectData } = useProject(projectId);
  const projectERPSystemIds = projectData?.erp_systems?.map((s) => s.erp_system_id) ?? [];
  const firstERPSystemId = projectERPSystemIds[0] ?? undefined;

  const { data: wavesData } = useWaves({ project_id: projectId });
  const waves = wavesData?.items ?? [];

  const { data: opcoData } = useWaveOpCos(waveId, true);
  const opcos = opcoData?.items ?? [];

  // Entity tree from wave assignments (when wave is selected) or from project's ERP system
  const { data: waveEntityTreeData } = useWaveEntityTree(waveId);
  const { data: projectEntityHierarchy } = useEntityTypeHierarchy(
    firstERPSystemId ? { erp_system_id: firstERPSystemId } : undefined,
    !waveId && !!firstERPSystemId // Only fetch project-level entities when no wave selected
  );
  // Global entity types fallback: when no wave and no ERP system, use all root entities
  const hasWaveOrERP = !!waveId || !!firstERPSystemId;
  const { data: globalEntityData } = useEntityTypes({ level: 1 }, !hasWaveOrERP);
  const globalEntities = globalEntityData?.items ?? [];

  // Use wave entities when wave is selected, otherwise use project's ERP system entities,
  // otherwise fall back to global root entity types.
  const waveEntities = waveEntityTreeData ?? [];
  const projectEntities = projectEntityHierarchy ?? [];
  const hasEntities = waveEntities.length > 0 || projectEntities.length > 0 || globalEntities.length > 0;

  // Sub-entities for the selected entity (derived from tree data)
  const subEntitiesForSelected = (() => {
    if (!entityTypeId) return [];
    // From wave entity tree
    const waveNode = waveEntities.find((n) => n.id === entityTypeId);
    if (waveNode?.children?.length) {
      return waveNode.children.map((c) => ({ id: c.id, entity_name: c.entity_name }));
    }
    // From project entity hierarchy
    const projNode = projectEntities.find((n) => n.id === entityTypeId);
    if (projNode?.children?.length) {
      return projNode.children.map((c) => ({ id: c.id, entity_name: c.entity_name }));
    }
    return [];
  })();

  const { data: batchesData } = useBatches(projectId, {
    wave_id: waveId || undefined,
    operating_company_id: opcoId || undefined,
    entity_type_id: entityTypeId || undefined,
  });
  const batches = batchesData ?? [];

  // ── Mutations ───────────────────────────────────────────────────────────
  const uploadMutation = useUploadFile();
  const createBatchMutation = useCreateBatch();

  // ── File validation ─────────────────────────────────────────────────────
  const validateFile = useCallback((file: File): string | null => {
    const ext = '.' + file.name.split('.').pop()?.toLowerCase();
    if (!ACCEPTED_EXTENSIONS.includes(ext)) {
      return `Unsupported file type: ${ext}. Accepted: ${ACCEPTED_EXTENSIONS.join(', ')}`;
    }
    if (file.size > MAX_SIZE_BYTES) {
      return `File too large: ${(file.size / 1024 / 1024).toFixed(1)} MB. Maximum: 100 MB.`;
    }
    return null;
  }, []);

  const handleFileSelect = useCallback(
    (file: File) => {
      const error = validateFile(file);
      setValidationError(error);
      if (!error) {
        setSelectedFile(file);
      }
    },
    [validateFile],
  );

  // ── Drag & drop ─────────────────────────────────────────────────────────
  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragOver(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragOver(false);
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setDragOver(false);
      const file = e.dataTransfer.files?.[0];
      if (file) handleFileSelect(file);
    },
    [handleFileSelect],
  );

  const handleBrowseClick = useCallback(() => {
    fileInputRef.current?.click();
  }, []);

  const handleFileInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) handleFileSelect(file);
      // Reset input so the same file can be re-selected
      e.target.value = '';
    },
    [handleFileSelect],
  );

  // ── Cascade reset ───────────────────────────────────────────────────────
  const handleWaveChange = useCallback((value: string) => {
    setWaveId(value);
    setOpcoId('');
    setEntityTypeId('');
    setBatchId('');
    setShowNewBatch(false);
    setNewBatchName('');
  }, []);

  const handleOpcoChange = useCallback((value: string) => {
    setOpcoId(value);
    setBatchId('');
    setShowNewBatch(false);
    setNewBatchName('');
  }, []);

  const handleEntityChange = useCallback((value: string) => {
    setEntityTypeId(value);
    setSubEntityTypeId('');
    setBatchId('');
    setShowNewBatch(false);
    setNewBatchName('');
  }, []);

  const handleSubEntityChange = useCallback((value: string) => {
    setSubEntityTypeId(value);
  }, []);

  const handleBatchChange = useCallback((value: string) => {
    if (value === '__new__') {
      setShowNewBatch(true);
      setBatchId('');
    } else {
      setShowNewBatch(false);
      setNewBatchName('');
      setBatchId(value);
    }
  }, []);

  // ── Upload ──────────────────────────────────────────────────────────────
  const handleUpload = useCallback(async () => {
    if (!selectedFile) return;

    // If creating a new batch, do it first
    let resolvedBatchId = batchId || undefined;
    if (showNewBatch && newBatchName.trim()) {
      try {
        const batch = await createBatchMutation.mutateAsync({
          batch_name: newBatchName.trim(),
          project_id: projectId,
          wave_id: waveId || undefined,
          operating_company_id: opcoId || undefined,
        });
        resolvedBatchId = batch.id;
      } catch {
        // Error handled by mutation's onError toast
        return;
      }
    }

    uploadMutation.mutate(
      {
        file: selectedFile,
        project_id: projectId,
        wave_id: waveId || undefined,
        operating_company_id: opcoId || undefined,
        entity_type_id: subEntityTypeId || entityTypeId || undefined,
        batch_id: resolvedBatchId,
        load_method: loadMethod || undefined,
        file_purpose: filePurpose || undefined,
        file_category: fileCategory || undefined,
        file_description: fileDescription || undefined,
      },
      {
        onSuccess: (response) => {
          onUploadComplete?.(response);
          handleReset();
          onOpenChange(false);
        },
      },
    );
  }, [
    selectedFile, projectId, waveId, opcoId, entityTypeId, subEntityTypeId, batchId, loadMethod,
    showNewBatch, newBatchName, filePurpose, fileCategory, fileDescription,
    uploadMutation, createBatchMutation, onUploadComplete, onOpenChange,
  ]);

  // ── Reset ───────────────────────────────────────────────────────────────
  const handleReset = useCallback(() => {
    setSelectedFile(null);
    setValidationError(null);
    setDragOver(false);
    setWaveId('');
    setOpcoId('');
    setEntityTypeId('');
    setSubEntityTypeId('');
    setBatchId('');
    setNewBatchName('');
    setShowNewBatch(false);
    setLoadMethod('replace');
    setFilePurpose('source_data');
    setFileCategory('master_data');
    setFileDescription('');
  }, []);

  const handleOpenChange = useCallback(
    (nextOpen: boolean) => {
      if (!nextOpen) handleReset();
      onOpenChange(nextOpen);
    },
    [onOpenChange, handleReset],
  );

  const isUploading = uploadMutation.isPending || createBatchMutation.isPending;

  // ── Render ──────────────────────────────────────────────────────────────
  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="max-w-4xl w-[95vw] max-h-[92vh] p-0">
        <DialogHeader className="px-6 pt-6 pb-0">
          <DialogTitle className="text-base font-semibold">Upload File</DialogTitle>
          <DialogDescription className="text-xs text-muted-foreground">
            Upload a data file to the project catalog. Optionally assign to a wave, business unit, entity, and batch.
          </DialogDescription>
        </DialogHeader>

        <ScrollArea className="max-h-[calc(90vh-10rem)]">
          <div className="px-6 py-4 space-y-5">
            {/* ── Drop Zone ──────────────────────────────────────────── */}
            <div
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              onClick={handleBrowseClick}
              className={`
                relative border-2 border-dashed rounded-xl p-6 text-center transition-all cursor-pointer
                ${dragOver
                  ? 'border-primary bg-primary/5'
                  : selectedFile
                    ? 'border-emerald-500/40 bg-emerald-500/5'
                    : 'border-border bg-muted/20 hover:border-primary/30 hover:bg-muted/30'
                }
              `}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept={ACCEPTED_EXTENSIONS.join(',')}
                onChange={handleFileInputChange}
                className="hidden"
              />

              {selectedFile ? (
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-emerald-500/10 flex items-center justify-center shrink-0">
                    {selectedFile.name.match(/\.(xlsx|xls)$/i)
                      ? <FileSpreadsheet className="w-5 h-5 text-emerald-400" />
                      : <FileText className="w-5 h-5 text-emerald-400" />
                    }
                  </div>
                  <div className="text-left min-w-0 flex-1">
                    <p className="text-sm font-medium text-foreground truncate">{selectedFile.name}</p>
                    <p className="text-xs text-muted-foreground">
                      {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
                    </p>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-7 w-7 shrink-0"
                    onClick={(e) => {
                      e.stopPropagation();
                      setSelectedFile(null);
                      setValidationError(null);
                    }}
                  >
                    <X className="w-4 h-4" />
                  </Button>
                </div>
              ) : (
                <>
                  <CloudUpload className={`w-8 h-8 mx-auto mb-2 ${dragOver ? 'text-primary' : 'text-muted-foreground/50'}`} />
                  <p className="text-sm font-medium text-foreground">
                    Drop file here or click to browse
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">
                    CSV, Excel (.xlsx/.xls), JSON, TSV, XML — up to 100 MB
                  </p>
                </>
              )}
            </div>

            {validationError && (
              <p className="text-xs text-destructive">{validationError}</p>
            )}

            {/* ── Upload progress ─────────────────────────────────── */}
            {isUploading && (
              <div className="space-y-1.5">
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>{createBatchMutation.isPending ? 'Creating batch...' : 'Uploading file...'}</span>
                </div>
                <Progress value={undefined} className="h-1.5" />
              </div>
            )}

            <Separator />

            {/* ── Cascade Selectors ───────────────────────────────── */}
            <div className="space-y-3">
              <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Assignment (optional)
              </p>

              {/* Wave */}
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <Label className="text-xs">Wave</Label>
                  <Select key={`wave-${waveId}`} onValueChange={handleWaveChange} defaultValue={waveId || undefined}>
                    <SelectTrigger className="h-8 text-xs">
                      <SelectValue placeholder="Select wave..." />
                    </SelectTrigger>
                    <SelectContent>
                      {waves.map((w) => (
                        <SelectItem key={w.id} value={w.id} className="text-xs">
                          {w.wave_name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                {/* OpCo — enabled when wave selected */}
                <div className="space-y-1.5">
                  <Label className="text-xs">Business Unit</Label>
                  <Select
                    key={`opco-${waveId}-${opcoId}`}
                    onValueChange={handleOpcoChange}
                    defaultValue={opcoId || undefined}
                    disabled={!waveId}
                  >
                    <SelectTrigger className="h-8 text-xs">
                      <SelectValue placeholder={waveId ? 'Select BU...' : 'Select wave first'} />
                    </SelectTrigger>
                    <SelectContent>
                      {opcos.map((a) => (
                        <SelectItem key={a.operating_company_id} value={a.operating_company_id} className="text-xs">
                          {a.opco_name || a.opco_code || a.operating_company_id}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              {/* Entity + Sub-Entity */}
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <Label className="text-xs">Entity</Label>
                  <Select
                    key={`entity-${waveId}-${entityTypeId}`}
                    onValueChange={handleEntityChange}
                    defaultValue={entityTypeId || undefined}
                    disabled={!hasEntities}
                  >
                    <SelectTrigger className="h-8 text-xs">
                      <SelectValue placeholder={hasEntities ? 'Select entity...' : 'No entities available'} />
                    </SelectTrigger>
                    <SelectContent>
                      {waveId
                        ? waveEntities.map((node) => (
                            <EntityTreeItems key={node.id} node={node} />
                          ))
                        : projectEntities.length > 0
                          ? projectEntities.map((node) => (
                              <ProjectEntityTreeItems key={node.id} node={node} />
                            ))
                          : globalEntities.map((et) => (
                              <SelectItem key={et.id} value={et.id} className="text-xs">
                                <span className="flex items-center gap-1.5">
                                  {et.entity_name}
                                  {et.domain && (
                                    <span className="text-[10px] text-muted-foreground">({et.domain})</span>
                                  )}
                                </span>
                              </SelectItem>
                            ))
                      }
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <Label className="text-xs">Sub-Entity <span className="text-muted-foreground font-normal">(optional)</span></Label>
                  <Select
                    key={`sub-entity-${entityTypeId}-${subEntityTypeId}`}
                    onValueChange={handleSubEntityChange}
                    defaultValue={subEntityTypeId || undefined}
                    disabled={!entityTypeId || !subEntitiesForSelected.length}
                  >
                    <SelectTrigger className="h-8 text-xs">
                      <SelectValue placeholder={subEntitiesForSelected.length ? 'Select sub-entity...' : 'None'} />
                    </SelectTrigger>
                    <SelectContent>
                      {subEntitiesForSelected.map((se) => (
                        <SelectItem key={se.id} value={se.id} className="text-xs">
                          {se.entity_name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              {/* Load Method */}
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <Label className="text-xs">Load Method</Label>
                  <div className="flex gap-3 h-8 items-center">
                    <label className="flex items-center gap-1.5 text-xs cursor-pointer">
                      <input
                        type="radio"
                        name="loadMethod"
                        value="replace"
                        checked={loadMethod === 'replace'}
                        onChange={() => setLoadMethod('replace')}
                        className="w-3.5 h-3.5"
                      />
                      Replace
                    </label>
                    <label className="flex items-center gap-1.5 text-xs cursor-pointer">
                      <input
                        type="radio"
                        name="loadMethod"
                        value="append"
                        checked={loadMethod === 'append'}
                        onChange={() => setLoadMethod('append')}
                        className="w-3.5 h-3.5"
                      />
                      Append
                    </label>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                {/* Batch */}
                <div className="space-y-1.5">
                  <Label className="text-xs">Batch</Label>
                  <Select
                    key={`batch-${waveId}-${opcoId}-${entityTypeId}-${batchId}`}
                    onValueChange={handleBatchChange}
                    defaultValue={batchId || undefined}
                  >
                    <SelectTrigger className="h-8 text-xs">
                      <SelectValue placeholder="Select batch..." />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="__new__" className="text-xs">
                        <span className="flex items-center gap-1.5">
                          <Plus className="w-3 h-3" /> Create New Batch
                        </span>
                      </SelectItem>
                      {batches.map((b) => (
                        <SelectItem key={b.id} value={b.id} className="text-xs">
                          {b.batch_name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              {/* New batch name input */}
              {showNewBatch && (
                <div className="space-y-1.5">
                  <Label className="text-xs">New Batch Name</Label>
                  <Input
                    value={newBatchName}
                    onChange={(e) => setNewBatchName(e.target.value)}
                    placeholder="e.g. Batch 1 — Customers"
                    className="h-8 text-xs"
                  />
                </div>
              )}
            </div>

            <Separator />

            {/* ── Classification ──────────────────────────────────── */}
            <div className="space-y-3">
              <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Classification (optional)
              </p>

              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <Label className="text-xs">Purpose</Label>
                  <Select key="purpose-select" value={filePurpose} onValueChange={setFilePurpose}>
                    <SelectTrigger className="h-8 text-xs">
                      <SelectValue placeholder="Select purpose..." />
                    </SelectTrigger>
                    <SelectContent>
                      {FILE_PURPOSES.map((p) => (
                        <SelectItem key={p.value} value={p.value} className="text-xs">
                          {p.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <Label className="text-xs">Category</Label>
                  <Select key="category-select" value={fileCategory} onValueChange={setFileCategory}>
                    <SelectTrigger className="h-8 text-xs">
                      <SelectValue placeholder="Select category..." />
                    </SelectTrigger>
                    <SelectContent>
                      {FILE_CATEGORIES.map((c) => (
                        <SelectItem key={c.value} value={c.value} className="text-xs">
                          {c.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className="space-y-1.5">
                <Label className="text-xs">Description</Label>
                <Textarea
                  value={fileDescription}
                  onChange={(e) => setFileDescription(e.target.value)}
                  placeholder="Brief description of this file..."
                  className="text-xs min-h-[60px] resize-none"
                  rows={2}
                />
              </div>
            </div>
          </div>
        </ScrollArea>

        <DialogFooter className="px-6 pb-6 pt-0 gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => handleOpenChange(false)}
            disabled={isUploading}
          >
            Cancel
          </Button>
          <Button
            size="sm"
            onClick={handleUpload}
            disabled={!selectedFile || isUploading || !!validationError}
            className="gap-1.5"
          >
            {isUploading ? (
              <><Loader2 className="w-3.5 h-3.5 animate-spin" /> Uploading...</>
            ) : (
              <><CloudUpload className="w-3.5 h-3.5" /> Upload</>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ─── Entity Select Items (root entities only — no sub-entities) ──────────────

function EntityTreeItems({ node }: { node: WaveEntityTreeNode }) {
  // Only render root-level entities (level=1). Sub-entities are excluded
  // because files are captured at entity level, not sub-entity level.
  if (node.level > 1) return null;
  return (
    <SelectItem
      value={node.id}
      className="text-xs"
    >
      <span className="flex items-center gap-1.5">
        {node.entity_name}
        {node.domain && (
          <span className="text-[10px] text-muted-foreground">({node.domain})</span>
        )}
      </span>
    </SelectItem>
  );
}

function ProjectEntityTreeItems({ node }: { node: EntityTypeTreeNode }) {
  // Only render root-level entities (level=1). Sub-entities are excluded.
  if (node.level > 1) return null;
  return (
    <SelectItem
      value={node.id}
      className="text-xs"
    >
      <span className="flex items-center gap-1.5">
        {node.entity_name}
        {node.domain && (
          <span className="text-[10px] text-muted-foreground">({node.domain})</span>
        )}
      </span>
    </SelectItem>
  );
}
