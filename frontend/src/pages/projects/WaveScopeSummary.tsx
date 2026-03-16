/**
 * WaveScopeSummary
 * ─────────────────────────────────────────────────────────────────────────────
 * Compact summary card showing wave scope metrics:
 * OpCo count, Entity count, Sub-Entity count, Batch count, File count.
 *
 * File: frontend/src/pages/projects/WaveScopeSummary.tsx
 */

import React from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { Badge } from '@/components/ui/badge';
import {
  Building2,
  Layers,
  GitBranch,
  CheckCircle2,
  Activity,
} from 'lucide-react';
import { useWaveScopeSummary } from '@/hooks/useWaveScope';

interface WaveScopeSummaryProps {
  waveId: string;
}

interface MetricCardProps {
  icon: React.ReactNode;
  label: string;
  value: number;
  sublabel?: string;
  color: string;
}

function MetricCard({ icon, label, value, sublabel, color }: MetricCardProps) {
  return (
    <div className="flex items-center gap-3 p-3 rounded-lg bg-muted/30 border border-border/50">
      <div className={`flex items-center justify-center w-9 h-9 rounded-lg ${color}`}>
        {icon}
      </div>
      <div className="min-w-0">
        <div className="text-xl font-semibold text-foreground leading-tight">{value}</div>
        <div className="text-xs text-muted-foreground truncate">{label}</div>
        {sublabel && (
          <div className="text-[10px] text-muted-foreground/70 truncate">{sublabel}</div>
        )}
      </div>
    </div>
  );
}

export default function WaveScopeSummary({ waveId }: WaveScopeSummaryProps) {
  const { data: summary, isLoading, isError } = useWaveScopeSummary(waveId);

  if (isLoading) {
    return (
      <Card className="bg-card border-border">
        <CardContent className="p-4">
          <div className="flex items-center gap-2 mb-3">
            <Skeleton className="h-4 w-4" />
            <Skeleton className="h-4 w-32" />
          </div>
          <div className="grid grid-cols-3 gap-3">
            {Array.from({ length: 3 }).map((_, i) => (
              <Skeleton key={i} className="h-[72px] rounded-lg" />
            ))}
          </div>
        </CardContent>
      </Card>
    );
  }

  if (isError || !summary) {
    return (
      <Card className="bg-card border-border">
        <CardContent className="p-4">
          <div className="flex items-center gap-2 text-muted-foreground text-sm">
            <Activity className="w-4 h-4" />
            <span>Scope summary unavailable</span>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="bg-card border-border">
      <CardContent className="p-4">
        {/* Header */}
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Activity className="w-4 h-4 text-primary" />
            <span className="text-sm font-medium text-foreground">Scope Summary</span>
          </div>
          <div className="flex items-center gap-2">
            {summary.active_entities > 0 && (
              <Badge variant="outline" className="text-[10px] bg-emerald-500/10 text-emerald-400 border-emerald-500/30">
                <CheckCircle2 className="w-3 h-3 mr-1" />
                {summary.active_entities} active
              </Badge>
            )}
            {summary.completed_entities > 0 && (
              <Badge variant="outline" className="text-[10px] bg-blue-500/10 text-blue-400 border-blue-500/30">
                {summary.completed_entities} completed
              </Badge>
            )}
          </div>
        </div>

        {/* Metrics Grid */}
        <div className="grid grid-cols-3 gap-3">
          <MetricCard
            icon={<Building2 className="w-4 h-4 text-blue-400" />}
            label="BU's"
            value={summary.opco_count}
            sublabel={summary.active_opcos < summary.opco_count ? `${summary.active_opcos} active` : undefined}
            color="bg-blue-500/10"
          />
          <MetricCard
            icon={<Layers className="w-4 h-4 text-violet-400" />}
            label="Entities"
            value={summary.entity_count}
            color="bg-violet-500/10"
          />
          <MetricCard
            icon={<GitBranch className="w-4 h-4 text-amber-400" />}
            label="Sub-Entities"
            value={summary.sub_entity_count}
            color="bg-amber-500/10"
          />
        </div>
      </CardContent>
    </Card>
  );
}
