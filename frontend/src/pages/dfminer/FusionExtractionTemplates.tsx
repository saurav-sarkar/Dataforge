// ============================================================================
// DFMiner — Fusion Extraction Templates
// API-fetched Oracle Fusion extraction templates with per-template test capability
// ============================================================================

import { useState, useMemo, useCallback, useRef } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Tooltip, TooltipContent, TooltipProvider, TooltipTrigger,
} from '@/components/ui/tooltip'
import {
  ChevronRight, ChevronDown, Play, CheckCircle2, XCircle,
  Loader2, FlaskConical, Database,
} from 'lucide-react'
import { useExtractionTemplates } from '@/hooks/useExtractionTemplates'
import { dfminerQueriesApi } from '@/lib/dfminer-api'
import type { FusionExtractionTemplateListItem } from '@/lib/extraction-templates-api'

type TestStatus = 'idle' | 'running' | 'pass' | 'fail'

interface FusionExtractionTemplatesProps {
  onSelect: (sql: string) => void
  connectionId?: string
}

/** Replace {snapshot_date} placeholder with SYSDATE for testing */
function prepareSqlForTest(sql: string): string {
  return sql.replace(/\{snapshot_date\}/gi, 'SYSDATE')
}

/** Group templates by object_category, preserving display_order */
function groupByCategory(items: FusionExtractionTemplateListItem[]) {
  const map = new Map<string, FusionExtractionTemplateListItem[]>()
  for (const t of items) {
    const key = t.object_category
    if (!map.has(key)) map.set(key, [])
    map.get(key)!.push(t)
  }
  // Sort templates within each category by display_order
  for (const [, templates] of map) {
    templates.sort((a, b) => a.display_order - b.display_order)
  }
  return map
}

export default function FusionExtractionTemplates({ onSelect, connectionId }: FusionExtractionTemplatesProps) {
  const { data, isLoading } = useExtractionTemplates({ active_only: true, include_sql: true })
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})
  const [statuses, setStatuses] = useState<Record<string, TestStatus>>({})
  const [testingAll, setTestingAll] = useState(false)
  const cancelRef = useRef(false)

  const templates = data?.items ?? []
  const grouped = useMemo(() => groupByCategory(templates), [templates])

  const toggle = (cat: string) => {
    setExpanded(prev => ({ ...prev, [cat]: !prev[cat] }))
  }

  const setStatus = useCallback((id: string, s: TestStatus) => {
    setStatuses(prev => ({ ...prev, [id]: s }))
  }, [])

  const testOne = useCallback(async (template: FusionExtractionTemplateListItem) => {
    if (!connectionId || !template.bip_sql_template) return
    setStatus(template.id, 'running')
    try {
      const sql = prepareSqlForTest(template.bip_sql_template)
      const res = await dfminerQueriesApi.execute({
        connection_id: connectionId,
        sql,
        max_rows: 1,
        background: false,
      })
      setStatus(template.id, res.status === 'completed' ? 'pass' : 'fail')
    } catch {
      setStatus(template.id, 'fail')
    }
  }, [connectionId, setStatus])

  const testAll = useCallback(async () => {
    if (!connectionId) return
    cancelRef.current = false
    setTestingAll(true)
    // Reset all to idle first
    setStatuses({})

    for (const t of templates) {
      if (cancelRef.current) break
      if (!t.bip_sql_template) {
        setStatus(t.id, 'fail')
        continue
      }
      await testOne(t)
    }
    setTestingAll(false)
  }, [connectionId, templates, testOne, setStatus])

  const stopTestAll = useCallback(() => {
    cancelRef.current = true
  }, [])

  // Summary counts
  const passCount = Object.values(statuses).filter(s => s === 'pass').length
  const failCount = Object.values(statuses).filter(s => s === 'fail').length
  const testedCount = passCount + failCount

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-6 text-muted-foreground">
        <Loader2 className="w-4 h-4 animate-spin mr-2" />
        <span className="text-xs">Loading templates...</span>
      </div>
    )
  }

  if (templates.length === 0) return null

  return (
    <div>
      {/* Section header */}
      <div className="flex items-center justify-between px-2 py-2">
        <div className="flex items-center gap-1.5">
          <FlaskConical className="w-3.5 h-3.5 text-violet-400" />
          <span className="text-xs font-semibold text-foreground">Fusion Extraction Templates</span>
          <Badge variant="secondary" className="text-[9px] px-1 py-0 h-4">
            {templates.length}
          </Badge>
        </div>
        <div className="flex items-center gap-1.5">
          {testedCount > 0 && (
            <Badge
              variant={failCount === 0 ? 'default' : 'destructive'}
              className="text-[9px] px-1.5 py-0 h-4"
            >
              {passCount}/{testedCount} passed
            </Badge>
          )}
          <TooltipProvider delayDuration={200}>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-6 px-2 text-[10px]"
                  disabled={!connectionId || testingAll}
                  onClick={testingAll ? stopTestAll : testAll}
                >
                  {testingAll ? (
                    <>
                      <Loader2 className="w-3 h-3 mr-1 animate-spin" />
                      Stop
                    </>
                  ) : (
                    <>
                      <Play className="w-3 h-3 mr-1" />
                      Test All
                    </>
                  )}
                </Button>
              </TooltipTrigger>
              <TooltipContent side="left" className="text-[10px]">
                {connectionId
                  ? 'Execute each template with max_rows=1 to verify connectivity'
                  : 'Select a connection first'}
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        </div>
      </div>

      {/* Category tree */}
      <div className="px-1">
        {Array.from(grouped.entries()).map(([category, items]) => {
          const isOpen = expanded[category] ?? false
          const catPassCount = items.filter(t => statuses[t.id] === 'pass').length
          const catFailCount = items.filter(t => statuses[t.id] === 'fail').length
          const catTested = catPassCount + catFailCount

          return (
            <div key={category} className="mb-0.5">
              {/* Category header */}
              <button
                className="w-full flex items-center gap-1.5 px-2 py-1.5 text-xs font-medium rounded hover:bg-muted/50 transition-colors"
                onClick={() => toggle(category)}
              >
                {isOpen ? (
                  <ChevronDown className="w-3 h-3 text-muted-foreground" />
                ) : (
                  <ChevronRight className="w-3 h-3 text-muted-foreground" />
                )}
                <Database className="w-3.5 h-3.5 text-violet-400" />
                <span className="flex-1 text-left">{category}</span>
                {catTested > 0 && (
                  <Badge
                    variant={catFailCount === 0 ? 'outline' : 'destructive'}
                    className="text-[9px] px-1 py-0 h-4"
                  >
                    {catPassCount}/{catTested}
                  </Badge>
                )}
                <Badge variant="secondary" className="text-[9px] px-1 py-0 h-4">
                  {items.length}
                </Badge>
              </button>

              {/* Templates in category */}
              {isOpen && (
                <div className="ml-3 border-l border-border/50 pl-2">
                  {items.map(t => {
                    const status = statuses[t.id] || 'idle'
                    return (
                      <div
                        key={t.id}
                        className="flex items-center gap-1 group"
                      >
                        <button
                          className="flex-1 text-left px-2 py-1.5 rounded text-xs hover:bg-muted/50 transition-colors min-w-0"
                          onClick={() => t.bip_sql_template && onSelect(t.bip_sql_template)}
                          title={t.bip_sql_template || t.display_name}
                        >
                          <div className="flex items-center gap-1.5">
                            <span className="font-medium truncate flex-1">{t.display_name}</span>
                            <Badge variant="outline" className="text-[8px] px-1 py-0 h-3.5 flex-shrink-0">
                              {t.bip_service}
                            </Badge>
                            {/* Status dot */}
                            {status === 'pass' && <CheckCircle2 className="w-3 h-3 text-emerald-500 flex-shrink-0" />}
                            {status === 'fail' && <XCircle className="w-3 h-3 text-red-500 flex-shrink-0" />}
                            {status === 'running' && <Loader2 className="w-3 h-3 text-blue-400 animate-spin flex-shrink-0" />}
                          </div>
                          <p className="text-[10px] text-muted-foreground mt-0.5 truncate">
                            {t.target_table}
                          </p>
                        </button>

                        {/* Per-template play button */}
                        <TooltipProvider delayDuration={200}>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button
                                variant="ghost"
                                size="icon"
                                className="h-6 w-6 flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity"
                                disabled={!connectionId || status === 'running'}
                                onClick={(e) => {
                                  e.stopPropagation()
                                  testOne(t)
                                }}
                              >
                                <Play className="w-3 h-3" />
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent side="right" className="text-[10px]">
                              {connectionId ? 'Test this template' : 'Select a connection'}
                            </TooltipContent>
                          </Tooltip>
                        </TooltipProvider>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
