import { useMemo } from 'react'
import { DragDropContext, type DropResult } from '@hello-pangea/dnd'
import type { IssueResponse, IssueStatus } from '../../../lib/governance-types'
import KanbanColumn from '../board/KanbanColumn'

const BOARD_STATUSES: IssueStatus[] = [
  'open', 'in_progress', 'pending_review', 'resolved', 'closed', 'deferred',
]

interface Props {
  issues: IssueResponse[]
  onStatusChange: (issueId: string, newStatus: IssueStatus) => void
  onCardClick: (issue: IssueResponse) => void
}

export default function IssueBoardView({ issues, onStatusChange, onCardClick }: Props) {
  // Group issues by status
  const columns = useMemo(() => {
    const map: Record<string, IssueResponse[]> = {}
    for (const s of BOARD_STATUSES) map[s] = []
    for (const issue of issues) {
      const key = BOARD_STATUSES.includes(issue.status) ? issue.status : 'open'
      map[key].push(issue)
    }
    return map
  }, [issues])

  function handleDragEnd(result: DropResult) {
    const { draggableId, destination } = result
    if (!destination) return
    const newStatus = destination.droppableId as IssueStatus
    const issue = issues.find(i => i.id === draggableId)
    if (!issue || issue.status === newStatus) return
    onStatusChange(draggableId, newStatus)
  }

  return (
    <DragDropContext onDragEnd={handleDragEnd}>
      <div className="flex gap-3 overflow-x-auto pb-4" style={{ minHeight: 400 }}>
        {BOARD_STATUSES.map(status => (
          <KanbanColumn
            key={status}
            status={status}
            issues={columns[status] ?? []}
            onCardClick={onCardClick}
          />
        ))}
      </div>
    </DragDropContext>
  )
}
