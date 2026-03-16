// ============================================================================
// DataForge AI — Unified AI Dashboard React Query Hooks
// Week 23: Hooks for combined DFMiner + DASM AI analytics.
// ============================================================================

import { useQuery } from '@tanstack/react-query'
import {
  getUnifiedDashboard,
  getDFMinerMetrics,
  getDASMMappingMetrics,
} from '../lib/unified-dashboard-api'

export const dashboardKeys = {
  unified: (days: number) => ['ai-dashboard', 'unified', days] as const,
  dfminer: (days: number) => ['ai-dashboard', 'dfminer-metrics', days] as const,
  dasm: (days: number) => ['ai-dashboard', 'dasm-mapping-metrics', days] as const,
}

export function useUnifiedDashboard(days = 30) {
  return useQuery({
    queryKey: dashboardKeys.unified(days),
    queryFn: () => getUnifiedDashboard(days),
    staleTime: 60_000,
  })
}

export function useDFMinerMetrics(days = 30) {
  return useQuery({
    queryKey: dashboardKeys.dfminer(days),
    queryFn: () => getDFMinerMetrics(days),
    staleTime: 60_000,
  })
}

export function useDASMMappingMetrics(days = 30) {
  return useQuery({
    queryKey: dashboardKeys.dasm(days),
    queryFn: () => getDASMMappingMetrics(days),
    staleTime: 60_000,
  })
}
