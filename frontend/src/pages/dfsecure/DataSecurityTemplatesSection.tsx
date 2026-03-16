/**
 * DFSecure — Data Security Policy Templates Section
 * Browse built-in templates for Oracle Fusion data security policies.
 */
import { useMemo } from 'react'
import { Database } from 'lucide-react'
import { useDFSecureDataSecurityTemplates } from '../../hooks/useDFSecure'
import OracleDataGrid from '../../components/OracleDataGrid'

export default function DataSecurityTemplatesSection() {
  const { data: templates, isLoading } = useDFSecureDataSecurityTemplates()

  const rows = useMemo(() => {
    if (!templates?.items) return []
    return templates.items.map((t, i) => ({
      id: String(i),
      name: t.name,
      module: t.module,
      security_context: t.security_context,
      oracle_policy: t.oracle_policy,
      applicable_roles: t.applicable_roles.join(', ') || '—',
      required_parameters: t.required_parameters.join(', '),
    }))
  }, [templates])

  if (!isLoading && !templates?.items?.length) {
    return (
      <div className="text-center text-muted-foreground py-12">
        <Database className="w-10 h-10 mx-auto mb-3 opacity-30" />
        <p className="font-medium">No data security templates</p>
        <p className="text-sm mt-1">Templates are loaded from built-in seed data</p>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <OracleDataGrid
        rows={rows}
        columns={['name', 'module', 'security_context', 'oracle_policy', 'applicable_roles', 'required_parameters']}
        totalRows={templates?.total || rows.length}
        isLoading={isLoading}
        defaultPageSize={25}
      />

      {/* Detail cards */}
      {templates?.items && templates.items.length > 0 && (
        <div className="space-y-1">
          {templates.items.map((t, i) => (
            <div key={i} className="px-3 py-2 border border-border rounded-lg bg-card">
              <div className="flex items-center gap-2">
                <Database className="w-3.5 h-3.5 text-primary" />
                <span className="text-sm font-medium">{t.name}</span>
                <span className="text-[10px] px-1.5 py-0.5 bg-muted rounded text-muted-foreground">{t.module}</span>
                <span className="text-[10px] px-1.5 py-0.5 bg-blue-500/10 rounded text-blue-400">{t.security_context}</span>
              </div>
              {t.description && <p className="text-xs text-muted-foreground mt-1 ml-5">{t.description}</p>}
              {t.applicable_roles.length > 0 && (
                <div className="flex flex-wrap gap-1 mt-1 ml-5">
                  {t.applicable_roles.map(r => (
                    <span key={r} className="text-[10px] px-1.5 py-0.5 bg-muted rounded text-muted-foreground font-mono">{r}</span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
