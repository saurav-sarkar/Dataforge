// ============================================================================
// Rule Detail Sheet — right-side slide-out panel
// ============================================================================

import { Sheet, SheetContent, SheetHeader, SheetTitle } from '@/components/ui/sheet';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';
import { Pencil, Copy, X } from 'lucide-react';
import { useRule, useCloneRule } from '@/hooks/useRulesCatalog';
import { RULE_STATUS_CONFIG, RULE_TYPE_CONFIG, SCOPE_TYPE_CONFIG } from '@/lib/rules-types';
import type { RuleResponse } from '@/lib/rules-types';

interface Props {
  ruleId: string | null;
  onClose: () => void;
  onEdit: (rule: RuleResponse) => void;
}

export default function RuleDetailSheet({ ruleId, onClose, onEdit }: Props) {
  const { data: rule, isLoading } = useRule(ruleId ?? undefined);
  const cloneRule = useCloneRule();

  if (!ruleId) return null;

  const statusCfg = rule ? RULE_STATUS_CONFIG[rule.status] : null;
  const typeCfg = rule ? RULE_TYPE_CONFIG[rule.rule_type] : null;

  return (
    <Sheet open={!!ruleId} onOpenChange={(open) => { if (!open) onClose(); }}>
      <SheetContent className="w-[50vw] sm:max-w-[50vw] overflow-y-auto">
        <SheetHeader className="pb-4">
          {isLoading ? (
            <div className="h-6 w-48 bg-muted animate-pulse rounded" />
          ) : rule ? (
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs text-muted-foreground">{rule.rule_code}</span>
                {statusCfg && (
                  <Badge variant="outline" style={{ borderColor: statusCfg.color, color: statusCfg.color }}>
                    {statusCfg.label}
                  </Badge>
                )}
              </div>
              <SheetTitle className="text-lg">{rule.rule_name}</SheetTitle>
              <div className="flex gap-2">
                <Button size="sm" variant="outline" onClick={() => onEdit(rule)}>
                  <Pencil className="w-3 h-3 mr-1" /> Edit
                </Button>
                <Button size="sm" variant="outline"
                  onClick={() => cloneRule.mutate(rule.id)}
                  disabled={cloneRule.isPending}>
                  <Copy className="w-3 h-3 mr-1" /> Clone
                </Button>
                <Button size="sm" variant="ghost" onClick={onClose}>
                  <X className="w-3 h-3" />
                </Button>
              </div>
            </div>
          ) : null}
        </SheetHeader>

        {rule && (
          <div className="space-y-5 pt-2">
            {/* Overview */}
            <section>
              <h4 className="text-xs font-semibold uppercase text-muted-foreground mb-2">Overview</h4>
              <p className="text-sm">{rule.description}</p>
              {rule.reason && (
                <p className="text-xs text-muted-foreground mt-2">
                  <span className="font-medium">Reason:</span> {rule.reason}
                </p>
              )}
              <div className="flex gap-2 mt-3">
                {typeCfg && (
                  <Badge variant="secondary" style={{ backgroundColor: typeCfg.color + '20', color: typeCfg.color }}>
                    {typeCfg.label}
                  </Badge>
                )}
                <Badge variant="outline">Priority: {rule.priority}</Badge>
                <Badge variant="outline">v{rule.version}</Badge>
                {rule.is_blocking && <Badge variant="destructive">Blocking</Badge>}
              </div>
            </section>

            <Separator />

            {/* Examples */}
            {(rule.example_before || rule.example_after) && (
              <>
                <section>
                  <h4 className="text-xs font-semibold uppercase text-muted-foreground mb-2">Examples</h4>
                  <div className="grid grid-cols-2 gap-3">
                    {rule.example_before && (
                      <Card>
                        <CardContent className="p-3">
                          <p className="text-[10px] font-semibold uppercase text-muted-foreground mb-1">Before</p>
                          <pre className="text-xs font-mono whitespace-pre-wrap bg-destructive/5 p-2 rounded">
                            {rule.example_before}
                          </pre>
                        </CardContent>
                      </Card>
                    )}
                    {rule.example_after && (
                      <Card>
                        <CardContent className="p-3">
                          <p className="text-[10px] font-semibold uppercase text-muted-foreground mb-1">After</p>
                          <pre className="text-xs font-mono whitespace-pre-wrap bg-emerald-500/5 p-2 rounded">
                            {rule.example_after}
                          </pre>
                        </CardContent>
                      </Card>
                    )}
                  </div>
                </section>
                <Separator />
              </>
            )}

            {/* Configuration */}
            {rule.rule_definition && Object.keys(rule.rule_definition).length > 0 && (
              <>
                <section>
                  <h4 className="text-xs font-semibold uppercase text-muted-foreground mb-2">Rule Definition</h4>
                  <pre className="text-xs font-mono bg-muted/50 p-3 rounded overflow-x-auto max-h-48">
                    {JSON.stringify(rule.rule_definition, null, 2)}
                  </pre>
                </section>
                <Separator />
              </>
            )}

            {/* Metadata */}
            <section>
              <h4 className="text-xs font-semibold uppercase text-muted-foreground mb-2">Metadata</h4>
              <div className="grid grid-cols-2 gap-y-2 text-xs">
                <div>
                  <span className="text-muted-foreground">Category:</span>{' '}
                  <span className="font-medium">{rule.category?.category_name ?? '—'}</span>
                </div>
                <div>
                  <span className="text-muted-foreground">Scope:</span>{' '}
                  {rule.scope ? (
                    <Badge variant="outline" className="text-[10px]"
                      style={{ borderColor: SCOPE_TYPE_CONFIG[rule.scope.scope_type]?.color }}>
                      {rule.scope.scope_name}
                    </Badge>
                  ) : '—'}
                </div>
                <div>
                  <span className="text-muted-foreground">Execution Order:</span>{' '}
                  <span className="font-medium">{rule.execution_order}</span>
                </div>
                <div>
                  <span className="text-muted-foreground">Blocking:</span>{' '}
                  <span className="font-medium">{rule.is_blocking ? 'Yes' : 'No'}</span>
                </div>
                {rule.business_owner && (
                  <div>
                    <span className="text-muted-foreground">Business Owner:</span>{' '}
                    <span className="font-medium">{rule.business_owner}</span>
                  </div>
                )}
                {rule.technical_owner && (
                  <div>
                    <span className="text-muted-foreground">Technical Owner:</span>{' '}
                    <span className="font-medium">{rule.technical_owner}</span>
                  </div>
                )}
              </div>
              {rule.tags && rule.tags.length > 0 && (
                <div className="flex gap-1 flex-wrap mt-2">
                  {rule.tags.map(tag => (
                    <Badge key={tag} variant="secondary" className="text-[10px]">{tag}</Badge>
                  ))}
                </div>
              )}
            </section>

            <Separator />

            {/* Execution Stats */}
            {(rule.execution_count != null || rule.success_rate != null) && (
              <section>
                <h4 className="text-xs font-semibold uppercase text-muted-foreground mb-2">Execution Stats</h4>
                <div className="grid grid-cols-2 gap-3">
                  <Card>
                    <CardContent className="p-3 text-center">
                      <p className="text-2xl font-bold">{rule.execution_count ?? 0}</p>
                      <p className="text-[10px] text-muted-foreground">Executions</p>
                    </CardContent>
                  </Card>
                  <Card>
                    <CardContent className="p-3 text-center">
                      <p className="text-2xl font-bold">
                        {rule.success_rate != null ? `${(Number(rule.success_rate) * 100).toFixed(1)}%` : '—'}
                      </p>
                      <p className="text-[10px] text-muted-foreground">Success Rate</p>
                    </CardContent>
                  </Card>
                </div>
              </section>
            )}

            {/* Timestamps */}
            <section className="text-[10px] text-muted-foreground space-y-0.5">
              <p>Created: {new Date(rule.created_at).toLocaleString()}</p>
              <p>Updated: {new Date(rule.updated_at).toLocaleString()}</p>
            </section>
          </div>
        )}
      </SheetContent>
    </Sheet>
  );
}
