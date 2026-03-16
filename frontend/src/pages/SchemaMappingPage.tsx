// ═══════════════════════════════════════════════════════════
// SchemaMappingPage — Top-level page for Schema Mapping
// Integrates with PipelineContext (no separate project selector)
// Replaces old MappingPage.tsx for the pipeline 'schema-mappings' sub-activity
// ═══════════════════════════════════════════════════════════

import { usePipeline } from '@/contexts/PipelineContext'
import { useGlobalProject } from '@/hooks/useGlobalProject'
import SchemaMappingCanvas from '@/components/schema-mapping/SchemaMappingCanvas'

export default function SchemaMappingPage() {
  const { projectId: pipelineProjectId, entityTypeId } = usePipeline()
  const { projectId: globalProjectId } = useGlobalProject()

  const projectId = pipelineProjectId ?? globalProjectId

  if (!projectId) {
    return (
      <div className="flex items-center justify-center h-full min-h-[300px]">
        <div className="text-center text-muted-foreground">
          <p className="text-sm font-medium">No project selected</p>
          <p className="text-xs mt-1">Select a project from the pipeline context bar above</p>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full">
      <SchemaMappingCanvas
        projectId={projectId}
        entityTypeId={entityTypeId}
      />
    </div>
  )
}
