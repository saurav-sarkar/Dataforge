import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../contexts/AuthContext'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Eye, EyeOff, ArrowRight, GitBranch, ChevronRight, Lock, AlertCircle, Pickaxe,
  FileInput, Sparkles, ArrowRightLeft, Gem, Copy,
  Upload, Scale, Shield, CheckSquare, Rocket, Brain,
} from 'lucide-react'

/* ═══════ Animated background — data pipeline flow lines ═══════ */
function DataFlowBg() {
  return (
    <svg className="absolute inset-0 w-full h-full opacity-60" viewBox="0 0 800 900" fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
          <path d="M 40 0 L 0 0 0 40" fill="none" stroke="rgba(59,130,246,0.05)" strokeWidth="0.5"/>
        </pattern>
        <linearGradient id="lineGrad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#3b82f6" stopOpacity="0.5"/>
          <stop offset="50%" stopColor="#f59e0b" stopOpacity="0.7"/>
          <stop offset="100%" stopColor="#10b981" stopOpacity="0.5"/>
        </linearGradient>
        <filter id="glow"><feGaussianBlur stdDeviation="3" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
      </defs>
      <rect width="800" height="900" fill="url(#grid)"/>
      {[
        "M 80 100 C 200 100, 250 250, 400 200 S 600 300, 700 250",
        "M 60 300 C 180 280, 300 400, 400 380 S 550 450, 720 400",
        "M 100 500 C 200 480, 350 550, 450 520 S 600 600, 750 560",
        "M 50 700 C 180 680, 300 750, 420 720 S 580 780, 720 740",
      ].map((d, i) => (
        <g key={i}>
          <path d={d} stroke="rgba(59,130,246,0.06)" strokeWidth="1" fill="none"/>
          <path d={d} stroke="url(#lineGrad)" strokeWidth="1.5" fill="none" strokeDasharray="8 12"
            style={{ animation: `dash 20s linear infinite`, animationDelay: `${i * 3}s`, strokeDashoffset: 1000 }}/>
        </g>
      ))}
      {[
        [120,100],[400,200],[700,250],[180,290],[400,380],[720,400],
        [150,500],[450,520],[750,560],[100,700],[420,720],[720,740],
        [300,150],[550,300],[250,450],[600,500],[350,650],[550,700],
      ].map(([cx,cy], i) => (
        <g key={`n${i}`}>
          <circle cx={cx} cy={cy} r="2.5" fill="#3b82f6" opacity="0.4"
            style={{ animation: `pulse-glow 3s ease-in-out infinite`, animationDelay: `${i * 0.4}s` }}/>
          <circle cx={cx} cy={cy} r="7" fill="none" stroke="#3b82f6" strokeWidth="0.5" opacity="0.15"
            style={{ animation: `pulse-glow 3s ease-in-out infinite`, animationDelay: `${i * 0.4 + 0.5}s` }}/>
        </g>
      ))}
      {[
        [400,200,'#f59e0b'],[400,380,'#3b82f6'],[450,520,'#10b981'],[420,720,'#f59e0b'],
      ].map(([cx,cy,color], i) => (
        <g key={`h${i}`} filter="url(#glow)">
          <circle cx={cx as number} cy={cy as number} r="4" fill={color as string} opacity="0.6"
            style={{ animation: `pulse-glow 4s ease-in-out infinite`, animationDelay: `${i * 1.2}s` }}/>
        </g>
      ))}
    </svg>
  )
}

/* ═══════ Pipeline stage chip ═══════ */
function PipelineStage({ icon: Icon, label, color, delay, active }: {
  icon: React.ElementType; label: string; color: string; delay: string; active?: boolean
}) {
  return (
    <div className="flex flex-col items-center gap-1 opacity-0" style={{ animation: 'slide-up 0.6s ease-out forwards', animationDelay: delay }}>
      <div className={`w-11 h-11 xl:w-[52px] xl:h-[52px] rounded-lg flex items-center justify-center border transition-all duration-500
        ${active
          ? `${color} bg-opacity-20 border-current shadow-lg shadow-current/20`
          : 'text-white/30 border-white/[0.06] bg-white/[0.02]'
        }`}>
        <Icon className="w-5 h-5 xl:w-6 xl:h-6" />
      </div>
      <span className={`text-[10px] xl:text-xs font-medium tracking-wide whitespace-nowrap ${active ? 'text-white/80' : 'text-white/35'}`}>{label}</span>
    </div>
  )
}

/* ═══════ Feature card ═══════ */
function FeatureCard({ icon: Icon, title, desc, accent, delay }: {
  icon: React.ElementType; title: string; desc: string; accent: string; delay: string
}) {
  return (
    <div
      className="group rounded-xl border border-white/[0.06] bg-white/[0.02] backdrop-blur-sm p-4 hover:border-white/[0.12] hover:bg-white/[0.04] transition-all duration-300 opacity-0"
      style={{ animation: 'slide-up 0.6s ease-out forwards', animationDelay: delay }}
    >
      <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${accent} bg-opacity-15 border border-current/10 mb-3`}>
        <Icon className="w-4 h-4" />
      </div>
      <h3 className="text-[13px] font-semibold text-white/90 mb-1">{title}</h3>
      <p className="text-[11px] text-white/40 leading-relaxed">{desc}</p>
    </div>
  )
}

/* ═══════ Main Login Page ═══════ */
export default function LoginPage() {
  const { login, error: authError, isLoading: authLoading, clearError, authConfig, loginWithSSO } = useAuth()
  const queryClient = useQueryClient()
  const [showPassword, setShowPassword] = useState(false)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [localError, setLocalError] = useState('')

  const error = localError || authError

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setLocalError('')
    clearError()

    if (!username.trim()) { setLocalError('Username is required'); return }
    if (!password.trim()) { setLocalError('Password is required'); return }

    try {
      queryClient.clear()
      await login({ username: username.trim(), password })
    } catch {
      // Error is handled by AuthContext
    }
  }

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#080c14]">
      {/* ═══════ LEFT: Product Showcase (2/3) ═══════ */}
      <div className="hidden lg:flex lg:w-[62%] relative overflow-hidden">
        <DataFlowBg />
        <div className="absolute inset-0 bg-gradient-to-br from-[#080c14] via-[#0b1222]/70 to-[#0a1628]/50" />
        <div className="absolute inset-0 bg-gradient-to-t from-[#080c14] via-transparent to-[#080c14]/40" />

        <div className="relative z-10 flex flex-col justify-between p-10 xl:p-12 w-full">
          {/* Logo */}
          <div>
            <div className="flex items-center gap-3 opacity-0" style={{ animation: 'slide-up 0.5s ease-out forwards' }}>
              <img
                src="/logos/DataForge-AppIcon.png"
                alt="DataForgeAI"
                className="h-12 w-12 object-contain"
              />
              <span className="text-2xl font-bold tracking-tight text-white">
                DataForge<span style={{ color: '#D4A574' }}>AI</span>
                <sup className="text-[10px] text-white/40 ml-0.5 font-normal">&trade;</sup>
              </span>
            </div>
          </div>

          {/* Hero text + Pipeline */}
          <div className="max-w-2xl -mt-6">
            <p className="text-blue-400/60 text-xs font-semibold tracking-[0.2em] uppercase mb-4 opacity-0" style={{ animation: 'slide-up 0.6s ease-out forwards', animationDelay: '150ms' }}>
              Intelligent Data Conversion & Governance
            </p>
            <h2 className="text-3xl xl:text-[2.6rem] font-bold text-white leading-[1.15] mb-5 opacity-0" style={{ animation: 'slide-up 0.6s ease-out forwards', animationDelay: '250ms' }}>
              End-to-End Pipeline{' '}
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-blue-400 via-amber-400 to-emerald-400">
                from Source Data
              </span>
              <br />to ERP Go-Live
            </h2>
            <p className="text-white/40 text-sm leading-relaxed max-w-lg opacity-0" style={{ animation: 'slide-up 0.6s ease-out forwards', animationDelay: '350ms' }}>
              One workbench for the entire data conversion lifecycle — acquisition, profiling, cleansing,
              enrichment, mapping, reconciliation and sign-off. Every record tracked. Every decision governed.
            </p>

            {/* ═══════ Data Conversion Pipeline ═══════ */}
            <div className="mt-8 opacity-0" style={{ animation: 'slide-up 0.6s ease-out forwards', animationDelay: '400ms' }}>
              <p className="text-xs text-white/25 uppercase tracking-[0.15em] font-medium mb-3">Data Conversion Lifecycle</p>
              <div className="flex items-start gap-1 xl:gap-2 flex-nowrap">
                {[
                  { icon: FileInput,      label: 'Acquire',   color: 'text-blue-400',    delay: '500ms'  },
                  { icon: Sparkles,       label: 'Cleanse',   color: 'text-amber-400',   delay: '560ms'  },
                  { icon: ArrowRightLeft, label: 'Transform', color: 'text-orange-400',  delay: '620ms'  },
                  { icon: Gem,            label: 'Enrich',    color: 'text-purple-400',  delay: '680ms'  },
                  { icon: Copy,           label: 'DeDupe',    color: 'text-cyan-400',    delay: '740ms'  },
                  { icon: GitBranch,      label: 'Map',       color: 'text-emerald-400', delay: '800ms'  },
                  { icon: Upload,         label: 'Load',      color: 'text-sky-400',     delay: '860ms'  },
                  { icon: Scale,          label: 'Recon',     color: 'text-pink-400',    delay: '920ms'  },
                  { icon: Shield,         label: 'Govern',    color: 'text-rose-400',    delay: '980ms'  },
                  { icon: CheckSquare,    label: 'Sign-Off',  color: 'text-indigo-400',  delay: '1040ms' },
                  { icon: Rocket,         label: 'Cut Over',  color: 'text-green-400',   delay: '1100ms' },
                ].map((stage, i, arr) => (
                  <span key={stage.label} className="contents">
                    <PipelineStage icon={stage.icon} label={stage.label} color={stage.color} delay={stage.delay} active />
                    {i < arr.length - 1 && <ChevronRight className="w-3 h-3 xl:w-3.5 xl:h-3.5 text-white/10 mt-3.5 xl:mt-[18px] flex-shrink-0" />}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* ═══════ Feature Grid ═══════ */}
          <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 mt-6">
            <FeatureCard
              icon={GitBranch}
              title="Record-Level Lineage"
              desc="Track every transformation from source through load with full audit trail"
              accent="text-blue-400"
              delay="1300ms"
            />
            <FeatureCard
              icon={Brain}
              title="AI-Assisted Mapping"
              desc="Intelligent field mapping with confidence scoring and AI-generated SQL"
              accent="text-amber-400"
              delay="1400ms"
            />
            <FeatureCard
              icon={Pickaxe}
              title="DFMiner — Live SQL"
              desc="Query Oracle Fusion directly via BIP passthrough with schema browser and AI SQL"
              accent="text-teal-400"
              delay="1500ms"
            />
            <FeatureCard
              icon={Shield}
              title="Governed Workflows"
              desc="Stage-gated approvals, versioned mappings, issue tracking and environment deployments"
              accent="text-rose-400"
              delay="1600ms"
            />
          </div>
        </div>
      </div>

      {/* ═══════ RIGHT: Login Form ═══════ */}
      <div className="w-full lg:w-[38%] flex flex-col justify-center px-8 sm:px-12 lg:px-10 xl:px-14 relative bg-[#0a0e18]">
        {/* Divider glow */}
        <div className="absolute left-0 top-0 bottom-0 w-px bg-gradient-to-b from-transparent via-blue-500/15 to-transparent hidden lg:block" />

        <div className="w-full max-w-sm mx-auto">
          {/* Mobile logo */}
          <div className="flex items-center gap-2.5 mb-8 lg:hidden">
            <img src="/logos/DataForge-AppIcon.png" alt="DataForgeAI" className="h-10 w-10 object-contain" />
            <span className="text-xl font-bold tracking-tight text-white">
              DataForge<span style={{ color: '#D4A574' }}>AI</span>
              <sup className="text-[9px] text-white/40 ml-0.5 font-normal">&trade;</sup>
            </span>
          </div>

          {/* Header */}
          <div className="mb-8">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-blue-500/10 border border-blue-500/15 mb-5">
              <Lock className="w-3 h-3 text-blue-400" />
              <span className="text-[11px] text-blue-400 font-medium">Secure Environment</span>
            </div>
            <h2 className="text-2xl font-bold text-white mb-2">Welcome back</h2>
            <p className="text-sm text-white/40">Sign in to your DataForge AI workspace</p>
          </div>

          {/* Form — hidden when local login is disabled (SSO-only mode) */}
          {authConfig?.local_login_enabled !== false && (
          <form onSubmit={handleLogin} className="space-y-5">
            <div className="space-y-2">
              <Label htmlFor="username" className="text-[11px] font-medium text-white/50 uppercase tracking-wider">Username</Label>
              <Input
                id="username" type="text" placeholder="Enter your username"
                value={username} onChange={e => { setUsername(e.target.value); setLocalError('') }}
                autoComplete="username" autoFocus
                className="h-11 bg-white/[0.04] border-white/[0.08] text-white placeholder:text-white/20 focus:border-blue-500/50 focus:ring-blue-500/20 rounded-lg"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="password" className="text-[11px] font-medium text-white/50 uppercase tracking-wider">Password</Label>
              <div className="relative">
                <Input
                  id="password" type={showPassword ? 'text' : 'password'} placeholder="Enter your password"
                  value={password} onChange={e => { setPassword(e.target.value); setLocalError('') }}
                  autoComplete="current-password"
                  className="h-11 bg-white/[0.04] border-white/[0.08] text-white placeholder:text-white/20 focus:border-blue-500/50 focus:ring-blue-500/20 rounded-lg pr-10"
                />
                <button type="button" onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-white/25 hover:text-white/60 transition-colors">
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              <div className="flex justify-end">
                <button type="button" className="text-[11px] text-blue-400/60 hover:text-blue-400 transition-colors">Forgot password?</button>
              </div>
            </div>

            {error && (
              <div className="flex items-center gap-2 text-xs text-red-400 bg-red-500/10 border border-red-500/15 rounded-lg px-3 py-2.5">
                <AlertCircle className="w-4 h-4 flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <Button type="submit" disabled={authLoading}
              className="w-full h-11 bg-gradient-to-r from-blue-600 to-blue-500 hover:from-blue-500 hover:to-blue-400 text-white font-medium rounded-lg shadow-lg shadow-blue-500/20 transition-all duration-300 disabled:opacity-50">
              {authLoading ? (
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Authenticating...</span>
                </div>
              ) : (
                <div className="flex items-center gap-2">
                  <span>Sign In</span>
                  <ArrowRight className="w-4 h-4" />
                </div>
              )}
            </Button>
          </form>
          )}

          {/* SSO section — shown only when Auth0 is configured */}
          {authConfig?.auth0_enabled && (
            <>
              <div className="flex items-center gap-3 my-6">
                <div className="flex-1 h-px bg-white/[0.06]" />
                <span className="text-[10px] text-white/25 uppercase tracking-wider">or</span>
                <div className="flex-1 h-px bg-white/[0.06]" />
              </div>
              <Button
                type="button"
                variant="outline"
                onClick={() => loginWithSSO()}
                className="w-full h-11 bg-white/[0.04] border-white/[0.08] text-white/70 hover:bg-white/[0.08] hover:text-white hover:border-white/[0.12]"
              >
                <Shield className="w-4 h-4 mr-2" />
                Sign in with SSO
              </Button>
            </>
          )}

          {/* Capabilities strip — mobile-visible, desktop subtle */}
          <div className="mt-8 lg:hidden">
            <div className="flex flex-wrap gap-2 justify-center">
              {['Data Pipeline', 'DFMiner', 'AI Mapping', 'Governance'].map(tag => (
                <span key={tag} className="text-[10px] text-white/30 px-2 py-1 rounded-full border border-white/[0.06] bg-white/[0.02]">
                  {tag}
                </span>
              ))}
            </div>
          </div>

          {/* Platform stats — desktop only */}
          <div className="hidden lg:flex items-center justify-center gap-6 mt-8 pt-6 border-t border-white/[0.04]">
            {[
              { value: '11', label: 'Pipeline Stages' },
              { value: 'AI', label: 'SQL & Mapping' },
              { value: '100%', label: 'Audit Trail' },
            ].map(stat => (
              <div key={stat.label} className="text-center">
                <p className="text-sm font-bold text-white/60">{stat.value}</p>
                <p className="text-[10px] text-white/25">{stat.label}</p>
              </div>
            ))}
          </div>

          <div className="mt-6 text-center">
            <p className="text-[10px] text-white/20">
              DataForge AI v1.0 &middot; 2026 &middot; All rights reserved
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
