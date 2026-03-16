import { useApp } from '../App'
import { Card, CardContent } from '@/components/ui/card'
import { Construction } from 'lucide-react'

export default function PlaceholderPage() {
  const { currentPage } = useApp()

  const titles: Record<string, string> = {
    enrichment: 'Enrichment',
    dedup: 'Deduplication',
    signoffs: 'Sign-offs',
    reconciliation: 'Reconciliation',
    audit: 'Audit Trail',
    quality: 'Quality Scores',
    organizations: 'Organizations',
  }

  return (
    <div className="flex items-center justify-center h-full">
      <Card className="bg-card border-border max-w-md w-full">
        <CardContent className="p-8 text-center">
          <div className="w-14 h-14 rounded-2xl bg-muted/50 flex items-center justify-center mx-auto mb-4">
            <Construction className="w-7 h-7 text-muted-foreground" />
          </div>
          <h3 className="text-lg font-semibold text-foreground mb-2">
            {titles[currentPage] || currentPage}
          </h3>
          <p className="text-sm text-muted-foreground">
            This module is coming soon. The backend APIs are ready — the frontend UI is being built.
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
