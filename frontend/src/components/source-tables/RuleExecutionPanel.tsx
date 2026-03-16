// ============================================================================
// DataForge AI — Rule Execution Panel (Per-Rule + Bulk)
//
// Shows applicable rules grouped by category. Per-rule flow:
//   Preview → View Changes (sheet with before/after) → Apply Changes
//
// Preview = QUALIFICATION mode (read-only, detects issues)
// Apply   = TRANSFORMATION mode (writes fixes to trn_* table)
// ============================================================================

import { useState, useEffect, useMemo, useCallback, useRef } from 'react'
import {
  Clock, CheckCircle2, XCircle, Loader2, ShieldCheck,
  ChevronDown, ChevronUp, RotateCcw, PlayCircle, Eye, Pencil, Database,
  Square, CheckSquare, MinusSquare, Settings2,
} from 'lucide-react'
import {
  useApplicableRules,
  useExecuteRules,
  useRuleExecutionStatus,
  useRuleExecutionRuns,
  useRuleRunDetail,
} from '../../hooks/useSourceTableRules'
import { useFieldSelections } from '../../hooks/useRuleFieldSelections'
import RulePreviewSheet from './RulePreviewSheet'
import RuleFieldMappingDialog from './RuleFieldMappingDialog'
import type { RuleResponse } from '../../lib/rules-types'
import type { RuleExecutionStatus, RuleExecutionRequest } from '../../lib/source-table-rules-api'
import type { RuleFieldSelection } from '../../lib/rule-field-selection-api'

interface RuleExecutionPanelProps {
  sourceTableId: string
  projectId: string
  entityType: string
  /** Physical trn_* table name for TRANSFORMATION mode */
  targetTableName?: string | null
  /** Pipeline stage filter: CLEANSING (default) or TRANSFORMATION */
  pipelineStage?: 'CLEANSING' | 'TRANSFORMATION'
  onExecutionComplete: (runId: string) => void
  onShowHistory: () => void
}

interface RuleResult {
  passed: number
  failed: number
  modified: number
  processed: number
  status: string
  executionId: string | null
}

type ExecMode = 'QUALIFICATION' | 'TRANSFORMATION'

export default function RuleExecutionPanel({
  sourceTableId,
  projectId,
  entityType,
  targetTableName,
  pipelineStage,
  onExecutionComplete,
  onShowHistory,
}: RuleExecutionPanelProps) {
  const [expanded, setExpanded] = useState(true)
  // '__all__' = bulk, specific rule_code = single, null = idle
  const [executingCode, setExecutingCode] = useState<string | null>(null)
  const [executionMode, setExecutionMode] = useState<ExecMode>('QUALIFICATION')
  const [taskId, setTaskId] = useState<string | null>(null)
  const [detailRunId, setDetailRunId] = useState<string | null>(null)
  const [ruleResults, setRuleResults] = useState<Map<string, RuleResult>>(new Map())
  // Rules awaiting result fetch (prevents flicker between "Running..." and results)
  const [awaitingResults, setAwaitingResults] = useState<Set<string>>(new Set())

  // Preview sheet state
  const [previewSheetOpen, setPreviewSheetOpen] = useState(false)
  const [previewExecutionId, setPreviewExecutionId] = useState<string | null>(null)
  const [previewRuleCode, setPreviewRuleCode] = useState<string | null>(null)
  const [previewRuleName, setPreviewRuleName] = useState<string | null>(null)
  const [isApplyingFromSheet, setIsApplyingFromSheet] = useState(false)

  // "Test Apply" auto-open: after QUALIFICATION finishes, auto-open preview sheet
  const [autoOpenPreviewFor, setAutoOpenPreviewFor] = useState<string | null>(null)

  // ─── Field Mapping Dialog ──────────────────────────────────────────────────
  const [fieldMappingOpen, setFieldMappingOpen] = useState(false)
  const [fieldMappingRuleId, setFieldMappingRuleId] = useState<string | null>(null)
  const [fieldMappingRuleCode, setFieldMappingRuleCode] = useState<string | null>(null)
  const [fieldMappingRuleName, setFieldMappingRuleName] = useState<string | null>(null)

  // ─── Rule Selection (checkboxes) ─────────────────────────────────────────
  const [selectedRuleCodes, setSelectedRuleCodes] = useState<Set<string>>(new Set())

  // ─── Data Queries ──────────────────────────────────────────────────────────

  const { data: rulesData, isLoading: loadingRules } = useApplicableRules(entityType, pipelineStage, projectId)
  const rules = rulesData?.items ?? []

  // Auto-select all rules when they load
  useEffect(() => {
    if (rules.length > 0 && selectedRuleCodes.size === 0) {
      setSelectedRuleCodes(new Set(rules.map(r => r.rule_code)))
    }
  }, [rules]) // eslint-disable-line react-hooks/exhaustive-deps

  const executeMut = useExecuteRules()

  const { data: statusData } = useRuleExecutionStatus(
    executingCode ? taskId : null,
  )
  const { data: runsData } = useRuleExecutionRuns(sourceTableId)

  // Field selections: user-configured field mappings per rule
  const { data: fieldSelectionsData } = useFieldSelections(projectId, sourceTableId)
  const fieldSelectionsMap = useMemo(() => {
    const map = new Map<string, RuleFieldSelection>()
    for (const sel of fieldSelectionsData ?? []) {
      map.set(sel.rule_id, sel)
    }
    return map
  }, [fieldSelectionsData])

  // Fetch run detail to populate per-rule results
  const { data: runDetailData } = useRuleRunDetail(detailRunId)

  // ─── Grouped Rules ─────────────────────────────────────────────────────────

  const groupedRules = useMemo(() => {
    const groups = new Map<string, { categoryName: string; rules: RuleResponse[] }>()
    for (const rule of rules) {
      const catName = rule.category?.category_name ?? 'Uncategorized'
      const catCode = rule.category?.category_code ?? '_uncategorized'
      if (!groups.has(catCode)) {
        groups.set(catCode, { categoryName: catName, rules: [] })
      }
      groups.get(catCode)!.rules.push(rule)
    }
    return groups
  }, [rules])

  // ─── Refs to break useEffect dependency cycles ───────────────────────────
  // Keep callback in ref so the terminal-state effect never re-fires due to
  // parent re-renders changing the callback identity.
  const onCompleteRef = useRef(onExecutionComplete)
  onCompleteRef.current = onExecutionComplete

  // Track task IDs we've already handled (SUCCESS/FAILURE) so that a stale
  // RUNNING row in refetched runsData can't re-trigger the auto-detect effect.
  const processedTasksRef = useRef(new Set<string>())

  // ─── Auto-detect running task on mount ─────────────────────────────────────

  useEffect(() => {
    if (runsData?.runs && !executingCode) {
      const running = runsData.runs.find(
        r => r.status === 'RUNNING'
          && r.celery_task_id
          && !processedTasksRef.current.has(r.celery_task_id),
      )
      if (running?.celery_task_id) {
        setTaskId(running.celery_task_id)
        if (running.rule_codes && running.rule_codes.length === 1) {
          setExecutingCode(running.rule_codes[0])
        } else {
          setExecutingCode('__all__')
        }
      }
    }
  }, [runsData, executingCode])

  // ─── Populate results from run detail ──────────────────────────────────────

  useEffect(() => {
    if (!runDetailData?.executions || !detailRunId) return
    const isBulk = runDetailData.executions.length > 1
    setRuleResults(prev => {
      const next = isBulk ? new Map<string, RuleResult>() : new Map(prev)
      for (const exec of runDetailData.executions) {
        if (exec.rule_code) {
          next.set(exec.rule_code, {
            passed: exec.records_passed,
            failed: exec.records_failed,
            modified: exec.records_modified,
            processed: exec.records_processed,
            status: exec.execution_status ?? 'COMPLETED',
            executionId: exec.id,
          })
        }
      }
      return next
    })
    // Clear "awaiting results" flags — results are now loaded
    setAwaitingResults(prev => {
      if (prev.size === 0) return prev
      const next = new Set(prev)
      for (const exec of runDetailData.executions) {
        if (exec.rule_code) next.delete(exec.rule_code)
      }
      return next
    })

    // Auto-open preview sheet for "Test Apply" flow
    if (autoOpenPreviewFor) {
      const matchExec = runDetailData.executions.find(e => e.rule_code === autoOpenPreviewFor)
      if (matchExec) {
        const matchRule = rules.find(r => r.rule_code === autoOpenPreviewFor)
        setPreviewRuleCode(autoOpenPreviewFor)
        setPreviewRuleName(matchRule?.rule_name ?? autoOpenPreviewFor)
        setPreviewExecutionId(matchExec.id)
        setPreviewSheetOpen(true)
        setAutoOpenPreviewFor(null)
      }
    }

    setDetailRunId(null)
  }, [runDetailData, detailRunId, autoOpenPreviewFor, rules])

  // ─── Watch for terminal states ─────────────────────────────────────────────

  useEffect(() => {
    if (!statusData || !executingCode || !taskId) return
    // Prevent processing the same task twice (breaks the re-render loop)
    if (processedTasksRef.current.has(taskId)) return

    if (statusData.state === 'SUCCESS') {
      processedTasksRef.current.add(taskId)
      const runId = (statusData.result as Record<string, string> | undefined)?.run_id
      const wasApplyFromSheet = isApplyingFromSheet
      const wasTransformation = executionMode === 'TRANSFORMATION'

      // Mark rules as "awaiting results" to prevent UI flicker
      // (shows spinner instead of plain buttons until results load)
      if (executingCode && executingCode !== '__all__') {
        setAwaitingResults(prev => new Set(prev).add(executingCode))
      }

      // Close sheet + reset execution state first
      if (wasApplyFromSheet) {
        setIsApplyingFromSheet(false)
        setPreviewSheetOpen(false)
      }
      setExecutingCode(null)
      setTaskId(null)

      if (runId) {
        setDetailRunId(runId)
        // Only trigger parent grid refetch for TRANSFORMATION mode
        // (QUALIFICATION is read-only — no data changed, no grid refresh needed)
        if (wasTransformation) {
          if (wasApplyFromSheet) {
            setTimeout(() => onCompleteRef.current(runId), 350)
          } else {
            onCompleteRef.current(runId)
          }
        }
      }
    } else if (statusData.state === 'FAILURE') {
      processedTasksRef.current.add(taskId)
      setIsApplyingFromSheet(false)
      setExecutingCode(null)
      setTaskId(null)
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusData, executingCode, taskId])

  // ─── Handlers ──────────────────────────────────────────────────────────────

  const executeRule = useCallback((ruleCodes: string[] | undefined, mode: ExecMode) => {
    const req: RuleExecutionRequest = {
      source_table_id: sourceTableId,
      project_id: projectId,
      entity_type: entityType,
      rule_codes: ruleCodes,
      executed_by: 'admin',
      execution_mode: mode,
      pipeline_stage: pipelineStage ?? null,
    }
    if (mode === 'TRANSFORMATION' && targetTableName) {
      req.target_table_name = targetTableName
    }
    const code = ruleCodes?.length === 1 ? ruleCodes[0] : '__all__'
    setExecutionMode(mode)
    executeMut.mutate(req, {
      onSuccess: (data) => {
        setTaskId(data.task_id)
        setExecutingCode(code)
      },
    })
  }, [executeMut, sourceTableId, projectId, entityType, targetTableName, pipelineStage])

  const handlePreviewSingle = useCallback((ruleCode: string) => {
    executeRule([ruleCode], 'QUALIFICATION')
  }, [executeRule])

  const handleTestApply = useCallback((ruleCode: string) => {
    setAutoOpenPreviewFor(ruleCode)
    executeRule([ruleCode], 'QUALIFICATION')
  }, [executeRule])

  const handleViewChanges = useCallback((ruleCode: string, ruleName: string, executionId: string) => {
    setPreviewRuleCode(ruleCode)
    setPreviewRuleName(ruleName)
    setPreviewExecutionId(executionId)
    setPreviewSheetOpen(true)
  }, [])

  const handleApplyFromSheet = useCallback(() => {
    if (!previewRuleCode) return
    setIsApplyingFromSheet(true)
    executeRule([previewRuleCode], 'TRANSFORMATION')
  }, [executeRule, previewRuleCode])

  const handleApplySingle = useCallback((ruleCode: string) => {
    executeRule([ruleCode], 'TRANSFORMATION')
  }, [executeRule])

  const handleConfigureFields = useCallback((rule: RuleResponse) => {
    setFieldMappingRuleId(rule.id)
    setFieldMappingRuleCode(rule.rule_code)
    setFieldMappingRuleName(rule.rule_name)
    setFieldMappingOpen(true)
  }, [])

  const handlePreviewSelected = useCallback(() => {
    const codes = [...selectedRuleCodes]
    executeRule(codes.length > 0 ? codes : undefined, 'QUALIFICATION')
  }, [executeRule, selectedRuleCodes])

  const handleApplySelected = useCallback(() => {
    const codes = [...selectedRuleCodes]
    executeRule(codes.length > 0 ? codes : undefined, 'TRANSFORMATION')
  }, [executeRule, selectedRuleCodes])

  // ─── Selection Helpers ──────────────────────────────────────────────────────

  const toggleRule = useCallback((ruleCode: string) => {
    setSelectedRuleCodes(prev => {
      const next = new Set(prev)
      if (next.has(ruleCode)) next.delete(ruleCode)
      else next.add(ruleCode)
      return next
    })
  }, [])

  const toggleAll = useCallback(() => {
    if (selectedRuleCodes.size === rules.length) {
      setSelectedRuleCodes(new Set())
    } else {
      setSelectedRuleCodes(new Set(rules.map(r => r.rule_code)))
    }
  }, [rules, selectedRuleCodes.size])

  // ─── Derived State ─────────────────────────────────────────────────────────

  const isExecuting = !!executingCode
  const hasRuns = (runsData?.total ?? 0) > 0
  const latestCompleted = runsData?.runs?.find(r => r.status === 'COMPLETED')
  const totalResults = ruleResults.size
  const totalPassed = [...ruleResults.values()].reduce((s, r) => s + r.passed, 0)
  const totalFailed = [...ruleResults.values()].reduce((s, r) => s + r.failed, 0)
  const canApply = !!targetTableName
  const selectedCount = selectedRuleCodes.size
  const allSelected = selectedCount === rules.length && rules.length > 0
  const someSelected = selectedCount > 0 && selectedCount < rules.length

  // ─── Render ────────────────────────────────────────────────────────────────

  return (
    <>
      <div className="rounded-lg border border-border bg-card/50 overflow-hidden">
        {/* Header Bar */}
        <div className="flex items-center gap-2 px-4 py-2">
          <ShieldCheck className="w-4 h-4 text-primary shrink-0" />
          <span className="text-sm font-medium text-foreground">
            {pipelineStage === 'TRANSFORMATION' ? 'Data Transformation Rules' : 'Data Quality Rules'}
          </span>
          <span className="text-[11px] px-2 py-0.5 rounded-full bg-primary/10 text-primary font-medium">
            {entityType}
          </span>
          {loadingRules ? (
            <Loader2 className="w-3 h-3 animate-spin text-muted-foreground" />
          ) : (
            <span className="text-xs text-muted-foreground">
              {selectedCount}/{rules.length} selected
            </span>
          )}

          {totalResults > 0 && (
            <span className="text-xs text-muted-foreground ml-1">
              &middot; <span className="text-emerald-500">{totalPassed.toLocaleString()} passed</span>
              {totalFailed > 0 && (
                <>, <span className="text-red-500">{totalFailed.toLocaleString()} failed</span></>
              )}
            </span>
          )}

          <div className="ml-auto flex items-center gap-2">
            {latestCompleted && !isExecuting && (
              <span className="text-[11px] text-muted-foreground hidden lg:inline">
                Last: {latestCompleted.completed_at
                  ? new Date(latestCompleted.completed_at).toLocaleString()
                  : '—'}
              </span>
            )}
            {hasRuns && (
              <button
                onClick={onShowHistory}
                className="flex items-center gap-1 px-2 py-1.5 rounded-md text-xs font-medium text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
              >
                <Clock className="w-3 h-3" /> History
              </button>
            )}
            <button
              onClick={handlePreviewSelected}
              disabled={isExecuting || executeMut.isPending || selectedCount === 0}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium bg-blue-500/10 text-blue-600 hover:bg-blue-500/20 disabled:opacity-50 transition-colors"
              title={`Preview ${selectedCount} selected rules (read-only analysis)`}
            >
              {executingCode === '__all__' ? (
                <Loader2 className="w-3 h-3 animate-spin" />
              ) : (
                <Eye className="w-3 h-3" />
              )}
              Preview{selectedCount < rules.length ? ` (${selectedCount})` : ' All'}
            </button>
            {canApply && (
              <button
                onClick={handleApplySelected}
                disabled={isExecuting || executeMut.isPending || selectedCount === 0}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
                title={`Apply ${selectedCount} selected rules to transformation table`}
              >
                {executingCode === '__all__' ? (
                  <Loader2 className="w-3 h-3 animate-spin" />
                ) : (
                  <PlayCircle className="w-3 h-3" />
                )}
                Apply{selectedCount < rules.length ? ` (${selectedCount})` : ' All'}
              </button>
            )}
            <button
              onClick={() => setExpanded(!expanded)}
              className="p-1.5 rounded-md text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
              title={expanded ? 'Collapse rule list' : 'Expand rule list'}
            >
              {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>

        {/* Bulk Execution Progress Bar */}
        {executingCode === '__all__' && statusData && (
          <BulkProgressBar statusData={statusData} />
        )}

        {/* Rules List (collapsible) */}
        {expanded && (
          <div className="border-t border-border max-h-[360px] overflow-y-auto">
            {loadingRules ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
              </div>
            ) : rules.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground text-sm">
                No active rules found for <strong>{entityType}</strong> entity type.
                <br />
                <span className="text-xs">Assign rules to this project under Projects &amp; Waves → Rules tab.</span>
              </div>
            ) : (
              <>
                {/* Select All header */}
                <div className="px-4 py-1.5 bg-muted/20 border-b border-border/50 flex items-center gap-2">
                  <button
                    onClick={toggleAll}
                    className="text-muted-foreground hover:text-foreground transition-colors shrink-0"
                    title={allSelected ? 'Deselect all' : 'Select all'}
                  >
                    {allSelected ? (
                      <CheckSquare className="w-3.5 h-3.5 text-primary" />
                    ) : someSelected ? (
                      <MinusSquare className="w-3.5 h-3.5 text-primary" />
                    ) : (
                      <Square className="w-3.5 h-3.5" />
                    )}
                  </button>
                  <span className="text-[11px] font-medium text-muted-foreground">
                    {allSelected ? 'Deselect All' : 'Select All'}
                  </span>
                </div>
                {[...groupedRules.entries()].map(([catCode, group]) => (
                  <div key={catCode}>
                    <div className="px-4 py-1.5 bg-muted/30 border-b border-border/50 flex items-center gap-2">
                      <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider">
                        {group.categoryName}
                      </span>
                      <span className="text-[10px] text-muted-foreground">({group.rules.length})</span>
                    </div>
                    {group.rules.map(rule => (
                      <RuleRow
                        key={rule.id}
                        rule={rule}
                        checked={selectedRuleCodes.has(rule.rule_code)}
                        onToggle={() => toggleRule(rule.rule_code)}
                        result={ruleResults.get(rule.rule_code)}
                        isExecuting={executingCode === rule.rule_code}
                        isLoadingResults={awaitingResults.has(rule.rule_code)}
                        isAnyExecuting={isExecuting}
                        statusData={executingCode === rule.rule_code ? statusData ?? null : null}
                        onPreview={() => handlePreviewSingle(rule.rule_code)}
                        onTestApply={() => handleTestApply(rule.rule_code)}
                        onApply={() => handleApplySingle(rule.rule_code)}
                        onViewChanges={(executionId) => handleViewChanges(rule.rule_code, rule.rule_name, executionId)}
                        onConfigureFields={() => handleConfigureFields(rule)}
                        fieldSelection={fieldSelectionsMap.get(rule.id)}
                        canApply={canApply}
                        isPending={executeMut.isPending}
                      />
                    ))}
                  </div>
                ))}
              </>
            )}
          </div>
        )}
      </div>

      {/* Preview Sheet */}
      <RulePreviewSheet
        open={previewSheetOpen}
        onOpenChange={setPreviewSheetOpen}
        executionId={previewExecutionId}
        ruleCode={previewRuleCode}
        ruleName={previewRuleName}
        canApply={canApply}
        isApplying={isApplyingFromSheet && isExecuting}
        onApply={handleApplyFromSheet}
      />

      {/* Field Mapping Dialog */}
      {fieldMappingRuleId && (
        <RuleFieldMappingDialog
          open={fieldMappingOpen}
          onOpenChange={setFieldMappingOpen}
          ruleId={fieldMappingRuleId}
          ruleCode={fieldMappingRuleCode ?? ''}
          ruleName={fieldMappingRuleName ?? ''}
          projectId={projectId}
          sourceTableId={sourceTableId}
          existingSelection={fieldSelectionsMap.get(fieldMappingRuleId)}
        />
      )}
    </>
  )
}

// ─── Bulk Progress Bar ───────────────────────────────────────────────────────

function BulkProgressBar({ statusData }: { statusData: RuleExecutionStatus }) {
  const pct = statusData.progress ?? 0
  const step = statusData.step ?? 'Executing...'
  const groupInfo = statusData.total_groups > 0
    ? `Group ${statusData.groups_completed + 1}/${statusData.total_groups}`
    : ''
  const rowsInfo = statusData.total_rows > 0
    ? `${statusData.records_processed.toLocaleString()} / ${statusData.total_rows.toLocaleString()} rows`
    : ''
  const rps = statusData.rows_per_sec > 0
    ? `${statusData.rows_per_sec.toFixed(0)} rows/sec`
    : ''

  return (
    <div className="px-4 py-2 border-t border-blue-500/20 bg-blue-500/5">
      <div className="flex items-center gap-2 text-xs mb-1">
        <Loader2 className="w-3 h-3 animate-spin text-blue-500 shrink-0" />
        <span className="text-foreground font-medium">{step}</span>
        {groupInfo && <span className="text-muted-foreground">{groupInfo}</span>}
        <div className="ml-auto flex items-center gap-3 text-muted-foreground">
          {rowsInfo && <span>{rowsInfo}</span>}
          {rps && <span>{rps}</span>}
          <span className="text-blue-500 font-medium">{pct}%</span>
        </div>
      </div>
      <div className="w-full h-1.5 rounded-full bg-muted overflow-hidden">
        <div
          className="h-full rounded-full bg-blue-500 transition-all duration-500 ease-out"
          style={{ width: `${Math.min(pct, 100)}%` }}
        />
      </div>
    </div>
  )
}

// ─── Rule Row ────────────────────────────────────────────────────────────────

const RULE_TYPE_COLORS: Record<string, string> = {
  REGEX: 'bg-pink-500/10 text-pink-500',
  FUNCTION: 'bg-purple-500/10 text-purple-500',
  VALIDATION: 'bg-blue-500/10 text-blue-500',
  TRANSFORMATION: 'bg-amber-500/10 text-amber-500',
  LOOKUP: 'bg-cyan-500/10 text-cyan-500',
  API: 'bg-emerald-500/10 text-emerald-500',
  SQL: 'bg-stone-500/10 text-stone-500',
  PYTHON: 'bg-indigo-500/10 text-indigo-500',
  COMPOSITE: 'bg-slate-500/10 text-slate-500',
  ENRICHMENT: 'bg-teal-500/10 text-teal-500',
}

function RuleRow({
  rule,
  checked,
  onToggle,
  result,
  isExecuting,
  isLoadingResults,
  isAnyExecuting,
  statusData,
  onPreview,
  onTestApply,
  onApply,
  onViewChanges,
  onConfigureFields,
  fieldSelection,
  canApply,
  isPending,
}: {
  rule: RuleResponse
  checked: boolean
  onToggle: () => void
  result?: RuleResult
  isExecuting: boolean
  isLoadingResults: boolean
  isAnyExecuting: boolean
  statusData: RuleExecutionStatus | null
  onPreview: () => void
  onTestApply: () => void
  onApply: () => void
  onViewChanges: (executionId: string) => void
  onConfigureFields: () => void
  fieldSelection?: RuleFieldSelection | null
  canApply: boolean
  isPending: boolean
}) {
  const typeColor = RULE_TYPE_COLORS[rule.rule_type] ?? 'bg-muted text-muted-foreground'
  const hasResult = !!result
  const hasFailed = hasResult && result.failed > 0
  const allPassed = hasResult && result.failed === 0
  const fieldsConfirmed = fieldSelection?.is_confirmed === true
  const hasFieldSelection = !!fieldSelection

  return (
    <div className={`flex items-center gap-3 px-4 py-2 border-b border-border/30 transition-colors ${
      isExecuting ? 'bg-blue-500/5' : 'hover:bg-muted/10'
    }`}>
      {/* Checkbox */}
      <button onClick={onToggle} className="shrink-0 text-muted-foreground hover:text-foreground transition-colors">
        {checked ? (
          <CheckSquare className="w-3.5 h-3.5 text-primary" />
        ) : (
          <Square className="w-3.5 h-3.5" />
        )}
      </button>

      {/* Status dot */}
      <div className={`w-2 h-2 rounded-full shrink-0 ${
        isExecuting || isLoadingResults ? 'bg-blue-500 animate-pulse'
          : allPassed ? 'bg-emerald-500'
          : hasFailed ? 'bg-red-500'
          : 'bg-muted-foreground/30'
      }`} />

      {/* Rule info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="font-mono text-[11px] text-primary font-medium shrink-0">
            {rule.rule_code}
          </span>
          <span className="text-xs text-foreground truncate">{rule.rule_name}</span>
          <span className={`inline-flex px-1.5 py-0.5 rounded text-[10px] font-medium shrink-0 ${typeColor}`}>
            {rule.rule_type}
          </span>
          {/* Reference table badge for lookup rules */}
          {(() => {
            const config = (rule.rule_definition as Record<string, unknown>)?.config as Record<string, unknown> | undefined
            const refTable = config?.reference_table_name as string | undefined
            const returnCol = config?.return_column as string | undefined
            if (refTable) {
              return (
                <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium bg-cyan-500/10 text-cyan-500 shrink-0">
                  <Database className="w-2.5 h-2.5" />
                  {refTable}{returnCol ? `.${returnCol}` : ''}
                </span>
              )
            }
            return null
          })()}
        </div>

        {/* Inline progress for single-rule execution */}
        {isExecuting && statusData && (
          <div className="flex items-center gap-2 mt-1">
            <div className="flex-1 h-1 rounded-full bg-muted overflow-hidden">
              <div
                className="h-full rounded-full bg-blue-500 transition-all duration-500"
                style={{ width: `${Math.min(statusData.progress ?? 0, 100)}%` }}
              />
            </div>
            <span className="text-[10px] text-blue-500 font-medium shrink-0">
              {statusData.progress ?? 0}%
            </span>
          </div>
        )}
      </div>

      {/* Per-rule results + View Changes link */}
      {hasResult && !isExecuting && !isLoadingResults && (
        <div className="flex items-center gap-2 text-[11px] shrink-0">
          <span className="flex items-center gap-0.5 text-emerald-500">
            <CheckCircle2 className="w-3 h-3" />
            {result.passed.toLocaleString()}
          </span>
          {result.failed > 0 && (
            <span className="flex items-center gap-0.5 text-red-500">
              <XCircle className="w-3 h-3" />
              {result.failed.toLocaleString()}
            </span>
          )}
          {result.modified > 0 && (
            <span className="text-blue-500">{result.modified} mod</span>
          )}
          {/* View Changes button — appears when there are failures or modifications */}
          {(result.failed > 0 || result.modified > 0) && result.executionId && (
            <button
              onClick={() => onViewChanges(result.executionId!)}
              className="ml-1 px-1.5 py-0.5 rounded text-[10px] font-medium text-blue-600 bg-blue-500/10 hover:bg-blue-500/20 transition-colors"
            >
              View
            </button>
          )}
        </div>
      )}

      {/* Configure Fields + Preview + Apply buttons */}
      <div className="flex items-center gap-1 shrink-0">
        {/* Field config status indicator */}
        {!isExecuting && !isLoadingResults && (
          <button
            onClick={onConfigureFields}
            disabled={isAnyExecuting}
            title={fieldsConfirmed ? 'Fields configured — click to edit' : hasFieldSelection ? 'Fields set but not confirmed' : 'Configure field mappings'}
            className={`flex items-center gap-1 px-1.5 py-1 rounded-md text-[11px] font-medium transition-colors ${
              isAnyExecuting
                ? 'text-muted-foreground/30 cursor-not-allowed'
                : fieldsConfirmed
                  ? 'text-emerald-500 hover:bg-emerald-500/10'
                  : hasFieldSelection
                    ? 'text-amber-500 hover:bg-amber-500/10'
                    : 'text-muted-foreground hover:text-foreground hover:bg-muted/50'
            }`}
          >
            <Settings2 className="w-3 h-3" />
          </button>
        )}

        {isExecuting || isLoadingResults ? (
          <span className="flex items-center gap-1 px-2 py-1 text-[11px] text-blue-500">
            <Loader2 className="w-3 h-3 animate-spin" />
            {isLoadingResults ? 'Loading...' : 'Running...'}
          </span>
        ) : (
          <>
            <button
              onClick={onPreview}
              disabled={isAnyExecuting || isPending}
              title="Preview — run in read-only mode (detects issues)"
              className={`flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-medium transition-colors ${
                isAnyExecuting || isPending
                  ? 'text-muted-foreground/30 cursor-not-allowed'
                  : hasResult
                    ? 'text-muted-foreground hover:text-foreground hover:bg-muted/50'
                    : 'text-blue-600 hover:bg-blue-500/10'
              }`}
            >
              {hasResult ? <RotateCcw className="w-3 h-3" /> : <Eye className="w-3 h-3" />}
              Preview
            </button>
            <button
              onClick={onTestApply}
              disabled={isAnyExecuting || isPending}
              title="Test Apply — run in test mode and show before/after preview"
              className={`flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-medium transition-colors ${
                isAnyExecuting || isPending
                  ? 'text-muted-foreground/30 cursor-not-allowed'
                  : 'text-amber-600 hover:bg-amber-500/10'
              }`}
            >
              <PlayCircle className="w-3 h-3" />
              Test Apply
            </button>
            {canApply && (
              <button
                onClick={onApply}
                disabled={isAnyExecuting || isPending}
                title={fieldsConfirmed ? 'Apply — run and commit fixes to transformation table' : 'Configure & confirm fields before applying'}
                className={`flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-medium transition-colors ${
                  isAnyExecuting || isPending
                    ? 'text-muted-foreground/30 cursor-not-allowed'
                    : 'text-primary hover:bg-primary/10'
                }`}
              >
                <Pencil className="w-3 h-3" />
                Apply
              </button>
            )}
          </>
        )}
      </div>
    </div>
  )
}
