/**
 * FilePreviewGrid — Tabular preview of parsed file content
 * ─────────────────────────────────────────────────────────────────────────────
 * Fetches JSON grid data from GET /files/{id}/content via useFileContent hook.
 * Renders columns as headers, rows as body with client-side sort and search.
 *
 * File: frontend/src/components/FilePreviewGrid.tsx
 */

import { useState, useMemo } from 'react';
import {
  Table, TableHeader, TableRow, TableHead, TableBody, TableCell,
} from '@/components/ui/table';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  ArrowUpDown, ArrowUp, ArrowDown, Search, AlertCircle, FileX2, Download,
} from 'lucide-react';
import { useFileContent } from '@/hooks/useFiles';

// ─── Props ───────────────────────────────────────────────────────────────────

interface FilePreviewGridProps {
  fileId: string;
  version?: string;
  maxRows?: number;
  onDownload?: () => void;
}

// ─── Component ───────────────────────────────────────────────────────────────

export default function FilePreviewGrid({
  fileId,
  version,
  maxRows = 200,
  onDownload,
}: FilePreviewGridProps) {
  const { data, isLoading, isError, error } = useFileContent(fileId, {
    version,
    limit: maxRows,
  });

  const [search, setSearch] = useState('');
  const [sortCol, setSortCol] = useState<string | null>(null);
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');

  // ── Sort handler ────────────────────────────────────────────────────────
  const handleSort = (col: string) => {
    if (sortCol === col) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortCol(col);
      setSortDir('asc');
    }
  };

  // ── Filter + sort rows client-side ──────────────────────────────────────
  const filteredRows = useMemo(() => {
    if (!data?.rows) return [];

    let rows = data.rows;

    // Text search across all columns
    if (search.trim()) {
      const q = search.toLowerCase();
      rows = rows.filter((row) =>
        Object.values(row).some((v) =>
          v !== null && v !== undefined && String(v).toLowerCase().includes(q),
        ),
      );
    }

    // Sort
    if (sortCol) {
      rows = [...rows].sort((a, b) => {
        const av = a[sortCol];
        const bv = b[sortCol];
        if (av == null && bv == null) return 0;
        if (av == null) return 1;
        if (bv == null) return -1;

        // Numeric comparison if both parse as numbers
        const an = Number(av);
        const bn = Number(bv);
        if (!isNaN(an) && !isNaN(bn)) {
          return sortDir === 'asc' ? an - bn : bn - an;
        }

        // String comparison
        const cmp = String(av).localeCompare(String(bv));
        return sortDir === 'asc' ? cmp : -cmp;
      });
    }

    return rows;
  }, [data?.rows, search, sortCol, sortDir]);

  // ── Loading ─────────────────────────────────────────────────────────────
  if (isLoading) {
    return (
      <div className="space-y-2 p-4">
        <Skeleton className="h-4 w-48" />
        <Skeleton className="h-8 w-full" />
        {Array.from({ length: 8 }).map((_, i) => (
          <Skeleton key={i} className="h-6 w-full" />
        ))}
      </div>
    );
  }

  // ── Error ───────────────────────────────────────────────────────────────
  if (isError) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <AlertCircle className="w-8 h-8 text-destructive mb-2" />
        <p className="text-sm font-medium text-foreground">Failed to load preview</p>
        <p className="text-xs text-muted-foreground mt-1">
          {(error as Error)?.message || 'An unexpected error occurred.'}
        </p>
      </div>
    );
  }

  // ── Empty ───────────────────────────────────────────────────────────────
  if (!data || !data.columns?.length) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <FileX2 className="w-8 h-8 text-muted-foreground/50 mb-2" />
        <p className="text-sm font-medium text-foreground">No content available</p>
        <p className="text-xs text-muted-foreground mt-1">
          This file has no parseable content to preview.
        </p>
      </div>
    );
  }

  // ── Render ──────────────────────────────────────────────────────────────
  return (
    <div className="space-y-3">
      {/* Toolbar */}
      <div className="flex items-center justify-between gap-3">
        <div className="relative flex-1 max-w-xs">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter rows..."
            className="h-8 pl-8 text-xs"
          />
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="outline" className="text-[10px] font-mono">
            {filteredRows.length} / {data.row_count} rows
          </Badge>
          <Badge variant="outline" className="text-[10px] font-mono">
            {data.column_count} cols
          </Badge>
        </div>
      </div>

      {/* Preview limited banner */}
      {data.preview_limited && (
        <div className="flex items-center justify-between gap-2 px-3 py-1.5 rounded-md bg-amber-500/10 border border-amber-500/20 text-xs text-amber-400">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-3.5 h-3.5 shrink-0" />
            Showing {data.rows.length.toLocaleString()} of {data.row_count.toLocaleString()} total rows.
          </div>
          {onDownload && (
            <Button
              variant="outline" size="sm"
              className="h-6 text-[10px] gap-1 shrink-0"
              onClick={onDownload}
            >
              <Download className="w-3 h-3" /> Download Full File
            </Button>
          )}
        </div>
      )}

      {/* Table */}
      <div className="border rounded-lg overflow-hidden">
        <div className="overflow-x-auto max-h-[500px] overflow-y-auto">
          <Table>
            <TableHeader className="sticky top-0 z-10 bg-muted/80 backdrop-blur-sm">
              <TableRow className="hover:bg-transparent">
                <TableHead className="text-[10px] text-muted-foreground w-12 text-center">#</TableHead>
                {data.columns.map((col) => {
                  const isActive = sortCol === col;
                  return (
                    <TableHead
                      key={col}
                      className="text-[10px] cursor-pointer select-none hover:text-foreground transition-colors whitespace-nowrap"
                      onClick={() => handleSort(col)}
                    >
                      <span className="inline-flex items-center gap-1">
                        {col}
                        {isActive ? (
                          sortDir === 'asc'
                            ? <ArrowUp className="w-3 h-3 text-primary" />
                            : <ArrowDown className="w-3 h-3 text-primary" />
                        ) : (
                          <ArrowUpDown className="w-3 h-3 opacity-30" />
                        )}
                      </span>
                    </TableHead>
                  );
                })}
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredRows.length === 0 ? (
                <TableRow>
                  <TableCell
                    colSpan={data.columns.length + 1}
                    className="text-center text-xs text-muted-foreground py-8"
                  >
                    No rows match your filter.
                  </TableCell>
                </TableRow>
              ) : (
                filteredRows.map((row, idx) => (
                  <TableRow key={idx} className="hover:bg-muted/30">
                    <TableCell className="text-[10px] text-muted-foreground text-center font-mono tabular-nums">
                      {idx + 1}
                    </TableCell>
                    {data.columns.map((col) => (
                      <TableCell
                        key={col}
                        className="text-xs font-mono whitespace-nowrap max-w-[300px] truncate"
                        title={row[col] != null ? String(row[col]) : ''}
                      >
                        {row[col] != null ? String(row[col]) : (
                          <span className="text-muted-foreground/40 italic">null</span>
                        )}
                      </TableCell>
                    ))}
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>
      </div>

      {/* Search empty footer */}
      {search && filteredRows.length > 0 && filteredRows.length < data.rows.length && (
        <p className="text-[11px] text-muted-foreground">
          Showing {filteredRows.length} of {data.rows.length} preview rows matching "{search}"
        </p>
      )}
    </div>
  );
}
