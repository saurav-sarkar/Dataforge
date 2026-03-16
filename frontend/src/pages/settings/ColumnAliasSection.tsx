/**
 * ColumnAliasSection — Settings UI for managing column name equivalence groups.
 *
 * Features:
 * - Table listing all alias groups with entry count
 * - Click row to expand/edit entries inline
 * - Add Group dialog (name + description + initial comma-separated entries)
 * - Add/remove individual entries within a group
 * - Delete group with confirmation
 */
import { useState } from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog';
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel,
  AlertDialogContent, AlertDialogDescription, AlertDialogFooter,
  AlertDialogHeader, AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import {
  Plus, Trash2, ChevronDown, ChevronRight, Loader2, X,
} from 'lucide-react';
import { useToast } from '@/hooks/use-toast';
import {
  useColumnAliasGroups,
  useCreateAliasGroup,
  useDeleteAliasGroup,
  useAddAliasEntry,
  useRemoveAliasEntry,
} from '@/hooks/useColumnAliases';
import type { ColumnAliasGroup } from '@/lib/column-alias-types';

export default function ColumnAliasSection() {
  const { data: groups, isLoading } = useColumnAliasGroups();
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<ColumnAliasGroup | null>(null);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-xs text-muted-foreground">
          Define column name equivalence groups. During D2 scoring, if a mandatory column isn't
          found by name, aliases are checked. Groups are also reusable for source-to-target mapping.
        </p>
        <Button size="sm" className="h-8 text-xs gap-1.5" onClick={() => setShowCreate(true)}>
          <Plus className="w-3.5 h-3.5" />
          Add Group
        </Button>
      </div>

      {(!groups || groups.length === 0) ? (
        <Card className="p-6 text-center">
          <p className="text-sm text-muted-foreground">
            No alias groups defined yet. Click "Add Group" to create one.
          </p>
        </Card>
      ) : (
        <Card>
          <CardContent className="p-0">
            <table className="w-full">
              <thead>
                <tr className="border-b border-border bg-muted/30">
                  <th className="w-8 px-3 py-2" />
                  <th className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-3 py-2 text-left">
                    Group Name
                  </th>
                  <th className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-3 py-2 text-left">
                    Description
                  </th>
                  <th className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-3 py-2 text-center w-24">
                    Entries
                  </th>
                  <th className="w-16 px-3 py-2" />
                </tr>
              </thead>
              <tbody>
                {groups.map((g) => (
                  <GroupRow
                    key={g.id}
                    group={g}
                    isExpanded={expandedId === g.id}
                    onToggle={() => setExpandedId(expandedId === g.id ? null : g.id)}
                    onDelete={() => setDeleteTarget(g)}
                  />
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>
      )}

      {showCreate && (
        <CreateGroupDialog onClose={() => setShowCreate(false)} />
      )}

      {deleteTarget && (
        <DeleteGroupDialog
          group={deleteTarget}
          onClose={() => setDeleteTarget(null)}
        />
      )}
    </div>
  );
}

// ── Group Row + Expansion ─────────────────────────────────────

function GroupRow({
  group,
  isExpanded,
  onToggle,
  onDelete,
}: {
  group: ColumnAliasGroup;
  isExpanded: boolean;
  onToggle: () => void;
  onDelete: () => void;
}) {
  return (
    <>
      <tr
        className="border-b border-border/50 hover:bg-muted/20 cursor-pointer transition-colors"
        onClick={onToggle}
      >
        <td className="px-3 py-2.5">
          {isExpanded
            ? <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" />
            : <ChevronRight className="w-3.5 h-3.5 text-muted-foreground" />}
        </td>
        <td className="px-3 py-2.5">
          <span className="text-xs font-medium text-foreground">{group.group_name}</span>
        </td>
        <td className="px-3 py-2.5">
          <span className="text-xs text-muted-foreground line-clamp-1">
            {group.description || '—'}
          </span>
        </td>
        <td className="px-3 py-2.5 text-center">
          <Badge variant="secondary" className="text-[10px]">
            {group.entries.length}
          </Badge>
        </td>
        <td className="px-3 py-2.5" onClick={(e) => e.stopPropagation()}>
          <Button
            variant="ghost"
            size="icon"
            className="h-7 w-7 text-muted-foreground hover:text-red-400"
            onClick={onDelete}
          >
            <Trash2 className="w-3.5 h-3.5" />
          </Button>
        </td>
      </tr>

      {isExpanded && (
        <tr>
          <td colSpan={5} className="bg-muted/10 px-6 py-3">
            <EntryList group={group} />
          </td>
        </tr>
      )}
    </>
  );
}

// ── Entry List (inline editable) ──────────────────────────────

function EntryList({ group }: { group: ColumnAliasGroup }) {
  const [newEntry, setNewEntry] = useState('');
  const addEntry = useAddAliasEntry();
  const removeEntry = useRemoveAliasEntry();
  const { toast } = useToast();

  const handleAdd = () => {
    const val = newEntry.trim();
    if (!val) return;
    addEntry.mutate(
      { groupId: group.id, colName: val },
      {
        onSuccess: () => {
          setNewEntry('');
          toast({ title: 'Entry added' });
        },
        onError: (err) => {
          toast({ title: 'Error', description: err.message, variant: 'destructive' });
        },
      },
    );
  };

  const handleRemove = (entryId: string) => {
    removeEntry.mutate(
      { groupId: group.id, entryId },
      {
        onError: (err) => {
          toast({ title: 'Error', description: err.message, variant: 'destructive' });
        },
      },
    );
  };

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-1.5">
        {group.entries.map((e) => (
          <span
            key={e.id}
            className="inline-flex items-center gap-1 text-[11px] font-mono px-2 py-0.5 rounded-full bg-primary/10 text-primary"
          >
            {e.col_name}
            <button
              onClick={() => handleRemove(e.id)}
              className="hover:text-red-400 transition-colors"
              disabled={removeEntry.isPending}
            >
              <X className="w-3 h-3" />
            </button>
          </span>
        ))}
      </div>
      <div className="flex items-center gap-2">
        <Input
          value={newEntry}
          onChange={(e) => setNewEntry(e.target.value)}
          placeholder="New column name..."
          className="h-7 text-xs w-48"
          onKeyDown={(e) => e.key === 'Enter' && handleAdd()}
        />
        <Button
          size="sm"
          variant="outline"
          className="h-7 text-[11px] gap-1"
          onClick={handleAdd}
          disabled={!newEntry.trim() || addEntry.isPending}
        >
          {addEntry.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <Plus className="w-3 h-3" />}
          Add
        </Button>
      </div>
    </div>
  );
}

// ── Create Group Dialog ───────────────────────────────────────

function CreateGroupDialog({ onClose }: { onClose: () => void }) {
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [entriesStr, setEntriesStr] = useState('');
  const createGroup = useCreateAliasGroup();
  const { toast } = useToast();

  const handleCreate = () => {
    if (!name.trim()) return;
    const entries = entriesStr
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    createGroup.mutate(
      { group_name: name.trim(), description: description.trim() || undefined, entries },
      {
        onSuccess: () => {
          toast({ title: 'Group created' });
          onClose();
        },
        onError: (err) => {
          toast({ title: 'Error', description: err.message, variant: 'destructive' });
        },
      },
    );
  };

  return (
    <Dialog open onOpenChange={() => onClose()}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle className="text-sm">Create Alias Group</DialogTitle>
        </DialogHeader>
        <div className="space-y-3">
          <div>
            <Label className="text-xs">Group Name</Label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Supplier Name Variants"
              className="h-8 text-xs mt-1"
            />
          </div>
          <div>
            <Label className="text-xs">Description (optional)</Label>
            <Input
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="What columns does this group cover?"
              className="h-8 text-xs mt-1"
            />
          </div>
          <div>
            <Label className="text-xs">Initial Entries (comma-separated)</Label>
            <Textarea
              value={entriesStr}
              onChange={(e) => setEntriesStr(e.target.value)}
              placeholder="supplier_name, vendor_name, supp_name"
              className="text-xs mt-1 h-20"
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Cancel</Button>
          <Button
            size="sm"
            onClick={handleCreate}
            disabled={!name.trim() || createGroup.isPending}
          >
            {createGroup.isPending && <Loader2 className="w-3 h-3 animate-spin mr-1" />}
            Create
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ── Delete Group Dialog ───────────────────────────────────────

function DeleteGroupDialog({
  group,
  onClose,
}: {
  group: ColumnAliasGroup;
  onClose: () => void;
}) {
  const deleteGroup = useDeleteAliasGroup();
  const { toast } = useToast();

  const handleDelete = () => {
    deleteGroup.mutate(group.id, {
      onSuccess: () => {
        toast({ title: 'Group deleted' });
        onClose();
      },
      onError: (err) => {
        toast({ title: 'Error', description: err.message, variant: 'destructive' });
      },
    });
  };

  return (
    <AlertDialog open onOpenChange={() => onClose()}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle className="text-sm">Delete Alias Group</AlertDialogTitle>
          <AlertDialogDescription className="text-xs">
            Are you sure you want to delete "{group.group_name}"?
            This will remove all {group.entries.length} entries. This action cannot be undone.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction
            onClick={handleDelete}
            className="bg-red-600 hover:bg-red-700"
          >
            {deleteGroup.isPending && <Loader2 className="w-3 h-3 animate-spin mr-1" />}
            Delete
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
