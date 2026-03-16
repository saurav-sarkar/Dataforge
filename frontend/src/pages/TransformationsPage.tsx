/**
 * TransformationsPage — Rule-Based Transformation Workbench
 * ─────────────────────────────────────────────────────────────────────────────
 * Full transformation workbench for data conversion rules: reference table
 * lookups, calculations, field concatenation, cross-table joins.
 *
 * Two views:
 * 1. List View — source table grid → click "Transform" to enter data view
 * 2. Data View — back button + table header + ensureStaging + OracleDataGrid
 *    + RuleExecutionPanel (pipelineStage=TRANSFORMATION) + history sheet
 *
 * Rules shown here have pipeline_stage=TRANSFORMATION with TRN_* categories.
 * Source tables are never modified — rules run on trn_* staging tables.
 */
import { useState, useEffect, useMemo, useCallback } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft, Database, Loader2, Workflow, Pencil,
} from 'lucide-react';
import { useToast } from '@/hooks/use-toast';

import { useGlobalProject } from '@/hooks/useGlobalProject';
import { usePipelineFilters } from '@/hooks/usePipelineFilters';
import { useEntityTypes } from '@/hooks/useProjectData';
import { useSourceTableList } from '@/hooks/useSourceTables';
import {
  useEnsureStaging, useIterationData,
  useUpdateTransformationRows, useFormatTransformationColumn,
  transformationKeys,
} from '@/hooks/useTransformations';
import {
  useColumnSummary, useRuleExecutionRuns, useCreateIssuesFromRun,
} from '@/hooks/useSourceTableRules';
import { useApp } from '@/App';
import type { ColumnRuleSummary } from '@/lib/source-table-rules-api';

import OracleDataGrid from '@/components/OracleDataGrid';
import RuleExecutionPanel from '@/components/source-tables/RuleExecutionPanel';
import ColumnRuleSheet from '@/components/source-tables/ColumnRuleSheet';
import ExecutionHistorySheet from '@/components/source-tables/ExecutionHistorySheet';


export function TransformationsPage() {
  const { toast } = useToast();
  const { setCurrentPage } = useApp();
  const { projectId } = useGlobalProject();
  const { entityTypeId: pipelineEntityTypeId } = usePipelineFilters();
  const queryClient = useQueryClient();

  // ─── State ────────────────────────────────────────────
  const [selectedTableId, setSelectedTableId] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<'list' | 'data'>('list');
  const [dataPage, setDataPage] = useState(1);
  const [dataPageSize, setDataPageSize] = useState(500);

  // Staging (transformation table) state
  const [stagingIterationId, setStagingIterationId] = useState<string | null>(null);
  const [stagingTableName, setStagingTableName] = useState<string | null>(null);
  const [stagingLoading, setStagingLoading] = useState(false);

  // Rule execution state
  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [columnSheetField, setColumnSheetField] = useState<string | null>(null);
  const [showHistory, setShowHistory] = useState(false);

  // ─── Data Queries ─────────────────────────────────────
  const { data: tablesData, isLoading: loadingTables } = useSourceTableList(
    projectId ? { project_id: projectId } : undefined,
  );
  const allTables = tablesData?.items ?? [];
  const tables = pipelineEntityTypeId
    ? allTables.filter((t) => t.entity_type_id === pipelineEntityTypeId)
    : allTables;

  // Load data from transformation table (trn_*), not source table
  const skip = (dataPage - 1) * dataPageSize;
  const { data: trnData, isLoading: loadingData } = useIterationData(
    viewMode === 'data' ? stagingIterationId : null,
    skip, dataPageSize,
  );

  // Rule data
  const { data: columnSummaryData } = useColumnSummary(
    viewMode === 'data' ? activeRunId : null,
  );
  const { data: runsData } = useRuleExecutionRuns(
    viewMode === 'data' ? selectedTableId : null,
  );

  const columnHealthMap = useMemo(() => {
    const map = new Map<string, ColumnRuleSummary>();
    if (columnSummaryData?.columns) {
      for (const col of columnSummaryData.columns) {
        map.set(col.field_name, col);
      }
    }
    return map;
  }, [columnSummaryData]);

  // Auto-detect latest completed run
  useEffect(() => {
    if (viewMode === 'data' && !activeRunId && runsData?.runs) {
      const completed = runsData.runs.find(r => r.status === 'COMPLETED');
      if (completed) setActiveRunId(completed.id);
    }
  }, [viewMode, activeRunId, runsData]);

  // Reset to list view when project changes
  useEffect(() => {
    if (viewMode !== 'list') goBack();
  }, [projectId]); // eslint-disable-line react-hooks/exhaustive-deps

  // Mutations
  const ensureStagingMut = useEnsureStaging();
  const updateRowsMut = useUpdateTransformationRows();
  const formatColumnMut = useFormatTransformationColumn();
  const createIssuesMut = useCreateIssuesFromRun();
  const [issuesCreated, setIssuesCreated] = useState(false);

  const selectedTable = useMemo(
    () => tables.find(t => t.id === selectedTableId),
    [tables, selectedTableId],
  );

  // Resolve entity type name
  const { data: entityTypesData } = useEntityTypes({}, !!selectedTable?.entity_type_id);
  const resolvedEntityType = useMemo(() => {
    if (!selectedTable?.entity_type_id || !entityTypesData?.items) return 'CUSTOMER';
    const et = entityTypesData.items.find((e: { id: string }) => e.id === selectedTable.entity_type_id);
    if (!et) return 'CUSTOMER';
    return et.entity_code.split('_')[0];
  }, [selectedTable?.entity_type_id, entityTypesData]);

  // Reset issuesCreated flag when run changes
  useEffect(() => { setIssuesCreated(false); }, [activeRunId]);

  const columnsWithRules = columnSummaryData?.total_columns_with_rules ?? 0;
  const failingColumns = useMemo(
    () => (columnSummaryData?.columns ?? []).filter(c => c.pass_rate < 100).length,
    [columnSummaryData],
  );

  // ─── Handlers ─────────────────────────────────────────
  function goBack() {
    setViewMode('list');
    setSelectedTableId(null);
    setStagingIterationId(null);
    setStagingTableName(null);
    setActiveRunId(null);
    setDataPage(1);
  }

  function openDataView(id: string) {
    setSelectedTableId(id);
    setViewMode('data');
    setActiveRunId(null);
    setDataPage(1);
    setStagingLoading(true);

    // Ensure staging table exists — creates v1 from src_* if needed
    ensureStagingMut.mutate(
      { sourceTableId: id, projectId: projectId! },
      {
        onSuccess: (iteration) => {
          setStagingIterationId(iteration.id);
          setStagingTableName(iteration.table_name);
          setStagingLoading(false);
        },
        onError: (err) => {
          setStagingLoading(false);
          toast({
            title: 'Failed to create staging table',
            description: err.message,
            variant: 'destructive',
          });
          goBack();
        },
      },
    );
  }

  const handleExecutionComplete = useCallback((runId: string) => {
    setActiveRunId(runId);
    // Refetch transformation data — rules may have modified rows
    if (stagingIterationId) {
      queryClient.invalidateQueries({
        queryKey: transformationKeys.iterationData(stagingIterationId, skip, dataPageSize),
      });
    }
    queryClient.invalidateQueries({ queryKey: ['source-table-rules'] });
  }, [queryClient, stagingIterationId, skip, dataPageSize]);

  function handleSelectHistoryRun(runId: string) {
    setActiveRunId(runId);
    if (stagingIterationId) {
      queryClient.invalidateQueries({
        queryKey: transformationKeys.iterationData(stagingIterationId, skip, dataPageSize),
      });
    }
  }

  // Convert iteration data to OracleDataGrid format
  const gridRows = trnData?.rows ?? [];
  const gridColumns = trnData?.columns ?? [];
  const gridTotalRows = trnData?.total_rows ?? 0;

  // ─── Render: Data View ────────────────────────────────
  if (viewMode === 'data' && selectedTableId) {
    return (
      <div className="space-y-4">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={goBack} className="p-1.5 rounded-lg hover:bg-muted/50 text-muted-foreground hover:text-foreground transition-colors">
              <ArrowLeft className="w-5 h-5" />
            </button>
            <Workflow className="w-5 h-5 text-primary" />
            <div>
              <h1 className="text-lg font-semibold text-foreground">Transformations</h1>
              {selectedTable && (
                <p className="text-sm text-muted-foreground font-mono">
                  {stagingTableName ?? selectedTable.table_name}
                  {stagingTableName && (
                    <span className="ml-2 text-[11px] text-primary/70">(transformation table)</span>
                  )}
                </p>
              )}
            </div>
          </div>
        </div>

        {/* Table Info Bar */}
        {selectedTable && (
          <div className="flex items-center gap-6 px-4 py-2.5 rounded-lg bg-muted/30 border border-border text-sm">
            <span><strong>Source:</strong> {selectedTable.original_filename ?? '—'}</span>
            <span><strong>Rows:</strong> {(gridTotalRows || selectedTable.row_count)?.toLocaleString() ?? '—'}</span>
            <span><strong>Columns:</strong> {gridColumns.length || selectedTable.total_columns}</span>
            <span><strong>Version:</strong> v{selectedTable.version}</span>
            {stagingTableName && (
              <span className="text-xs text-primary/70 font-medium">Editing: {stagingTableName}</span>
            )}
          </div>
        )}

        {/* Rule Execution Panel — TRANSFORMATION pipeline stage */}
        {selectedTableId && projectId && (
          <RuleExecutionPanel
            sourceTableId={selectedTableId}
            projectId={projectId}
            entityType={resolvedEntityType}
            targetTableName={stagingTableName}
            pipelineStage="TRANSFORMATION"
            onExecutionComplete={handleExecutionComplete}
            onShowHistory={() => setShowHistory(true)}
          />
        )}

        {/* Legend Bar */}
        {columnsWithRules > 0 && (
          <div className="flex items-center gap-4 px-4 py-1.5 rounded-lg bg-muted/20 border border-border/50 text-xs text-muted-foreground">
            <span className="font-medium text-foreground">Rule Results:</span>
            <span className="flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-emerald-500" />
              Pass (&ge;95%)
            </span>
            <span className="flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-amber-500" />
              Warning (80-95%)
            </span>
            <span className="flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-red-500" />
              Fail (&lt;80%)
            </span>
            <span className="ml-auto flex items-center gap-3">
              <span>
                {columnsWithRules} columns with rules
                {activeRunId && (
                  <> | Run: <span className="font-mono">{activeRunId.slice(0, 8)}...</span></>
                )}
              </span>
              {activeRunId && failingColumns > 0 && (
                <button
                  disabled={issuesCreated}
                  onClick={() => {
                    createIssuesMut.mutate(
                      { runId: activeRunId, createdBy: 'admin' },
                      {
                        onSuccess: (result) => {
                          setIssuesCreated(true);
                          toast({
                            title: `Created ${result.issues_created} Issues`,
                            description: 'Navigating to DFNexus...',
                          });
                          setTimeout(() => setCurrentPage('governance'), 1200);
                        },
                        onError: (err) => {
                          toast({ title: 'Failed to create issues', description: err.message, variant: 'destructive' });
                        },
                      },
                    );
                  }}
                  className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-medium transition-colors ${
                    issuesCreated
                      ? 'bg-emerald-500/15 text-emerald-400 cursor-default'
                      : 'bg-red-500/15 text-red-400 hover:bg-red-500/25 border border-red-500/30'
                  }`}
                >
                  {issuesCreated ? 'Issues Created' : `Create Issues (${failingColumns})`}
                </button>
              )}
            </span>
          </div>
        )}

        {/* OracleDataGrid — loads from trn_* table */}
        <div className="rounded-xl border border-border bg-card overflow-hidden" style={{ height: 'calc(100vh - var(--pipeline-chrome-offset, 0px) - 340px)', minHeight: '400px' }}>
          {stagingLoading ? (
            <div className="flex items-center justify-center h-full">
              <div className="flex flex-col items-center gap-3 text-muted-foreground">
                <Loader2 className="w-8 h-8 animate-spin" />
                <p className="text-sm">Creating staging table...</p>
              </div>
            </div>
          ) : (
            <OracleDataGrid
              rows={gridRows}
              columns={gridColumns}
              totalRows={gridTotalRows}
              isLoading={loadingData}
              editable={true}
              metaColumnPrefix="_trn_"
              defaultPageSize={500}
              serverPagination
              serverPage={dataPage}
              serverPageSize={dataPageSize}
              onServerPageChange={(page, size) => {
                setDataPage(page);
                setDataPageSize(size);
              }}
              onCellValueChanged={(event) => {
                const rowId = event.data._trn_id as string;
                if (rowId && event.field && stagingIterationId) {
                  updateRowsMut.mutate({
                    iterationId: stagingIterationId,
                    updates: [{ row_id: rowId, column: event.field, value: event.newValue }],
                  });
                }
              }}
              onServerFormatColumn={(column, operation) => {
                if (!stagingIterationId) return;
                formatColumnMut.mutate(
                  { iterationId: stagingIterationId, column, operation },
                  {
                    onSuccess: (result) => {
                      toast({
                        title: `Formatted ${result.affected.toLocaleString()} rows`,
                        description: `Applied "${operation}" to column "${column}" across all rows.`,
                      });
                    },
                    onError: (err) => {
                      toast({ title: 'Format failed', description: err.message, variant: 'destructive' });
                    },
                  },
                );
              }}
            />
          )}
        </div>

        {/* Sheets */}
        <ColumnRuleSheet
          open={!!columnSheetField}
          onOpenChange={(open) => { if (!open) setColumnSheetField(null); }}
          runId={activeRunId}
          fieldName={columnSheetField}
          columnSummary={columnSheetField ? columnHealthMap.get(columnSheetField) ?? null : null}
        />
        <ExecutionHistorySheet
          open={showHistory}
          onOpenChange={setShowHistory}
          sourceTableId={selectedTableId}
          onSelectRun={handleSelectHistoryRun}
        />
      </div>
    );
  }

  // ─── Render: Source Table List ─────────────────────────
  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex items-center gap-3">
        <Workflow className="w-6 h-6 text-primary" />
        <div>
          <h1 className="text-xl font-semibold text-foreground">Transformations</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Select a source table to apply transformation rules (lookups, calculations, concatenation)
          </p>
        </div>
      </div>

      {/* Source Table List */}
      <div className="rounded-xl border border-border bg-card overflow-hidden">
        {loadingTables ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-6 h-6 animate-spin text-muted-foreground" />
          </div>
        ) : tables.length === 0 ? (
          <div className="text-center py-20 text-muted-foreground">
            <Database className="w-10 h-10 mx-auto mb-3 opacity-40" />
            <p className="text-sm">No source tables for this project yet.</p>
            <p className="text-xs mt-1">Promote qualified files from the Data Profiling page.</p>
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border bg-muted/30">
                <th className="text-left px-4 py-2.5 font-medium text-muted-foreground">Table Name</th>
                <th className="text-left px-4 py-2.5 font-medium text-muted-foreground">Source File</th>
                <th className="text-right px-4 py-2.5 font-medium text-muted-foreground">Rows</th>
                <th className="text-right px-4 py-2.5 font-medium text-muted-foreground">Columns</th>
                <th className="text-left px-4 py-2.5 font-medium text-muted-foreground">Status</th>
                <th className="text-left px-4 py-2.5 font-medium text-muted-foreground">Created</th>
                <th className="text-right px-4 py-2.5 font-medium text-muted-foreground">Actions</th>
              </tr>
            </thead>
            <tbody>
              {tables.map(t => (
                <tr key={t.id} className="border-b border-border/50 hover:bg-muted/20 transition-colors">
                  <td className="px-4 py-3">
                    <span className="font-mono text-xs text-foreground">{t.table_name}</span>
                    {t.display_name && t.display_name !== t.table_name && (
                      <p className="text-[11px] text-muted-foreground">{t.display_name}</p>
                    )}
                  </td>
                  <td className="px-4 py-3 text-muted-foreground">{t.original_filename ?? '—'}</td>
                  <td className="px-4 py-3 text-right font-mono">{t.row_count?.toLocaleString() ?? '—'}</td>
                  <td className="px-4 py-3 text-right font-mono">{t.total_columns}</td>
                  <td className="px-4 py-3">
                    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium ${t.is_active ? 'bg-emerald-500/10 text-emerald-500' : 'bg-muted text-muted-foreground'}`}>
                      {t.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-muted-foreground text-xs">
                    {t.created_at ? new Date(t.created_at).toLocaleDateString() : '—'}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      onClick={() => openDataView(t.id)}
                      title="Open for Transformation"
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-primary text-primary-foreground hover:bg-primary/90 transition-colors"
                    >
                      <Pencil className="w-3 h-3" />
                      Transform
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

export default TransformationsPage;
