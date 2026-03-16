// ============================================================================
// ShoutoutsPage — Recognition wall with leaderboard sidebar
// ============================================================================

import { useState } from 'react';
import { Plus, Trophy, Heart, Filter } from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import ShoutoutCard from '@/components/shoutouts/ShoutoutCard';
import ShoutoutCreateDialog from '@/components/shoutouts/ShoutoutCreateDialog';
import { useShoutouts, useToggleReaction, useTogglePin, useDeleteShoutout, useShoutoutLeaderboard } from '@/hooks/useShoutouts';
import { useAuth } from '@/contexts/AuthContext';

// ─── Filter constants ────────────────────────────────────────────────────────

const CATEGORY_OPTIONS = [
  { value: '__all__', label: 'All Categories' },
  { value: 'teamwork', label: 'Teamwork' },
  { value: 'innovation', label: 'Innovation' },
  { value: 'quality', label: 'Quality' },
  { value: 'delivery', label: 'Delivery' },
  { value: 'mentorship', label: 'Mentorship' },
];

const PERIOD_OPTIONS = [
  { value: 'week', label: 'This Week' },
  { value: 'month', label: 'This Month' },
  { value: 'quarter', label: 'This Quarter' },
  { value: 'all', label: 'All Time' },
];

// ─── Component ───────────────────────────────────────────────────────────────

export default function ShoutoutsPage() {
  const { user } = useAuth();
  const [createOpen, setCreateOpen] = useState(false);
  const [categoryFilter, setCategoryFilter] = useState('__all__');
  const [leaderboardPeriod, setLeaderboardPeriod] = useState('month');

  // ── Queries ──────────────────────────────────────────────────────────────

  const listParams = {
    category: categoryFilter === '__all__' ? undefined : categoryFilter,
    limit: 50,
  };
  const { data: shoutoutsData, isLoading } = useShoutouts(listParams);
  const shoutouts = shoutoutsData?.items ?? [];

  const { data: leaderboardData } = useShoutoutLeaderboard({
    period: leaderboardPeriod,
    limit: 10,
  });
  const leaderboard = leaderboardData?.entries ?? [];

  // ── Mutations ────────────────────────────────────────────────────────────

  const reactMutation = useToggleReaction();
  const pinMutation = useTogglePin();
  const deleteMutation = useDeleteShoutout();

  const handleReact = (id: string) => {
    reactMutation.mutate({ shoutoutId: id });
  };

  const handlePin = (id: string) => {
    pinMutation.mutate(id);
  };

  const handleDelete = (id: string) => {
    if (window.confirm('Delete this shoutout?')) {
      deleteMutation.mutate(id);
    }
  };

  // ── Separate pinned from regular ─────────────────────────────────────────

  const pinned = shoutouts.filter(s => s.is_pinned);
  const regular = shoutouts.filter(s => !s.is_pinned);

  return (
    <div className="space-y-5">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-foreground">Recognition Wall</h2>
          <p className="text-xs text-muted-foreground mt-0.5">
            Celebrate great work and recognize your colleagues
          </p>
        </div>
        <Button onClick={() => setCreateOpen(true)} size="sm" className="gap-1.5">
          <Plus className="w-3.5 h-3.5" />
          Give a Shoutout
        </Button>
      </div>

      <div className="flex gap-5">
        {/* ── Main Wall ─────────────────────────────────────────────────────── */}
        <div className="flex-1 min-w-0 space-y-4">
          {/* Filters */}
          <div className="flex items-center gap-2">
            <span className="text-muted-foreground">
              <Filter className="w-3.5 h-3.5" />
            </span>
            <Select value={categoryFilter} onValueChange={setCategoryFilter}>
              <SelectTrigger className="w-44 h-8 text-xs">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {CATEGORY_OPTIONS.map(c => (
                  <SelectItem key={c.value} value={c.value}>{c.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <span className="text-xs text-muted-foreground">
              {shoutoutsData?.total ?? 0} shoutouts
            </span>
          </div>

          {/* Loading */}
          {isLoading ? (
            <div className="flex items-center justify-center py-16">
              <div className="w-6 h-6 border-2 border-primary border-t-transparent rounded-full animate-spin" />
            </div>
          ) : shoutouts.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16 text-muted-foreground">
              <Heart className="w-12 h-12 mb-3 opacity-20" />
              <p className="text-sm font-medium">No shoutouts yet</p>
              <p className="text-xs mt-1">Be the first to recognize a colleague!</p>
            </div>
          ) : (
            <>
              {/* Pinned section */}
              {pinned.length > 0 && (
                <div className="space-y-3">
                  <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">
                    Pinned
                  </h3>
                  <div className="grid gap-3">
                    {pinned.map(s => (
                      <ShoutoutCard
                        key={s.id}
                        shoutout={s}
                        onReact={handleReact}
                        onPin={handlePin}
                        onDelete={handleDelete}
                        currentUserId={user?.id}
                      />
                    ))}
                  </div>
                </div>
              )}

              {/* Regular shoutouts */}
              <div className="grid gap-3">
                {regular.map(s => (
                  <ShoutoutCard
                    key={s.id}
                    shoutout={s}
                    onReact={handleReact}
                    onPin={handlePin}
                    onDelete={handleDelete}
                    currentUserId={user?.id}
                  />
                ))}
              </div>
            </>
          )}
        </div>

        {/* ── Leaderboard Sidebar ───────────────────────────────────────────── */}
        <div className="w-72 shrink-0">
          <div className="rounded-lg border border-border bg-card p-4 sticky top-5">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Trophy className="w-4 h-4 text-amber-500" />
                <h3 className="text-sm font-semibold text-foreground">Leaderboard</h3>
              </div>
              <Select value={leaderboardPeriod} onValueChange={setLeaderboardPeriod}>
                <SelectTrigger className="w-28 h-7 text-[11px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {PERIOD_OPTIONS.map(p => (
                    <SelectItem key={p.value} value={p.value}>{p.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {leaderboard.length === 0 ? (
              <p className="text-xs text-muted-foreground text-center py-4">No data yet</p>
            ) : (
              <div className="space-y-2">
                {leaderboard.map((entry, idx) => (
                  <div
                    key={entry.user_id}
                    className="flex items-center gap-2.5 py-1.5"
                  >
                    {/* Rank */}
                    <span className={`w-5 text-center text-xs font-bold ${
                      idx === 0 ? 'text-amber-500' : idx === 1 ? 'text-slate-400' : idx === 2 ? 'text-amber-700' : 'text-muted-foreground'
                    }`}>
                      {idx + 1}
                    </span>

                    {/* Avatar */}
                    <div className="w-6 h-6 rounded-full bg-gradient-to-br from-blue-500 to-emerald-500 flex items-center justify-center text-white text-[9px] font-bold shrink-0">
                      {(entry.full_name || entry.username)
                        .split(' ')
                        .map(n => n[0])
                        .join('')
                        .slice(0, 2)
                        .toUpperCase()}
                    </div>

                    {/* Name */}
                    <div className="flex-1 min-w-0">
                      <p className="text-xs font-medium text-foreground truncate">
                        {entry.full_name || entry.username}
                      </p>
                    </div>

                    {/* Count */}
                    <div className="flex items-center gap-1 text-xs text-muted-foreground">
                      <Heart className="w-3 h-3" />
                      {entry.shoutout_count}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Create Dialog */}
      <ShoutoutCreateDialog
        open={createOpen}
        onOpenChange={setCreateOpen}
      />
    </div>
  );
}
