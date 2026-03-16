// ============================================================================
// Scopes Tab — CRUD table with drill-down to rules
// Click rule count or "View Rules" to navigate to Rules tab filtered by scope
// ============================================================================

import { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import { Switch } from '@/components/ui/switch';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog';
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Plus, Pencil, Trash2, Eye } from 'lucide-react';
import { useRuleScopes, useCreateScope, useUpdateScope, useDeleteScope } from '@/hooks/useRulesCatalog';
import { SCOPE_TYPE_CONFIG } from '@/lib/rules-types';
import type { RuleScopeResponse, ScopeType } from '@/lib/rules-types';
import type { DrillDownFilter } from '../RulesCatalogPage';

const SCOPE_TYPES: ScopeType[] = ['GLOBAL', 'COUNTRY', 'REGION', 'OPCO'];

interface Props {
  onDrillDown: (filter: DrillDownFilter) => void;
}

export default function ScopesTab({ onDrillDown }: Props) {
  const { data: scopes = [], isLoading } = useRuleScopes();
  const createScope = useCreateScope();
  const updateScope = useUpdateScope();
  const deleteScope = useDeleteScope();

  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<RuleScopeResponse | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<RuleScopeResponse | null>(null);

  // Form state
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [scopeType, setScopeType] = useState<ScopeType>('GLOBAL');
  const [countryCode, setCountryCode] = useState('');
  const [description, setDescription] = useState('');
  const [active, setActive] = useState(true);

  useEffect(() => {
    if (editing) {
      setCode(editing.scope_code);
      setName(editing.scope_name);
      setScopeType(editing.scope_type);
      setCountryCode(editing.country_code ?? '');
      setDescription(editing.description ?? '');
      setActive(editing.is_active);
    } else {
      setCode(''); setName(''); setScopeType('GLOBAL'); setCountryCode('');
      setDescription(''); setActive(true);
    }
  }, [editing, formOpen]);

  const handleSubmit = () => {
    if (editing) {
      updateScope.mutate({ id: editing.id, data: {
        scope_name: name, scope_type: scopeType,
        country_code: countryCode || undefined,
        description: description || undefined, is_active: active,
      }}, { onSuccess: () => { setFormOpen(false); setEditing(null); } });
    } else {
      createScope.mutate({
        scope_code: code, scope_name: name, scope_type: scopeType,
        country_code: countryCode || undefined,
        description: description || undefined, is_active: active,
      }, { onSuccess: () => { setFormOpen(false); } });
    }
  };

  const handleToggleActive = (scope: RuleScopeResponse) => {
    updateScope.mutate({ id: scope.id, data: { is_active: !scope.is_active } });
  };

  const handleViewRules = (scope: RuleScopeResponse) => {
    onDrillDown({ scope_id: scope.id, scope_name: scope.scope_name });
  };

  const isPending = createScope.isPending || updateScope.isPending;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold">Rule Scopes</h3>
          <p className="text-xs text-muted-foreground">
            Define geographic / organizational applicability. Click a scope's rule count to drill down.
          </p>
        </div>
        <Button size="sm" onClick={() => { setEditing(null); setFormOpen(true); }}>
          <Plus className="w-3.5 h-3.5 mr-1" /> Add Scope
        </Button>
      </div>

      <Card>
        <CardContent className="p-0">
          <table className="w-full">
            <thead>
              <tr className="border-b border-border bg-muted/30">
                <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Code</th>
                <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Name</th>
                <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Description</th>
                <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Type</th>
                <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Country</th>
                <th className="text-center text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Rules</th>
                <th className="text-center text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Active</th>
                <th className="text-right text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2 w-28">Actions</th>
              </tr>
            </thead>
            <tbody>
              {isLoading ? (
                Array.from({ length: 3 }).map((_, i) => (
                  <tr key={i} className="border-b border-border/50">
                    <td colSpan={8} className="px-3 py-3"><div className="h-4 bg-muted animate-pulse rounded" /></td>
                  </tr>
                ))
              ) : scopes.length === 0 ? (
                <tr>
                  <td colSpan={8} className="text-center py-8 text-sm text-muted-foreground">
                    No scopes yet. Add one to define rule applicability.
                  </td>
                </tr>
              ) : (
                scopes.map(scope => {
                  const typeCfg = SCOPE_TYPE_CONFIG[scope.scope_type];
                  return (
                    <tr key={scope.id} className="border-b border-border/50 hover:bg-muted/20 transition-colors">
                      <td className="px-3 py-2"><span className="font-mono text-xs">{scope.scope_code}</span></td>
                      <td className="px-3 py-2"><span className="text-xs font-medium">{scope.scope_name}</span></td>
                      <td className="px-3 py-2">
                        <span className="text-xs text-muted-foreground line-clamp-1">
                          {scope.description ?? '—'}
                        </span>
                      </td>
                      <td className="px-3 py-2">
                        <Badge variant="outline" className="text-[10px]"
                          style={{ borderColor: typeCfg?.color, color: typeCfg?.color }}>
                          {typeCfg?.label ?? scope.scope_type}
                        </Badge>
                      </td>
                      <td className="px-3 py-2"><span className="text-xs">{scope.country_code ?? '—'}</span></td>
                      <td className="px-3 py-2 text-center">
                        <button
                          onClick={() => handleViewRules(scope)}
                          className="inline-flex items-center gap-1 hover:underline cursor-pointer"
                          title={`View ${scope.rule_count ?? 0} rules in ${scope.scope_name}`}
                        >
                          <Badge variant="secondary" className="text-[10px] cursor-pointer hover:bg-primary/20">
                            {scope.rule_count ?? 0}
                          </Badge>
                        </button>
                      </td>
                      <td className="px-3 py-2 text-center">
                        <Switch checked={scope.is_active} onCheckedChange={() => handleToggleActive(scope)} />
                      </td>
                      <td className="px-3 py-2 text-right">
                        <div className="flex gap-1 justify-end">
                          <Button size="icon" variant="ghost" className="h-7 w-7"
                            title="View rules in this scope"
                            onClick={() => handleViewRules(scope)}>
                            <Eye className="w-3 h-3" />
                          </Button>
                          <Button size="icon" variant="ghost" className="h-7 w-7"
                            onClick={() => { setEditing(scope); setFormOpen(true); }}>
                            <Pencil className="w-3 h-3" />
                          </Button>
                          <Button size="icon" variant="ghost" className="h-7 w-7 text-destructive"
                            onClick={() => setDeleteTarget(scope)}>
                            <Trash2 className="w-3 h-3" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </CardContent>
      </Card>

      {/* Form Dialog */}
      <Dialog open={formOpen} onOpenChange={(open) => { setFormOpen(open); if (!open) setEditing(null); }}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>{editing ? 'Edit Scope' : 'Add Scope'}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3">
            <div>
              <Label className="text-xs">Scope Code</Label>
              <Input className="h-8 text-xs mt-1 font-mono" value={code}
                onChange={(e) => setCode(e.target.value)} placeholder="US" disabled={!!editing} />
            </div>
            <div>
              <Label className="text-xs">Scope Name</Label>
              <Input className="h-8 text-xs mt-1" value={name}
                onChange={(e) => setName(e.target.value)} placeholder="United States" />
            </div>
            <div>
              <Label className="text-xs">Scope Type</Label>
              <Select value={scopeType} onValueChange={(v) => setScopeType(v as ScopeType)}>
                <SelectTrigger className="h-8 text-xs mt-1"><SelectValue /></SelectTrigger>
                <SelectContent>
                  {SCOPE_TYPES.map(t => (
                    <SelectItem key={t} value={t}>{SCOPE_TYPE_CONFIG[t].label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            {(scopeType === 'COUNTRY') && (
              <div>
                <Label className="text-xs">Country Code (ISO 3166-1)</Label>
                <Input className="h-8 text-xs mt-1 font-mono uppercase" maxLength={2}
                  value={countryCode} onChange={(e) => setCountryCode(e.target.value.toUpperCase())}
                  placeholder="US" />
              </div>
            )}
            <div>
              <Label className="text-xs">Description</Label>
              <Textarea className="text-xs mt-1" rows={2} value={description}
                onChange={(e) => setDescription(e.target.value)} />
            </div>
            <div className="flex items-center gap-2">
              <Switch checked={active} onCheckedChange={setActive} />
              <Label className="text-xs">Active</Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => { setFormOpen(false); setEditing(null); }}>Cancel</Button>
            <Button onClick={handleSubmit} disabled={isPending || !code || !name}>
              {isPending ? 'Saving...' : editing ? 'Update' : 'Create'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Confirmation */}
      <AlertDialog open={!!deleteTarget} onOpenChange={(open) => { if (!open) setDeleteTarget(null); }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Scope</AlertDialogTitle>
            <AlertDialogDescription>
              Delete <strong>{deleteTarget?.scope_code}</strong> — {deleteTarget?.scope_name}?
              Rules using this scope will need reassignment.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction className="bg-destructive text-destructive-foreground"
              onClick={() => { if (deleteTarget) deleteScope.mutate(deleteTarget.id, { onSuccess: () => setDeleteTarget(null) }); }}>
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
