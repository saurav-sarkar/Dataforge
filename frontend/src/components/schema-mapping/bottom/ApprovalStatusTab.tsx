// ApprovalStatusTab — Approval workflow with visual step indicator
import { useState } from 'react'
import {
  useApprovalStatus, useInitiateApproval, useApproveStep, useRejectStep,
  useMappingVersions,
} from '@/hooks/useMappingGovernance'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { ScrollArea } from '@/components/ui/scroll-area'
import { ShieldCheck, Check, X, Loader2, Play, Clock, AlertCircle } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { ApprovalStepInfo } from '@/lib/schema-mapping-types'

interface ApprovalStatusTabProps {
  mappingId: string | null
  latestVersionId: string | null
}

const OVERALL_STATUS_CONFIG: Record<string, { label: string; icon: React.ElementType; className: string }> = {
  not_started:  { label: 'Not Started',  icon: Clock,       className: 'text-muted-foreground' },
  in_progress:  { label: 'In Progress',  icon: Loader2,     className: 'text-amber-600' },
  approved:     { label: 'Approved',      icon: ShieldCheck, className: 'text-green-600' },
  rejected:     { label: 'Rejected',      icon: AlertCircle, className: 'text-red-600' },
}

const STEP_ICON_STYLES = {
  approved: { outer: 'bg-green-100 dark:bg-green-900', icon: Check, iconClass: 'text-green-600 dark:text-green-400' },
  rejected: { outer: 'bg-red-100 dark:bg-red-900', icon: X, iconClass: 'text-red-600 dark:text-red-400' },
} as const

function StepIcon({ status }: { status: ApprovalStepInfo['approval_status'] }) {
  const cfg = STEP_ICON_STYLES[status as keyof typeof STEP_ICON_STYLES]
  if (cfg) {
    const Icon = cfg.icon
    return (
      <div className={cn('h-8 w-8 rounded-full flex items-center justify-center shrink-0', cfg.outer)}>
        <Icon className={cn('h-4 w-4', cfg.iconClass)} />
      </div>
    )
  }
  return (
    <div className="h-8 w-8 rounded-full border-2 border-muted-foreground/40 flex items-center justify-center shrink-0">
      <div className="h-2.5 w-2.5 rounded-full bg-muted-foreground/40" />
    </div>
  )
}

function stepConnectorColor(status: ApprovalStepInfo['approval_status']): string {
  if (status === 'approved') return 'bg-green-400'
  if (status === 'rejected') return 'bg-red-400'
  return 'bg-border'
}

function formatApprovalType(type: string): string {
  return type
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase())
}

export default function ApprovalStatusTab({ mappingId, latestVersionId }: ApprovalStatusTabProps) {
  const [rejectReason, setRejectReason] = useState('')
  const [notes, setNotes] = useState('')
  const [expandedStepId, setExpandedStepId] = useState<string | null>(null)

  // Queries
  const { data: approval, isLoading } = useApprovalStatus(latestVersionId)
  const { data: versions } = useMappingVersions(mappingId)

  // Mutations
  const initiateMut = useInitiateApproval(mappingId ?? '')
  const approveMut = useApproveStep(mappingId ?? '')
  const rejectMut = useRejectStep(mappingId ?? '')

  if (!mappingId) {
    return (
      <div className="flex flex-col items-center justify-center h-32 text-muted-foreground text-sm">
        <ShieldCheck className="h-8 w-8 mb-2 opacity-40" />
        Select a mapping to view approval status
      </div>
    )
  }

  if (!latestVersionId) {
    return (
      <div className="flex flex-col items-center justify-center h-32 text-muted-foreground text-sm">
        <Clock className="h-8 w-8 mb-2 opacity-40" />
        No versions found. Create a version first to initiate approvals.
      </div>
    )
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-8">
        <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
      </div>
    )
  }

  const latestVersion = versions?.find((v) => v.id === latestVersionId)
  const overallStatus = approval?.overall_status ?? 'not_started'
  const statusConfig = OVERALL_STATUS_CONFIG[overallStatus] ?? OVERALL_STATUS_CONFIG.not_started
  const StatusIcon = statusConfig.icon
  const steps = approval?.steps ?? []
  const canInitiate = approval?.can_initiate ?? (steps.length === 0)

  return (
    <div className="flex flex-col gap-4 h-full">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <StatusIcon className={cn('h-5 w-5', statusConfig.className, overallStatus === 'in_progress' && 'animate-spin')} />
          <div>
            <div className="flex items-center gap-2">
              <span className={cn('text-sm font-medium', statusConfig.className)}>{statusConfig.label}</span>
              {latestVersion && <Badge variant="outline" className="text-[10px]">v{latestVersion.version_number}</Badge>}
            </div>
            {approval && approval.total_steps > 0 && (
              <span className="text-xs text-muted-foreground">
                {approval.completed_steps}/{approval.total_steps} steps complete{approval.pending_steps > 0 && ` -- ${approval.pending_steps} pending`}
              </span>
            )}
          </div>
        </div>
        {canInitiate && (
          <Button size="sm" disabled={initiateMut.isPending} onClick={() => initiateMut.mutate({ versionId: latestVersionId })}>
            {initiateMut.isPending ? <Loader2 className="h-3.5 w-3.5 mr-1.5 animate-spin" /> : <Play className="h-3.5 w-3.5 mr-1.5" />}
            Initiate Approval
          </Button>
        )}
      </div>

      {/* Visual stepper */}
      {steps.length > 0 && (
        <ScrollArea className="flex-1 -mx-1">
          <div className="px-1">
            {steps.map((step, idx) => {
              const isExpanded = expandedStepId === step.id
              const isLast = idx === steps.length - 1

              return (
                <div key={step.id} className="flex gap-3">
                  {/* Step indicator + connector line */}
                  <div className="flex flex-col items-center">
                    <StepIcon status={step.approval_status} />
                    {!isLast && (
                      <div className={cn('w-0.5 flex-1 min-h-[2rem]', stepConnectorColor(step.approval_status))} />
                    )}
                  </div>

                  {/* Step content */}
                  <div className={cn('flex-1 pb-4', isLast && 'pb-0')}>
                    <button
                      onClick={() => setExpandedStepId(isExpanded ? null : step.id)}
                      className="w-full text-left"
                    >
                      <div className="flex items-center gap-2 mb-0.5">
                        <span className="text-sm font-medium">
                          Step {step.step_number}: {formatApprovalType(step.approval_type)}
                        </span>
                        <Badge
                          className={cn('text-[10px] px-1.5 py-0', {
                            'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300': step.approval_status === 'pending',
                            'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300': step.approval_status === 'approved',
                            'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300': step.approval_status === 'rejected',
                          })}
                        >
                          {step.approval_status}
                        </Badge>
                      </div>
                      <div className="text-xs text-muted-foreground">
                        Role: {step.required_role_code}
                        {step.approver_username && ` -- ${step.approver_username}`}
                        {step.decision_at && ` -- ${new Date(step.decision_at).toLocaleDateString()}`}
                      </div>
                    </button>

                    {(step.decision_notes || step.rejection_reason) && (
                      <div className="mt-1.5 p-2 rounded bg-muted/50 text-xs">
                        {step.rejection_reason && <p className="text-red-600 dark:text-red-400 mb-1">Reason: {step.rejection_reason}</p>}
                        {step.decision_notes && <p className="text-muted-foreground">{step.decision_notes}</p>}
                      </div>
                    )}
                    {isExpanded && step.approval_status === 'pending' && (
                      <div className="mt-2 flex flex-col gap-2 p-3 rounded-lg border bg-card">
                        <Input placeholder="Notes (optional)" value={notes} onChange={(e) => setNotes(e.target.value)} className="h-8 text-xs" />
                        <div className="flex items-center gap-2">
                          <Button size="sm" className="h-7 text-xs bg-green-600 hover:bg-green-700 text-white" disabled={approveMut.isPending} onClick={() => approveMut.mutate({ approvalId: step.id, notes: notes || undefined }, { onSuccess: () => { setNotes(''); setExpandedStepId(null) } })}>
                            {approveMut.isPending ? <Loader2 className="h-3 w-3 mr-1 animate-spin" /> : <Check className="h-3 w-3 mr-1" />}
                            Approve
                          </Button>
                          <div className="flex-1" />
                          <Textarea placeholder="Rejection reason (required)" value={rejectReason} onChange={(e) => setRejectReason(e.target.value)} className="text-xs min-h-[2rem] h-8 resize-none" rows={1} />
                          <Button size="sm" variant="destructive" className="h-7 text-xs" disabled={rejectMut.isPending || !rejectReason.trim()} onClick={() => rejectMut.mutate({ approvalId: step.id, reason: rejectReason, notes: notes || undefined }, { onSuccess: () => { setRejectReason(''); setNotes(''); setExpandedStepId(null) } })}>
                            {rejectMut.isPending ? <Loader2 className="h-3 w-3 mr-1 animate-spin" /> : <X className="h-3 w-3 mr-1" />}
                            Reject
                          </Button>
                        </div>
                      </div>
                    )}
                    {!isExpanded && step.approval_status === 'pending' && (
                      <button onClick={() => setExpandedStepId(step.id)} className="mt-1 text-[11px] text-primary hover:underline">
                        Click to review and take action
                      </button>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </ScrollArea>
      )}

      {/* Empty state when no approval workflow */}
      {steps.length === 0 && !canInitiate && (
        <div className="text-center text-sm text-muted-foreground py-8">
          No approval workflow found for this version.
        </div>
      )}
    </div>
  )
}
