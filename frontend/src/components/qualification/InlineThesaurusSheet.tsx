/**
 * InlineThesaurusSheet — Right-side panel for adding column aliases.
 *
 * Opens from QualificationReport when [+Alias] is clicked.
 * Shows existing alias groups with search, "Add to group" per group,
 * "Create New Group" section, and "Re-qualify File" footer button.
 */
import { useState, useMemo } from 'react';
import {
  Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription, SheetFooter,
} from '@/components/ui/sheet';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Loader2, Plus, Search, RefreshCw, BookOpen } from 'lucide-react';
import { useToast } from '@/hooks/use-toast';

import {
  useColumnAliasGroups,
  useAddAliasEntry,
  useCreateAliasGroup,
} from '@/hooks/useColumnAliases';
import { useQualifyFile } from '@/hooks/useQualification';

interface Props {
  open: boolean;
  onClose: () => void;
  prefilledColumnName?: string;
  fileId: string;
  entityTypeId?: string;
  projectId?: string;
  loadMethod?: string;
}

export default function InlineThesaurusSheet({
  open, onClose, prefilledColumnName, fileId, entityTypeId, projectId, loadMethod,
}: Props) {
  const [search, setSearch] = useState('');
  const [newGroupName, setNewGroupName] = useState('');
  const { toast } = useToast();

  const { data: groups, isLoading: groupsLoading } = useColumnAliasGroups();
  const addEntry = useAddAliasEntry();
  const createGroup = useCreateAliasGroup();
  const qualifyFile = useQualifyFile();

  // Filter groups by search
  const filteredGroups = useMemo(() => {
    if (!groups) return [];
    if (!search.trim()) return groups;
    const q = search.toLowerCase();
    return groups.filter(
      (g) =>
        g.group_name.toLowerCase().includes(q) ||
        g.entries.some((e) => e.col_name.toLowerCase().includes(q)),
    );
  }, [groups, search]);

  const handleAddToGroup = (groupId: string) => {
    if (!prefilledColumnName) return;
    addEntry.mutate(
      { groupId, colName: prefilledColumnName },
      {
        onSuccess: () => {
          toast({
            title: 'Alias Added',
            description: `"${prefilledColumnName}" added to group.`,
          });
        },
        onError: (err) => {
          toast({ title: 'Error', description: err.message, variant: 'destructive' });
        },
      },
    );
  };

  const handleCreateGroup = () => {
    if (!newGroupName.trim()) return;
    createGroup.mutate(
      {
        group_name: newGroupName.trim(),
        entries: prefilledColumnName ? [prefilledColumnName] : [],
      },
      {
        onSuccess: () => {
          toast({
            title: 'Group Created',
            description: `Group "${newGroupName.trim()}" created${prefilledColumnName ? ` with "${prefilledColumnName}"` : ''}.`,
          });
          setNewGroupName('');
        },
        onError: (err) => {
          toast({ title: 'Error', description: err.message, variant: 'destructive' });
        },
      },
    );
  };

  const handleReQualify = () => {
    qualifyFile.mutate(
      {
        file_id: fileId,
        entity_type_id: entityTypeId,
        project_id: projectId,
        load_method: loadMethod,
      },
      {
        onSuccess: () => {
          toast({ title: 'Re-qualification Started', description: 'Profiling and scoring in progress...' });
          onClose();
        },
        onError: (err) => {
          toast({ title: 'Re-qualification Failed', description: err.message, variant: 'destructive' });
        },
      },
    );
  };

  // Check if column already exists in a group
  const columnExistsIn = useMemo(() => {
    if (!prefilledColumnName || !groups) return new Set<string>();
    const set = new Set<string>();
    const lower = prefilledColumnName.toLowerCase();
    for (const g of groups) {
      if (g.entries.some((e) => e.col_name.toLowerCase() === lower)) {
        set.add(g.id);
      }
    }
    return set;
  }, [prefilledColumnName, groups]);

  return (
    <Sheet open={open} onOpenChange={(v) => { if (!v) onClose(); }}>
      <SheetContent side="right" className="sm:max-w-lg w-full overflow-y-auto">
        <SheetHeader>
          <SheetTitle className="text-sm flex items-center gap-2">
            <BookOpen className="w-4 h-4" />
            Column Thesaurus
          </SheetTitle>
          <SheetDescription className="text-xs">
            {prefilledColumnName ? (
              <>Add <span className="font-mono font-semibold text-foreground">"{prefilledColumnName}"</span> to an alias group, or create a new group.</>
            ) : (
              <>Browse and manage column alias groups.</>
            )}
          </SheetDescription>
        </SheetHeader>

        <div className="mt-4 space-y-4">
          {/* Search */}
          <div className="relative">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
            <Input
              className="h-8 text-xs pl-8"
              placeholder="Search groups or aliases..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          {/* Alias Groups list */}
          {groupsLoading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-4 h-4 animate-spin text-muted-foreground" />
            </div>
          ) : filteredGroups.length === 0 ? (
            <p className="text-xs text-muted-foreground text-center py-6">
              {search ? 'No groups match your search.' : 'No alias groups yet. Create one below.'}
            </p>
          ) : (
            <div className="space-y-2 max-h-[400px] overflow-y-auto">
              {filteredGroups.map((g) => {
                const alreadyIn = columnExistsIn.has(g.id);
                return (
                  <div key={g.id} className="p-2.5 rounded-md border border-border/50 bg-muted/5">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs font-medium text-foreground">{g.group_name}</span>
                      <Badge variant="secondary" className="text-[9px]">{g.entries.length} entries</Badge>
                    </div>
                    <div className="flex flex-wrap gap-1 mb-1.5">
                      {g.entries.slice(0, 8).map((e) => (
                        <Badge key={e.id} variant="outline" className="text-[9px] font-mono">
                          {e.col_name}
                        </Badge>
                      ))}
                      {g.entries.length > 8 && (
                        <span className="text-[9px] text-muted-foreground">+{g.entries.length - 8} more</span>
                      )}
                    </div>
                    {prefilledColumnName && (
                      <Button
                        size="sm"
                        variant={alreadyIn ? 'secondary' : 'outline'}
                        className="h-6 text-[10px] gap-1 w-full"
                        disabled={alreadyIn || addEntry.isPending}
                        onClick={() => handleAddToGroup(g.id)}
                      >
                        {addEntry.isPending ? (
                          <Loader2 className="w-2.5 h-2.5 animate-spin" />
                        ) : alreadyIn ? (
                          'Already in group'
                        ) : (
                          <>
                            <Plus className="w-2.5 h-2.5" />
                            Add "{prefilledColumnName}" to this group
                          </>
                        )}
                      </Button>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {/* Create New Group */}
          <div className="p-3 rounded-md border border-border/50 bg-muted/10">
            <p className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider mb-2">
              Create New Group
            </p>
            <div className="flex gap-2">
              <div className="flex-1">
                <Label className="text-[10px] text-muted-foreground">Group Name</Label>
                <Input
                  className="h-7 text-xs mt-0.5"
                  placeholder="e.g. supplier_name"
                  value={newGroupName}
                  onChange={(e) => setNewGroupName(e.target.value)}
                  onKeyDown={(e) => { if (e.key === 'Enter') handleCreateGroup(); }}
                />
              </div>
              <div className="flex items-end">
                <Button
                  size="sm"
                  className="h-7 text-[10px] gap-1"
                  disabled={!newGroupName.trim() || createGroup.isPending}
                  onClick={handleCreateGroup}
                >
                  {createGroup.isPending ? (
                    <Loader2 className="w-2.5 h-2.5 animate-spin" />
                  ) : (
                    <Plus className="w-2.5 h-2.5" />
                  )}
                  Create
                </Button>
              </div>
            </div>
            {prefilledColumnName && (
              <p className="text-[9px] text-muted-foreground mt-1">
                "{prefilledColumnName}" will be added as the first entry.
              </p>
            )}
          </div>
        </div>

        <SheetFooter className="mt-6">
          <Button variant="outline" size="sm" onClick={onClose}>Close</Button>
          <Button
            size="sm"
            className="gap-1.5"
            onClick={handleReQualify}
            disabled={qualifyFile.isPending}
          >
            {qualifyFile.isPending ? (
              <Loader2 className="w-3 h-3 animate-spin" />
            ) : (
              <RefreshCw className="w-3 h-3" />
            )}
            Re-qualify File
          </Button>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}
