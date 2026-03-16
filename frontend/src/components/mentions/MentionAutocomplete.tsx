// ============================================================================
// MentionAutocomplete — Fuzzy dropdown for @mention user search
// Renders below the cursor position in a MentionInput or textarea
// ============================================================================

import { useEffect, useRef } from 'react';
import { AtSign, Users, Circle } from 'lucide-react';
import type { MentionAutocompleteResult } from '@/lib/mentions-types';

// ─── Presence colour map ─────────────────────────────────────────────────────

const presenceColor: Record<string, string> = {
  Available: 'text-emerald-500',
  Busy: 'text-red-500',
  DoNotDisturb: 'text-red-600',
  Away: 'text-amber-500',
  Offline: 'text-muted-foreground/40',
};

// ─── Props ───────────────────────────────────────────────────────────────────

interface MentionAutocompleteProps {
  items: MentionAutocompleteResult[];
  loading?: boolean;
  activeIndex: number;
  onSelect: (user: MentionAutocompleteResult) => void;
  position?: { top: number; left: number };
  visible: boolean;
}

// ─── Component ───────────────────────────────────────────────────────────────

export default function MentionAutocomplete({
  items,
  loading,
  activeIndex,
  onSelect,
  position,
  visible,
}: MentionAutocompleteProps) {
  const listRef = useRef<HTMLDivElement>(null);

  // Scroll active item into view
  useEffect(() => {
    if (!listRef.current) return;
    const active = listRef.current.children[activeIndex] as HTMLElement | undefined;
    active?.scrollIntoView({ block: 'nearest' });
  }, [activeIndex]);

  if (!visible) return null;

  const style: React.CSSProperties = position
    ? { position: 'absolute', top: position.top, left: position.left, zIndex: 50 }
    : { zIndex: 50 };

  return (
    <div
      style={style}
      className="w-72 max-h-56 overflow-y-auto rounded-lg border border-border bg-popover shadow-lg"
      ref={listRef}
    >
      {loading ? (
        <div className="flex items-center justify-center py-4">
          <div className="w-4 h-4 border-2 border-primary border-t-transparent rounded-full animate-spin" />
        </div>
      ) : items.length === 0 ? (
        <div className="px-3 py-4 text-center text-xs text-muted-foreground">
          No users found
        </div>
      ) : (
        items.map((user, idx) => (
          <button
            key={user.user_id}
            className={`
              w-full flex items-center gap-2.5 px-3 py-2 text-left text-xs
              transition-colors
              ${idx === activeIndex ? 'bg-primary/10 text-primary' : 'hover:bg-muted/50'}
            `}
            onMouseDown={(e) => {
              e.preventDefault(); // prevent textarea blur
              onSelect(user);
            }}
          >
            {/* Avatar */}
            <div className="w-7 h-7 rounded-full bg-gradient-to-br from-blue-500 to-emerald-500 flex items-center justify-center text-white text-[10px] font-bold shrink-0">
              {(user.full_name || user.username)
                .split(' ')
                .map(n => n[0])
                .join('')
                .slice(0, 2)
                .toUpperCase()}
            </div>

            {/* Info */}
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-1">
                <span className="font-medium truncate">{user.full_name}</span>
                {user.is_project_member && (
                  <span title="Project member"><Users className="w-3 h-3 text-primary shrink-0" /></span>
                )}
              </div>
              <div className="flex items-center gap-1 text-muted-foreground">
                <AtSign className="w-2.5 h-2.5" />
                <span className="truncate">{user.mention_handle ?? user.username}</span>
                {user.department && (
                  <>
                    <span className="mx-0.5">·</span>
                    <span className="truncate">{user.department}</span>
                  </>
                )}
              </div>
            </div>

            {/* Presence dot */}
            {user.ms_presence_status && (
              <span title={user.ms_presence_status}>
                <Circle className={`w-2.5 h-2.5 fill-current shrink-0 ${presenceColor[user.ms_presence_status] ?? presenceColor.Offline}`} />
              </span>
            )}
          </button>
        ))
      )}
    </div>
  );
}
