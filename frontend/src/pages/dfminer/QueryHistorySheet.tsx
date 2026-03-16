// ============================================================================
// DFMiner — Query History Sheet (right-side drawer)
// ============================================================================

import { useState } from 'react'
import {
  Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription,
} from '@/components/ui/sheet'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Clock, CheckCircle2, XCircle, Loader2, Search } from 'lucide-react'
import { useDFMinerHistory } from '@/hooks/useDFMiner'

interface QueryHistorySheetProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  connectionId?: string
  onSelect: (sql: string) => void
}

function formatTime(iso: string): string {
  const d = new Date(iso)
  const now = new Date()
  const diff = now.getTime() - d.getTime()
  const mins = Math.floor(diff / 60_000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins}m ago`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  if (days < 7) return `${days}d ago`
  return d.toLocaleDateString()
}

function truncateSql(sql: string, max = 120): string {
  const oneLine = sql.replace(/\s+/g, ' ').trim()
  return oneLine.length > max ? oneLine.slice(0, max) + '...' : oneLine
}

export default function QueryHistorySheet({
  open,
  onOpenChange,
  connectionId,
  onSelect,
}: QueryHistorySheetProps) {
  const [search, setSearch] = useState('')
  const debouncedSearch = search.length >= 2 ? search : undefined

  const { data, isLoading } = useDFMinerHistory({
    connection_id: connectionId || undefined,
    search: debouncedSearch,
    limit: 100,
  })

  const items = data?.items ?? []

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" className="w-[420px] sm:max-w-[420px] p-0">
        <SheetHeader className="px-4 pt-4 pb-3 border-b border-border space-y-2">
          <SheetTitle className="flex items-center gap-2 text-sm">
            <Clock className="w-4 h-4" />
            Query History
          </SheetTitle>
          <SheetDescription className="text-xs">
            {data ? `${data.total} queries` : 'Loading...'}
            {connectionId ? ' (filtered by connection)' : ''}
          </SheetDescription>
          <div className="relative">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
            <Input
              placeholder="Search SQL history..."
              value={search}
              onChange={e => setSearch(e.target.value)}
              className="h-8 pl-8 text-xs"
              aria-label="Search SQL history"
            />
          </div>
        </SheetHeader>

        <ScrollArea className="h-[calc(100vh-100px)]">
          {isLoading ? (
            <div className="flex items-center justify-center py-12 text-muted-foreground">
              <Loader2 className="w-5 h-5 animate-spin" />
            </div>
          ) : items.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-muted-foreground gap-2">
              <Clock className="w-8 h-8 opacity-30" />
              <p className="text-sm">No query history yet</p>
            </div>
          ) : (
            <div className="divide-y divide-border" role="list" aria-label="Query history">
              {items.map(item => (
                <button
                  key={item.id}
                  role="listitem"
                  className="w-full text-left px-4 py-3 hover:bg-muted/40 transition-colors"
                  onClick={() => onSelect(item.sql_text)}
                  aria-label={`${item.status} query: ${item.sql_text.slice(0, 60)}`}
                >
                  {/* Status + time */}
                  <div className="flex items-center justify-between mb-1.5">
                    <div className="flex items-center gap-1.5">
                      {item.status === 'completed' ? (
                        <CheckCircle2 className="w-3 h-3 text-emerald-500" />
                      ) : (
                        <XCircle className="w-3 h-3 text-destructive" />
                      )}
                      <span className="text-[10px] text-muted-foreground">{formatTime(item.created_at)}</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      {item.row_count != null && (
                        <Badge variant="outline" className="text-[9px] px-1 py-0">
                          {item.row_count.toLocaleString()} rows
                        </Badge>
                      )}
                      {item.duration_ms != null && (
                        <span className="text-[10px] text-muted-foreground tabular-nums">
                          {item.duration_ms.toLocaleString()}ms
                        </span>
                      )}
                    </div>
                  </div>

                  {/* SQL preview */}
                  <p className="text-xs font-mono text-foreground/80 leading-relaxed">
                    {truncateSql(item.sql_text)}
                  </p>

                  {/* Error message */}
                  {item.error_message && (
                    <p className="text-[10px] text-destructive mt-1 truncate">
                      {item.error_message}
                    </p>
                  )}
                </button>
              ))}
            </div>
          )}
        </ScrollArea>
      </SheetContent>
    </Sheet>
  )
}
