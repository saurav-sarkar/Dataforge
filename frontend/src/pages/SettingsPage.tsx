// ============================================================================
// DataForge AI — SettingsPage.tsx
// Global Platform Settings — Two-panel layout with category sidebar
// ============================================================================

import { useState, useEffect, useCallback } from 'react';
import {
  Settings, Users, Database, HardDrive, Wifi,
  Lock, FileUp, Cog, MapPin, Bell, Activity, Globe,
  Brain, BookOpen, Save, Loader2, CheckCircle2, Eye, EyeOff,
  ChevronDown, ChevronRight, LayoutTemplate, MessageSquare, Radar, BarChart3, Link2,
} from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Switch } from '@/components/ui/switch';
import { Separator } from '@/components/ui/separator';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';

import UsersRolesSection from '@/pages/settings/UsersRolesSection';
import ERPConfigSection from '@/pages/settings/ERPConfigSection';
import TeamsConfigSection from '@/pages/settings/TeamsConfigSection';
import QualificationRulesSection from '@/pages/settings/QualificationRulesSection';
import ColumnAliasSection from '@/pages/settings/ColumnAliasSection';
import {
  useSettingsCategory, useUpdateSettingsCategory,
} from '@/hooks/useProjectData';

import type { SystemSettingResponse } from '@/lib/project-types';

// ─── Section Definitions ─────────────────────────────────────────────────────

interface SettingSection {
  key: string;
  label: string;
  description: string;
  icon: React.ElementType;
  isComponent?: boolean; // true = render a custom component, not settings form
}

interface SettingGroup {
  title: string;
  colorClass: string; // Tailwind text color for the group label
  sections: SettingSection[];
}

const SETTING_GROUPS: SettingGroup[] = [
  {
    title: 'Platform',
    colorClass: 'text-blue-500',
    sections: [
      { key: 'general', label: 'General', description: 'App environment, logging, debug mode', icon: Settings },
      { key: 'database', label: 'Database', description: 'PostgreSQL connection & pool settings', icon: Database },
      { key: 'object_storage', label: 'Object Storage', description: 'MinIO / S3 buckets & endpoints', icon: HardDrive },
      { key: 'cache_queue', label: 'Cache & Queue', description: 'Redis & Celery broker config', icon: Cog },
      { key: 'network', label: 'Network', description: 'CORS, proxy, allowed origins', icon: Globe },
    ],
  },
  {
    title: 'Security & Access',
    colorClass: 'text-emerald-500',
    sections: [
      { key: 'authentication', label: 'Authentication', description: 'JWT tokens, encryption keys', icon: Lock },
      { key: 'users_roles', label: 'Users & Roles', description: 'User accounts, RBAC & role matrix', icon: Users, isComponent: true },
    ],
  },
  {
    title: 'Processing',
    colorClass: 'text-amber-500',
    sections: [
      { key: 'file_processing', label: 'File Processing', description: 'Upload limits, chunk sizes', icon: FileUp },
      { key: 'workers_tasks', label: 'Workers & Tasks', description: 'Celery concurrency & timeouts', icon: Activity },
      { key: 'address_validation', label: 'Address Validation', description: 'OSM Nominatim geocoding defaults', icon: MapPin },
    ],
  },
  {
    title: 'Integrations & Intelligence',
    colorClass: 'text-purple-500',
    sections: [
      { key: 'erp_systems', label: 'ERP Configuration', description: 'ERP systems, modules & entity types', icon: Wifi, isComponent: true },
      { key: 'teams_integration', label: 'Microsoft Teams', description: 'Teams connection, user sync, role mapping & channels', icon: MessageSquare, isComponent: true },
      { key: 'oracle_discovery', label: 'Oracle Discovery', description: 'REST API version & endpoint discovery defaults', icon: Radar },
      { key: 'ai_gateway', label: 'AI Gateway', description: 'AI providers & virtual keys', icon: Brain },
      { key: 'notifications', label: 'Notifications', description: 'Slack webhooks, email alerts', icon: Bell },
      { key: 'monitoring', label: 'Monitoring', description: 'Prometheus, Grafana & ELK', icon: Activity },
    ],
  },
  {
    title: 'Rules Engine',
    colorClass: 'text-red-500',
    sections: [
      { key: 'rules_catalog', label: 'Rules Catalog', description: 'Define, version & categorize global rules', icon: BookOpen, isComponent: true },
      { key: 'rule_templates', label: 'Rule Templates', description: 'Reusable rule groups & presets', icon: LayoutTemplate, isComponent: true },
      { key: 'qualification_rules', label: 'Qualification Rules', description: 'Scoring dimensions & weights per entity', icon: BarChart3, isComponent: true },
      { key: 'column_aliases', label: 'Column Aliases', description: 'Column name equivalence groups for D2 scoring', icon: Link2, isComponent: true },
    ],
  },
];

// Flatten for lookups
const ALL_SECTIONS = SETTING_GROUPS.flatMap(g => g.sections);

// ═══════════════════════════════════════════════════════════════════════════
// Settings Form Section — renders editable form from system_settings API
// ═══════════════════════════════════════════════════════════════════════════

function SettingsFormSection({ categoryKey }: { categoryKey: string }) {
  const { data, isLoading, isError } = useSettingsCategory(categoryKey);
  const updateMutation = useUpdateSettingsCategory();
  const [values, setValues] = useState<Record<string, string>>({});
  const [revealedSecrets, setRevealedSecrets] = useState<Set<string>>(new Set());
  const [saved, setSaved] = useState(false);

  // Initialize form values when data loads
  useEffect(() => {
    if (data?.settings) {
      const init: Record<string, string> = {};
      data.settings.forEach((s: SystemSettingResponse) => {
        init[s.setting_key] = s.setting_value ?? '';
      });
      setValues(init);
      setSaved(false);
    }
  }, [data]);

  const handleChange = useCallback((key: string, val: string) => {
    setValues(prev => ({ ...prev, [key]: val }));
    setSaved(false);
  }, []);

  const handleSave = useCallback(() => {
    updateMutation.mutate(
      { category: categoryKey, data: { settings: values } },
      { onSuccess: () => { setSaved(true); setTimeout(() => setSaved(false), 3000); } }
    );
  }, [categoryKey, values, updateMutation]);

  const toggleSecret = useCallback((key: string) => {
    setRevealedSecrets(prev => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key); else next.add(key);
      return next;
    });
  }, []);

  if (isLoading) return (
    <div className="space-y-4">
      {Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-14 w-full" />)}
    </div>
  );

  if (isError || !data?.settings) return (
    <Card className="p-6">
      <p className="text-muted-foreground text-sm">
        No settings found for category <code className="text-xs bg-muted px-1.5 py-0.5 rounded">{categoryKey}</code>.
        Settings will appear here once seeded in the database.
      </p>
    </Card>
  );

  const settings = data.settings as SystemSettingResponse[];

  return (
    <div className="space-y-6">
      {/* Settings Rows */}
      <Card>
        <CardContent className="p-0 divide-y">
          {settings.map((s) => {
            const val = values[s.setting_key] ?? s.setting_value ?? '';
            const isSecret = s.is_secret;
            const isRevealed = revealedSecrets.has(s.setting_key);
            const selectOpts = s.select_options ? s.select_options.split(',').map(o => o.trim()) : [];
            const isBool = s.value_type === 'boolean' || val === 'true' || val === 'false';

            return (
              <div key={s.id} className="flex items-center gap-4 px-4 py-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <Label className="text-sm font-medium">{s.display_name || s.setting_key}</Label>
                    {!s.is_editable && <Badge variant="outline" className="text-[10px]">read-only</Badge>}
                    {isSecret && <Badge variant="secondary" className="text-[10px]">secret</Badge>}
                  </div>
                  {s.description && (
                    <p className="text-xs text-muted-foreground mt-0.5">{s.description}</p>
                  )}
                </div>

                <div className="w-64 shrink-0">
                  {isBool && s.is_editable ? (
                    <div className="flex items-center gap-2 justify-end">
                      <span className="text-xs text-muted-foreground">{val === 'true' ? 'Enabled' : 'Disabled'}</span>
                      <Switch
                        checked={val === 'true'}
                        onCheckedChange={(checked) => handleChange(s.setting_key, String(checked))}
                      />
                    </div>
                  ) : selectOpts.length > 0 && s.is_editable ? (
                    <Select value={val} onValueChange={(v) => handleChange(s.setting_key, v)}>
                      <SelectTrigger className="h-8 text-xs">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {selectOpts.map(o => <SelectItem key={o} value={o} className="text-xs">{o}</SelectItem>)}
                      </SelectContent>
                    </Select>
                  ) : isSecret ? (
                    <div className="flex gap-1">
                      <Input
                        type={isRevealed ? 'text' : 'password'}
                        value={isRevealed ? val : '••••••••••'}
                        onChange={(e) => handleChange(s.setting_key, e.target.value)}
                        disabled={!s.is_editable}
                        className="h-8 text-xs font-mono"
                      />
                      <Button variant="ghost" size="icon" className="h-8 w-8 shrink-0" onClick={() => toggleSecret(s.setting_key)}>
                        {isRevealed ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                      </Button>
                    </div>
                  ) : (
                    <Input
                      value={val}
                      onChange={(e) => handleChange(s.setting_key, e.target.value)}
                      disabled={!s.is_editable}
                      className="h-8 text-xs font-mono"
                    />
                  )}
                </div>
              </div>
            );
          })}
        </CardContent>
      </Card>

      {/* Save Bar */}
      <div className="flex items-center justify-between">
        <p className="text-xs text-muted-foreground">
          Some settings may require a container restart to take effect.
        </p>
        <div className="flex items-center gap-2">
          {saved && (
            <span className="flex items-center gap-1 text-xs text-emerald-600">
              <CheckCircle2 className="w-3.5 h-3.5" /> Saved
            </span>
          )}
          <Button size="sm" className="h-8 gap-1.5" onClick={handleSave} disabled={updateMutation.isPending}>
            {updateMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
            {updateMutation.isPending ? 'Saving…' : 'Save Changes'}
          </Button>
        </div>
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// Rules Catalog Placeholder (will be expanded in Phase 4)
// ═══════════════════════════════════════════════════════════════════════════

function RulesCatalogSection() {
  return (
    <div className="space-y-4">
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-sm">Global Rules Catalog</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground mb-4">
            Define and version rules that can be assigned to any project. Rules created here appear in
            Project Settings → Rules → "Assign from Catalog".
          </p>
          <div className="grid grid-cols-3 gap-3">
            {[
              { label: 'Address Rules', count: 12, color: 'bg-blue-500/10 text-blue-600' },
              { label: 'Data Quality', count: 8, color: 'bg-emerald-500/10 text-emerald-600' },
              { label: 'Name Standardization', count: 5, color: 'bg-amber-500/10 text-amber-600' },
              { label: 'Deduplication', count: 3, color: 'bg-purple-500/10 text-purple-600' },
              { label: 'Format Validation', count: 6, color: 'bg-red-500/10 text-red-600' },
              { label: 'Custom', count: 2, color: 'bg-gray-500/10 text-gray-600' },
            ].map(cat => (
              <Card key={cat.label} className="p-3">
                <p className="text-xs font-medium">{cat.label}</p>
                <p className="text-lg font-bold">{cat.count}</p>
                <Badge variant="outline" className={`text-[10px] ${cat.color}`}>rules</Badge>
              </Card>
            ))}
          </div>
          <p className="text-xs text-muted-foreground mt-4 italic">
            Full rules CRUD management coming in Phase 4. Currently read-only preview.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}

function RuleTemplatesSection() {
  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-sm">Rule Templates</CardTitle>
      </CardHeader>
      <CardContent>
        <p className="text-sm text-muted-foreground">
          Create reusable rule groups (presets) that can be bulk-assigned to new projects.
          Templates bundle related rules with pre-configured execution orders and mandatory flags.
        </p>
        <p className="text-xs text-muted-foreground mt-3 italic">
          Template management coming in Phase 4.
        </p>
      </CardContent>
    </Card>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// MAIN SETTINGS PAGE
// ═══════════════════════════════════════════════════════════════════════════

export default function SettingsPage() {
  const [activeSection, setActiveSection] = useState('users_roles');
  const [collapsedGroups, setCollapsedGroups] = useState<Set<string>>(new Set());

  const activeDef = ALL_SECTIONS.find(s => s.key === activeSection) || ALL_SECTIONS[0];
  const IconComp = activeDef.icon;

  const toggleGroup = useCallback((title: string) => {
    setCollapsedGroups(prev => {
      const next = new Set(prev);
      if (next.has(title)) next.delete(title); else next.add(title);
      return next;
    });
  }, []);

  // Determine which component to render based on the active section
  const renderContent = () => {
    if (activeSection === 'users_roles') return <UsersRolesSection />;
    if (activeSection === 'erp_systems') return <ERPConfigSection />;
    if (activeSection === 'teams_integration') return <TeamsConfigSection />;
    if (activeSection === 'rules_catalog') return <RulesCatalogSection />;
    if (activeSection === 'rule_templates') return <RuleTemplatesSection />;
    if (activeSection === 'qualification_rules') return <QualificationRulesSection />;
    if (activeSection === 'column_aliases') return <ColumnAliasSection />;
    return <SettingsFormSection key={activeSection} categoryKey={activeSection} />;
  };

  return (
    <div className="flex h-full">
      {/* ─── Left Sidebar ─────────────────────────── */}
      <div className="w-56 shrink-0 border-r border-border/60 bg-muted/30">
        <ScrollArea className="h-full">
          <div className="p-3">
            <h3 className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider px-2 mb-3">
              Global Configuration
            </h3>
            <nav className="space-y-1">
              {SETTING_GROUPS.map(group => {
                const isCollapsed = collapsedGroups.has(group.title);

                return (
                  <div key={group.title}>
                    {/* Group Header */}
                    <button
                      onClick={() => toggleGroup(group.title)}
                      className="w-full flex items-center justify-between px-2 py-1.5 text-[10px] font-semibold uppercase tracking-[0.08em] hover:bg-muted/50 rounded-md transition-colors"
                    >
                      <span className={group.colorClass}>{group.title}</span>
                      {isCollapsed
                        ? <ChevronRight className="w-3 h-3 text-muted-foreground" />
                        : <ChevronDown className="w-3 h-3 text-muted-foreground" />
                      }
                    </button>

                    {/* Group Items */}
                    {!isCollapsed && (
                      <div className="mt-0.5 mb-2 space-y-0.5">
                        {group.sections.map(section => {
                          const isActive = activeSection === section.key;
                          const SIcon = section.icon;
                          return (
                            <button
                              key={section.key}
                              onClick={() => setActiveSection(section.key)}
                              className={`
                                w-full flex items-center gap-2 px-2.5 py-1.5 rounded-md text-xs transition-colors text-left
                                ${isActive
                                  ? 'bg-primary/10 text-primary font-medium'
                                  : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                                }
                              `}
                            >
                              <SIcon className="w-3.5 h-3.5 shrink-0" />
                              <span className="truncate">{section.label}</span>
                            </button>
                          );
                        })}
                      </div>
                    )}
                  </div>
                );
              })}
            </nav>
          </div>
        </ScrollArea>
      </div>

      {/* ─── Main Content ─────────────────────────── */}
      <div className="flex-1 min-w-0">
        <ScrollArea className="h-full">
          <div className="max-w-4xl mx-auto px-6 py-6">
            {/* Section Header */}
            <div className="flex items-center gap-3 mb-5">
              <div className="p-2 rounded-lg bg-primary/10">
                <IconComp className="w-5 h-5 text-primary" />
              </div>
              <div>
                <h2 className="text-lg font-semibold">{activeDef.label}</h2>
                <p className="text-xs text-muted-foreground">{activeDef.description}</p>
              </div>
            </div>

            <Separator className="mb-5" />

            {renderContent()}
          </div>
        </ScrollArea>
      </div>
    </div>
  );
}
