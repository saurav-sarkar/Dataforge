import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Plus, RefreshCw, Minus, AlertTriangle, FileText
} from 'lucide-react'
import type { DiffReport } from '../../lib/oracle-discovery-api'

interface Props {
  report: DiffReport | undefined
  isLoading: boolean
}

export default function DiscoveryDiffViewer({ report, isLoading }: Props) {
  if (isLoading) {
    return (
      <div className="space-y-3">
        {[1, 2, 3].map(i => (
          <Card key={i} className="bg-card border-border">
            <CardContent className="p-4"><Skeleton className="h-12 w-full" /></CardContent>
          </Card>
        ))}
      </div>
    )
  }

  if (!report) {
    return (
      <Card className="bg-card border-border">
        <CardContent className="p-8 text-center">
          <FileText className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">No diff report available.</p>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-4">
      {/* Summary */}
      <div className="flex items-center gap-3">
        <Badge variant="outline" className="text-[11px]">
          {report.total_diffs} total changes
        </Badge>
        {report.breaking_changes.length > 0 && (
          <Badge variant="outline" className="text-[11px] text-red-400 border-red-500/20 gap-1">
            <AlertTriangle className="w-3 h-3" /> {report.breaking_changes.length} breaking
          </Badge>
        )}
      </div>

      {/* New resources */}
      {report.new_resources.length > 0 && (
        <DiffSection
          title="New Resources"
          icon={Plus}
          iconColor="text-emerald-400"
          bgColor="bg-emerald-500/10"
          items={report.new_resources}
        />
      )}

      {/* Updated resources */}
      {report.updated_resources.length > 0 && (
        <DiffSection
          title="Updated Resources"
          icon={RefreshCw}
          iconColor="text-blue-400"
          bgColor="bg-blue-500/10"
          items={report.updated_resources}
        />
      )}

      {/* Deprecated resources */}
      {report.deprecated_resources.length > 0 && (
        <DiffSection
          title="Deprecated Resources"
          icon={Minus}
          iconColor="text-amber-400"
          bgColor="bg-amber-500/10"
          items={report.deprecated_resources}
        />
      )}

      {/* Breaking changes */}
      {report.breaking_changes.length > 0 && (
        <DiffSection
          title="Breaking Changes"
          icon={AlertTriangle}
          iconColor="text-red-400"
          bgColor="bg-red-500/10"
          items={report.breaking_changes}
        />
      )}

      {report.total_diffs === 0 && (
        <Card className="bg-card border-border">
          <CardContent className="p-6 text-center text-sm text-muted-foreground">
            No differences found — all resources match the existing repository.
          </CardContent>
        </Card>
      )}
    </div>
  )
}

function DiffSection({
  title, icon: Icon, iconColor, bgColor, items,
}: {
  title: string
  icon: React.ElementType
  iconColor: string
  bgColor: string
  items: Record<string, unknown>[]
}) {
  return (
    <Card className="bg-card border-border">
      <CardContent className="p-4 space-y-3">
        <div className="flex items-center gap-2">
          <div className={`w-6 h-6 rounded flex items-center justify-center ${bgColor}`}>
            <Icon className={`w-3.5 h-3.5 ${iconColor}`} />
          </div>
          <h4 className="text-xs font-semibold text-foreground">{title}</h4>
          <Badge variant="outline" className="text-[10px]">{items.length}</Badge>
        </div>
        <div className="space-y-1">
          {items.map((item, i) => (
            <div key={i} className="flex items-center gap-3 py-1.5 px-2 rounded hover:bg-muted/20 text-xs">
              <span className="font-mono font-medium text-foreground">
                {(item.resource_name as string) || (item.name as string) || `Item ${i + 1}`}
              </span>
              {item.action != null ? (
                <Badge variant="outline" className="text-[10px]">{String(item.action)}</Badge>
              ) : null}
              {item.diff_summary != null ? (
                <span className="text-muted-foreground truncate">{String(item.diff_summary)}</span>
              ) : null}
              {!!item.is_breaking_change && (
                <AlertTriangle className="w-3 h-3 text-red-400 flex-shrink-0" />
              )}
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
