/**
 * DataEditor — AG Grid-based Excel-like data editor.
 *
 * Core component for the Cleansing page. Loads file content from the API,
 * renders an editable grid with virtual scrolling, and saves back to MinIO.
 *
 * Features:
 * - Cell editing with undo/redo (AG Grid built-in)
 * - Column formatting (trim, case, etc.)
 * - Find & Replace (global/column, regex)
 * - Filter, sort, resize columns
 * - Keyboard shortcuts: Ctrl+S save, Ctrl+H find/replace
 * - beforeunload guard when dirty
 */
import { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { AgGridReact } from 'ag-grid-react';
import {
  AllCommunityModule,
  ModuleRegistry,
  type ColDef,
  type GridApi,
  type GridReadyEvent,
  type CellValueChangedEvent,
} from 'ag-grid-community';
import { Loader2, Maximize2, Minimize2, Search, Columns3, EyeOff } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Checkbox } from '@/components/ui/checkbox';
import { ScrollArea } from '@/components/ui/scroll-area';

import { useFileContent, useSaveFileContent } from '@/hooks/useFiles';
import DataEditorToolbar from './DataEditorToolbar';
import FindReplaceDialog from './FindReplaceDialog';
import { applyFormatToValue, type FormatOperation } from './ColumnFormatMenu';
import RecordDetailDrawer from '@/components/RecordDetailDrawer';

// Register all AG Grid community modules once
ModuleRegistry.registerModules([AllCommunityModule]);

interface DataEditorProps {
  fileId: string;
  filename: string;
  onDirtyChange?: (dirty: boolean) => void;
  onSaveSuccess?: () => void;
}

export default function DataEditor({
  fileId,
  filename,
  onDirtyChange,
  onSaveSuccess,
}: DataEditorProps) {
  // ─── State ──────────────────────────────────────────────
  const gridApiRef = useRef<GridApi | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [isDirty, setIsDirty] = useState(false);
  const [selectedColumn, setSelectedColumn] = useState<string | null>(null);
  const [findReplaceOpen, setFindReplaceOpen] = useState(false);
  const [rowData, setRowData] = useState<Record<string, unknown>[]>([]);
  const [columns, setColumns] = useState<string[]>([]);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [detailOpen, setDetailOpen] = useState(false);
  const [detailRecord, setDetailRecord] = useState<Record<string, unknown> | null>(null);
  const [detailRowIndex, setDetailRowIndex] = useState(0);

  // Quick search, column visibility, hide blank columns
  const [quickFilter, setQuickFilter] = useState('');
  const [hiddenCols, setHiddenCols] = useState<Set<string>>(new Set());
  const [hideBlankCols, setHideBlankCols] = useState(false);
  const [colSearch, setColSearch] = useState('');

  // Sync fullscreen state with browser fullscreen API
  useEffect(() => {
    const handler = () => setIsFullscreen(!!document.fullscreenElement);
    document.addEventListener('fullscreenchange', handler);
    return () => document.removeEventListener('fullscreenchange', handler);
  }, []);

  const toggleFullscreen = useCallback(() => {
    if (!containerRef.current) return;
    if (document.fullscreenElement) {
      document.exitFullscreen();
    } else {
      containerRef.current.requestFullscreen();
    }
  }, []);

  const handleDetailNavigate = useCallback((delta: -1 | 1) => {
    const newIdx = detailRowIndex + delta;
    if (newIdx < 0 || newIdx >= rowData.length) return;
    setDetailRecord(rowData[newIdx]);
    setDetailRowIndex(newIdx);
  }, [detailRowIndex, rowData]);

  // ─── Data Loading ───────────────────────────────────────
  const { data: content, isLoading, isError, error } = useFileContent(fileId, {
    limit: 10000,
  });

  // Initialize rowData from API response (deep clone for mutability)
  useEffect(() => {
    if (content?.rows && content?.columns) {
      setRowData(content.rows.map((r) => ({ ...r })));
      setColumns(content.columns);
      setIsDirty(false);
    }
  }, [content]);

  // ─── Blank Column Detection ──────────────────────────────
  const blankCols = useMemo(() => {
    if (!rowData.length) return new Set<string>();
    const blank = new Set<string>();
    for (const col of columns) {
      const allBlank = rowData.every(row => {
        const v = row[col];
        return v == null || v === '';
      });
      if (allBlank) blank.add(col);
    }
    return blank;
  }, [rowData, columns]);

  const effectiveHiddenCols = useMemo(() => {
    if (!hideBlankCols) return hiddenCols;
    const merged = new Set(hiddenCols);
    for (const col of blankCols) merged.add(col);
    return merged;
  }, [hiddenCols, hideBlankCols, blankCols]);

  // ─── Save Mutation ─────────────────────────────────────
  const saveMutation = useSaveFileContent();

  // ─── Dirty tracking ────────────────────────────────────
  useEffect(() => {
    onDirtyChange?.(isDirty);
  }, [isDirty, onDirtyChange]);

  // beforeunload guard
  useEffect(() => {
    const handler = (e: BeforeUnloadEvent) => {
      if (isDirty) {
        e.preventDefault();
      }
    };
    window.addEventListener('beforeunload', handler);
    return () => window.removeEventListener('beforeunload', handler);
  }, [isDirty]);

  // ─── Column Definitions ────────────────────────────────
  const columnDefs = useMemo<ColDef[]>(() => {
    const rowNumCol: ColDef = {
      headerName: '#',
      valueGetter: (params) => (params.node?.rowIndex ?? 0) + 1,
      width: 60,
      pinned: 'left',
      editable: false,
      sortable: false,
      filter: false,
      suppressMovable: true,
      cellStyle: {
        color: 'hsl(var(--muted-foreground))',
        fontSize: '11px',
        textAlign: 'center',
      },
    };

    const dataCols: ColDef[] = columns
      .filter((col) => !effectiveHiddenCols.has(col))
      .map((col) => ({
        headerName: col,
        field: col,
        editable: true,
        sortable: true,
        filter: true,
        resizable: true,
        minWidth: 100,
      }));

    // Row detail (transpose) action button — pinned right
    const actionCol: ColDef = {
      headerName: '',
      colId: '_action_detail',
      width: 44,
      pinned: 'right',
      editable: false,
      sortable: false,
      filter: false,
      suppressMovable: true,
      cellRenderer: (params: { data: Record<string, unknown>; node: { rowIndex: number | null } }) => {
        if (!params.data) return null;
        return (
          <button
            className="w-full h-full flex items-center justify-center opacity-40 hover:opacity-100 transition-opacity"
            title="View record detail"
            onClick={(e) => {
              e.stopPropagation();
              setDetailRecord(params.data);
              setDetailRowIndex(params.node.rowIndex ?? 0);
              setDetailOpen(true);
            }}
          >
            <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <rect width="18" height="18" x="3" y="3" rx="2"/>
              <line x1="3" x2="21" y1="9" y2="9"/>
              <line x1="3" x2="21" y1="15" y2="15"/>
            </svg>
          </button>
        );
      },
    };

    return [rowNumCol, ...dataCols, actionCol];
  }, [columns, effectiveHiddenCols]);

  const defaultColDef = useMemo<ColDef>(
    () => ({
      editable: true,
      sortable: true,
      filter: true,
      floatingFilter: true,
      resizable: true,
      minWidth: 100,
    }),
    [],
  );

  // ─── Grid Events ───────────────────────────────────────
  const onGridReady = useCallback((params: GridReadyEvent) => {
    gridApiRef.current = params.api;
  }, []);

  const onCellValueChanged = useCallback((_event: CellValueChangedEvent) => {
    setIsDirty(true);
  }, []);

  // ─── Column Formatting ─────────────────────────────────
  const handleFormat = useCallback(
    (op: FormatOperation) => {
      const api = gridApiRef.current;
      if (!api || !selectedColumn) return;

      api.forEachNode((node) => {
        if (!node.data) return;
        const oldVal = node.data[selectedColumn];
        const newVal = applyFormatToValue(oldVal, op);
        if (newVal !== oldVal) {
          node.setDataValue(selectedColumn, newVal);
        }
      });
      setIsDirty(true);
    },
    [selectedColumn],
  );

  // ─── Find/Replace data changed callback ────────────────
  const handleFindReplaceDataChanged = useCallback(() => {
    setIsDirty(true);
  }, []);

  // ─── Undo / Redo ───────────────────────────────────────
  const handleUndo = useCallback(() => {
    gridApiRef.current?.undoCellEditing();
  }, []);

  const handleRedo = useCallback(() => {
    gridApiRef.current?.redoCellEditing();
  }, []);

  // ─── Save ──────────────────────────────────────────────
  const handleSave = useCallback(() => {
    const api = gridApiRef.current;
    if (!api) return;

    const allRows: Record<string, unknown>[] = [];
    api.forEachNode((node) => {
      if (node.data) allRows.push({ ...node.data });
    });

    saveMutation.mutate(
      {
        fileId,
        data: {
          columns,
          rows: allRows,
          version: 'cleaned',
        },
      },
      {
        onSuccess: () => {
          setIsDirty(false);
          onSaveSuccess?.();
        },
      },
    );
  }, [fileId, columns, saveMutation, onSaveSuccess]);

  // ─── Keyboard Shortcuts ────────────────────────────────
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 's') {
        e.preventDefault();
        if (isDirty) handleSave();
      }
      if ((e.ctrlKey || e.metaKey) && e.key === 'h') {
        e.preventDefault();
        setFindReplaceOpen(true);
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [isDirty, handleSave]);

  // ─── Render ────────────────────────────────────────────
  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-96">
        <Loader2 className="w-6 h-6 animate-spin text-muted-foreground" />
        <span className="ml-2 text-sm text-muted-foreground">Loading {filename}...</span>
      </div>
    );
  }

  if (isError) {
    return (
      <div className="flex items-center justify-center h-96">
        <p className="text-sm text-red-400">
          Failed to load file content: {(error as Error)?.message || 'Unknown error'}
        </p>
      </div>
    );
  }

  return (
    <div ref={containerRef} className={`flex flex-col h-full ${isFullscreen ? 'bg-background p-3' : ''}`}>
      {/* Toolbar Row 1: Format, Find/Replace, Undo/Redo, Save */}
      <div className="flex items-center gap-1">
        <div className="flex-1">
          <DataEditorToolbar
            columns={columns}
            selectedColumn={selectedColumn}
            onColumnSelect={setSelectedColumn}
            onFormat={handleFormat}
            onFindReplace={() => setFindReplaceOpen(true)}
            onUndo={handleUndo}
            onRedo={handleRedo}
            onSave={handleSave}
            isDirty={isDirty}
            isSaving={saveMutation.isPending}
            rowCount={rowData.length}
            colCount={columns.length}
          />
        </div>
        <Button
          variant="outline"
          size="sm"
          className="h-8 w-8 p-0 flex-shrink-0"
          onClick={toggleFullscreen}
          aria-label={isFullscreen ? 'Exit fullscreen' : 'Fullscreen'}
          title={isFullscreen ? 'Exit fullscreen (Esc)' : 'Fullscreen'}
        >
          {isFullscreen ? <Minimize2 className="w-3.5 h-3.5" /> : <Maximize2 className="w-3.5 h-3.5" />}
        </Button>
      </div>

      {/* Toolbar Row 2: Quick search, Column visibility, Hide blanks */}
      <div className="flex items-center gap-2 px-1 py-1 border-b border-border">
        {/* Quick search */}
        <div className="relative flex-1 min-w-[200px] max-w-[320px]">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
          <Input
            placeholder="Quick search..."
            value={quickFilter}
            onChange={e => setQuickFilter(e.target.value)}
            className="h-7 pl-8 text-xs"
          />
        </div>

        {/* Column visibility */}
        <Popover>
          <PopoverTrigger asChild>
            <Button variant="outline" size="sm" className="h-7 gap-1.5 text-xs">
              <Columns3 className="w-3.5 h-3.5" />
              Columns
              {hiddenCols.size > 0 && (
                <Badge variant="secondary" className="text-[9px] px-1 py-0 ml-0.5">
                  {columns.length - effectiveHiddenCols.size}/{columns.length}
                </Badge>
              )}
            </Button>
          </PopoverTrigger>
          <PopoverContent className="w-72 p-0" align="start">
            <div className="p-2 border-b border-border">
              <div className="relative">
                <Search className="absolute left-2 top-1/2 -translate-y-1/2 w-3 h-3 text-muted-foreground" />
                <Input
                  placeholder="Search columns..."
                  value={colSearch}
                  onChange={e => setColSearch(e.target.value)}
                  className="h-7 pl-7 text-xs"
                />
              </div>
            </div>
            <div className="px-3 py-2 border-b border-border flex items-center justify-between">
              <label className="flex items-center gap-2 cursor-pointer">
                <Checkbox
                  checked={effectiveHiddenCols.size === 0 ? true : effectiveHiddenCols.size === columns.length ? false : 'indeterminate'}
                  onCheckedChange={(checked) => {
                    if (checked) { setHiddenCols(new Set()); setHideBlankCols(false); }
                    else setHiddenCols(new Set(columns));
                  }}
                />
                <span className="text-xs font-medium text-foreground">
                  {effectiveHiddenCols.size === 0 ? 'Deselect All' : 'Select All'}
                </span>
              </label>
              <span className="text-[10px] text-muted-foreground tabular-nums">
                {columns.length - effectiveHiddenCols.size}/{columns.length}
              </span>
            </div>
            <ScrollArea className="h-[400px]">
              <div className="p-2 space-y-0.5">
                {columns
                  .filter(col => !colSearch || col.toLowerCase().includes(colSearch.toLowerCase()))
                  .map(col => (
                    <label key={col} className="flex items-center gap-2 px-1.5 py-1 rounded hover:bg-muted/40 cursor-pointer">
                      <Checkbox
                        checked={!hiddenCols.has(col)}
                        onCheckedChange={() => {
                          setHiddenCols(prev => {
                            const next = new Set(prev);
                            if (next.has(col)) next.delete(col);
                            else next.add(col);
                            return next;
                          });
                        }}
                      />
                      <span className="text-xs text-foreground truncate">{col}</span>
                    </label>
                  ))}
              </div>
            </ScrollArea>
          </PopoverContent>
        </Popover>

        {/* Hide blank columns */}
        {blankCols.size > 0 && (
          <Button
            variant={hideBlankCols ? 'secondary' : 'outline'}
            size="sm"
            className="h-7 gap-1.5 text-xs"
            onClick={() => setHideBlankCols(prev => !prev)}
          >
            <EyeOff className="w-3.5 h-3.5" />
            {hideBlankCols ? `Blanks hidden (${blankCols.size})` : `Hide blanks (${blankCols.size})`}
          </Button>
        )}
      </div>

      {/* AG Grid */}
      <div className="flex-1 ag-theme-quartz-dark" style={{ width: '100%', height: '100%' }}>
        <AgGridReact
          rowData={rowData}
          columnDefs={columnDefs}
          defaultColDef={defaultColDef}
          quickFilterText={quickFilter}
          onGridReady={onGridReady}
          onCellValueChanged={onCellValueChanged}
          undoRedoCellEditing
          undoRedoCellEditingLimit={50}
          stopEditingWhenCellsLoseFocus
          animateRows={false}
          suppressColumnVirtualisation={columns.length < 50}
        />
      </div>

      {/* Find & Replace Dialog */}
      <FindReplaceDialog
        open={findReplaceOpen}
        onOpenChange={setFindReplaceOpen}
        columns={columns}
        gridApi={gridApiRef.current}
        onDataChanged={handleFindReplaceDataChanged}
      />

      {/* Record detail drawer */}
      <RecordDetailDrawer
        open={detailOpen}
        onOpenChange={setDetailOpen}
        record={detailRecord}
        columns={columns}
        rowIndex={detailRowIndex + 1}
        totalRows={rowData.length}
        onNavigate={handleDetailNavigate}
      />
    </div>
  );
}
