// ============================================================================
// ShoutoutCard — Individual shoutout display with reactions, pin, category
// ============================================================================

import { Heart, Pin, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import type { ShoutoutResponse } from '@/lib/shoutouts-types';

// ─── Category config ─────────────────────────────────────────────────────────

const categoryConfig: Record<string, { label: string; color: string }> = {
  teamwork: { label: 'Teamwork', color: 'bg-blue-500/15 text-blue-600' },
  innovation: { label: 'Innovation', color: 'bg-purple-500/15 text-purple-600' },
  quality: { label: 'Quality', color: 'bg-emerald-500/15 text-emerald-600' },
  delivery: { label: 'Delivery', color: 'bg-amber-500/15 text-amber-600' },
  mentorship: { label: 'Mentorship', color: 'bg-pink-500/15 text-pink-600' },
};

// ─── Time ago helper ─────────────────────────────────────────────────────────

function timeAgo(dateStr: string): string {
  const now = new Date();
  const date = new Date(dateStr);
  const seconds = Math.floor((now.getTime() - date.getTime()) / 1000);
  if (seconds < 60) return 'Just now';
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
  if (seconds < 604800) return `${Math.floor(seconds / 86400)}d ago`;
  return date.toLocaleDateString();
}

// ─── Props ───────────────────────────────────────────────────────────────────

interface ShoutoutCardProps {
  shoutout: ShoutoutResponse;
  onReact: (id: string) => void;
  onPin?: (id: string) => void;
  onDelete?: (id: string) => void;
  currentUserId?: string;
}

// ─── Component ───────────────────────────────────────────────────────────────

export default function ShoutoutCard({
  shoutout,
  onReact,
  onPin,
  onDelete,
  currentUserId,
}: ShoutoutCardProps) {
  const cat = categoryConfig[shoutout.category] ?? {
    label: shoutout.category,
    color: 'bg-muted text-muted-foreground',
  };

  const senderInitials = (shoutout.sender_full_name ?? shoutout.sender_username ?? '?')
    .split(' ')
    .map(n => n[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const recipientInitials = (shoutout.recipient_full_name ?? shoutout.recipient_username ?? '?')
    .split(' ')
    .map(n => n[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const isOwner = currentUserId === shoutout.sender_id;

  return (
    <div
      className={`
        relative rounded-lg border bg-card p-4 transition-shadow hover:shadow-md
        ${shoutout.is_pinned ? 'border-primary/30 bg-primary/[0.02]' : 'border-border'}
      `}
    >
      {/* Pin indicator */}
      {shoutout.is_pinned && (
        <div className="absolute top-2 right-2">
          <span title="Pinned">
            <Pin className="w-3.5 h-3.5 text-primary fill-primary" />
          </span>
        </div>
      )}

      {/* Sender → Recipient header */}
      <div className="flex items-center gap-2 mb-3">
        {/* Sender avatar */}
        <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-emerald-500 flex items-center justify-center text-white text-[10px] font-bold shrink-0">
          {senderInitials}
        </div>

        <div className="flex items-center gap-1.5 min-w-0 text-xs">
          <span className="font-medium text-foreground truncate">
            {shoutout.sender_full_name ?? shoutout.sender_username}
          </span>
          <span className="text-muted-foreground">recognized</span>

          {/* Recipient avatar (small) */}
          <div className="w-5 h-5 rounded-full bg-gradient-to-br from-purple-500 to-pink-500 flex items-center justify-center text-white text-[8px] font-bold shrink-0">
            {recipientInitials}
          </div>
          <span className="font-medium text-foreground truncate">
            {shoutout.recipient_full_name ?? shoutout.recipient_username}
          </span>
        </div>
      </div>

      {/* Message */}
      <p className="text-sm text-foreground leading-relaxed mb-3">{shoutout.message}</p>

      {/* Footer: Category badge + reactions + actions */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          {/* Category badge */}
          <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${cat.color}`}>
            {cat.label}
          </span>

          {/* Visibility */}
          {shoutout.visibility !== 'public' && (
            <span className="text-[10px] text-muted-foreground/60 uppercase">{shoutout.visibility}</span>
          )}

          {/* Time */}
          <span className="text-[10px] text-muted-foreground/50">{timeAgo(shoutout.created_at)}</span>
        </div>

        <div className="flex items-center gap-1">
          {/* React button */}
          <Button
            variant="ghost"
            size="sm"
            className={`h-7 px-2 gap-1 text-xs ${shoutout.user_has_reacted ? 'text-red-500' : 'text-muted-foreground'}`}
            onClick={() => onReact(shoutout.id)}
          >
            <Heart className={`w-3.5 h-3.5 ${shoutout.user_has_reacted ? 'fill-current' : ''}`} />
            {shoutout.reaction_count > 0 && shoutout.reaction_count}
          </Button>

          {/* Pin toggle (admin/owner) */}
          {onPin && (
            <Button
              variant="ghost"
              size="icon"
              className="h-7 w-7 text-muted-foreground hover:text-primary"
              onClick={() => onPin(shoutout.id)}
            >
              <Pin className={`w-3.5 h-3.5 ${shoutout.is_pinned ? 'fill-current text-primary' : ''}`} />
            </Button>
          )}

          {/* Delete (owner only) */}
          {onDelete && isOwner && (
            <Button
              variant="ghost"
              size="icon"
              className="h-7 w-7 text-muted-foreground hover:text-destructive"
              onClick={() => onDelete(shoutout.id)}
            >
              <Trash2 className="w-3.5 h-3.5" />
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
