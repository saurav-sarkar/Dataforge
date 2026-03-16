import { useApp } from '../App'
import { PipelineProvider } from '../contexts/PipelineContext'
import PipelineContextBar from '../components/pipeline/PipelineContextBar'
import PipelineStageRail from '../components/pipeline/PipelineStageRail'
import PipelineSubActivityTabs from '../components/pipeline/PipelineSubActivityTabs'
import PipelineContent from '../components/pipeline/PipelineContent'

function PipelinePageInner() {
  return (
    <div className="flex flex-col h-[calc(100vh-theme(spacing.14))] -m-5">
      <PipelineContextBar />
      <PipelineStageRail />
      <PipelineSubActivityTabs />
      <div className="flex-1 min-h-0 overflow-auto p-4">
        <PipelineContent />
      </div>
    </div>
  )
}

export default function DataPipelinePage() {
  const { selectedProjectId } = useApp()

  return (
    <PipelineProvider initialProjectId={selectedProjectId}>
      <PipelinePageInner />
    </PipelineProvider>
  )
}
