// ============================================================================
// ShoutoutCreateDialog — Create a new shoutout with MentionInput
// ============================================================================

import { useState } from 'react';
import { Send } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import MentionInput from '@/components/mentions/MentionInput';
import { useCreateShoutout } from '@/hooks/useShoutouts';

// ─── Category options ────────────────────────────────────────────────────────

const CATEGORIES = [
  { value: 'teamwork', label: 'Teamwork' },
  { value: 'innovation', label: 'Innovation' },
  { value: 'quality', label: 'Quality' },
  { value: 'delivery', label: 'Delivery' },
  { value: 'mentorship', label: 'Mentorship' },
] as const;

const VISIBILITY_OPTIONS = [
  { value: 'public', label: 'Public' },
  { value: 'team', label: 'Team Only' },
  { value: 'private', label: 'Private' },
] as const;

// ─── Props ───────────────────────────────────────────────────────────────────

interface ShoutoutCreateDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectId?: string;
}

// ─── Component ───────────────────────────────────────────────────────────────

export default function ShoutoutCreateDialog({
  open,
  onOpenChange,
  projectId,
}: ShoutoutCreateDialogProps) {
  const [recipientId, setRecipientId] = useState('');
  const [message, setMessage] = useState('');
  const [category, setCategory] = useState<string>('teamwork');
  const [visibility, setVisibility] = useState<string>('public');

  const createMutation = useCreateShoutout();

  const resetForm = () => {
    setRecipientId('');
    setMessage('');
    setCategory('teamwork');
    setVisibility('public');
  };

  const handleSubmit = () => {
    if (!recipientId.trim() || !message.trim()) return;
    createMutation.mutate(
      {
        recipient_id: recipientId.trim(),
        message: message.trim(),
        category: category as 'teamwork' | 'innovation' | 'quality' | 'delivery' | 'mentorship',
        project_id: projectId ?? null,
        visibility: visibility as 'public' | 'private' | 'team',
      },
      {
        onSuccess: () => {
          resetForm();
          onOpenChange(false);
        },
      },
    );
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Give a Shoutout</DialogTitle>
          <DialogDescription>
            Recognize a colleague for their great work.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-2">
          {/* Recipient ID */}
          <div className="space-y-1.5">
            <Label htmlFor="recipient" className="text-xs">
              Recipient User ID
            </Label>
            <Input
              id="recipient"
              placeholder="Enter user ID"
              value={recipientId}
              onChange={(e) => setRecipientId(e.target.value)}
              className="text-sm"
            />
          </div>

          {/* Message with MentionInput */}
          <div className="space-y-1.5">
            <Label className="text-xs">Message</Label>
            <MentionInput
              value={message}
              onChange={setMessage}
              projectId={projectId}
              placeholder="Say something nice... use @ to mention others"
              rows={3}
            />
          </div>

          {/* Category + Visibility row */}
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label className="text-xs">Category</Label>
              <Select value={category} onValueChange={setCategory}>
                <SelectTrigger className="text-sm">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {CATEGORIES.map((c) => (
                    <SelectItem key={c.value} value={c.value}>
                      {c.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label className="text-xs">Visibility</Label>
              <Select value={visibility} onValueChange={setVisibility}>
                <SelectTrigger className="text-sm">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {VISIBILITY_OPTIONS.map((v) => (
                    <SelectItem key={v.value} value={v.value}>
                      {v.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            onClick={handleSubmit}
            disabled={!recipientId.trim() || !message.trim() || createMutation.isPending}
            className="gap-1.5"
          >
            <Send className="w-3.5 h-3.5" />
            {createMutation.isPending ? 'Sending...' : 'Send Shoutout'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
