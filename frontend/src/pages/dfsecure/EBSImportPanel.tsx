/**
 * DFSecure — EBS Import Panel
 * EBS R12 responsibility-to-Fusion role mapping in Assignments tab.
 */
import { useState, useMemo } from 'react'
import { Database, Sprout, Brain, Loader2, Check, AlertTriangle } from 'lucide-react'
import { toast } from '@/hooks/use-toast'
import {
  useDFSecureEBSMappings,
  useDFSecureCreateEBSMapping,
  useDFSecureSeedEBSMappings,
  useDFSecureAISuggestEBSMapping,
} from '../../hooks/useDFSecure'
import OracleDataGrid from '../../components/OracleDataGrid'

function ConfidenceBadge({ value }: { value?: number | null }) {
  if (value == null) return <span className="text-xs text-muted-foreground">—</span>
  const pct = Math.round(value * 100)
  const color = pct >= 90 ? 'bg-emerald-500/15 text-emerald-600' : pct >= 75 ? 'bg-blue-500/15 text-blue-600' : pct >= 50 ? 'bg-amber-500/15 text-amber-600' : 'bg-red-500/15 text-red-500'
  return <span className={`px-1.5 py-0.5 text-[10px] font-bold rounded ${color}`}>{pct}%</span>
}

export default function EBSImportPanel() {
  const { data: mappings, isLoading } = useDFSecureEBSMappings()
  const seedMut = useDFSecureSeedEBSMappings()
  const createMut = useDFSecureCreateEBSMapping()
  const aiSuggestMut = useDFSecureAISuggestEBSMapping()

  const [showAdd, setShowAdd] = useState(false)
  const [ebsName, setEbsName] = useState('')
  const [ebsKey, setEbsKey] = useState('')
  const [fusionRole, setFusionRole] = useState('')
  const [aiResult, setAiResult] = useState<{ suggested_fusion_role_code?: string; confidence?: number; reasoning?: string } | null>(null)

  const rows = useMemo(() => {
    if (!mappings?.items) return []
    return mappings.items.map(m => ({
      id: m.id,
      ebs_responsibility_name: m.ebs_responsibility_name,
      ebs_responsibility_key: m.ebs_responsibility_key || '—',
      fusion_role_code: m.fusion_role_code || '(unmapped)',
      mapping_status: m.mapping_status,
      confidence: m.confidence != null ? `${Math.round(m.confidence * 100)}%` : '—',
      notes: m.notes || '—',
    }))
  }, [mappings])

  const stats = useMemo(() => {
    if (!mappings?.items) return { total: 0, confirmed: 0, unmapped: 0, aiSuggested: 0 }
    const items = mappings.items
    return {
      total: items.length,
      confirmed: items.filter(m => m.mapping_status === 'CONFIRMED').length,
      unmapped: items.filter(m => !m.fusion_role_code).length,
      aiSuggested: items.filter(m => m.mapping_status === 'AI_SUGGESTED').length,
    }
  }, [mappings])

  function handleCreate() {
    if (!ebsName) return
    createMut.mutate(
      { ebs_responsibility_name: ebsName, ebs_responsibility_key: ebsKey || undefined, fusion_role_code: fusionRole || undefined, mapping_status: fusionRole ? 'MANUAL' : 'UNMAPPED' },
      {
        onSuccess: () => {
          setShowAdd(false); setEbsName(''); setEbsKey(''); setFusionRole(''); setAiResult(null)
          toast({ title: 'Mapping created' })
        },
      },
    )
  }

  function handleAISuggest() {
    if (!ebsName) return
    setAiResult(null)
    aiSuggestMut.mutate(ebsName, {
      onSuccess: (result) => {
        setAiResult(result)
        if (result.suggested_fusion_role_code) {
          setFusionRole(result.suggested_fusion_role_code)
        }
      },
      onError: () => toast({ title: 'AI suggestion failed', variant: 'destructive' }),
    })
  }

  function handleSeed() {
    seedMut.mutate(undefined, {
      onSuccess: (r) => toast({ title: 'Seed complete', description: `${r.created} created, ${r.skipped} skipped` }),
      onError: () => toast({ title: 'Seed failed', variant: 'destructive' }),
    })
  }

  const toolbar = (
    <div className="flex items-center gap-2">
      <button
        onClick={() => setShowAdd(true)}
        className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg bg-primary text-primary-foreground hover:bg-primary/90"
      >
        <Database className="w-3.5 h-3.5" /> Add Mapping
      </button>
      <button
        onClick={handleSeed}
        disabled={seedMut.isPending}
        className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg border border-border hover:bg-muted/50 disabled:opacity-50"
      >
        <Sprout className="w-3.5 h-3.5" />
        {seedMut.isPending ? 'Seeding...' : 'Seed Defaults'}
      </button>
    </div>
  )

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <h3 className="text-sm font-semibold flex items-center gap-2">
          <Database className="w-4 h-4 text-primary" />
          EBS R12 → Fusion Role Mapping
        </h3>
        <span className="text-[10px] bg-muted px-1.5 py-0.5 rounded text-muted-foreground">
          {stats.total} total · {stats.confirmed} confirmed · {stats.unmapped} unmapped
        </span>
      </div>

      {/* Add Mapping Form */}
      {showAdd && (
        <div className="border border-border rounded-lg p-4 bg-card space-y-3">
          <div className="grid grid-cols-3 gap-3">
            <input
              value={ebsName}
              onChange={e => setEbsName(e.target.value)}
              placeholder="EBS Responsibility Name"
              className="px-3 py-1.5 text-sm border border-border rounded-lg bg-background"
            />
            <input
              value={ebsKey}
              onChange={e => setEbsKey(e.target.value)}
              placeholder="EBS Key (optional)"
              className="px-3 py-1.5 text-sm border border-border rounded-lg bg-background"
            />
            <input
              value={fusionRole}
              onChange={e => setFusionRole(e.target.value)}
              placeholder="Fusion Role Code"
              className="px-3 py-1.5 text-sm border border-border rounded-lg bg-background"
            />
          </div>

          {/* AI Suggest */}
          <div className="flex items-center gap-2">
            <button
              onClick={handleAISuggest}
              disabled={!ebsName || aiSuggestMut.isPending}
              className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg bg-violet-500/20 text-violet-400 hover:bg-violet-500/30 disabled:opacity-50"
            >
              {aiSuggestMut.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Brain className="w-3.5 h-3.5" />}
              AI Suggest Fusion Role
            </button>
            {aiResult && (
              <div className="flex items-center gap-2 text-xs">
                {aiResult.suggested_fusion_role_code ? (
                  <>
                    <Check className="w-3.5 h-3.5 text-emerald-500" />
                    <span className="font-mono text-foreground">{aiResult.suggested_fusion_role_code}</span>
                    {aiResult.confidence != null && <ConfidenceBadge value={aiResult.confidence} />}
                    {aiResult.reasoning && <span className="text-muted-foreground truncate max-w-[300px]">{aiResult.reasoning}</span>}
                  </>
                ) : (
                  <>
                    <AlertTriangle className="w-3.5 h-3.5 text-amber-500" />
                    <span className="text-muted-foreground">No match found</span>
                  </>
                )}
              </div>
            )}
          </div>

          <div className="flex gap-2">
            <button
              onClick={handleCreate}
              disabled={createMut.isPending || !ebsName}
              className="px-3 py-1.5 text-xs font-medium rounded-lg bg-primary text-primary-foreground disabled:opacity-50"
            >
              {createMut.isPending ? 'Creating...' : 'Create Mapping'}
            </button>
            <button
              onClick={() => { setShowAdd(false); setAiResult(null) }}
              className="px-3 py-1.5 text-xs rounded-lg border border-border hover:bg-muted"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Mappings Grid */}
      {isLoading ? (
        <div className="text-sm text-muted-foreground py-8 text-center">
          <Loader2 className="w-5 h-5 animate-spin inline mr-2" />Loading EBS mappings...
        </div>
      ) : !mappings?.items?.length ? (
        <div className="bg-card border border-border rounded-xl p-12 text-center text-muted-foreground">
          <Database className="w-10 h-10 mx-auto mb-2 opacity-30" />
          <p className="text-sm">No EBS role mappings yet</p>
          <p className="text-xs mt-1">Click "Seed Defaults" to load 30 common EBS R12 → Fusion mappings</p>
        </div>
      ) : (
        <OracleDataGrid
          rows={rows}
          columns={['ebs_responsibility_name', 'ebs_responsibility_key', 'fusion_role_code', 'mapping_status', 'confidence', 'notes']}
          totalRows={mappings.total}
          isLoading={isLoading}
          toolbarExtra={toolbar}
          defaultPageSize={50}
        />
      )}
    </div>
  )
}
