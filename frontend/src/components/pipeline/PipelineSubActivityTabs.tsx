import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { usePipeline } from '../../contexts/PipelineContext'
import { getStage, type SubActivityId } from '../../lib/pipeline-types'

export default function PipelineSubActivityTabs() {
  const { activeStage, activeSubActivity, setActiveSubActivity } = usePipeline()
  const stage = getStage(activeStage)

  // Don't show tabs for single-activity stages
  if (stage.subActivities.length <= 1) return null

  return (
    <div className="border-b border-border px-4 py-2 bg-card/50 flex-shrink-0">
      <Tabs
        value={activeSubActivity}
        onValueChange={(v) => setActiveSubActivity(v as SubActivityId)}
      >
        <TabsList className="h-8">
          {stage.subActivities.map((sub) => (
            <TabsTrigger key={sub.id} value={sub.id} className="text-xs px-3 py-1">
              {sub.label}
            </TabsTrigger>
          ))}
        </TabsList>
      </Tabs>
    </div>
  )
}
