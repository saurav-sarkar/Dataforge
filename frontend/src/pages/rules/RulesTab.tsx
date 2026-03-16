// ============================================================================
// Rules Tab — main rules list with filters, drill-down support, full DB fields
// Accepts drillDown prop from parent for category/scope pre-filtering
// ============================================================================

import { useState, useCallback, useMemo, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import {
  Tooltip, TooltipContent, TooltipProvider, TooltipTrigger,
} from '@/components/ui/tooltip';
import { Plus, MoreHorizontal, Search, Copy, Trash2, Pencil, X, FolderTree, Globe, FileText, Tag } from 'lucide-react';
import { useRules, useDeleteRule, useCloneRule, useRuleCategories, useRuleScopes, useHandlerCoverage } from '@/hooks/useRulesCatalog';
import {
  RULE_STATUS_CONFIG, RULE_TYPE_CONFIG, SCOPE_TYPE_CONFIG,
} from '@/lib/rules-types';
import type { RuleResponse, RuleStatus, RuleType, RuleListParams } from '@/lib/rules-types';
import type { DrillDownFilter } from '../RulesCatalogPage';
import RuleFormDialog from './RuleFormDialog';
import RuleDetailSheet from './RuleDetailSheet';

const PAGE_SIZE = 25;
const __ALL = '__all__';

interface Props {
  drillDown?: DrillDownFilter | null;
  onClearDrillDown?: () => void;
}

export default function RulesTab({ drillDown, onClearDrillDown }: Props) {
  // Filters
  const [search, setSearch] = useState('');
  const [filterCategory, setFilterCategory] = useState(__ALL);
  const [filterScope, setFilterScope] = useState(__ALL);
  const [filterStatus, setFilterStatus] = useState(__ALL);
  const [filterType, setFilterType] = useState(__ALL);
  const [page, setPage] = useState(0);

  // Apply drill-down filter from parent
  useEffect(() => {
    if (drillDown) {
      if (drillDown.category_id) {
        setFilterCategory(drillDown.category_id);
        setFilterScope(__ALL);
      }
      if (drillDown.scope_id) {
        setFilterScope(drillDown.scope_id);
        setFilterCategory(__ALL);
      }
      setPage(0);
    }
  }, [drillDown]);

  // Dialog / Sheet state
  const [formOpen, setFormOpen] = useState(false);
  const [editingRule, setEditingRule] = useState<RuleResponse | null>(null);
  const [detailRuleId, setDetailRuleId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<RuleResponse | null>(null);

  // Reference data
  const { data: categories = [] } = useRuleCategories();
  const { data: scopes = [] } = useRuleScopes();
  const { data: handlerCoverage } = useHandlerCoverage();
  const implementedTypes = useMemo(
    () => new Set(handlerCoverage?.registered_handler_types ?? []),
    [handlerCoverage]
  );

  // Resolve mapping module filter to category IDs
  const mappingCategoryIds = useMemo(
    () => categories.filter(c => c.module === 'MAPPING').map(c => c.id),
    [categories],
  );

  // Build query params
  const params = useMemo<RuleListParams>(() => {
    let categoryFilter: string | undefined;
    if (filterCategory === '__mapping__') {
      // Use first mapping category; server filters by single category_id
      categoryFilter = mappingCategoryIds[0];
    } else if (filterCategory !== __ALL) {
      categoryFilter = filterCategory;
    }
    return {
      ...(search ? { search } : {}),
      ...(categoryFilter ? { category_id: categoryFilter } : {}),
      ...(filterScope !== __ALL ? { scope_id: filterScope } : {}),
      ...(filterStatus !== __ALL ? { status: filterStatus as RuleStatus } : {}),
      ...(filterType !== __ALL ? { rule_type: filterType as RuleType } : {}),
      skip: page * PAGE_SIZE,
      limit: PAGE_SIZE,
    };
  }, [search, filterCategory, filterScope, filterStatus, filterType, page, mappingCategoryIds]);

  const { data, isLoading } = useRules(params);
  // When mapping filter is active with multiple MAP_ categories, post-filter client-side
  const rawRules = data?.items ?? [];
  const rules = filterCategory === '__mapping__' && mappingCategoryIds.length > 1
    ? rawRules.filter(r => mappingCategoryIds.includes(r.category_id))
    : rawRules;
  const total = filterCategory === '__mapping__' && mappingCategoryIds.length > 1
    ? rules.length
    : (data?.total ?? 0);
  const totalPages = Math.ceil(total / PAGE_SIZE);

  const deleteRule = useDeleteRule();
  const cloneRule = useCloneRule();

  const handleEdit = useCallback((rule: RuleResponse) => {
    setEditingRule(rule);
    setFormOpen(true);
  }, []);

  const handleCreate = useCallback(() => {
    setEditingRule(null);
    setFormOpen(true);
  }, []);

  const handleDelete = useCallback(() => {
    if (deleteTarget) {
      deleteRule.mutate(deleteTarget.id, { onSuccess: () => setDeleteTarget(null) });
    }
  }, [deleteTarget, deleteRule]);

  const handleClearFilter = useCallback(() => {
    setFilterCategory(__ALL);
    setFilterScope(__ALL);
    setPage(0);
    onClearDrillDown?.();
  }, [onClearDrillDown]);

  // Category / scope lookup maps
  const catMap = useMemo(() => new Map(categories.map(c => [c.id, c])), [categories]);
  const scopeMap = useMemo(() => new Map(scopes.map(s => [s.id, s])), [scopes]);

  // Determine active drill-down label
  const drillDownLabel = drillDown?.category_name
    ? `Category: ${drillDown.category_name}`
    : drillDown?.scope_name
      ? `Scope: ${drillDown.scope_name}`
      : null;

  return (
    <div className="space-y-4">
      {/* Drill-down breadcrumb banner */}
      {drillDownLabel && (
        <div className="flex items-center gap-2 px-3 py-2 bg-primary/5 border border-primary/20 rounded-md">
          {drillDown?.category_name
            ? <FolderTree className="w-3.5 h-3.5 text-primary" />
            : <Globe className="w-3.5 h-3.5 text-primary" />
          }
          <span className="text-xs font-medium text-primary">
            Showing rules for {drillDownLabel}
          </span>
          <span className="text-xs text-muted-foreground">({total} rules)</span>
          <Button size="sm" variant="ghost" className="h-6 px-2 ml-auto text-xs"
            onClick={handleClearFilter}>
            <X className="w-3 h-3 mr-1" /> Clear Filter
          </Button>
        </div>
      )}

      {/* Toolbar */}
      <div className="flex items-center gap-2 flex-wrap">
        <div className="relative flex-1 min-w-[200px] max-w-sm">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
          <Input className="h-8 text-xs pl-8" placeholder="Search rules..."
            value={search} onChange={(e) => { setSearch(e.target.value); setPage(0); }} />
        </div>

        <Select value={filterCategory} onValueChange={(v) => { setFilterCategory(v); setPage(0); }}>
          <SelectTrigger className="h-8 text-xs w-[160px]"><SelectValue placeholder="Category" /></SelectTrigger>
          <SelectContent>
            <SelectItem value={__ALL}>All Categories</SelectItem>
            <SelectItem value="__mapping__">Mapping (MAP_*)</SelectItem>
            {categories.map(c => (
              <SelectItem key={c.id} value={c.id}>{c.category_name}</SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={filterScope} onValueChange={(v) => { setFilterScope(v); setPage(0); }}>
          <SelectTrigger className="h-8 text-xs w-[140px]"><SelectValue placeholder="Scope" /></SelectTrigger>
          <SelectContent>
            <SelectItem value={__ALL}>All Scopes</SelectItem>
            {scopes.map(s => (
              <SelectItem key={s.id} value={s.id}>{s.scope_name}</SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={filterStatus} onValueChange={(v) => { setFilterStatus(v); setPage(0); }}>
          <SelectTrigger className="h-8 text-xs w-[130px]"><SelectValue placeholder="Status" /></SelectTrigger>
          <SelectContent>
            <SelectItem value={__ALL}>All Statuses</SelectItem>
            {(Object.keys(RULE_STATUS_CONFIG) as RuleStatus[]).map(s => (
              <SelectItem key={s} value={s}>{RULE_STATUS_CONFIG[s].label}</SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={filterType} onValueChange={(v) => { setFilterType(v); setPage(0); }}>
          <SelectTrigger className="h-8 text-xs w-[130px]"><SelectValue placeholder="Type" /></SelectTrigger>
          <SelectContent>
            <SelectItem value={__ALL}>All Types</SelectItem>
            {(Object.keys(RULE_TYPE_CONFIG) as RuleType[]).map(t => (
              <SelectItem key={t} value={t}>{RULE_TYPE_CONFIG[t].label}</SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Button size="sm" onClick={handleCreate}>
          <Plus className="w-3.5 h-3.5 mr-1" /> Create Rule
        </Button>
      </div>

      {/* Table */}
      <Card>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-border bg-muted/30">
                  <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2 whitespace-nowrap">Rule Code</th>
                  <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2 min-w-[180px]">Name</th>
                  <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2 min-w-[200px]">Description</th>
                  <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Category</th>
                  <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Scope</th>
                  <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Type</th>
                  <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Status</th>
                  <th className="text-center text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2 whitespace-nowrap">Priority</th>
                  <th className="text-center text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2 whitespace-nowrap">Exec Order</th>
                  <th className="text-center text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Info</th>
                  <th className="text-right text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2 w-12"></th>
                </tr>
              </thead>
              <tbody>
                {isLoading ? (
                  Array.from({ length: 5 }).map((_, i) => (
                    <tr key={i} className="border-b border-border/50">
                      <td colSpan={11} className="px-3 py-3">
                        <div className="h-4 bg-muted animate-pulse rounded w-full" />
                      </td>
                    </tr>
                  ))
                ) : rules.length === 0 ? (
                  <tr>
                    <td colSpan={11} className="text-center py-12 text-sm text-muted-foreground">
                      No rules found. {drillDownLabel ? 'Try clearing the filter.' : 'Create your first rule to get started.'}
                    </td>
                  </tr>
                ) : (
                  rules.map(rule => {
                    const cat = catMap.get(rule.category_id);
                    const scope = scopeMap.get(rule.scope_id);
                    const stCfg = RULE_STATUS_CONFIG[rule.status];
                    const tpCfg = RULE_TYPE_CONFIG[rule.rule_type];
                    const scCfg = scope ? SCOPE_TYPE_CONFIG[scope.scope_type] : null;
                    const hasExamples = !!(rule.example_before || rule.example_after);
                    const hasTags = rule.tags && rule.tags.length > 0;
                    const handlerType = typeof rule.rule_definition?.type === 'string' ? rule.rule_definition.type : '';
                    const isHandlerImplemented = handlerType ? implementedTypes.has(handlerType) : false;

                    return (
                      <tr key={rule.id}
                        className="border-b border-border/50 hover:bg-muted/20 cursor-pointer transition-colors"
                        onClick={() => setDetailRuleId(rule.id)}>
                        <td className="px-3 py-2">
                          <span className="font-mono text-xs font-medium whitespace-nowrap">{rule.rule_code}</span>
                        </td>
                        <td className="px-3 py-2">
                          <span className="text-xs font-medium">{rule.rule_name}</span>
                        </td>
                        <td className="px-3 py-2">
                          <span className="text-xs text-muted-foreground line-clamp-2">
                            {rule.description}
                          </span>
                        </td>
                        <td className="px-3 py-2">
                          {cat && <Badge variant="outline" className="text-[10px] whitespace-nowrap">{cat.category_name}</Badge>}
                        </td>
                        <td className="px-3 py-2">
                          {scope && (
                            <Badge variant="outline" className="text-[10px] whitespace-nowrap"
                              style={{ borderColor: scCfg?.color, color: scCfg?.color }}>
                              {scope.scope_name}
                            </Badge>
                          )}
                        </td>
                        <td className="px-3 py-2">
                          <Badge variant="secondary" className="text-[10px]"
                            style={{ backgroundColor: (tpCfg?.color ?? '#888') + '20', color: tpCfg?.color }}>
                            {tpCfg?.label ?? rule.rule_type}
                          </Badge>
                        </td>
                        <td className="px-3 py-2">
                          <Badge variant="outline" className="text-[10px]"
                            style={{ borderColor: stCfg?.color, color: stCfg?.color }}>
                            {stCfg?.label ?? rule.status}
                          </Badge>
                        </td>
                        <td className="px-3 py-2 text-center">
                          <span className="text-xs font-medium">{rule.priority}</span>
                        </td>
                        <td className="px-3 py-2 text-center">
                          <span className="text-xs text-muted-foreground">{rule.execution_order}</span>
                        </td>
                        <td className="px-3 py-2 text-center" onClick={(e) => e.stopPropagation()}>
                          <TooltipProvider delayDuration={200}>
                            <div className="flex items-center gap-0.5 justify-center">
                              {hasExamples && (
                                <Tooltip>
                                  <TooltipTrigger>
                                    <FileText className="w-3 h-3 text-blue-500" />
                                  </TooltipTrigger>
                                  <TooltipContent side="top" className="max-w-xs">
                                    <p className="text-[10px] font-semibold mb-1">Before / After Example</p>
                                    {rule.example_before && (
                                      <p className="text-[10px]"><span className="text-destructive">Before:</span> {rule.example_before}</p>
                                    )}
                                    {rule.example_after && (
                                      <p className="text-[10px]"><span className="text-emerald-600">After:</span> {rule.example_after}</p>
                                    )}
                                  </TooltipContent>
                                </Tooltip>
                              )}
                              {hasTags && (
                                <Tooltip>
                                  <TooltipTrigger>
                                    <Tag className="w-3 h-3 text-orange-500" />
                                  </TooltipTrigger>
                                  <TooltipContent side="top">
                                    <p className="text-[10px]">{rule.tags!.join(', ')}</p>
                                  </TooltipContent>
                                </Tooltip>
                              )}
                              {rule.is_blocking && (
                                <Tooltip>
                                  <TooltipTrigger>
                                    <Badge variant="destructive" className="text-[8px] px-1 h-4">BLK</Badge>
                                  </TooltipTrigger>
                                  <TooltipContent side="top">
                                    <p className="text-[10px]">Blocking rule — stops execution on failure</p>
                                  </TooltipContent>
                                </Tooltip>
                              )}
                              {handlerType && (
                                <Tooltip>
                                  <TooltipTrigger>
                                    <Badge variant="outline" className="text-[8px] px-1 h-4"
                                      style={{
                                        borderColor: isHandlerImplemented ? '#4caf50' : '#ff9800',
                                        color: isHandlerImplemented ? '#4caf50' : '#ff9800',
                                      }}>
                                      {isHandlerImplemented ? 'IMPL' : 'PEND'}
                                    </Badge>
                                  </TooltipTrigger>
                                  <TooltipContent side="top">
                                    <p className="text-[10px]">
                                      Handler: <span className="font-mono">{handlerType}</span>
                                      {' — '}
                                      {isHandlerImplemented ? 'Implemented' : 'Pending implementation'}
                                    </p>
                                  </TooltipContent>
                                </Tooltip>
                              )}
                            </div>
                          </TooltipProvider>
                        </td>
                        <td className="px-3 py-2 text-right" onClick={(e) => e.stopPropagation()}>
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button size="icon" variant="ghost" className="h-7 w-7">
                                <MoreHorizontal className="w-3.5 h-3.5" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              <DropdownMenuItem onClick={() => handleEdit(rule)}>
                                <Pencil className="w-3 h-3 mr-2" /> Edit
                              </DropdownMenuItem>
                              <DropdownMenuItem onClick={() => cloneRule.mutate(rule.id)}>
                                <Copy className="w-3 h-3 mr-2" /> Clone
                              </DropdownMenuItem>
                              <DropdownMenuItem className="text-destructive" onClick={() => setDeleteTarget(rule)}>
                                <Trash2 className="w-3 h-3 mr-2" /> Delete
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between text-xs text-muted-foreground">
          <span>
            Showing {page * PAGE_SIZE + 1}–{Math.min((page + 1) * PAGE_SIZE, total)} of {total}
          </span>
          <div className="flex gap-1">
            <Button size="sm" variant="outline" disabled={page === 0}
              onClick={() => setPage(p => p - 1)}>Previous</Button>
            <Button size="sm" variant="outline" disabled={page >= totalPages - 1}
              onClick={() => setPage(p => p + 1)}>Next</Button>
          </div>
        </div>
      )}

      {/* Detail Sheet */}
      <RuleDetailSheet ruleId={detailRuleId} onClose={() => setDetailRuleId(null)} onEdit={handleEdit} />

      {/* Form Dialog */}
      <RuleFormDialog open={formOpen} onOpenChange={setFormOpen} rule={editingRule} />

      {/* Delete Confirmation */}
      <AlertDialog open={!!deleteTarget} onOpenChange={(open) => { if (!open) setDeleteTarget(null); }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Rule</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete <strong>{deleteTarget?.rule_code}</strong> — {deleteTarget?.rule_name}?
              This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDelete} className="bg-destructive text-destructive-foreground">
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
