import { useState, useEffect } from 'react'
import { ArrowLeft, Save } from 'lucide-react'
import type {
  IssueResponse, IssueCreate, IssueUpdate,
  IssueType, IssueSeverity, IssueSource,
} from '../../../lib/governance-types'
import { ISSUE_TYPE_CONFIG, SEVERITY_CONFIG } from '../../../lib/governance-types'

interface Props {
  issue?: IssueResponse | null    // null = create mode
  projectId: string
  currentUser: string
  onSave: (data: IssueCreate | IssueUpdate, isNew: boolean) => void
  onCancel: () => void
  saving?: boolean
}

export default function IssueCreateEditView({
  issue, projectId, currentUser, onSave, onCancel, saving,
}: Props) {
  const isNew = !issue
  const [form, setForm] = useState({
    title: '',
    description: '',
    issue_type: 'data_quality' as IssueType,
    severity: 'medium' as IssueSeverity,
    priority: 3,
    category: '',
    assigned_to: '',
    due_date: '',
    estimated_hours: '',
    tags: '',
    affected_records: '',
    affected_fields: '',
  })

  useEffect(() => {
    if (issue) {
      setForm({
        title: issue.title,
        description: issue.description,
        issue_type: issue.issue_type,
        severity: issue.severity,
        priority: issue.priority ?? 3,
        category: issue.category ?? '',
        assigned_to: issue.assigned_to ?? '',
        due_date: issue.due_date?.split('T')[0] ?? '',
        estimated_hours: issue.estimated_hours?.toString() ?? '',
        tags: (issue.tags ?? []).join(', '),
        affected_records: issue.affected_records?.toString() ?? '',
        affected_fields: (issue.affected_fields ?? []).join(', '),
      })
    }
  }, [issue])

  function handleSubmit() {
    if (!form.title.trim()) return

    if (isNew) {
      const data: IssueCreate = {
        project_id: projectId,
        title: form.title.trim(),
        description: form.description.trim(),
        issue_type: form.issue_type,
        severity: form.severity,
        priority: form.priority,
        raised_by: currentUser,
        source: 'manual' as IssueSource,
        category: form.category || undefined,
        assigned_to: form.assigned_to || undefined,
        due_date: form.due_date || undefined,
        estimated_hours: form.estimated_hours ? Number(form.estimated_hours) : undefined,
        tags: form.tags ? form.tags.split(',').map(t => t.trim()).filter(Boolean) : undefined,
        affected_records: form.affected_records ? Number(form.affected_records) : undefined,
        affected_fields: form.affected_fields ? form.affected_fields.split(',').map(f => f.trim()).filter(Boolean) : undefined,
      }
      onSave(data, true)
    } else {
      const data: IssueUpdate = {
        title: form.title.trim(),
        description: form.description.trim(),
        issue_type: form.issue_type,
        severity: form.severity,
        priority: form.priority,
        category: form.category || null,
        assigned_to: form.assigned_to || null,
        due_date: form.due_date || null,
        estimated_hours: form.estimated_hours ? Number(form.estimated_hours) : null,
        tags: form.tags ? form.tags.split(',').map(t => t.trim()).filter(Boolean) : null,
        affected_records: form.affected_records ? Number(form.affected_records) : null,
        affected_fields: form.affected_fields ? form.affected_fields.split(',').map(f => f.trim()).filter(Boolean) : null,
      }
      onSave(data, false)
    }
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center gap-3 px-4 py-3 border-b border-border bg-muted/10">
        <button onClick={onCancel} className="p-1.5 rounded-lg hover:bg-muted/50 text-muted-foreground hover:text-foreground transition-colors">
          <ArrowLeft className="w-4 h-4" />
        </button>
        <h2 className="text-lg font-semibold text-foreground">
          {isNew ? 'Create Issue' : `Edit ${issue!.issue_number}`}
        </h2>
        <div className="flex-1" />
        <button
          onClick={handleSubmit}
          disabled={!form.title.trim() || saving}
          className="inline-flex items-center gap-1.5 px-4 py-1.5 text-sm font-medium rounded-md bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
        >
          <Save className="w-3.5 h-3.5" />
          {saving ? 'Saving...' : isNew ? 'Create' : 'Save'}
        </button>
      </div>

      {/* Form */}
      <div className="flex-1 overflow-y-auto p-6">
        <div className="max-w-3xl mx-auto space-y-8">
          {/* Section 1: Core Details */}
          <Section title="Core Details">
            <FormField label="Title" required>
              <input
                value={form.title}
                onChange={e => setForm(f => ({ ...f, title: e.target.value }))}
                placeholder="Issue title..."
                className="w-full px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </FormField>
            <FormField label="Description">
              <textarea
                value={form.description}
                onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
                placeholder="Describe the issue... (Markdown supported)"
                rows={6}
                className="w-full px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary resize-y"
              />
            </FormField>
            <FormField label="Type">
              <select
                value={form.issue_type}
                onChange={e => setForm(f => ({ ...f, issue_type: e.target.value as IssueType }))}
                className="w-full px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground"
              >
                {Object.entries(ISSUE_TYPE_CONFIG).map(([k, v]) => (
                  <option key={k} value={k}>{v.icon} {v.label}</option>
                ))}
              </select>
            </FormField>
          </Section>

          {/* Section 2: Classification */}
          <Section title="Classification">
            <div className="grid grid-cols-2 gap-4">
              <FormField label="Severity">
                <select
                  value={form.severity}
                  onChange={e => setForm(f => ({ ...f, severity: e.target.value as IssueSeverity }))}
                  className="w-full px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground"
                >
                  {Object.entries(SEVERITY_CONFIG).map(([k, v]) => (
                    <option key={k} value={k}>{v.label}</option>
                  ))}
                </select>
              </FormField>
              <FormField label="Priority">
                <select
                  value={form.priority}
                  onChange={e => setForm(f => ({ ...f, priority: Number(e.target.value) }))}
                  className="w-full px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground"
                >
                  {[1, 2, 3, 4, 5].map(p => <option key={p} value={p}>P{p}</option>)}
                </select>
              </FormField>
            </div>
            <FormField label="Category">
              <input
                value={form.category}
                onChange={e => setForm(f => ({ ...f, category: e.target.value }))}
                placeholder="Optional category..."
                className="w-full px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground placeholder:text-muted-foreground"
              />
            </FormField>
            <FormField label="Tags (comma-separated)">
              <input
                value={form.tags}
                onChange={e => setForm(f => ({ ...f, tags: e.target.value }))}
                placeholder="e.g. rule-fail, supplier"
                className="w-full px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground placeholder:text-muted-foreground"
              />
            </FormField>
          </Section>

          {/* Section 3: Assignment */}
          <Section title="Assignment">
            <div className="grid grid-cols-2 gap-4">
              <FormField label="Assignee">
                <input
                  value={form.assigned_to}
                  onChange={e => setForm(f => ({ ...f, assigned_to: e.target.value }))}
                  placeholder="Username..."
                  className="w-full px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground placeholder:text-muted-foreground"
                />
              </FormField>
              <FormField label="Due Date">
                <input
                  type="date"
                  value={form.due_date}
                  onChange={e => setForm(f => ({ ...f, due_date: e.target.value }))}
                  className="w-full px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground"
                />
              </FormField>
            </div>
            <FormField label="Estimated Hours">
              <input
                type="number"
                value={form.estimated_hours}
                onChange={e => setForm(f => ({ ...f, estimated_hours: e.target.value }))}
                placeholder="Hours..."
                min="0"
                className="w-48 px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground placeholder:text-muted-foreground"
              />
            </FormField>
          </Section>

          {/* Section 4: Evidence */}
          <Section title="Evidence">
            <div className="grid grid-cols-2 gap-4">
              <FormField label="Affected Records">
                <input
                  type="number"
                  value={form.affected_records}
                  onChange={e => setForm(f => ({ ...f, affected_records: e.target.value }))}
                  placeholder="Count..."
                  min="0"
                  className="w-full px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground placeholder:text-muted-foreground"
                />
              </FormField>
              <FormField label="Affected Fields (comma-separated)">
                <input
                  value={form.affected_fields}
                  onChange={e => setForm(f => ({ ...f, affected_fields: e.target.value }))}
                  placeholder="e.g. email, phone"
                  className="w-full px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground placeholder:text-muted-foreground"
                />
              </FormField>
            </div>
          </Section>

          {/* Source info (read-only for auto-generated) */}
          {!isNew && issue!.is_auto_generated && (
            <Section title="Source Information">
              <div className="text-sm text-muted-foreground bg-muted/10 rounded-lg p-4 border border-border/50">
                This issue was auto-generated by <span className="font-medium text-foreground">{issue!.source}</span>.
                Source cannot be changed for auto-generated issues.
              </div>
            </Section>
          )}
        </div>
      </div>
    </div>
  )
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="space-y-4">
      <h3 className="text-sm font-semibold text-foreground border-b border-border pb-2">{title}</h3>
      <div className="space-y-4">{children}</div>
    </div>
  )
}

function FormField({ label, required, children }: { label: string; required?: boolean; children: React.ReactNode }) {
  return (
    <div className="space-y-1.5">
      <label className="text-xs font-medium text-muted-foreground">
        {label}{required && <span className="text-red-400 ml-0.5">*</span>}
      </label>
      {children}
    </div>
  )
}
