// ============================================================================
// DataForge AI — Unified AI Dashboard API
// Week 23: Combined DFMiner + DASM AI analytics endpoints.
// ============================================================================

import { apiFetch } from './api'

// ─── Types ───────────────────────────────────────────────

export interface DFMinerAIMetrics {
  total_queries: number
  successful: number
  failed: number
  avg_confidence: number
  avg_execution_time_ms: number
  total_feedback: number
  positive_feedback: number
  negative_feedback: number
  correction_rate: number
  unique_users: number
  queries_by_day: { date: string; count: number }[]
}

export interface DASMAIMappingMetrics {
  total_suggestions: number
  accepted: number
  rejected: number
  modified: number
  pending: number
  avg_confidence: number
  thesaurus_count: number
  ai_count: number
  acceptance_rate: number
  unique_mappings: number
  suggestions_by_day: { date: string; count: number }[]
}

export interface UnifiedAIDashboardResponse {
  period_days: number
  dfminer: DFMinerAIMetrics
  dasm_mapping: DASMAIMappingMetrics
  combined_ai_requests: number
  combined_accuracy: number
  cross_system_ref_tables: number
  generated_at: string
}

// ─── API Functions ───────────────────────────────────────

export function getUnifiedDashboard(days = 30): Promise<UnifiedAIDashboardResponse> {
  return apiFetch(`/ai-dashboard/unified`, { params: { days } })
}

export function getDFMinerMetrics(days = 30): Promise<DFMinerAIMetrics> {
  return apiFetch(`/ai-dashboard/dfminer-metrics`, { params: { days } })
}

export function getDASMMappingMetrics(days = 30): Promise<DASMAIMappingMetrics> {
  return apiFetch(`/ai-dashboard/dasm-mapping-metrics`, { params: { days } })
}
