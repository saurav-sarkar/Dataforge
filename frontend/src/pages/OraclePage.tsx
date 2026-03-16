import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Progress } from '@/components/ui/progress'
import {
  Globe, CheckCircle2, Play, RefreshCw, Settings2,
  Database, Server
} from 'lucide-react'

const endpoints = [
  { name: 'receivablesCustomers', module: 'FSCM', method: 'REST', status: 'Active', lastSync: '1 hr ago', records: 12450, loaded: 8400 },
  { name: 'Suppliers', module: 'FSCM', method: 'REST', status: 'Active', lastSync: '3 hrs ago', records: 3200, loaded: 3200 },
  { name: 'CustomerAddresses', module: 'FSCM', method: 'REST', status: 'Active', lastSync: '1 hr ago', records: 18900, loaded: 12100 },
  { name: 'CustomerContacts', module: 'FSCM', method: 'REST', status: 'Pending', lastSync: '—', records: 8900, loaded: 0 },
  { name: 'Workers', module: 'HCM', method: 'REST', status: 'Testing', lastSync: '5 hrs ago', records: 8900, loaded: 450 },
  { name: 'ItemsV2', module: 'FSCM', method: 'REST', status: 'Not Configured', lastSync: '—', records: 0, loaded: 0 },
]

const loadBatches = [
  { id: 'LB-048', endpoint: 'receivablesCustomers', records: 500, status: 'Completed', success: 498, errors: 2, time: '2m 14s', date: '30 Jan 15:30' },
  { id: 'LB-047', endpoint: 'receivablesCustomers', records: 500, status: 'Completed', success: 492, errors: 8, time: '2m 32s', date: '30 Jan 14:45' },
  { id: 'LB-046', endpoint: 'CustomerAddresses', records: 1000, status: 'Completed', success: 987, errors: 13, time: '4m 08s', date: '30 Jan 13:20' },
  { id: 'LB-045', endpoint: 'Suppliers', records: 800, status: 'Failed', success: 0, errors: 800, time: '0m 42s', date: '29 Jan 16:00' },
  { id: 'LB-044', endpoint: 'Suppliers', records: 800, status: 'Completed', success: 795, errors: 5, time: '3m 55s', date: '29 Jan 17:30' },
]

const statusColors: Record<string, string> = {
  'Active': 'bg-emerald-500/15 text-emerald-400 border-emerald-500/20',
  'Testing': 'bg-cyan-500/15 text-cyan-400 border-cyan-500/20',
  'Pending': 'bg-amber-500/15 text-amber-400 border-amber-500/20',
  'Not Configured': 'bg-muted text-muted-foreground border-border',
  'Completed': 'bg-emerald-500/15 text-emerald-400',
  'Failed': 'bg-red-500/15 text-red-400',
}

export default function OraclePage() {
  return (
    <div className="space-y-5 max-w-[1400px]">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-foreground">Oracle Fusion Integration</h2>
          <p className="text-xs text-muted-foreground mt-0.5">Manage endpoints, schemas, and load operations</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" className="gap-1.5 text-xs"><RefreshCw className="w-3.5 h-3.5" /> Sync Schemas</Button>
          <Button variant="outline" size="sm" className="gap-1.5 text-xs"><Settings2 className="w-3.5 h-3.5" /> Config</Button>
        </div>
      </div>

      {/* Connection status */}
      <Card className="bg-card border-border">
        <CardContent className="p-4 flex items-center gap-6">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/15 flex items-center justify-center">
              <Server className="w-5 h-5 text-emerald-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-foreground">Air Control Concepts — Oracle Fusion</p>
              <p className="text-xs text-muted-foreground">https://fa-xxxx-dev.oraclecloud.com</p>
            </div>
          </div>
          <Badge className="bg-emerald-500/15 text-emerald-400 border-emerald-500/20">
            <CheckCircle2 className="w-3 h-3 mr-1" /> Connected
          </Badge>
          <div className="ml-auto flex items-center gap-4 text-xs text-muted-foreground">
            <span>FSCM: 4 endpoints</span>
            <span>HCM: 1 endpoint</span>
            <span>CRM: 0 endpoints</span>
          </div>
        </CardContent>
      </Card>

      <Tabs defaultValue="endpoints">
        <TabsList>
          <TabsTrigger value="endpoints" className="text-xs">Endpoints</TabsTrigger>
          <TabsTrigger value="loads" className="text-xs">Load History</TabsTrigger>
          <TabsTrigger value="reference" className="text-xs">Reference Data</TabsTrigger>
        </TabsList>

        <TabsContent value="endpoints" className="mt-4 space-y-3">
          {endpoints.map((ep, i) => (
            <Card key={i} className="bg-card border-border">
              <CardContent className="p-4">
                <div className="flex items-center gap-4">
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <Globe className="w-4 h-4 text-primary" />
                      <h4 className="text-sm font-mono font-medium text-foreground">{ep.name}</h4>
                      <Badge variant="outline" className="text-[10px]">{ep.module}</Badge>
                      <Badge variant="outline" className={`text-[10px] ${statusColors[ep.status]}`}>{ep.status}</Badge>
                    </div>
                    <p className="text-xs text-muted-foreground mt-1">
                      {ep.method} · Last sync: {ep.lastSync}
                      {ep.records > 0 && ` · ${ep.records.toLocaleString()} source records`}
                    </p>
                  </div>
                  {ep.loaded > 0 && (
                    <div className="w-40">
                      <div className="flex items-center justify-between text-[11px] mb-1">
                        <span className="text-muted-foreground">Loaded</span>
                        <span className="font-medium text-foreground">{Math.round((ep.loaded / ep.records) * 100)}%</span>
                      </div>
                      <Progress value={(ep.loaded / ep.records) * 100} className="h-1.5" />
                      <p className="text-[11px] text-muted-foreground mt-1">{ep.loaded.toLocaleString()} / {ep.records.toLocaleString()}</p>
                    </div>
                  )}
                  <Button variant="ghost" size="sm" className="gap-1.5 text-xs">
                    <Play className="w-3.5 h-3.5" /> Load
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </TabsContent>

        <TabsContent value="loads" className="mt-4">
          <Card className="bg-card border-border">
            <CardContent className="p-0">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-border bg-muted/30">
                    {['Batch ID', 'Endpoint', 'Records', 'Success', 'Errors', 'Duration', 'Status', 'Date'].map(h => (
                      <th key={h} className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-4 py-3 text-left">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {loadBatches.map((lb, i) => (
                    <tr key={i} className="border-b border-border/50 hover:bg-muted/20">
                      <td className="px-4 py-3 text-xs font-mono font-medium text-foreground">{lb.id}</td>
                      <td className="px-4 py-3 text-xs font-mono text-muted-foreground">{lb.endpoint}</td>
                      <td className="px-4 py-3 text-xs font-mono">{lb.records}</td>
                      <td className="px-4 py-3 text-xs font-mono text-emerald-400">{lb.success}</td>
                      <td className="px-4 py-3 text-xs font-mono text-red-400">{lb.errors}</td>
                      <td className="px-4 py-3 text-xs text-muted-foreground">{lb.time}</td>
                      <td className="px-4 py-3"><span className={`text-[11px] font-medium px-2 py-0.5 rounded-full ${statusColors[lb.status]}`}>{lb.status}</span></td>
                      <td className="px-4 py-3 text-xs text-muted-foreground">{lb.date}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="reference" className="mt-4">
          <div className="grid grid-cols-3 gap-4">
            {[
              { name: 'Payment Terms', records: 24, lastSync: '28 Jan' },
              { name: 'Business Units', records: 8, lastSync: '28 Jan' },
              { name: 'Legal Entities', records: 3, lastSync: '28 Jan' },
              { name: 'Customer Classes', records: 12, lastSync: '27 Jan' },
              { name: 'Set IDs', records: 5, lastSync: '27 Jan' },
              { name: 'Lookup Values', records: 340, lastSync: '28 Jan' },
            ].map((rd, i) => (
              <Card key={i} className="bg-card border-border hover:border-primary/30 transition-colors cursor-pointer">
                <CardContent className="p-4">
                  <div className="flex items-center justify-between">
                    <h4 className="text-sm font-medium text-foreground">{rd.name}</h4>
                    <Database className="w-4 h-4 text-muted-foreground" />
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">{rd.records} records · Synced {rd.lastSync}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  )
}
