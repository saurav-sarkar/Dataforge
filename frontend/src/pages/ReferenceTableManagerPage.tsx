import { useState } from 'react'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { BookOpen, Cloud, FileCode } from 'lucide-react'
import ReferenceTablesPage from './ReferenceTablesPage'
import FusionReferencesPage from './FusionReferencesPage'
import ExtractionTemplatesPage from './ExtractionTemplatesPage'

type TabId = 'reference-tables' | 'fusion-references' | 'extraction-templates'

export default function ReferenceTableManagerPage() {
  const [activeTab, setActiveTab] = useState<TabId>('reference-tables')

  return (
    <div className="space-y-4">
      <Tabs value={activeTab} onValueChange={(v) => setActiveTab(v as TabId)}>
        <TabsList>
          <TabsTrigger value="reference-tables" className="gap-1.5">
            <BookOpen className="w-3.5 h-3.5" />
            Reference Tables
          </TabsTrigger>
          <TabsTrigger value="fusion-references" className="gap-1.5">
            <Cloud className="w-3.5 h-3.5" />
            Fusion References
          </TabsTrigger>
          <TabsTrigger value="extraction-templates" className="gap-1.5">
            <FileCode className="w-3.5 h-3.5" />
            Extraction Templates
          </TabsTrigger>
        </TabsList>

        <TabsContent value="reference-tables">
          <ReferenceTablesPage />
        </TabsContent>
        <TabsContent value="fusion-references">
          <FusionReferencesPage />
        </TabsContent>
        <TabsContent value="extraction-templates">
          <ExtractionTemplatesPage />
        </TabsContent>
      </Tabs>
    </div>
  )
}
