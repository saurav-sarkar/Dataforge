import { useEffect } from 'react'
import { useApp } from '../App'
import { usePipeline } from '../contexts/PipelineContext'

/**
 * Convenience hook that syncs PipelineContext.projectId with AppContext.selectedProjectId
 * bidirectionally. Use this inside DataPipelinePage to keep both in sync.
 */
export function usePipelineContext() {
  const pipeline = usePipeline()
  const { selectedProjectId, setSelectedProjectId } = useApp()

  // Sync: AppContext → Pipeline (on mount or when header selector changes)
  useEffect(() => {
    if (selectedProjectId && selectedProjectId !== pipeline.projectId) {
      pipeline.setProjectId(selectedProjectId)
    }
    // Only run when AppContext's project changes externally
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedProjectId])

  // Sync: Pipeline → AppContext (when pipeline selector changes)
  useEffect(() => {
    if (pipeline.projectId && pipeline.projectId !== selectedProjectId) {
      setSelectedProjectId(pipeline.projectId)
    }
    // Only run when Pipeline's project changes
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pipeline.projectId])

  return pipeline
}
