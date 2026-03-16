import {
  FileInput, Sparkles, ArrowRightLeft, Gem, Copy,
  GitBranch, Upload, Scale, Shield, CheckSquare, Rocket,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

// ─── Stage & Sub-Activity Definitions ────────────────────────

export type PipelineStageId =
  | 'acquire' | 'cleanse' | 'transform' | 'enrich' | 'dedupe'
  | 'map' | 'load' | 'recon' | 'govern' | 'signoff' | 'cutover'

export type SubActivityId =
  | 'file-management' | 'source-tables' | 'data-profiling'
  | 'cleansing-rules'
  | 'transformations'
  | 'enrichment'
  | 'deduplication'
  | 'schema-mappings' | 'crosswalk-mappings'
  | 'load-orchestration'
  | 'reconciliation'
  | 'audit-trail'
  | 'sign-offs'
  | 'reports' | 'quality-scores' | 'documentation'

export interface SubActivity {
  id: SubActivityId
  label: string
  isPlaceholder: boolean
}

export interface PipelineStage {
  id: PipelineStageId
  label: string
  icon: LucideIcon
  subActivities: SubActivity[]
}

// ─── Pipeline Stages Constant ────────────────────────────────

export const PIPELINE_STAGES: PipelineStage[] = [
  {
    id: 'acquire',
    label: 'Acquire',
    icon: FileInput,
    subActivities: [
      { id: 'file-management', label: 'File Management', isPlaceholder: false },
      { id: 'data-profiling', label: 'Data Profiling', isPlaceholder: false },
      { id: 'source-tables', label: 'Source Tables', isPlaceholder: false },
    ],
  },
  {
    id: 'cleanse',
    label: 'Cleanse',
    icon: Sparkles,
    subActivities: [
      { id: 'cleansing-rules', label: 'Cleansing & Rules', isPlaceholder: false },
    ],
  },
  {
    id: 'transform',
    label: 'Transform',
    icon: ArrowRightLeft,
    subActivities: [
      { id: 'transformations', label: 'Transformations', isPlaceholder: false },
    ],
  },
  {
    id: 'enrich',
    label: 'Enrich',
    icon: Gem,
    subActivities: [
      { id: 'enrichment', label: 'Enrichment', isPlaceholder: true },
    ],
  },
  {
    id: 'dedupe',
    label: 'DeDupe',
    icon: Copy,
    subActivities: [
      { id: 'deduplication', label: 'Deduplication', isPlaceholder: true },
    ],
  },
  {
    id: 'map',
    label: 'Map',
    icon: GitBranch,
    subActivities: [
      { id: 'schema-mappings', label: 'Schema Mappings', isPlaceholder: false },
      { id: 'crosswalk-mappings', label: 'Crosswalk Mappings', isPlaceholder: false },
    ],
  },
  {
    id: 'load',
    label: 'Load',
    icon: Upload,
    subActivities: [
      { id: 'load-orchestration', label: 'Load Orchestration', isPlaceholder: false },
    ],
  },
  {
    id: 'recon',
    label: 'Recon',
    icon: Scale,
    subActivities: [
      { id: 'reconciliation', label: 'Reconciliation', isPlaceholder: true },
    ],
  },
  {
    id: 'govern',
    label: 'Govern',
    icon: Shield,
    subActivities: [
      { id: 'audit-trail', label: 'Audit Trail', isPlaceholder: true },
    ],
  },
  {
    id: 'signoff',
    label: 'Sign-Off',
    icon: CheckSquare,
    subActivities: [
      { id: 'sign-offs', label: 'Sign-offs', isPlaceholder: true },
    ],
  },
  {
    id: 'cutover',
    label: 'Cut Over',
    icon: Rocket,
    subActivities: [
      { id: 'reports', label: 'Reports', isPlaceholder: false },
      { id: 'quality-scores', label: 'Quality Scores', isPlaceholder: true },
      { id: 'documentation', label: 'Documentation', isPlaceholder: true },
    ],
  },
]

// ─── Helpers ──────────────────────────────────────────────────

export function getStage(id: PipelineStageId): PipelineStage {
  return PIPELINE_STAGES.find((s) => s.id === id)!
}

export function getDefaultSubActivity(stageId: PipelineStageId): SubActivityId {
  return getStage(stageId).subActivities[0].id
}
