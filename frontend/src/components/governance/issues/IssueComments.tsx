import { useState } from 'react'
import { Send, ArrowRightLeft, UserCheck, Settings, Trash2 } from 'lucide-react'
import { useIssueComments, useIssueHistory, useAddComment, useDeleteComment } from '../../../hooks/useGovernance'
import type { CommentResponse, HistoryResponse } from '../../../lib/governance-types'
import MentionInput from '../shared/MentionInput'
import AssigneeAvatar from '../shared/AssigneeAvatar'

interface Props {
  issueId: string
  currentUser: string
}

type ActivityItem =
  | { kind: 'comment'; data: CommentResponse; time: number }
  | { kind: 'history'; data: HistoryResponse; time: number }

function timeAgo(dateStr: string): string {
  const d = new Date(dateStr)
  const now = new Date()
  const secs = Math.floor((now.getTime() - d.getTime()) / 1000)
  if (secs < 60) return 'just now'
  const mins = Math.floor(secs / 60)
  if (mins < 60) return `${mins}m ago`
  const hrs = Math.floor(mins / 60)
  if (hrs < 24) return `${hrs}h ago`
  const days = Math.floor(hrs / 24)
  if (days < 30) return `${days}d ago`
  return d.toLocaleDateString()
}

function renderMentions(text: string): React.ReactNode {
  const parts = text.split(/(@\w+)/g)
  return parts.map((part, i) =>
    part.startsWith('@') ? (
      <span key={i} className="text-primary font-medium">{part}</span>
    ) : (
      <span key={i}>{part}</span>
    )
  )
}

const HISTORY_ICONS: Record<string, typeof ArrowRightLeft> = {
  status_change: ArrowRightLeft,
  assignment: UserCheck,
  field_change: Settings,
}

export default function IssueComments({ issueId, currentUser }: Props) {
  const [commentText, setCommentText] = useState('')
  const { data: commentsData } = useIssueComments(issueId)
  const { data: historyData } = useIssueHistory(issueId)
  const addCommentMut = useAddComment()
  const deleteCommentMut = useDeleteComment()

  const comments = commentsData?.items ?? []
  const history = historyData?.items ?? []

  // Merge comments and history into a single timeline
  const timeline: ActivityItem[] = [
    ...comments.map(c => ({
      kind: 'comment' as const,
      data: c,
      time: new Date(c.created_at).getTime(),
    })),
    ...history.map(h => ({
      kind: 'history' as const,
      data: h,
      time: new Date(h.changed_at).getTime(),
    })),
  ].sort((a, b) => a.time - b.time)

  function handleSubmit() {
    if (!commentText.trim()) return
    const mentions = [...commentText.matchAll(/@(\w+)/g)].map(m => m[1])
    addCommentMut.mutate(
      {
        issueId,
        commentedBy: currentUser,
        data: {
          comment: commentText.trim(),
          comment_type: 'comment',
          mentions: mentions.length > 0 ? mentions : undefined,
        },
      },
      { onSuccess: () => setCommentText('') }
    )
  }

  return (
    <div className="space-y-4">
      {/* Comment Input */}
      <div className="space-y-2">
        <MentionInput
          value={commentText}
          onChange={setCommentText}
          placeholder="Add a comment... (use @ to mention)"
          rows={2}
        />
        <div className="flex justify-end">
          <button
            onClick={handleSubmit}
            disabled={!commentText.trim() || addCommentMut.isPending}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-md bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
          >
            <Send className="w-3 h-3" />
            {addCommentMut.isPending ? 'Sending...' : 'Comment'}
          </button>
        </div>
      </div>

      {/* Timeline */}
      <div className="space-y-3">
        {timeline.length === 0 && (
          <p className="text-sm text-muted-foreground italic py-4 text-center">No activity yet.</p>
        )}
        {timeline.map((item, _i) => {
          if (item.kind === 'comment') {
            const c = item.data
            const isSystem = c.comment_type === 'system' || c.comment_type === 'status_change' || c.comment_type === 'assignment'
            return (
              <div key={`c-${c.id}`} className={`flex gap-3 ${isSystem ? 'opacity-70' : ''}`}>
                <div className="flex-shrink-0 mt-0.5">
                  {isSystem ? (
                    <div className="w-6 h-6 rounded-full bg-muted/50 flex items-center justify-center">
                      <Settings className="w-3 h-3 text-muted-foreground" />
                    </div>
                  ) : (
                    <AssigneeAvatar name={c.commented_by} size="sm" />
                  )}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-medium text-foreground">{c.commented_by}</span>
                    <span className="text-[10px] text-muted-foreground">{timeAgo(c.created_at)}</span>
                    {c.comment_type !== 'comment' && (
                      <span className="text-[10px] px-1.5 py-0 rounded bg-muted/50 text-muted-foreground">{c.comment_type}</span>
                    )}
                    {c.commented_by === currentUser && !isSystem && (
                      <button
                        onClick={() => deleteCommentMut.mutate({ issueId, commentId: c.id })}
                        className="text-muted-foreground hover:text-red-400 transition-colors ml-auto"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    )}
                  </div>
                  <div className="text-sm text-foreground/80 mt-0.5 whitespace-pre-wrap">
                    {renderMentions(c.comment)}
                  </div>
                </div>
              </div>
            )
          } else {
            const h = item.data
            const Icon = HISTORY_ICONS[h.change_type] ?? Settings
            return (
              <div key={`h-${h.id}`} className="flex gap-3 opacity-60">
                <div className="flex-shrink-0 mt-0.5">
                  <div className="w-6 h-6 rounded-full bg-muted/30 flex items-center justify-center">
                    <Icon className="w-3 h-3 text-muted-foreground" />
                  </div>
                </div>
                <div className="flex-1 text-xs text-muted-foreground py-1">
                  <span className="font-medium text-foreground/70">{h.changed_by}</span>
                  {' '}
                  {h.change_description || `changed ${h.field_name}: ${h.old_value ?? '(none)'} → ${h.new_value ?? '(none)'}`}
                  <span className="ml-2 text-[10px]">{timeAgo(h.changed_at)}</span>
                </div>
              </div>
            )
          }
        })}
      </div>
    </div>
  )
}
