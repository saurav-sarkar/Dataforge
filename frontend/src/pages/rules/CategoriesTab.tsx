// ============================================================================
// Categories Tab — CRUD table with drill-down to rules
// Click rule count or "View Rules" to navigate to Rules tab filtered by category
// ============================================================================

import { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import { Switch } from '@/components/ui/switch';
import { Textarea } from '@/components/ui/textarea';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog';
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Plus, Pencil, Trash2, Eye } from 'lucide-react';
import { useRuleCategories, useCreateCategory, useUpdateCategory, useDeleteCategory } from '@/hooks/useRulesCatalog';
import type { RuleCategoryResponse } from '@/lib/rules-types';
import type { DrillDownFilter } from '../RulesCatalogPage';

interface Props {
  onDrillDown: (filter: DrillDownFilter) => void;
}

export default function CategoriesTab({ onDrillDown }: Props) {
  const { data: categories = [], isLoading } = useRuleCategories();
  const createCategory = useCreateCategory();
  const updateCategory = useUpdateCategory();
  const deleteCategory = useDeleteCategory();

  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<RuleCategoryResponse | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<RuleCategoryResponse | null>(null);

  // Form state
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [module, setModule] = useState('');
  const [description, setDescription] = useState('');
  const [order, setOrder] = useState(0);
  const [active, setActive] = useState(true);

  useEffect(() => {
    if (editing) {
      setCode(editing.category_code);
      setName(editing.category_name);
      setModule(editing.module ?? '');
      setDescription(editing.description ?? '');
      setOrder(editing.display_order);
      setActive(editing.is_active);
    } else {
      setCode(''); setName(''); setModule('DASM'); setDescription('');
      setOrder(categories.length + 1); setActive(true);
    }
  }, [editing, formOpen, categories.length]);

  const handleSubmit = () => {
    if (editing) {
      updateCategory.mutate({ id: editing.id, data: {
        category_name: name, module: module || undefined, description: description || undefined,
        display_order: order, is_active: active,
      }}, { onSuccess: () => { setFormOpen(false); setEditing(null); } });
    } else {
      createCategory.mutate({
        category_code: code, category_name: name, module: module || undefined,
        description: description || undefined, display_order: order, is_active: active,
      }, { onSuccess: () => { setFormOpen(false); } });
    }
  };

  const handleToggleActive = (cat: RuleCategoryResponse) => {
    updateCategory.mutate({ id: cat.id, data: { is_active: !cat.is_active } });
  };

  const handleViewRules = (cat: RuleCategoryResponse) => {
    onDrillDown({ category_id: cat.id, category_name: cat.category_name });
  };

  const isPending = createCategory.isPending || updateCategory.isPending;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold">Rule Categories</h3>
          <p className="text-xs text-muted-foreground">
            Organize rules into logical groups. Click a category's rule count to drill down.
          </p>
        </div>
        <Button size="sm" onClick={() => { setEditing(null); setFormOpen(true); }}>
          <Plus className="w-3.5 h-3.5 mr-1" /> Add Category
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
                <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Module</th>
                <th className="text-center text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Order</th>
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
              ) : categories.length === 0 ? (
                <tr>
                  <td colSpan={8} className="text-center py-8 text-sm text-muted-foreground">
                    No categories yet. Add one to organize your rules.
                  </td>
                </tr>
              ) : (
                [...categories].sort((a, b) => a.display_order - b.display_order).map(cat => (
                  <tr key={cat.id} className="border-b border-border/50 hover:bg-muted/20 transition-colors">
                    <td className="px-3 py-2"><span className="font-mono text-xs">{cat.category_code}</span></td>
                    <td className="px-3 py-2"><span className="text-xs font-medium">{cat.category_name}</span></td>
                    <td className="px-3 py-2">
                      <span className="text-xs text-muted-foreground line-clamp-1">
                        {cat.description ?? '—'}
                      </span>
                    </td>
                    <td className="px-3 py-2">
                      {cat.module && <Badge variant="outline" className="text-[10px]">{cat.module}</Badge>}
                    </td>
                    <td className="px-3 py-2 text-center"><span className="text-xs">{cat.display_order}</span></td>
                    <td className="px-3 py-2 text-center">
                      <button
                        onClick={() => handleViewRules(cat)}
                        className="inline-flex items-center gap-1 hover:underline cursor-pointer"
                        title={`View ${cat.rule_count ?? 0} rules in ${cat.category_name}`}
                      >
                        <Badge variant="secondary" className="text-[10px] cursor-pointer hover:bg-primary/20">
                          {cat.rule_count ?? 0}
                        </Badge>
                      </button>
                    </td>
                    <td className="px-3 py-2 text-center">
                      <Switch checked={cat.is_active} onCheckedChange={() => handleToggleActive(cat)} />
                    </td>
                    <td className="px-3 py-2 text-right">
                      <div className="flex gap-1 justify-end">
                        <Button size="icon" variant="ghost" className="h-7 w-7"
                          title="View rules in this category"
                          onClick={() => handleViewRules(cat)}>
                          <Eye className="w-3 h-3" />
                        </Button>
                        <Button size="icon" variant="ghost" className="h-7 w-7"
                          onClick={() => { setEditing(cat); setFormOpen(true); }}>
                          <Pencil className="w-3 h-3" />
                        </Button>
                        <Button size="icon" variant="ghost" className="h-7 w-7 text-destructive"
                          onClick={() => setDeleteTarget(cat)}>
                          <Trash2 className="w-3 h-3" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </CardContent>
      </Card>

      {/* Form Dialog */}
      <Dialog open={formOpen} onOpenChange={(open) => { setFormOpen(open); if (!open) setEditing(null); }}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>{editing ? 'Edit Category' : 'Add Category'}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3">
            <div>
              <Label className="text-xs">Category Code</Label>
              <Input className="h-8 text-xs mt-1 font-mono" value={code}
                onChange={(e) => setCode(e.target.value)} placeholder="DC_ADDR" disabled={!!editing} />
            </div>
            <div>
              <Label className="text-xs">Category Name</Label>
              <Input className="h-8 text-xs mt-1" value={name}
                onChange={(e) => setName(e.target.value)} placeholder="Address Normalization" />
            </div>
            <div>
              <Label className="text-xs">Module</Label>
              <Input className="h-8 text-xs mt-1" value={module}
                onChange={(e) => setModule(e.target.value)} placeholder="DASM" />
            </div>
            <div>
              <Label className="text-xs">Description</Label>
              <Textarea className="text-xs mt-1" rows={2} value={description}
                onChange={(e) => setDescription(e.target.value)} />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label className="text-xs">Display Order</Label>
                <Input type="number" className="h-8 text-xs mt-1" value={order}
                  onChange={(e) => setOrder(Number(e.target.value))} />
              </div>
              <div className="flex items-end gap-2 pb-0.5">
                <Switch checked={active} onCheckedChange={setActive} />
                <Label className="text-xs">Active</Label>
              </div>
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
            <AlertDialogTitle>Delete Category</AlertDialogTitle>
            <AlertDialogDescription>
              Delete <strong>{deleteTarget?.category_code}</strong> — {deleteTarget?.category_name}?
              Rules in this category will need reassignment.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction className="bg-destructive text-destructive-foreground"
              onClick={() => { if (deleteTarget) deleteCategory.mutate(deleteTarget.id, { onSuccess: () => setDeleteTarget(null) }); }}>
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
