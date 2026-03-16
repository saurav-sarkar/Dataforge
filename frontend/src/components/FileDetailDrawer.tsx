/**
 * FileDetailDrawer — Side drawer showing full file detail, preview, metadata, storage
 * ─────────────────────────────────────────────────────────────────────────────
 * Opens from file catalog table row click. 4 tabs:
 *   Overview | Content Preview | Metadata | Storage
 *
 * File: frontend/src/components/FileDetailDrawer.tsx
 */

import { useState, useEffect } from 'react';
import {
  Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription,
} from '@/components/ui/sheet';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Separator } from '@/components/ui/separator';
import { Skeleton } from '@/components/ui/skeleton';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog';
import {
  Download, Trash2, Link2, FileSpreadsheet, FileText, Database, Save,
  Loader2, CheckCircle2, Clock, AlertCircle, ChevronRight, HardDrive,
  Shield, Eye,
} from 'lucide-react';
import {
  useFileDetail, useUpdateFile, useDeleteFile, useDownloadFile,
  useCopyPresignedUrl, useMinioStatus,
} from '@/hooks/useFiles';
import { useEntityTypes } from '@/hooks/useProjectData';
import { PROCESSING_STATUS_CONFIG } from '@/lib/files-types';
import type { FileUpdateRequest } from '@/lib/files-types';
import FilePreviewGrid from './FilePreviewGrid';

// ─── Props ───────────────────────────────────────────────────────────────────

interface FileDetailDrawerProps {
  fileId: string | null;
  onClose: () => void;
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

function formatBytes(bytes: number | null | undefined): string {
  if (bytes == null) return '—';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
  return `${(bytes / 1024 / 1024 / 1024).toFixed(2)} GB`;
}

function formatDate(dateStr: string | null | undefined): string {
  if (!dateStr) return '—';
  try {
    return new Date(dateStr).toLocaleString(undefined, {
      year: 'numeric', month: 'short', day: 'numeric',
      hour: '2-digit', minute: '2-digit',
    });
  } catch { return dateStr; }
}

function relativeTime(dateStr: string | null | undefined): string {
  if (!dateStr) return '';
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60_000);
  if (mins < 1) return 'just now';
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  return `${days}d ago`;
}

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

// ─── Component ───────────────────────────────────────────────────────────────

export default function FileDetailDrawer({ fileId, onClose }: FileDetailDrawerProps) {
  const { data: file, isLoading } = useFileDetail(fileId);
  const updateMutation = useUpdateFile();
  const deleteMutation = useDeleteFile();
  const { download } = useDownloadFile();
  const { copyUrl } = useCopyPresignedUrl();

  const isOpen = !!fileId;

  return (
    <Sheet open={isOpen} onOpenChange={(open) => { if (!open) onClose(); }}>
      <SheetContent side="right" className="w-full sm:max-w-2xl p-0 flex flex-col">
        {isLoading ? (
          <>
            <SheetHeader className="px-6 pt-6 pb-3">
              <SheetTitle className="sr-only">Loading file details</SheetTitle>
            </SheetHeader>
            <DrawerSkeleton />
          </>
        ) : file ? (
          <>
            {/* Header */}
            <SheetHeader className="px-6 pt-6 pb-3 shrink-0">
              <div className="flex items-start gap-3 pr-8">
                <FileTypeIcon mimeType={file.mime_type} className="w-9 h-9 shrink-0 mt-0.5" />
                <div className="min-w-0 flex-1">
                  <SheetTitle className="text-sm font-semibold truncate">
                    {file.original_filename}
                  </SheetTitle>
                  <SheetDescription className="text-xs text-muted-foreground mt-0.5">
                    {formatBytes(file.file_size_bytes)} · {file.record_count?.toLocaleString() ?? '—'} rows · {file.column_count ?? '—'} cols
                  </SheetDescription>
                </div>
              </div>

              {/* Action buttons */}
              <div className="flex items-center gap-1.5 mt-2">
                <Button
                  variant="outline" size="sm" className="h-7 text-xs gap-1.5"
                  onClick={() => fileId && download(fileId)}
                >
                  <Download className="w-3.5 h-3.5" /> Download
                </Button>
                <Button
                  variant="outline" size="sm" className="h-7 text-xs gap-1.5"
                  onClick={() => fileId && copyUrl(fileId)}
                >
                  <Link2 className="w-3.5 h-3.5" /> Copy Link
                </Button>
                <div className="flex-1" />
                <AlertDialog>
                  <AlertDialogTrigger asChild>
                    <Button
                      variant="ghost" size="sm"
                      className="h-7 text-xs gap-1.5 text-destructive hover:text-destructive"
                    >
                      <Trash2 className="w-3.5 h-3.5" /> Delete
                    </Button>
                  </AlertDialogTrigger>
                  <AlertDialogContent>
                    <AlertDialogHeader>
                      <AlertDialogTitle>Delete file?</AlertDialogTitle>
                      <AlertDialogDescription>
                        This will remove <strong>{file.original_filename}</strong> from the catalog.
                        This action cannot be easily undone.
                      </AlertDialogDescription>
                    </AlertDialogHeader>
                    <AlertDialogFooter>
                      <AlertDialogCancel>Cancel</AlertDialogCancel>
                      <AlertDialogAction
                        className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                        disabled={deleteMutation.isPending}
                        onClick={() => {
                          if (!fileId) return;
                          deleteMutation.mutate(
                            { fileId },
                            { onSuccess: () => onClose() },
                          );
                        }}
                      >
                        {deleteMutation.isPending ? 'Deleting...' : 'Delete'}
                      </AlertDialogAction>
                    </AlertDialogFooter>
                  </AlertDialogContent>
                </AlertDialog>
              </div>
            </SheetHeader>

            <Separator />

            {/* Tabs */}
            <Tabs defaultValue="overview" className="flex-1 flex flex-col min-h-0">
              <TabsList className="mx-6 mt-3 mb-0 w-auto justify-start h-8 bg-muted/50">
                <TabsTrigger value="overview" className="text-xs h-7 px-3">
                  <Eye className="w-3 h-3 mr-1.5" /> Overview
                </TabsTrigger>
                <TabsTrigger value="content" className="text-xs h-7 px-3">
                  <Database className="w-3 h-3 mr-1.5" /> Content
                </TabsTrigger>
                <TabsTrigger value="metadata" className="text-xs h-7 px-3">
                  <FileText className="w-3 h-3 mr-1.5" /> Metadata
                </TabsTrigger>
                <TabsTrigger value="storage" className="text-xs h-7 px-3">
                  <HardDrive className="w-3 h-3 mr-1.5" /> Storage
                </TabsTrigger>
              </TabsList>

              <ScrollArea className="flex-1">
                {/* ── Overview Tab ──────────────────────────────────── */}
                <TabsContent value="overview" className="px-6 py-4 mt-0 space-y-5">
                  <OverviewTab file={file} />
                </TabsContent>

                {/* ── Content Preview Tab ───────────────────────────── */}
                <TabsContent value="content" className="px-6 py-4 mt-0">
                  {fileId && (
                    <FilePreviewGrid
                      fileId={fileId}
                      onDownload={() => download(fileId)}
                    />
                  )}
                </TabsContent>

                {/* ── Metadata Tab ─────────────────────────────────── */}
                <TabsContent value="metadata" className="px-6 py-4 mt-0">
                  <MetadataTab
                    fileId={file.file_id}
                    file={file}
                    mutation={updateMutation}
                  />
                </TabsContent>

                {/* ── Storage Tab ──────────────────────────────────── */}
                <TabsContent value="storage" className="px-6 py-4 mt-0">
                  <StorageTab fileId={file.file_id} file={file} />
                </TabsContent>
              </ScrollArea>
            </Tabs>
          </>
        ) : (
          <>
            <SheetHeader className="px-6 pt-6 pb-3">
              <SheetTitle className="sr-only">File not found</SheetTitle>
            </SheetHeader>
            <div className="flex items-center justify-center h-full">
              <p className="text-sm text-muted-foreground">File not found.</p>
            </div>
          </>
        )}
      </SheetContent>
    </Sheet>
  );
}

// ═══════════════════════════════════════════════════════════════════════════════
// Sub-components
// ═══════════════════════════════════════════════════════════════════════════════

// ─── File Type Icon ──────────────────────────────────────────────────────────

function FileTypeIcon({ mimeType, className }: { mimeType: string | null; className?: string }) {
  const iconClass = `${className ?? 'w-5 h-5'}`;
  const wrapClass = 'rounded-lg bg-muted/50 flex items-center justify-center';

  if (mimeType?.includes('spreadsheet') || mimeType?.includes('excel')) {
    return <div className={wrapClass}><FileSpreadsheet className={`${iconClass} text-emerald-400`} /></div>;
  }
  if (mimeType?.includes('json')) {
    return <div className={wrapClass}><Database className={`${iconClass} text-amber-400`} /></div>;
  }
  return <div className={wrapClass}><FileText className={`${iconClass} text-blue-400`} /></div>;
}

// ─── Status Badge ────────────────────────────────────────────────────────────

function StatusBadge({ status, label }: { status: string | null; label?: string }) {
  if (!status) return <span className="text-xs text-muted-foreground">—</span>;

  const config = PROCESSING_STATUS_CONFIG[status];
  const displayLabel = label ?? config?.label ?? status;
  const color = config?.color ?? '#9e9e9e';

  return (
    <span
      className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] font-medium"
      style={{ color, backgroundColor: `${color}20` }}
    >
      <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: color }} />
      {displayLabel}
    </span>
  );
}

// ─── Detail Row ──────────────────────────────────────────────────────────────

function DetailRow({ label, value, mono }: { label: string; value: React.ReactNode; mono?: boolean }) {
  return (
    <div className="flex items-start justify-between gap-4 py-1.5">
      <span className="text-xs text-muted-foreground shrink-0">{label}</span>
      <span className={`text-xs text-right ${mono ? 'font-mono' : ''}`}>
        {value || <span className="text-muted-foreground/50">—</span>}
      </span>
    </div>
  );
}

// ─── Overview Tab ────────────────────────────────────────────────────────────

function OverviewTab({ file }: { file: NonNullable<ReturnType<typeof useFileDetail>['data']> }) {
  // Build hierarchy breadcrumb parts
  const breadcrumb = [
    file.project_name || file.project_code,
    file.wave_name,
    file.batch_name,
    file.entity_type_name,
  ].filter(Boolean);

  return (
    <>
      {/* Status badges row */}
      <div className="flex flex-wrap items-center gap-2">
        <StatusBadge status={file.processing_status} />
        {file.cleaning_status && <StatusBadge status={file.cleaning_status} label={`Cleaning: ${file.cleaning_status}`} />}
        {file.validation_status && <StatusBadge status={file.validation_status} label={`Validation: ${file.validation_status}`} />}
        {file.is_validated && (
          <Badge variant="outline" className="text-[10px] text-emerald-400 border-emerald-500/30 gap-1">
            <CheckCircle2 className="w-3 h-3" /> Validated
          </Badge>
        )}
        {file.is_confidential && (
          <Badge variant="outline" className="text-[10px] text-amber-400 border-amber-500/30 gap-1">
            <Shield className="w-3 h-3" /> Confidential
          </Badge>
        )}
      </div>

      {/* Hierarchy breadcrumb */}
      {breadcrumb.length > 0 && (
        <div className="flex items-center gap-1 text-xs text-muted-foreground flex-wrap">
          {breadcrumb.map((part, i) => (
            <span key={i} className="flex items-center gap-1">
              {i > 0 && <ChevronRight className="w-3 h-3" />}
              <span className="text-foreground">{part}</span>
            </span>
          ))}
        </div>
      )}

      {/* File Info */}
      <div className="space-y-0.5">
        <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1.5">File Info</p>
        <DetailRow label="Filename" value={file.original_filename} />
        <DetailRow label="Type" value={file.mime_type} mono />
        <DetailRow label="Extension" value={file.file_extension} mono />
        <DetailRow label="Size" value={formatBytes(file.file_size_bytes)} />
        <DetailRow label="SHA-256" value={
          <span className="max-w-[200px] truncate inline-block" title={file.sha256_hash}>
            {file.sha256_hash}
          </span>
        } mono />
      </div>

      <Separator />

      {/* Data Profile */}
      <div className="space-y-0.5">
        <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1.5">Data Profile</p>
        <DetailRow label="Rows" value={file.record_count?.toLocaleString()} mono />
        <DetailRow label="Columns" value={file.column_count} mono />
        <DetailRow label="Has Header" value={file.has_header == null ? '—' : file.has_header ? 'Yes' : 'No'} />
        <DetailRow label="Quality Score" value={file.quality_score != null ? `${file.quality_score}%` : null} />
        <DetailRow label="Duplicates" value={file.duplicate_count?.toLocaleString()} mono />
        <DetailRow label="Errors" value={file.error_record_count?.toLocaleString()} mono />
      </div>

      <Separator />

      {/* Versioning & Timestamps */}
      <div className="space-y-0.5">
        <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1.5">Version & Audit</p>
        <DetailRow label="Version" value={
          <span className="flex items-center gap-1.5">
            v{file.version_number}
            {file.is_latest_version && (
              <Badge variant="outline" className="text-[9px] px-1 py-0">latest</Badge>
            )}
          </span>
        } />
        <DetailRow label="Uploaded By" value={file.uploaded_by_username} />
        <DetailRow label="Uploaded" value={
          <span title={formatDate(file.upload_timestamp)}>
            {formatDate(file.upload_timestamp)}
            <span className="text-muted-foreground ml-1.5">({relativeTime(file.upload_timestamp)})</span>
          </span>
        } />
        <DetailRow label="Created" value={formatDate(file.created_at)} />
        <DetailRow label="Updated" value={formatDate(file.updated_at)} />
      </div>

      {/* Classification */}
      {(file.file_purpose || file.file_category || file.file_description) && (
        <>
          <Separator />
          <div className="space-y-0.5">
            <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1.5">Classification</p>
            <DetailRow label="Purpose" value={file.file_purpose} />
            <DetailRow label="Category" value={file.file_category} />
            {file.file_description && (
              <div className="pt-1">
                <span className="text-xs text-muted-foreground">Description</span>
                <p className="text-xs mt-0.5">{file.file_description}</p>
              </div>
            )}
          </div>
        </>
      )}
    </>
  );
}

// ─── Metadata Tab (editable) ─────────────────────────────────────────────────

function MetadataTab({
  fileId,
  file,
  mutation,
}: {
  fileId: string;
  file: NonNullable<ReturnType<typeof useFileDetail>['data']>;
  mutation: ReturnType<typeof useUpdateFile>;
}) {
  const [description, setDescription] = useState(file.file_description ?? '');
  const [purpose, setPurpose] = useState(file.file_purpose ?? '');
  const [category, setCategory] = useState(file.file_category ?? '');
  const [entityTypeId, setEntityTypeId] = useState(file.entity_type_id ?? '');
  const [businessOwner, setBusinessOwner] = useState('');
  const [technicalOwner, setTechnicalOwner] = useState('');
  const [dataSteward, setDataSteward] = useState('');

  // Fetch entity types for dropdown
  const { data: entityTypesData } = useEntityTypes({ level: 1 });
  const entityTypes = Array.isArray(entityTypesData) ? entityTypesData : (entityTypesData as any)?.items ?? [];

  // Reset form when file changes
  useEffect(() => {
    setDescription(file.file_description ?? '');
    setPurpose(file.file_purpose ?? '');
    setCategory(file.file_category ?? '');
    setEntityTypeId(file.entity_type_id ?? '');
  }, [file.file_id, file.file_description, file.file_purpose, file.file_category, file.entity_type_id]);

  const handleSave = () => {
    const data: FileUpdateRequest = {};
    if (description !== (file.file_description ?? '')) data.file_description = description;
    if (purpose !== (file.file_purpose ?? '')) data.file_purpose = purpose;
    if (category !== (file.file_category ?? '')) data.file_category = category;
    if (entityTypeId !== (file.entity_type_id ?? '')) {
      data.entity_type_id = entityTypeId || undefined;
      const match = entityTypes.find((e: any) => e.id === entityTypeId);
      data.entity_type_name = match?.entity_name ?? undefined;
    }
    if (businessOwner) data.business_owner = businessOwner;
    if (technicalOwner) data.technical_owner = technicalOwner;
    if (dataSteward) data.data_steward = dataSteward;

    if (Object.keys(data).length === 0) return;
    mutation.mutate({ fileId, data });
  };

  return (
    <div className="space-y-4">
      <div className="space-y-1.5">
        <Label className="text-xs">Description</Label>
        <Textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="File description..."
          className="text-xs min-h-[60px] resize-none"
          rows={3}
        />
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div className="space-y-1.5">
          <Label className="text-xs">Purpose</Label>
          <Select
            value={purpose || undefined}
            onValueChange={setPurpose}
          >
            <SelectTrigger className="h-8 text-xs">
              <SelectValue placeholder="Select..." />
            </SelectTrigger>
            <SelectContent>
              {FILE_PURPOSES.map((p) => (
                <SelectItem key={p.value} value={p.value} className="text-xs">{p.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-1.5">
          <Label className="text-xs">Category</Label>
          <Select
            value={category || undefined}
            onValueChange={setCategory}
          >
            <SelectTrigger className="h-8 text-xs">
              <SelectValue placeholder="Select..." />
            </SelectTrigger>
            <SelectContent>
              {FILE_CATEGORIES.map((c) => (
                <SelectItem key={c.value} value={c.value} className="text-xs">{c.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className="space-y-1.5">
        <Label className="text-xs">Entity</Label>
        <Select
          value={entityTypeId || undefined}
          onValueChange={setEntityTypeId}
        >
          <SelectTrigger className="h-8 text-xs">
            <SelectValue placeholder="Select entity..." />
          </SelectTrigger>
          <SelectContent>
            {entityTypes.map((et: any) => (
              <SelectItem key={et.id} value={et.id} className="text-xs">{et.entity_name}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <Separator />

      <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider">Ownership</p>

      <div className="grid grid-cols-2 gap-3">
        <div className="space-y-1.5">
          <Label className="text-xs">Business Owner</Label>
          <Input
            value={businessOwner}
            onChange={(e) => setBusinessOwner(e.target.value)}
            placeholder="User ID or name"
            className="h-8 text-xs"
          />
        </div>
        <div className="space-y-1.5">
          <Label className="text-xs">Technical Owner</Label>
          <Input
            value={technicalOwner}
            onChange={(e) => setTechnicalOwner(e.target.value)}
            placeholder="User ID or name"
            className="h-8 text-xs"
          />
        </div>
      </div>

      <div className="space-y-1.5">
        <Label className="text-xs">Data Steward</Label>
        <Input
          value={dataSteward}
          onChange={(e) => setDataSteward(e.target.value)}
          placeholder="User ID or name"
          className="h-8 text-xs"
        />
      </div>

      <Separator />

      {/* Security flags (read-only display) */}
      <div className="space-y-0.5">
        <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1.5">Security</p>
        <DetailRow label="Confidential" value={file.is_confidential ? 'Yes' : 'No'} />
        <DetailRow label="Contains PII" value={file.is_pii ? 'Yes' : 'No'} />
        <DetailRow label="Access Level" value={file.access_level} />
      </div>

      <div className="flex justify-end pt-2">
        <Button
          size="sm"
          className="gap-1.5 text-xs"
          onClick={handleSave}
          disabled={mutation.isPending}
        >
          {mutation.isPending
            ? <><Loader2 className="w-3.5 h-3.5 animate-spin" /> Saving...</>
            : <><Save className="w-3.5 h-3.5" /> Save Changes</>
          }
        </Button>
      </div>
    </div>
  );
}

// ─── Storage Tab ─────────────────────────────────────────────────────────────

function StorageTab({
  fileId,
  file,
}: {
  fileId: string;
  file: NonNullable<ReturnType<typeof useFileDetail>['data']>;
}) {
  const { data: minio, isLoading, isError } = useMinioStatus(fileId);
  const { copyUrl } = useCopyPresignedUrl();

  const versionLabels: Record<string, string> = {
    raw: 'Raw (Original)',
    cleaned: 'Cleaned',
    transformed: 'Transformed',
    enriched: 'OSM Enriched',
  };

  return (
    <div className="space-y-4">
      {/* MinIO Storage Versions */}
      <div className="space-y-0.5">
        <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1.5">MinIO Object Storage</p>
        {isLoading ? (
          <div className="space-y-2">
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-3/4" />
            <Skeleton className="h-4 w-1/2" />
          </div>
        ) : isError ? (
          <div className="flex items-center gap-2 text-xs text-destructive">
            <AlertCircle className="w-3.5 h-3.5" />
            Failed to load storage status.
          </div>
        ) : minio ? (
          <>
            <DetailRow label="Workflow Stage" value={minio.summary.workflow_stage} />
            <DetailRow label="Stored Versions" value={`${minio.summary.total_versions} of 4`} mono />
            <DetailRow label="Ready for Download" value={minio.summary.ready_for_download ? 'Yes' : 'No'} />

            <Separator className="my-3" />

            {/* Per-version status */}
            {(Object.entries(minio.versions) as [string, typeof minio.versions.raw][]).map(([key, ver]) => (
              <div key={key} className="space-y-0.5 mb-3">
                <div className="flex items-center gap-2 mb-1">
                  {ver.exists ? (
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                  ) : (
                    <Clock className="w-3.5 h-3.5 text-muted-foreground/40" />
                  )}
                  <span className="text-xs font-medium">{versionLabels[key] ?? key}</span>
                  {ver.exists && (
                    <Badge variant="outline" className="text-[9px] px-1.5 py-0 text-emerald-400 border-emerald-500/30">
                      Available
                    </Badge>
                  )}
                </div>
                {ver.exists && (
                  <>
                    <DetailRow label="Path" value={
                      <span className="max-w-[220px] truncate inline-block" title={ver.path ?? ''}>
                        {ver.path}
                      </span>
                    } mono />
                    <DetailRow label="Size" value={formatBytes(ver.size_bytes)} />
                    {ver.last_modified && <DetailRow label="Modified" value={formatDate(ver.last_modified)} />}
                  </>
                )}
              </div>
            ))}
          </>
        ) : null}
      </div>

      <Separator />

      {/* File path info from detail */}
      <div className="space-y-0.5">
        <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1.5">File Paths</p>
        <DetailRow label="File Path" value={
          <span className="max-w-[250px] truncate inline-block" title={file.file_path}>
            {file.file_path}
          </span>
        } mono />
        <DetailRow label="Stored Name" value={file.stored_filename} mono />
      </div>

      <Separator />

      {/* Processing pipeline */}
      <div className="space-y-0.5">
        <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1.5">Processing Pipeline</p>
        <PipelineRow
          label="Upload"
          status="completed"
          timestamp={file.upload_timestamp}
        />
        <PipelineRow
          label="Cleaning"
          status={file.cleaning_status}
          timestamp={file.cleaning_completed_at ?? file.cleaning_started_at}
          duration={file.cleaning_duration_seconds}
        />
        <PipelineRow
          label="Transformation"
          status={file.transformation_status}
          timestamp={file.transformation_completed_at ?? file.transformation_started_at}
        />
        <PipelineRow
          label="OSM Validation"
          status={file.osm_validation_status}
          timestamp={file.osm_validation_completed_at ?? file.osm_validation_started_at}
        />
        {file.cleaning_error_message && (
          <div className="mt-2 p-2 rounded-md bg-destructive/10 border border-destructive/20">
            <p className="text-[11px] text-destructive">{file.cleaning_error_message}</p>
          </div>
        )}
      </div>

      <Separator />

      {/* Download links */}
      <div className="space-y-2">
        <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider">Download Links</p>
        <Button
          variant="outline" size="sm" className="w-full h-8 text-xs gap-1.5"
          onClick={() => copyUrl(fileId, 1)}
        >
          <Link2 className="w-3.5 h-3.5" /> Copy Presigned URL (1 hour)
        </Button>
        <Button
          variant="outline" size="sm" className="w-full h-8 text-xs gap-1.5"
          onClick={() => copyUrl(fileId, 24)}
        >
          <Link2 className="w-3.5 h-3.5" /> Copy Presigned URL (24 hours)
        </Button>
      </div>
    </div>
  );
}

// ─── Pipeline Row ────────────────────────────────────────────────────────────

function PipelineRow({
  label,
  status,
  timestamp,
  duration,
}: {
  label: string;
  status: string | null;
  timestamp?: string | null;
  duration?: number | null;
}) {
  let icon = <Clock className="w-3.5 h-3.5 text-muted-foreground/40" />;
  let statusText = 'Pending';
  let textClass = 'text-muted-foreground/60';

  if (status === 'completed') {
    icon = <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />;
    statusText = 'Completed';
    textClass = 'text-emerald-400';
  } else if (status === 'processing' || status === 'queued') {
    icon = <Loader2 className="w-3.5 h-3.5 text-blue-400 animate-spin" />;
    statusText = status === 'queued' ? 'Queued' : 'Processing';
    textClass = 'text-blue-400';
  } else if (status === 'failed') {
    icon = <AlertCircle className="w-3.5 h-3.5 text-destructive" />;
    statusText = 'Failed';
    textClass = 'text-destructive';
  }

  return (
    <div className="flex items-center justify-between py-1">
      <div className="flex items-center gap-2">
        {icon}
        <span className="text-xs">{label}</span>
      </div>
      <div className="flex items-center gap-2">
        <span className={`text-[11px] ${textClass}`}>{statusText}</span>
        {timestamp && (
          <span className="text-[10px] text-muted-foreground">{relativeTime(timestamp)}</span>
        )}
        {duration != null && (
          <span className="text-[10px] text-muted-foreground font-mono">{duration.toFixed(1)}s</span>
        )}
      </div>
    </div>
  );
}

// ─── Loading Skeleton ────────────────────────────────────────────────────────

function DrawerSkeleton() {
  return (
    <div className="p-6 space-y-4">
      <div className="flex items-center gap-3">
        <Skeleton className="w-9 h-9 rounded-lg" />
        <div className="space-y-1.5 flex-1">
          <Skeleton className="h-4 w-48" />
          <Skeleton className="h-3 w-32" />
        </div>
      </div>
      <Skeleton className="h-8 w-64" />
      <Separator />
      {Array.from({ length: 10 }).map((_, i) => (
        <div key={i} className="flex justify-between">
          <Skeleton className="h-3 w-24" />
          <Skeleton className="h-3 w-32" />
        </div>
      ))}
    </div>
  );
}
