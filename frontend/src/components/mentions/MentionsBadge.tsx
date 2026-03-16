// ============================================================================
// MentionsBadge — Header bar button with unread @mention count
// Opens MentionsPanel on click (slide-out sheet)
// ============================================================================

import { useState, useRef, useEffect } from 'react';
import { AtSign, CheckCheck, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useMentionUnreadCount, useReceivedMentions, useMarkMentionAsRead, useMarkAllMentionsAsRead } from '@/hooks/useMentions';
import { useApp } from '../../App';
import type { MentionResponse } from '@/lib/mentions-types';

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

// ─── Source module display names ─────────────────────────────────────────────

const moduleLabels: Record<string, string> = {
  files: 'File Comment',
  governance: 'Governance',
  mapping: 'Schema Mapping',
  oracle: 'Oracle Fusion',
  shoutouts: 'Shoutout',
  project: 'Project',
  cleansing: 'Cleansing',
  reports: 'Report',
  dashboard: 'Dashboard',
};

// ─── Component ───────────────────────────────────────────────────────────────

export default function MentionsBadge() {
  const [isOpen, setIsOpen] = useState(false);
  const panelRef = useRef<HTMLDivElement>(null);

  const { data: unreadData } = useMentionUnreadCount();
  const unreadCount = unreadData?.unread_count ?? 0;

  const { data: mentionsData, isLoading } = useReceivedMentions({ limit: 15 });
  const mentions = mentionsData?.items ?? [];

  const markAsReadMutation = useMarkMentionAsRead();
  const markAllAsReadMutation = useMarkAllMentionsAsRead();

  const { setCurrentPage } = useApp();

  // Close on outside click
  useEffect(() => {
    if (!isOpen) return;
    const handleClick = (e: MouseEvent) => {
      if (panelRef.current && !panelRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, [isOpen]);

  const handleMentionClick = (mention: MentionResponse) => {
    if (!mention.is_read) {
      markAsReadMutation.mutate(mention.id);
    }
    if (mention.deep_link_url) {
      // Parse deep link to navigate within app
      // Deep links look like /projects/{id}, /governance/decisions/{id}, etc.
      const parts = mention.deep_link_url.split('/').filter(Boolean);
      if (parts.length > 0) {
        setCurrentPage(parts[0]);
      }
    }
    setIsOpen(false);
  };

  return (
    <div className="relative" ref={panelRef}>
      {/* Badge Button */}
      <Button
        variant="ghost"
        size="icon"
        className="h-8 w-8 text-muted-foreground hover:text-foreground relative"
        onClick={() => setIsOpen(!isOpen)}
      >
        <AtSign className="w-4 h-4" />
        {unreadCount > 0 && (
          <span className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 flex items-center justify-center text-[10px] font-bold text-white bg-primary rounded-full leading-none">
            {unreadCount > 99 ? '99+' : unreadCount}
          </span>
        )}
      </Button>

      {/* Dropdown Panel */}
      {isOpen && (
        <div className="absolute right-0 top-10 w-96 bg-popover border border-border rounded-lg shadow-xl z-50 overflow-hidden">
          {/* Header */}
          <div className="flex items-center justify-between px-4 py-3 border-b border-border bg-muted/30">
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-semibold text-foreground">Mentions</h3>
              {unreadCount > 0 && (
                <span className="text-xs text-muted-foreground">{unreadCount} unread</span>
              )}
            </div>
            <div className="flex items-center gap-1">
              {unreadCount > 0 && (
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-7 text-xs text-muted-foreground hover:text-foreground gap-1"
                  onClick={() => markAllAsReadMutation.mutate()}
                >
                  <CheckCheck className="w-3.5 h-3.5" />
                  Mark all read
                </Button>
              )}
              <Button
                variant="ghost"
                size="icon"
                className="h-7 w-7 text-muted-foreground"
                onClick={() => setIsOpen(false)}
              >
                <X className="w-3.5 h-3.5" />
              </Button>
            </div>
          </div>

          {/* Mention List */}
          <div className="max-h-[400px] overflow-y-auto">
            {isLoading ? (
              <div className="flex items-center justify-center py-8">
                <div className="w-5 h-5 border-2 border-primary border-t-transparent rounded-full animate-spin" />
              </div>
            ) : mentions.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
                <AtSign className="w-8 h-8 mb-2 opacity-30" />
                <p className="text-sm">No mentions</p>
                <p className="text-xs">When someone @mentions you, it will appear here.</p>
              </div>
            ) : (
              mentions.map((mention) => (
                <div
                  key={mention.id}
                  className={`
                    flex gap-3 px-4 py-3 border-b border-border/50
                    cursor-pointer transition-colors hover:bg-muted/50
                    ${!mention.is_read ? 'bg-primary/5' : ''}
                  `}
                  onClick={() => handleMentionClick(mention)}
                >
                  {/* Avatar */}
                  <div className="w-7 h-7 rounded-full bg-gradient-to-br from-blue-500 to-emerald-500 flex items-center justify-center text-white text-[10px] font-bold shrink-0 mt-0.5">
                    {(mention.mentioner_full_name ?? mention.mentioner_username ?? '?')
                      .split(' ')
                      .map(n => n[0])
                      .join('')
                      .slice(0, 2)
                      .toUpperCase()}
                  </div>

                  {/* Content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <p className={`text-xs leading-snug ${!mention.is_read ? 'font-semibold text-foreground' : 'text-muted-foreground'}`}>
                        <span className="font-medium">{mention.mentioner_full_name ?? mention.mentioner_username}</span>
                        {' mentioned you'}
                        {mention.source_module && (
                          <span> in <span className="text-primary">{moduleLabels[mention.source_module] ?? mention.source_module}</span></span>
                        )}
                      </p>
                      {!mention.is_read && (
                        <span className="flex-shrink-0 w-2 h-2 mt-1 bg-primary rounded-full" />
                      )}
                    </div>
                    {mention.text_excerpt && (
                      <p className="text-[11px] text-muted-foreground mt-0.5 line-clamp-2 italic">
                        "{mention.text_excerpt}"
                      </p>
                    )}
                    <p className="text-[11px] text-muted-foreground/60 mt-1">
                      {timeAgo(mention.created_at)}
                    </p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
