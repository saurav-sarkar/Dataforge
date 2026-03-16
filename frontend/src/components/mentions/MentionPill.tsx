// ============================================================================
// MentionPill — Non-editable styled chip for a resolved @mention
// Usage: <MentionPill username="john.smith" fullName="John Smith" />
// ============================================================================

import { AtSign } from 'lucide-react';

interface MentionPillProps {
  username: string;
  fullName?: string;
  onClick?: () => void;
}

export default function MentionPill({ username, fullName, onClick }: MentionPillProps) {
  return (
    <span
      className={`
        inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded-md text-xs font-medium
        bg-primary/10 text-primary border border-primary/20
        ${onClick ? 'cursor-pointer hover:bg-primary/20 transition-colors' : ''}
      `}
      title={fullName ?? username}
      onClick={onClick}
    >
      <AtSign className="w-3 h-3" />
      {username}
    </span>
  );
}
