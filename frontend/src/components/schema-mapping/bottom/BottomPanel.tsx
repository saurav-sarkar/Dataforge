// ═══════════════════════════════════════════════════════════
// BottomPanel — 6-tab panel at the bottom of the canvas
// Transform Config | Data Preview | Validation | AI | Versions | Approval
// ═══════════════════════════════════════════════════════════

import { lazy, Suspense } from 'react'
import {
  Pencil, Eye, CheckCircle, Sparkles, GitBranch, ShieldCheck,
  ChevronDown, ChevronUp,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import type { BottomTabId, FieldMappingBulkItem, ColumnDef } from '@/lib/schema-mapping-types'
import { Button } from '@/components/ui/button'

// Lazy load tab content
const TransformConfigTab = lazy(() => import('./TransformConfigTab'))
const DataPreviewTab = lazy(() => import('./DataPreviewTab'))
const ValidationResultsTab = lazy(() => import('./ValidationResultsTab'))
const AISuggestionsTab = lazy(() => import('./AISuggestionsTab'))
const VersionHistoryTab = lazy(() => import('./VersionHistoryTab'))
const ApprovalStatusTab = lazy(() => import('./ApprovalStatusTab'))

interface BottomPanelProps {
  activeTab: BottomTabId
  collapsed: boolean
  mappingId: string | null
  latestVersionId: string | null
  selectedFieldId: string | null
  localFields: FieldMappingBulkItem[] | null
  sourceColumns: ColumnDef[]
  onTabChange: (tab: BottomTabId) => void
  onToggleCollapse: () => void
  onUpdateField: (index: number, changes: Partial<FieldMappingBulkItem>) => void
  onOpenDialog: (type: 'concatenate' | 'lookup' | 'replace', fieldIndex: number) => void
}

const TABS: { id: BottomTabId; label: string; icon: React.ElementType }[] = [
  { id: 'transform', label: 'Transform Config', icon: Pencil },
  { id: 'preview', label: 'Data Preview', icon: Eye },
  { id: 'validation', label: 'Validation', icon: CheckCircle },
  { id: 'ai', label: 'AI Suggestions', icon: Sparkles },
  { id: 'versions', label: 'Version History', icon: GitBranch },
  { id: 'approval', label: 'Approval Status', icon: ShieldCheck },
]

function TabSpinner() {
  return (
    <div className="flex items-center justify-center h-20">
      <div className="w-5 h-5 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
    </div>
  )
}

export default function BottomPanel({
  activeTab, collapsed, mappingId, latestVersionId,
  selectedFieldId, localFields, sourceColumns,
  onTabChange, onToggleCollapse, onUpdateField, onOpenDialog,
}: BottomPanelProps) {
  return (
    <div className="flex flex-col h-full border-t bg-card">
      {/* Tab bar */}
      <div className="flex items-center border-b bg-muted/30 shrink-0">
        <div className="flex items-center gap-0.5 px-1 overflow-x-auto">
          {TABS.map((tab) => {
            const Icon = tab.icon
            return (
              <button
                key={tab.id}
                onClick={() => onTabChange(tab.id)}
                className={cn(
                  'flex items-center gap-1.5 px-3 py-2 text-xs font-medium whitespace-nowrap',
                  'border-b-2 transition-colors',
                  activeTab === tab.id
                    ? 'border-primary text-primary'
                    : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border',
                )}
              >
                <Icon className="h-3.5 w-3.5" />
                {tab.label}
              </button>
            )
          })}
        </div>

        <Button
          variant="ghost"
          size="icon"
          className="h-7 w-7 ml-auto mr-1"
          onClick={onToggleCollapse}
        >
          {collapsed ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </Button>
      </div>

      {/* Tab content */}
      {!collapsed && (
        <div className="flex-1 overflow-auto p-3">
          <Suspense fallback={<TabSpinner />}>
            {activeTab === 'transform' && (
              <TransformConfigTab
                selectedFieldId={selectedFieldId}
                localFields={localFields}
                sourceColumns={sourceColumns}
                onUpdateField={onUpdateField}
                onOpenDialog={onOpenDialog}
              />
            )}
            {activeTab === 'preview' && (
              <DataPreviewTab mappingId={mappingId} />
            )}
            {activeTab === 'validation' && (
              <ValidationResultsTab mappingId={mappingId} />
            )}
            {activeTab === 'ai' && (
              <AISuggestionsTab mappingId={mappingId} />
            )}
            {activeTab === 'versions' && (
              <VersionHistoryTab mappingId={mappingId} />
            )}
            {activeTab === 'approval' && (
              <ApprovalStatusTab mappingId={mappingId} latestVersionId={latestVersionId} />
            )}
          </Suspense>
        </div>
      )}
    </div>
  )
}
