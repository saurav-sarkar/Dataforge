/**
 * QualificationBadge — Displays qualification decision as a colored badge.
 *
 * BLOCKED -> red/shield
 * READY_FOR_LOAD -> green/check
 * READY_WITH_FIXES -> amber/wrench
 * PENDING -> gray/clock (not yet qualified)
 */
import { ShieldAlert, CheckCircle2, Wrench, Clock, Eye, ShieldCheck } from 'lucide-react';
import type { QualificationDecision } from '@/lib/qualification-types';

const CONFIG: Record<string, { label: string; icon: React.ElementType; className: string }> = {
  BLOCKED: {
    label: 'Blocked',
    icon: ShieldAlert,
    className: 'bg-red-500/15 text-red-400',
  },
  READY_FOR_LOAD: {
    label: 'Ready',
    icon: CheckCircle2,
    className: 'bg-emerald-500/15 text-emerald-400',
  },
  READY_WITH_FIXES: {
    label: 'Fixes Needed',
    icon: Wrench,
    className: 'bg-amber-500/15 text-amber-400',
  },
  REVIEW: {
    label: 'Review',
    icon: Eye,
    className: 'bg-purple-500/15 text-purple-400',
  },
  EXCEPTION_APPROVED: {
    label: 'Exception',
    icon: ShieldCheck,
    className: 'bg-blue-500/15 text-blue-400',
  },
  PENDING: {
    label: 'Pending',
    icon: Clock,
    className: 'bg-muted text-muted-foreground',
  },
};

interface Props {
  decision: QualificationDecision | string | null | undefined;
  /** If provided, shown as the effective decision instead of `decision`. */
  decisionOverride?: string | null;
  size?: 'sm' | 'md';
}

export default function QualificationBadge({ decision, decisionOverride, size = 'sm' }: Props) {
  const effectiveDecision = decisionOverride || decision;
  const key = effectiveDecision || 'PENDING';
  const cfg = CONFIG[key] || CONFIG.PENDING;
  const Icon = cfg.icon;

  const sizeClasses = size === 'sm'
    ? 'text-[10px] px-1.5 py-0.5 gap-1'
    : 'text-xs px-2 py-1 gap-1.5';

  const iconSize = size === 'sm' ? 'w-3 h-3' : 'w-3.5 h-3.5';

  return (
    <span className={`inline-flex items-center font-medium rounded-full ${cfg.className} ${sizeClasses}`}>
      <Icon className={iconSize} />
      {cfg.label}
    </span>
  );
}
