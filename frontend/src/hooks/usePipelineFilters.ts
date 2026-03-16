import { usePipelineOptional } from '../contexts/PipelineContext'

/**
 * Returns entity/module/ERP filter params from pipeline context.
 * Returns empty object when outside PipelineProvider or when no entity is selected.
 * Use this in pages that can be embedded inside the Data Pipeline.
 */
export function usePipelineFilters() {
  const ctx = usePipelineOptional()

  if (!ctx) return { projectId: null, waveId: null, entityTypeId: null, erpModuleId: null, erpSystemId: null, isInPipeline: false }

  return {
    projectId: ctx.projectId,
    waveId: ctx.waveId,
    entityTypeId: ctx.entityTypeId,
    erpModuleId: ctx.erpModuleId,
    erpSystemId: ctx.erpSystemId,
    isInPipeline: true,
  }
}
