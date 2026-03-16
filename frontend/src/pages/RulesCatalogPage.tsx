// ============================================================================
// Rules Catalog Page — Global admin page for rules engine
// Supports drill-down: Categories/Scopes → Rules filtered by selection
// ============================================================================

import { useState, useCallback } from 'react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { BookOpen, FolderTree, Globe, Layout } from 'lucide-react';
import RulesTab from './rules/RulesTab';
import CategoriesTab from './rules/CategoriesTab';
import ScopesTab from './rules/ScopesTab';

export interface DrillDownFilter {
  category_id?: string;
  category_name?: string;
  scope_id?: string;
  scope_name?: string;
}

export default function RulesCatalogPage() {
  const [activeTab, setActiveTab] = useState('rules');
  const [drillDown, setDrillDown] = useState<DrillDownFilter | null>(null);

  const handleDrillDown = useCallback((filter: DrillDownFilter) => {
    setDrillDown(filter);
    setActiveTab('rules');
  }, []);

  const handleClearDrillDown = useCallback(() => {
    setDrillDown(null);
  }, []);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold">Rules Catalog</h1>
        <p className="text-sm text-muted-foreground">
          Manage global data cleaning and transformation rules
        </p>
      </div>

      <Tabs value={activeTab} onValueChange={(v) => { setActiveTab(v); if (v !== 'rules') setDrillDown(null); }} className="space-y-4">
        <TabsList>
          <TabsTrigger value="rules" className="gap-1.5 text-xs">
            <BookOpen className="w-3.5 h-3.5" /> Rules
          </TabsTrigger>
          <TabsTrigger value="categories" className="gap-1.5 text-xs">
            <FolderTree className="w-3.5 h-3.5" /> Categories
          </TabsTrigger>
          <TabsTrigger value="scopes" className="gap-1.5 text-xs">
            <Globe className="w-3.5 h-3.5" /> Scopes
          </TabsTrigger>
          <TabsTrigger value="templates" className="gap-1.5 text-xs" disabled>
            <Layout className="w-3.5 h-3.5" /> Templates
          </TabsTrigger>
        </TabsList>

        <TabsContent value="rules" className="mt-0">
          <RulesTab drillDown={drillDown} onClearDrillDown={handleClearDrillDown} />
        </TabsContent>

        <TabsContent value="categories" className="mt-0">
          <CategoriesTab onDrillDown={handleDrillDown} />
        </TabsContent>

        <TabsContent value="scopes" className="mt-0">
          <ScopesTab onDrillDown={handleDrillDown} />
        </TabsContent>

        <TabsContent value="templates" className="mt-0">
          <div className="flex items-center justify-center h-48 text-muted-foreground text-sm">
            Rule templates coming soon
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
