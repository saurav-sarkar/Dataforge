// ============================================================================
// DFMiner — PGP Key Manager Dialog
// Manage PGP public keys for encrypted data exports.
// Private keys are NEVER stored on the server — returned once on generation.
// ============================================================================

import { useState } from 'react'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Badge } from '@/components/ui/badge'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import {
  AlertTriangle, Copy, Download, Key, Loader2, Plus, Shield,
  Star, Trash2, Upload,
} from 'lucide-react'
import { toast } from 'sonner'
import {
  useDFMinerPGPKeys,
  useUploadPGPKey,
  useGeneratePGPKey,
  useDeletePGPKey,
  useSetDefaultPGPKey,
} from '@/hooks/useDFMiner'
import type { PGPKeyGenerateResponse } from '@/lib/dfminer-types'

interface PGPKeyManagerProps {
  open: boolean
  onOpenChange: (open: boolean) => void
}

export default function PGPKeyManager({ open, onOpenChange }: PGPKeyManagerProps) {
  const { data: keyList, isLoading } = useDFMinerPGPKeys()
  const uploadMutation = useUploadPGPKey()
  const generateMutation = useGeneratePGPKey()
  const deleteMutation = useDeletePGPKey()
  const setDefaultMutation = useSetDefaultPGPKey()

  // Upload form
  const [uploadLabel, setUploadLabel] = useState('')
  const [uploadArmor, setUploadArmor] = useState('')
  const [uploadDefault, setUploadDefault] = useState(false)

  // Generate form
  const [genLabel, setGenLabel] = useState('')
  const [genName, setGenName] = useState('')
  const [genEmail, setGenEmail] = useState('')
  const [genAlgorithm, setGenAlgorithm] = useState<'RSA' | 'ECDSA'>('RSA')
  const [genKeySize, setGenKeySize] = useState(4096)
  const [genPassphrase, setGenPassphrase] = useState('')
  const [genDefault, setGenDefault] = useState(false)

  // Generated private key (shown once)
  const [generatedKey, setGeneratedKey] = useState<PGPKeyGenerateResponse | null>(null)
  const [privateKeySaved, setPrivateKeySaved] = useState(false)

  const handleUpload = () => {
    if (!uploadLabel.trim() || !uploadArmor.trim()) return
    uploadMutation.mutate(
      { key_label: uploadLabel, public_key_armor: uploadArmor, is_default: uploadDefault },
      {
        onSuccess: () => {
          toast.success('PGP key uploaded successfully')
          setUploadLabel('')
          setUploadArmor('')
          setUploadDefault(false)
        },
        onError: (err) => toast.error(err.message),
      },
    )
  }

  const handleGenerate = () => {
    if (!genLabel.trim() || !genName.trim() || !genEmail.trim()) return
    generateMutation.mutate(
      {
        key_label: genLabel,
        name: genName,
        email: genEmail,
        algorithm: genAlgorithm,
        key_size: genKeySize,
        passphrase: genPassphrase || null,
        is_default: genDefault,
      },
      {
        onSuccess: (data) => {
          setGeneratedKey(data)
          setPrivateKeySaved(false)
          toast.success('Key pair generated — save your private key now!')
        },
        onError: (err) => toast.error(err.message),
      },
    )
  }

  const handleDownloadPrivateKey = () => {
    if (!generatedKey) return
    const blob = new Blob([generatedKey.private_key_armor], { type: 'application/pgp-keys' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${generatedKey.key_label.replace(/\s+/g, '_')}_private.asc`
    a.click()
    URL.revokeObjectURL(url)
  }

  const handleCopyPrivateKey = () => {
    if (!generatedKey) return
    navigator.clipboard.writeText(generatedKey.private_key_armor)
    toast.success('Private key copied to clipboard')
  }

  const handleDelete = (id: string) => {
    deleteMutation.mutate(id, {
      onSuccess: () => toast.success('Key deleted'),
      onError: (err) => toast.error(err.message),
    })
  }

  const handleSetDefault = (id: string) => {
    setDefaultMutation.mutate(id, {
      onSuccess: () => toast.success('Default key updated'),
      onError: (err) => toast.error(err.message),
    })
  }

  const keys = keyList?.keys ?? []

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Shield className="w-5 h-5" />
            PGP Key Manager
          </DialogTitle>
        </DialogHeader>

        {/* Generated private key warning banner */}
        {generatedKey && !privateKeySaved && (
          <div className="rounded-lg border-2 border-amber-400 bg-amber-50 dark:bg-amber-950/30 p-4 space-y-3">
            <div className="flex items-start gap-2">
              <AlertTriangle className="w-5 h-5 text-amber-600 mt-0.5 flex-shrink-0" />
              <div>
                <p className="font-semibold text-amber-800 dark:text-amber-200">
                  Save your private key now!
                </p>
                <p className="text-sm text-amber-700 dark:text-amber-300 mt-1">
                  This private key will NOT be shown again. Download or copy it before closing.
                  You need this key to decrypt your exported files.
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Button size="sm" variant="outline" onClick={handleDownloadPrivateKey} className="gap-1.5">
                <Download className="w-3.5 h-3.5" />
                Download .asc
              </Button>
              <Button size="sm" variant="outline" onClick={handleCopyPrivateKey} className="gap-1.5">
                <Copy className="w-3.5 h-3.5" />
                Copy to Clipboard
              </Button>
              <div className="flex-1" />
              <Button
                size="sm"
                variant="default"
                onClick={() => { setPrivateKeySaved(true); setGeneratedKey(null) }}
              >
                I&apos;ve saved my key
              </Button>
            </div>
          </div>
        )}

        <Tabs defaultValue="keys" className="space-y-4">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="keys" className="text-xs gap-1.5">
              <Key className="w-3.5 h-3.5" />
              My Keys ({keys.length})
            </TabsTrigger>
            <TabsTrigger value="upload" className="text-xs gap-1.5">
              <Upload className="w-3.5 h-3.5" />
              Upload Key
            </TabsTrigger>
            <TabsTrigger value="generate" className="text-xs gap-1.5">
              <Plus className="w-3.5 h-3.5" />
              Generate Pair
            </TabsTrigger>
          </TabsList>

          {/* ─── Key List ───────────────────────────────────────────── */}
          <TabsContent value="keys" className="space-y-2">
            {isLoading ? (
              <div className="flex items-center justify-center py-8 text-muted-foreground">
                <Loader2 className="w-4 h-4 animate-spin mr-2" /> Loading keys...
              </div>
            ) : keys.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground text-sm">
                No PGP keys configured. Upload an existing key or generate a new pair.
              </div>
            ) : (
              <div className="space-y-2">
                {keys.map((k) => (
                  <div
                    key={k.id}
                    className="flex items-center gap-3 p-3 rounded-lg border bg-card text-sm"
                  >
                    <Key className="w-4 h-4 text-muted-foreground flex-shrink-0" />
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-medium truncate">{k.key_label}</span>
                        {k.is_default && (
                          <Badge variant="secondary" className="text-[10px] gap-0.5">
                            <Star className="w-2.5 h-2.5" /> Default
                          </Badge>
                        )}
                      </div>
                      <div className="text-xs text-muted-foreground mt-0.5 flex items-center gap-3">
                        <span className="font-mono">...{k.fingerprint.slice(-8)}</span>
                        <span>{k.algorithm} {k.key_size}</span>
                        {k.uid_email && <span>{k.uid_email}</span>}
                        {k.expires_at && (
                          <span>
                            Expires: {new Date(k.expires_at).toLocaleDateString()}
                          </span>
                        )}
                      </div>
                    </div>
                    <div className="flex items-center gap-1">
                      {!k.is_default && (
                        <Button
                          variant="ghost"
                          size="sm"
                          className="h-7 w-7 p-0"
                          onClick={() => handleSetDefault(k.id)}
                          disabled={setDefaultMutation.isPending}
                          title="Set as default"
                        >
                          <Star className="w-3.5 h-3.5" />
                        </Button>
                      )}
                      <Button
                        variant="ghost"
                        size="sm"
                        className="h-7 w-7 p-0 text-destructive"
                        onClick={() => handleDelete(k.id)}
                        disabled={deleteMutation.isPending}
                        title="Delete key"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </TabsContent>

          {/* ─── Upload Key ─────────────────────────────────────────── */}
          <TabsContent value="upload" className="space-y-4">
            <div className="space-y-2">
              <Label className="text-xs">Key Label</Label>
              <Input
                value={uploadLabel}
                onChange={(e) => setUploadLabel(e.target.value)}
                placeholder="e.g., Work Laptop Key"
                className="h-8 text-sm"
              />
            </div>
            <div className="space-y-2">
              <Label className="text-xs">Public Key (ASCII-armored)</Label>
              <Textarea
                value={uploadArmor}
                onChange={(e) => setUploadArmor(e.target.value)}
                placeholder="-----BEGIN PGP PUBLIC KEY BLOCK-----&#10;...&#10;-----END PGP PUBLIC KEY BLOCK-----"
                rows={8}
                className="font-mono text-xs"
              />
            </div>
            <div className="flex items-center gap-2">
              <Switch checked={uploadDefault} onCheckedChange={setUploadDefault} id="upload-default" />
              <Label htmlFor="upload-default" className="text-xs">Set as default key for exports</Label>
            </div>
            <Button
              onClick={handleUpload}
              disabled={!uploadLabel.trim() || !uploadArmor.trim() || uploadMutation.isPending}
              className="gap-1.5"
              size="sm"
            >
              {uploadMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Upload className="w-3.5 h-3.5" />}
              Upload Key
            </Button>
          </TabsContent>

          {/* ─── Generate Key Pair ──────────────────────────────────── */}
          <TabsContent value="generate" className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label className="text-xs">Key Label</Label>
                <Input
                  value={genLabel}
                  onChange={(e) => setGenLabel(e.target.value)}
                  placeholder="e.g., My DFMiner Key"
                  className="h-8 text-sm"
                />
              </div>
              <div className="space-y-2">
                <Label className="text-xs">Algorithm</Label>
                <Select value={genAlgorithm} onValueChange={(v) => setGenAlgorithm(v as 'RSA' | 'ECDSA')}>
                  <SelectTrigger className="h-8 text-sm">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="RSA">RSA (Recommended)</SelectItem>
                    <SelectItem value="ECDSA">ECDSA (P-256)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label className="text-xs">Name</Label>
                <Input
                  value={genName}
                  onChange={(e) => setGenName(e.target.value)}
                  placeholder="Your Name"
                  className="h-8 text-sm"
                />
              </div>
              <div className="space-y-2">
                <Label className="text-xs">Email</Label>
                <Input
                  value={genEmail}
                  onChange={(e) => setGenEmail(e.target.value)}
                  placeholder="you@company.com"
                  className="h-8 text-sm"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label className="text-xs">Key Size (RSA only)</Label>
                <Select
                  value={String(genKeySize)}
                  onValueChange={(v) => setGenKeySize(Number(v))}
                  disabled={genAlgorithm !== 'RSA'}
                >
                  <SelectTrigger className="h-8 text-sm">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="2048">2048-bit</SelectItem>
                    <SelectItem value="4096">4096-bit (Recommended)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label className="text-xs">Passphrase (optional)</Label>
                <Input
                  type="password"
                  value={genPassphrase}
                  onChange={(e) => setGenPassphrase(e.target.value)}
                  placeholder="Optional passphrase"
                  className="h-8 text-sm"
                />
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Switch checked={genDefault} onCheckedChange={setGenDefault} id="gen-default" />
              <Label htmlFor="gen-default" className="text-xs">Set as default key for exports</Label>
            </div>
            <Button
              onClick={handleGenerate}
              disabled={!genLabel.trim() || !genName.trim() || !genEmail.trim() || generateMutation.isPending}
              className="gap-1.5"
              size="sm"
            >
              {generateMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Key className="w-3.5 h-3.5" />}
              Generate Key Pair
            </Button>
            <p className="text-[11px] text-muted-foreground">
              The private key will be shown once after generation. You must save it — it is not stored on the server.
            </p>
          </TabsContent>
        </Tabs>
      </DialogContent>
    </Dialog>
  )
}
