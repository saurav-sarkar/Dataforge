/**
 * FilesPage — File Management page
 * ─────────────────────────────────────────────────────────────────────────────
 * Full file catalog with search, filters, statistics, upload, and detail drawer.
 * Wires together: useFileSearch, useFileStatistics, FileUploader, FileDetailDrawer.
 *
 * File: frontend/src/pages/FilesPage.tsx
 */

import { useState, useMemo } from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Table, TableHeader, TableRow, TableHead, TableBody, TableCell,
} from '@/components/ui/table';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import {
  Upload, Search, FileSpreadsheet, FileText, Database, FileJson,
  HardDrive, Files, AlertCircle, CheckCircle2, Clock,
  ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight,
  ArrowUpDown, ArrowUp, ArrowDown, X,
} from 'lucide-react';

import QualificationBadge from '@/components/QualificationBadge';
import { useGlobalProject } from '@/hooks/useGlobalProject';
import { usePipelineFilters } from '@/hooks/usePipelineFilters';
import { useFileSearch, useFileStatistics } from '@/hooks/useFiles';
import { useWaves } from '@/hooks/useProjectData';
import { PROCESSING_STATUS_CONFIG } from '@/lib/files-types';
import type { FileSearchRequest, FileListItem } from '@/lib/files-types';
import FileUploader from '@/components/FileUploader';
import FileDetailDrawer from '@/components/FileDetailDrawer';

// ─── Constants ──────────────────────────────────────────────────────────────

const PAGE_SIZE_OPTIONS = [25, 50, 100];

const STATUS_FILTER_OPTIONS = [
  'uploaded', 'profiling', 'profiled', 'cleaning', 'cleaned',
  'transforming', 'transformed', 'validating', 'validated', 'failed',
];

// ─── Helpers ────────────────────────────────────────────────────────────────

function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
}

function getFileTypeIcon(mimeType: string | null, fileType: string | null) {
  const t = (fileType || mimeType || '').toLowerCase();
  if (t.includes('spreadsheet') || t.includes('excel') || t.includes('xlsx') || t.includes('xls'))
    return FileSpreadsheet;
  if (t.includes('json')) return FileJson;
  if (t.includes('csv') || t.includes('text')) return FileText;
  if (t.includes('xml') || t.includes('database')) return Database;
  return FileText;
}

function StatusBadge({ status }: { status: string }) {
  const cfg = PROCESSING_STATUS_CONFIG[status];
  const label = cfg?.label || status;
  const color = cfg?.color || '#888';
  return (
    <span
      className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] font-medium"
      style={{ color, backgroundColor: `${color}18` }}
    >
      <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: color }} />
      {label}
    </span>
  );
}

// ─── Stats Cards ────────────────────────────────────────────────────────────

function StatsCards({ projectId }: { projectId: string }) {
  const { data: stats, isLoading, isError } = useFileStatistics(projectId);

  if (isLoading) {
    return (
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {Array.from({ length: 4 }).map((_, i) => (
          <Card key={i} className="bg-card border-border">
            <CardContent className="p-4">
              <Skeleton className="h-3 w-20 mb-2" />
              <Skeleton className="h-6 w-16" />
            </CardContent>
          </Card>
        ))}
      </div>
    );
  }

  if (isError || !stats) return null;

  // Backend returns Decimal as string — coerce to number
  const sizeMb = Number(stats.total_size_mb ?? 0);
  const sizeGb = Number(stats.total_size_gb ?? 0);

  const cards = [
    {
      label: 'Total Files',
      value: Number(stats.total_files ?? 0).toLocaleString(),
      icon: Files,
      color: 'text-blue-400',
    },
    {
      label: 'Total Size',
      value: sizeGb >= 1 ? `${sizeGb.toFixed(1)} GB` : `${sizeMb.toFixed(1)} MB`,
      icon: HardDrive,
      color: 'text-purple-400',
    },
    {
      label: 'Validated',
      value: Number(stats.validated_count ?? 0).toLocaleString(),
      icon: CheckCircle2,
      color: 'text-emerald-400',
    },
    {
      label: 'Errors',
      value: Number(stats.error_count ?? 0).toLocaleString(),
      icon: AlertCircle,
      color: 'text-red-400',
    },
  ];

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
      {cards.map((c) => (
        <Card key={c.label} className="bg-card border-border">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <p className="text-[11px] text-muted-foreground font-medium">{c.label}</p>
              <c.icon className={`w-4 h-4 ${c.color}`} />
            </div>
            <p className="text-xl font-bold text-foreground mt-1">{c.value}</p>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

// ─── Pagination ─────────────────────────────────────────────────────────────

function Pagination({
  page,
  totalPages,
  totalCount,
  pageSize,
  onPageChange,
  onPageSizeChange,
}: {
  page: number;
  totalPages: number;
  totalCount: number;
  pageSize: number;
  onPageChange: (p: number) => void;
  onPageSizeChange: (s: number) => void;
}) {
  return (
    <div className="flex items-center justify-between pt-2">
      <div className="flex items-center gap-2 text-xs text-muted-foreground">
        <span>Rows per page</span>
        <Select
          value={String(pageSize)}
          onValueChange={(v) => onPageSizeChange(Number(v))}
        >
          <SelectTrigger className="h-7 w-16 text-xs">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {PAGE_SIZE_OPTIONS.map((s) => (
              <SelectItem key={s} value={String(s)}>
                {s}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <span className="ml-2">
          {totalCount === 0
            ? 'No files'
            : `${(page - 1) * pageSize + 1}–${Math.min(page * pageSize, totalCount)} of ${totalCount.toLocaleString()}`}
        </span>
      </div>
      <div className="flex items-center gap-1">
        <Button
          variant="outline" size="icon" className="h-7 w-7"
          disabled={page <= 1}
          onClick={() => onPageChange(1)}
        >
          <ChevronsLeft className="w-3.5 h-3.5" />
        </Button>
        <Button
          variant="outline" size="icon" className="h-7 w-7"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
        >
          <ChevronLeft className="w-3.5 h-3.5" />
        </Button>
        <span className="text-xs text-muted-foreground px-2">
          Page {page} of {totalPages || 1}
        </span>
        <Button
          variant="outline" size="icon" className="h-7 w-7"
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
        >
          <ChevronRight className="w-3.5 h-3.5" />
        </Button>
        <Button
          variant="outline" size="icon" className="h-7 w-7"
          disabled={page >= totalPages}
          onClick={() => onPageChange(totalPages)}
        >
          <ChevronsRight className="w-3.5 h-3.5" />
        </Button>
      </div>
    </div>
  );
}

// ─── Table Skeleton ─────────────────────────────────────────────────────────

function TableSkeleton() {
  return (
    <div className="space-y-2 p-4">
      <Skeleton className="h-8 w-full" />
      {Array.from({ length: 8 }).map((_, i) => (
        <Skeleton key={i} className="h-10 w-full" />
      ))}
    </div>
  );
}

// ═════════════════════════════════════════════════════════════════════════════
// Main Page Component
// ═════════════════════════════════════════════════════════════════════════════

export default function FilesPage() {
  // ── Project selector (global) ────────────────────────────────────────
  const { projectId: globalProjectId } = useGlobalProject();
  const projectId = globalProjectId || null;
  const { waveId: pipelineWaveId, entityTypeId: pipelineEntityTypeId } = usePipelineFilters();

  // ── Filters ─────────────────────────────────────────────────────────────
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('__all__');
  const [waveFilter, setWaveFilter] = useState<string>('__all__');
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(50);
  const [sortBy, setSortBy] = useState('upload_timestamp');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');

  // Wave list for filter dropdown
  const { data: wavesData } = useWaves({ project_id: projectId ?? '' });
  const waves = useMemo(
    () => (wavesData as any)?.items ?? (Array.isArray(wavesData) ? wavesData : []),
    [wavesData],
  );

  // ── Build search request ────────────────────────────────────────────────
  const searchFilters: Partial<FileSearchRequest> = useMemo(() => {
    const f: Partial<FileSearchRequest> = {
      page,
      page_size: pageSize,
      sort_by: sortBy,
      sort_order: sortOrder,
      is_latest_version: true,
      include_deleted: false,
    };
    if (searchQuery.trim()) f.search_query = searchQuery.trim();
    if (statusFilter && statusFilter !== '__all__') f.processing_statuses = [statusFilter];
    if (waveFilter && waveFilter !== '__all__') f.wave_ids = [waveFilter];
    if (pipelineEntityTypeId) f.entity_type_ids = [pipelineEntityTypeId];
    return f;
  }, [page, pageSize, sortBy, sortOrder, searchQuery, statusFilter, waveFilter, pipelineEntityTypeId]);

  const {
    data: searchResult,
    isLoading: isSearchLoading,
    isError: isSearchError,
  } = useFileSearch(projectId, searchFilters);

  // ── UI state ────────────────────────────────────────────────────────────
  const [showUploader, setShowUploader] = useState(false);
  const [selectedFileId, setSelectedFileId] = useState<string | null>(null);

  // ── Sort handler ────────────────────────────────────────────────────────
  const handleSort = (col: string) => {
    if (sortBy === col) {
      setSortOrder((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortBy(col);
      setSortOrder('asc');
    }
    setPage(1);
  };

  // Reset page when filters change; keep __all__ sentinel as-is
  const updateFilter = (setter: (v: string) => void) => (v: string) => {
    setter(v);
    setPage(1);
  };

  const clearFilters = () => {
    setSearchQuery('');
    setStatusFilter('__all__');
    setWaveFilter('__all__');
    setPage(1);
  };

  const hasActiveFilters = !!searchQuery || statusFilter !== '__all__' || waveFilter !== '__all__';

  // ── Sort icon helper ──────────────────────────────────────────────────
  function SortIcon({ col }: { col: string }) {
    if (sortBy === col) {
      return sortOrder === 'asc'
        ? <ArrowUp className="w-3 h-3 text-primary" />
        : <ArrowDown className="w-3 h-3 text-primary" />;
    }
    return <ArrowUpDown className="w-3 h-3 opacity-30" />;
  }

  // ── Render ────────────────────────────────────────────────────────────
  return (
    <div className="space-y-5 max-w-[1400px]">
      {/* ── Header ──────────────────────────────────────────────────────── */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-foreground">File Management</h2>
          <p className="text-xs text-muted-foreground mt-0.5">
            Upload, process, and manage source data files
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Button
            size="sm"
            className="gap-1.5"
            disabled={!projectId}
            onClick={() => setShowUploader(true)}
          >
            <Upload className="w-4 h-4" /> Upload Files
          </Button>
        </div>
      </div>

      {/* ── No project selected ─────────────────────────────────────────── */}
      {!projectId && (
        <Card className="bg-card border-border">
          <CardContent className="flex flex-col items-center justify-center py-16 text-center">
            <Files className="w-10 h-10 text-muted-foreground/40 mb-3" />
            <p className="text-sm font-medium text-foreground">Select a Project</p>
            <p className="text-xs text-muted-foreground mt-1">
              Choose a project from the dropdown above to view its files.
            </p>
          </CardContent>
        </Card>
      )}

      {projectId && (
        <>
          {/* ── Stats Cards ───────────────────────────────────────────────── */}
          <StatsCards projectId={projectId} />

          {/* ── Filter Bar ────────────────────────────────────────────────── */}
          <div className="flex items-center gap-2 flex-wrap">
            {/* Wave filter */}
            <Select
              value={waveFilter}
              onValueChange={updateFilter(setWaveFilter)}
            >
              <SelectTrigger className="h-8 w-40 text-xs">
                <SelectValue placeholder="All Waves" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__all__">All Waves</SelectItem>
                {waves.map((w: any) => (
                  <SelectItem key={w.id} value={w.id}>
                    {w.wave_name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            {/* Status filter */}
            <Select
              value={statusFilter}
              onValueChange={updateFilter(setStatusFilter)}
            >
              <SelectTrigger className="h-8 w-40 text-xs">
                <SelectValue placeholder="All Statuses" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__all__">All Statuses</SelectItem>
                {STATUS_FILTER_OPTIONS.map((s) => (
                  <SelectItem key={s} value={s}>
                    {PROCESSING_STATUS_CONFIG[s]?.label || s}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            {/* Text search */}
            <div className="relative flex-1 max-w-xs">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
              <Input
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value);
                  setPage(1);
                }}
                placeholder="Search files..."
                className="h-8 pl-8 text-xs"
              />
            </div>

            {/* Clear filters */}
            {hasActiveFilters && (
              <Button
                variant="ghost"
                size="sm"
                className="h-8 gap-1 text-xs text-muted-foreground"
                onClick={clearFilters}
              >
                <X className="w-3 h-3" /> Clear
              </Button>
            )}

            <div className="ml-auto">
              <Badge variant="outline" className="text-[10px] font-mono">
                {searchResult?.total_count.toLocaleString() ?? '...'} files
              </Badge>
            </div>
          </div>

          {/* ── File Catalog Table ────────────────────────────────────────── */}
          <Card className="bg-card border-border">
            <CardContent className="p-0">
              {isSearchLoading ? (
                <TableSkeleton />
              ) : isSearchError ? (
                <div className="flex flex-col items-center justify-center py-16 text-center">
                  <AlertCircle className="w-8 h-8 text-destructive mb-2" />
                  <p className="text-sm font-medium text-foreground">Failed to load files</p>
                  <p className="text-xs text-muted-foreground mt-1">
                    Check your connection and try again.
                  </p>
                </div>
              ) : !searchResult?.files.length ? (
                <div className="flex flex-col items-center justify-center py-16 text-center">
                  <Files className="w-10 h-10 text-muted-foreground/40 mb-3" />
                  <p className="text-sm font-medium text-foreground">
                    {hasActiveFilters ? 'No files match your filters' : 'No files yet'}
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">
                    {hasActiveFilters
                      ? 'Try adjusting your filters or search query.'
                      : 'Upload your first file to get started.'}
                  </p>
                  {!hasActiveFilters && (
                    <Button
                      size="sm" className="mt-4 gap-1.5"
                      onClick={() => setShowUploader(true)}
                    >
                      <Upload className="w-4 h-4" /> Upload Files
                    </Button>
                  )}
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow className="hover:bg-transparent">
                        <TableHead
                          className="text-[11px] cursor-pointer select-none"
                          onClick={() => handleSort('original_filename')}
                        >
                          <span className="inline-flex items-center gap-1">
                            File Name <SortIcon col="original_filename" />
                          </span>
                        </TableHead>
                        <TableHead className="text-[11px]">Wave</TableHead>
                        <TableHead className="text-[11px]">Batch</TableHead>
                        <TableHead
                          className="text-[11px] text-right cursor-pointer select-none"
                          onClick={() => handleSort('file_size_bytes')}
                        >
                          <span className="inline-flex items-center gap-1 justify-end">
                            Size <SortIcon col="file_size_bytes" />
                          </span>
                        </TableHead>
                        <TableHead className="text-[11px]">Version</TableHead>
                        <TableHead
                          className="text-[11px] cursor-pointer select-none"
                          onClick={() => handleSort('processing_status')}
                        >
                          <span className="inline-flex items-center gap-1">
                            Status <SortIcon col="processing_status" />
                          </span>
                        </TableHead>
                        <TableHead className="text-[11px]">Validation</TableHead>
                        <TableHead className="text-[11px]">Qualification</TableHead>
                        <TableHead
                          className="text-[11px] cursor-pointer select-none"
                          onClick={() => handleSort('upload_timestamp')}
                        >
                          <span className="inline-flex items-center gap-1">
                            Uploaded <SortIcon col="upload_timestamp" />
                          </span>
                        </TableHead>
                        <TableHead className="text-[11px]">Uploaded By</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {searchResult.files.map((file: FileListItem) => {
                        const FileIcon = getFileTypeIcon(file.mime_type, file.file_type);
                        return (
                          <TableRow
                            key={file.file_id}
                            className="hover:bg-muted/30 cursor-pointer"
                            onClick={() => setSelectedFileId(file.file_id)}
                          >
                            <TableCell>
                              <div className="flex items-center gap-2.5">
                                <div className="w-8 h-8 rounded-lg bg-muted/50 flex items-center justify-center flex-shrink-0">
                                  <FileIcon className="w-4 h-4 text-muted-foreground" />
                                </div>
                                <div className="min-w-0">
                                  <p className="text-xs font-medium text-foreground truncate max-w-[240px]">
                                    {file.original_filename}
                                  </p>
                                  <p className="text-[11px] text-muted-foreground">
                                    {file.file_type || file.mime_type || '—'} · {formatBytes(file.file_size_bytes)}
                                  </p>
                                </div>
                              </div>
                            </TableCell>
                            <TableCell className="text-xs text-muted-foreground">
                              {file.wave_name || '—'}
                            </TableCell>
                            <TableCell className="text-xs text-muted-foreground">
                              {file.batch_name || '—'}
                            </TableCell>
                            <TableCell className="text-xs text-right font-mono tabular-nums">
                              {formatBytes(file.file_size_bytes)}
                            </TableCell>
                            <TableCell>
                              <Badge variant="outline" className="text-[10px] font-mono">
                                v{file.version_number}
                                {file.is_latest_version && (
                                  <span className="ml-1 text-emerald-400">latest</span>
                                )}
                              </Badge>
                            </TableCell>
                            <TableCell>
                              <StatusBadge status={file.processing_status} />
                            </TableCell>
                            <TableCell>
                              {file.is_validated ? (
                                <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400">
                                  <CheckCircle2 className="w-3 h-3" /> Validated
                                </span>
                              ) : file.validation_status ? (
                                <span className="inline-flex items-center gap-1 text-[11px] text-amber-400">
                                  <Clock className="w-3 h-3" /> {file.validation_status}
                                </span>
                              ) : (
                                <span className="text-[11px] text-muted-foreground/50">—</span>
                              )}
                            </TableCell>
                            <TableCell>
                              {(file as any).qualification_decision ? (
                                <QualificationBadge decision={(file as any).qualification_decision} />
                              ) : (
                                <span className="text-[11px] text-muted-foreground/50">—</span>
                              )}
                            </TableCell>
                            <TableCell className="text-xs text-muted-foreground whitespace-nowrap">
                              {new Date(file.upload_timestamp).toLocaleDateString('en-GB', {
                                day: '2-digit', month: 'short', year: 'numeric',
                              })}
                            </TableCell>
                            <TableCell className="text-xs text-muted-foreground">
                              {file.uploaded_by_username || '—'}
                            </TableCell>
                          </TableRow>
                        );
                      })}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>

          {/* ── Pagination ────────────────────────────────────────────────── */}
          {searchResult && searchResult.total_pages > 0 && (
            <Pagination
              page={searchResult.page}
              totalPages={searchResult.total_pages}
              totalCount={searchResult.total_count}
              pageSize={pageSize}
              onPageChange={setPage}
              onPageSizeChange={(s) => {
                setPageSize(s);
                setPage(1);
              }}
            />
          )}
        </>
      )}

      {/* ── FileUploader Dialog ───────────────────────────────────────────── */}
      {projectId && (
        <FileUploader
          projectId={projectId}
          open={showUploader}
          onOpenChange={setShowUploader}
          onUploadComplete={() => {
            setShowUploader(false);
          }}
          initialWaveId={pipelineWaveId}
          initialEntityTypeId={pipelineEntityTypeId}
        />
      )}

      {/* ── FileDetailDrawer ──────────────────────────────────────────────── */}
      <FileDetailDrawer
        fileId={selectedFileId}
        onClose={() => setSelectedFileId(null)}
      />
    </div>
  );
}
