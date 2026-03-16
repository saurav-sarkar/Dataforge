// ═══════════════════════════════════════════════════════════
// Mapping Constants — shared between MappingPage + AI Mapping components
// ═══════════════════════════════════════════════════════════

export const MAPPING_TYPES = [
  { value: 'direct', label: 'Direct' },
  { value: 'constant', label: 'Constant' },
  { value: 'lookup', label: 'Lookup' },
  { value: 'transform', label: 'Transform' },
  { value: 'concatenate', label: 'Concatenate' },
  { value: 'conditional', label: 'Conditional' },
  { value: 'expression', label: 'Expression' },
  { value: 'unmapped', label: 'Unmapped' },
] as const

export const STATUS_COLORS: Record<string, string> = {
  draft: 'bg-slate-500/15 text-slate-400 border-slate-500/20',
  review: 'bg-amber-500/15 text-amber-400 border-amber-500/20',
  approved: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/20',
  active: 'bg-blue-500/15 text-blue-400 border-blue-500/20',
  rejected: 'bg-red-500/15 text-red-400 border-red-500/20',
  locked: 'bg-violet-500/15 text-violet-400 border-violet-500/20',
  deprecated: 'bg-zinc-500/15 text-zinc-400 border-zinc-500/20',
}

export const CONFIDENCE_COLORS = {
  high: 'text-emerald-400',   // >= 90
  medium: 'text-amber-400',   // >= 70
  low: 'text-orange-400',     // >= 40
  veryLow: 'text-muted-foreground', // < 40
} as const

export function getConfidenceColor(confidence: number): string {
  if (confidence >= 0.9) return CONFIDENCE_COLORS.high
  if (confidence >= 0.7) return CONFIDENCE_COLORS.medium
  if (confidence >= 0.4) return CONFIDENCE_COLORS.low
  return CONFIDENCE_COLORS.veryLow
}

export const SUGGESTION_SOURCE_COLORS: Record<string, string> = {
  thesaurus: 'bg-blue-500/15 text-blue-400 border-blue-500/20',
  ai: 'bg-purple-500/15 text-purple-400 border-purple-500/20',
}
