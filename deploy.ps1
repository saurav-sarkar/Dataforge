#!/usr/bin/env pwsh
<#
.SYNOPSIS
    DataForge AI - DASM Module — Deployment Script (Windows / PowerShell)

.DESCRIPTION
    Builds, deploys, and announces the DataForge AI stack via Docker Compose.
    After deployment it:
      - Prints all service URLs and default credentials
      - Generates an HTML deployment report (Announce-DataForgeAI-Deployment.html)
      - Sends the report via email to configured recipients

    Host detection:
      Windows  → localhost  (local dev machine)
      Linux    → server IP  (remote access)
      Override → set DEPLOY_HOST in .env or environment

.PARAMETER BuildType
    Environment label: Development (default), Staging, Production

.PARAMETER Version
    Semantic version string (default: from .env APP_VERSION or "1.0.0")

.PARAMETER SkipBuild
    Skip docker compose build (use existing images)

.PARAMETER InfraOnly
    Start only infrastructure services (postgres, redis, minio)

.PARAMETER GenerateHtmlOnly
    Only generate the deployment HTML report — don't start containers

.PARAMETER Clean
    Stop all containers and remove project volumes before building

.PARAMETER NoCache
    Build images with --no-cache (forces full rebuild)

.PARAMETER Recipients
    Email recipients (string array). Also reads DEPLOY_EMAIL_RECIPIENTS from .env.

.PARAMETER NoEmail
    Skip sending deployment email notification

.EXAMPLE
    .\deploy.ps1
    .\deploy.ps1 -BuildType Staging -Version 1.2.0
    .\deploy.ps1 -Recipients "team@example.com","lead@example.com"
    .\deploy.ps1 -NoEmail
    .\deploy.ps1 -Clean -NoCache
#>

param(
    [ValidateSet("Development", "Staging", "Production")]
    [string]$BuildType = "Development",

    [string]$Version = "",

    [switch]$SkipBuild,
    [switch]$InfraOnly,
    [switch]$GenerateHtmlOnly,
    [switch]$Clean,
    [switch]$NoCache,

    [string[]]$Recipients = @(),
    [switch]$NoEmail,

    [Alias("h")]
    [switch]$Help
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# ── Help ─────────────────────────────────────────────────────────────────────
if ($Help) {
    Write-Host ""
    Write-Host "  DataForge AI - DASM Deployment Script" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "  Usage: .\deploy.ps1 [OPTIONS]" -ForegroundColor White
    Write-Host ""
    Write-Host "  Options:" -ForegroundColor Yellow
    Write-Host "    -BuildType <TYPE>      Development | Staging | Production  (default: Development)"
    Write-Host "    -Version <VER>         Semantic version (default: from .env APP_VERSION or 1.0.0)"
    Write-Host "    -SkipBuild             Skip docker compose build"
    Write-Host "    -InfraOnly             Start infra only (postgres, redis, minio)"
    Write-Host "    -GenerateHtmlOnly      Generate HTML report without starting containers"
    Write-Host "    -Clean                 Stop + remove volumes before building"
    Write-Host "    -NoCache               docker compose build --no-cache"
    Write-Host "    -Recipients <EMAILS>   Email recipients (also reads DEPLOY_EMAIL_RECIPIENTS from .env)"
    Write-Host "    -NoEmail               Skip deployment email"
    Write-Host "    -Help, -h              Show this help"
    Write-Host ""
    Write-Host "  Email / Host Config (.env):" -ForegroundColor Yellow
    Write-Host "    DEPLOY_HOST                Override auto-detected host address"
    Write-Host "    DEPLOY_EMAIL_SENDER        Sender address  (default: dataforgeai.workbench@gmail.com)"
    Write-Host "    DEPLOY_EMAIL_APP_PASSWORD   Gmail app password"
    Write-Host "    DEPLOY_EMAIL_RECIPIENTS     Comma-separated recipient list"
    Write-Host ""
    exit 0
}

# =============================================================================
#  PATHS & ENV LOADING
# =============================================================================
$ProjectRoot  = $PSScriptRoot
$EnvFile      = Join-Path $ProjectRoot ".env"
$ComposeFile  = Join-Path $ProjectRoot "docker-compose.yml"
$HtmlOutput   = Join-Path $ProjectRoot "Announce-DataForgeAI-Deployment.html"
$DeployLog    = Join-Path $ProjectRoot "deploy.log"

function Load-EnvFile([string]$Path) {
    $env = @{}
    if (-not (Test-Path $Path)) { return $env }
    Get-Content $Path | ForEach-Object {
        $line = $_.Trim()
        if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
            $parts = $line -split "=", 2
            $env[$parts[0].Trim()] = $parts[1].Trim()
        }
    }
    return $env
}

$envVars = Load-EnvFile $EnvFile

function Env([string]$Key, [string]$Default = "") {
    if ($envVars.ContainsKey($Key)) { return $envVars[$Key] }
    return $Default
}

# =============================================================================
#  RESOLVE VERSION
# =============================================================================
if (-not $Version) {
    $Version = Env "APP_VERSION" "1.0.0"
}

# =============================================================================
#  HOST ADDRESS DETECTION
# =============================================================================
function Resolve-HostAddress {
    # 1. Explicit override
    $override = Env "DEPLOY_HOST" ""
    if ($override) { return $override }

    # 2. Windows → localhost (local dev)
    if ($env:OS -eq "Windows_NT" -or $IsWindows) {
        return "localhost"
    }

    # 3. Linux → primary IP
    try {
        $raw = (& hostname -I 2>$null)
        if ($raw) {
            $ip = ($raw.Trim() -split '\s+')[0]
            if ($ip) { return $ip }
        }
    } catch {}

    # 4. macOS fallback
    try {
        $ip = (& ifconfig en0 2>$null | Select-String 'inet ' | ForEach-Object {
            if ($_ -match 'inet\s+(\d+\.\d+\.\d+\.\d+)') { $Matches[1] }
        })
        if ($ip) { return $ip }
    } catch {}

    return "localhost"
}

$hostAddr = Resolve-HostAddress

# =============================================================================
#  PORT CONFIGURATION
# =============================================================================
$ports = @{
    API            = Env "API_PORT"                 "8000"
    Frontend       = Env "FRONTEND_PORT"            "3001"
    DFMiner        = Env "DFMINER_PORT"             "8001"
    Flower         = Env "FLOWER_PORT"              "5555"
    Grafana        = Env "GRAFANA_PORT"             "3000"
    Prometheus     = Env "PROMETHEUS_PORT"           "9091"
    MinioApi       = Env "MINIO_API_PORT"            "9000"
    MinioConsole   = Env "MINIO_CONSOLE_PORT"        "9001"
    AIGateway      = Env "AI_GATEWAY_PORT"           "8090"
    Elasticsearch  = Env "ELASTICSEARCH_PORT"        "9200"
    Kibana         = Env "KIBANA_PORT"               "5601"
    Postgres       = Env "POSTGRES_PORT"             "5432"
    PostgresClient = Env "CLIENTDATA_POSTGRES_PORT"  "5433"
    Redis          = Env "REDIS_PORT"                "6379"
    Nginx          = Env "NGINX_HTTP_PORT"           "80"
    Metrics        = Env "METRICS_PORT"              "9090"
}

# =============================================================================
#  EMAIL CONFIGURATION
# =============================================================================
$emailSender   = Env "DEPLOY_EMAIL_SENDER"       "dataforgeai.workbench@gmail.com"
$emailPassword = Env "DEPLOY_EMAIL_APP_PASSWORD"  "hqca jxab bjqh ycvz"

# Merge recipients: -Recipients param > DEPLOY_EMAIL_RECIPIENTS env > default
if ($Recipients.Count -eq 0) {
    $envRecipients = Env "DEPLOY_EMAIL_RECIPIENTS" "sivakumar.sakthibalan@ethxsoftcon.com"
    if ($envRecipients) {
        $Recipients = $envRecipients -split "," | ForEach-Object { $_.Trim() } | Where-Object { $_ }
    }
}

# =============================================================================
#  HELPERS
# =============================================================================
function Write-Header([string]$Text) {
    $line = "=" * 64
    Write-Host ""
    Write-Host $line -ForegroundColor Cyan
    Write-Host "  $Text" -ForegroundColor Cyan
    Write-Host $line -ForegroundColor Cyan
}

function Write-Section([string]$Text) {
    Write-Host ""
    Write-Host "  --- $Text ---" -ForegroundColor Yellow
}

function Write-Row([string]$Label, [string]$Value, [string]$Color = "White") {
    Write-Host ("  {0,-24} {1}" -f $Label, $Value) -ForegroundColor $Color
}

function Write-CredRow([string]$App, [string]$User, [string]$Pass, [string]$Url) {
    Write-Host ("  {0,-20} {1,-28} {2,-20} {3}" -f $App, $User, $Pass, $Url) -ForegroundColor White
}

# =============================================================================
#  BUILD & DEPLOY
# =============================================================================
$containerCount = 0

if (-not $GenerateHtmlOnly) {
    Write-Header "DataForge AI - DASM Deployment ($BuildType)"
    Write-Host "  Version : $Version"
    Write-Host "  Host    : $hostAddr"
    Write-Host "  Time    : $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"

    # ── Clean ────────────────────────────────────────────────────────────────
    if ($Clean) {
        Write-Section "Cleaning: stopping containers and removing project volumes"
        $downOutput = docker compose -f $ComposeFile down --volumes --remove-orphans 2>&1
        $downOutput | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
        Write-Host "  Containers stopped and project volumes removed" -ForegroundColor Yellow
    }

    # ── Start Containers ─────────────────────────────────────────────────────
    if ($InfraOnly) {
        Write-Section "Starting Infrastructure Only"
        $upOutput = docker compose -f $ComposeFile up -d postgres postgres-clientdata redis minio 2>&1
        $upOutput | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
    }
    else {
        if (-not $SkipBuild) {
            Write-Section "Building Images"

            # Base image must be built first — it uses profiles: ["build"]
            # so it is excluded from the default `docker compose build`.
            # API, Worker, and Flower all depend on dasm-base:latest.
            Write-Host "  Building base image (dasm-base)..." -ForegroundColor Yellow
            if ($NoCache) {
                docker compose -f $ComposeFile --profile build build --no-cache base
            } else {
                docker compose -f $ComposeFile --profile build build base
            }
            if ($LASTEXITCODE -ne 0) {
                Write-Host "  ERROR: Base image build failed" -ForegroundColor Red
                exit 1
            }

            Write-Host "  Building application images..." -ForegroundColor Yellow
            if ($NoCache) {
                docker compose -f $ComposeFile build --no-cache
            } else {
                docker compose -f $ComposeFile build
            }
            if ($LASTEXITCODE -ne 0) {
                Write-Host "  ERROR: Application image build failed" -ForegroundColor Red
                exit 1
            }
        }
        Write-Section "Starting All Services"
        $upOutput = docker compose -f $ComposeFile up -d 2>&1
        $upOutput | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
        if ($LASTEXITCODE -ne 0) {
            Write-Host "  ERROR: docker compose up failed" -ForegroundColor Red
            exit 1
        }
    }

    # ── Post-Start Tasks (requires running app containers) ───────────────────
    if (-not $InfraOnly) {
        # Wait for API health
        Write-Section "Waiting for API health check"
        $maxRetries = 30
        $healthy = $false
        for ($i = 1; $i -le $maxRetries; $i++) {
            try {
                $resp = Invoke-WebRequest -Uri "http://localhost:$($ports.API)/health" `
                    -UseBasicParsing -TimeoutSec 3 -ErrorAction SilentlyContinue
                if ($resp.StatusCode -eq 200) {
                    Write-Host "  API healthy after $i attempts" -ForegroundColor Green
                    $healthy = $true
                    break
                }
            } catch { }
            Write-Host "  Attempt $i/$maxRetries ..." -ForegroundColor DarkGray
            Start-Sleep -Seconds 5
        }
        if (-not $healthy) {
            Write-Host "  WARNING: API did not become healthy within timeout" -ForegroundColor Red
        }

        # Ensure Client Data Database exists
        Write-Section "Ensuring Client Data Database Exists"
        $cdUser = Env "CLIENTDATA_POSTGRES_USER" "dataforge_client"
        $cdDb   = Env "CLIENTDATA_POSTGRES_DB"   "dataforge_clientdata"
        try {
            $dbCheck = docker exec df-dasm-postgres-clientdata psql -U $cdUser -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname = '$cdDb'" 2>$null
            if ($dbCheck.Trim() -ne "1") {
                docker exec df-dasm-postgres-clientdata psql -U $cdUser -d postgres -c "CREATE DATABASE $cdDb;"
                Write-Host "  Created database: $cdDb" -ForegroundColor Green
            } else {
                Write-Host "  Client Data database already exists" -ForegroundColor Green
            }
        } catch {
            Write-Host "  WARNING: Could not verify client data DB: $_" -ForegroundColor Yellow
        }

        # Platform DB migrations
        Write-Section "Running Platform DB Migrations"
        try {
            $migOutput = docker exec df-dasm-api alembic upgrade head 2>&1
            $migOutput | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
            if ($LASTEXITCODE -ne 0) {
                Write-Host "  ERROR: Platform DB migration failed" -ForegroundColor Red
            } else {
                Write-Host "  Platform DB migrations completed" -ForegroundColor Green
            }
        } catch {
            Write-Host "  WARNING: Platform DB migration error: $_" -ForegroundColor Yellow
        }

        # Client Data DB migrations
        Write-Section "Running Client Data DB Migrations"
        try {
            $migOutput = docker exec df-dasm-api alembic -c migrations/clientdata/alembic.ini upgrade head 2>&1
            $migOutput | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
            if ($LASTEXITCODE -ne 0) {
                Write-Host "  ERROR: Client Data DB migration failed" -ForegroundColor Red
            } else {
                Write-Host "  Client Data DB migrations completed" -ForegroundColor Green
            }
        } catch {
            Write-Host "  WARNING: Client Data DB migration error: $_" -ForegroundColor Yellow
        }

        # Seed platform data
        $seedDir = Join-Path $ProjectRoot "migrations" "seed_data"
        if (Test-Path $seedDir) {
            $sqlFiles = Get-ChildItem -Path $seedDir -Filter "*.sql" -File
            if ($sqlFiles.Count -gt 0) {
                Write-Section "Seeding Platform Data"
                foreach ($file in $sqlFiles) {
                    try {
                        Write-Host "  Seeding $($file.Name)" -ForegroundColor DarkGray
                        $seedOutput = Get-Content $file.FullName | docker exec -i df-dasm-postgres psql -U (Env "POSTGRES_USER" "dataforge") -d (Env "POSTGRES_DB" "dataforge_platform") 2>&1
                    } catch {
                        Write-Host "  WARNING: Seed error in $($file.Name): $_" -ForegroundColor Yellow
                    }
                }
                Write-Host "  Seed data applied" -ForegroundColor Green
            }
        }
    }

    # Container count
    $containerCount = (docker compose -f $ComposeFile ps --status running -q 2>$null | Measure-Object).Count
    Write-Host ""
    Write-Host "  Running containers: $containerCount" -ForegroundColor Green
}

# =============================================================================
#  RELEASE NOTES (last 15 commits since last tag)
# =============================================================================
$releaseNotes = ""
try {
    $lastTag = git -C $ProjectRoot describe --tags --abbrev=0 2>$null
    if ($lastTag) {
        $releaseNotes = git -C $ProjectRoot log "$lastTag..HEAD" --oneline --no-merges -15 2>$null
    } else {
        $releaseNotes = git -C $ProjectRoot log --oneline --no-merges -15 2>$null
    }
    if ($releaseNotes -is [array]) { $releaseNotes = $releaseNotes -join "`n" }
} catch {
    $releaseNotes = ""
}

# =============================================================================
#  PRINT SERVICE URLs
# =============================================================================
Write-Header "Service URLs  [$hostAddr]"

Write-Section "Application"
Write-Row "Frontend (React)"      "http://${hostAddr}:$($ports.Frontend)"         Green
Write-Row "Backend API"           "http://${hostAddr}:$($ports.API)"              Green
Write-Row "Swagger / OpenAPI"     "http://${hostAddr}:$($ports.API)/docs"         Green
Write-Row "ReDoc"                 "http://${hostAddr}:$($ports.API)/redoc"        Green
Write-Row "Health Check"          "http://${hostAddr}:$($ports.API)/health"       Green
Write-Row "DFMiner"               "http://${hostAddr}:$($ports.DFMiner)"          Green

Write-Section "AI & Task Processing"
Write-Row "AI Gateway (Bifrost)"  "http://${hostAddr}:$($ports.AIGateway)"        Magenta
Write-Row "AI Gateway Health"     "http://${hostAddr}:$($ports.AIGateway)/health" Magenta
Write-Row "Celery Flower"         "http://${hostAddr}:$($ports.Flower)"           Magenta

Write-Section "Storage & Databases"
Write-Row "MinIO Console"         "http://${hostAddr}:$($ports.MinioConsole)"     Yellow
Write-Row "MinIO API"             "http://${hostAddr}:$($ports.MinioApi)"         Yellow
Write-Row "Platform DB (PG)"      "${hostAddr}:$($ports.Postgres)"               Yellow
Write-Row "Client Data DB (PG)"   "${hostAddr}:$($ports.PostgresClient)"         Yellow
Write-Row "Redis"                 "${hostAddr}:$($ports.Redis)"                   Yellow

Write-Section "Monitoring & Logging"
Write-Row "Grafana"               "http://${hostAddr}:$($ports.Grafana)"          Cyan
Write-Row "Prometheus"            "http://${hostAddr}:$($ports.Prometheus)"       Cyan
Write-Row "Kibana"                "http://${hostAddr}:$($ports.Kibana)"           Cyan
Write-Row "Elasticsearch"         "http://${hostAddr}:$($ports.Elasticsearch)"    Cyan
Write-Row "App Metrics"           "http://${hostAddr}:$($ports.Metrics)/metrics"  Cyan

Write-Section "Reverse Proxy"
Write-Row "Nginx"                 "http://${hostAddr}:$($ports.Nginx)"            DarkGray

# =============================================================================
#  PRINT DEFAULT CREDENTIALS
# =============================================================================
Write-Header "Default Login Credentials (DEV)"
Write-Host ""
Write-Host ("  {0,-20} {1,-28} {2,-20} {3}" -f "APPLICATION", "USERNAME", "PASSWORD", "URL") -ForegroundColor DarkCyan
Write-Host ("  " + "-" * 96) -ForegroundColor DarkGray

Write-CredRow "DataForge AI"    "Admin"                                   "Admin"                                    "http://${hostAddr}:$($ports.Frontend)"
Write-CredRow "Swagger API"     "`u{2014}"                                "`u{2014}"                                 "http://${hostAddr}:$($ports.API)/docs"
Write-CredRow "Celery Flower"   (Env "FLOWER_USER" "admin")               (Env "FLOWER_PASSWORD" "change_me")        "http://${hostAddr}:$($ports.Flower)"
Write-CredRow "Grafana"         (Env "GRAFANA_ADMIN_USER" "admin")        (Env "GRAFANA_ADMIN_PASSWORD" "change_me") "http://${hostAddr}:$($ports.Grafana)"
Write-CredRow "MinIO Console"   (Env "MINIO_ROOT_USER" "minioadmin")      (Env "MINIO_ROOT_PASSWORD" "minioadmin")   "http://${hostAddr}:$($ports.MinioConsole)"
Write-CredRow "Platform DB"    (Env "POSTGRES_USER" "dataforge")         (Env "POSTGRES_PASSWORD" "change_me")      "${hostAddr}:$($ports.Postgres)"
Write-CredRow "Client Data DB" (Env "CLIENTDATA_POSTGRES_USER" "dataforge_client") (Env "CLIENTDATA_POSTGRES_PASSWORD" "change_me") "${hostAddr}:$($ports.PostgresClient)"
Write-CredRow "Redis"          "`u{2014}"                                (Env "REDIS_PASSWORD" "change_me")         "${hostAddr}:$($ports.Redis)"

Write-Host ""
Write-Section "Database Connection Strings"
Write-Row "Platform DB"    "postgresql://$(Env 'POSTGRES_USER' 'dataforge'):***@${hostAddr}:$($ports.Postgres)/$(Env 'POSTGRES_DB' 'dataforge_platform')"
Write-Row "Client Data DB" "postgresql://$(Env 'CLIENTDATA_POSTGRES_USER' 'dataforge_client'):***@${hostAddr}:$($ports.PostgresClient)/$(Env 'CLIENTDATA_POSTGRES_DB' 'dataforge_clientdata')"

# =============================================================================
#  QUICK COMMANDS
# =============================================================================
Write-Header "Quick Commands"
Write-Host ""
Write-Host "  # Tail API logs" -ForegroundColor DarkGray
Write-Host "  docker compose logs -f api" -ForegroundColor White
Write-Host ""
Write-Host "  # Run migrations" -ForegroundColor DarkGray
Write-Host "  docker exec -it df-dasm-api alembic upgrade head" -ForegroundColor White
Write-Host ""
Write-Host "  # Run tests" -ForegroundColor DarkGray
Write-Host "  docker exec -it df-dasm-api python -m pytest tests/ -v" -ForegroundColor White
Write-Host ""
Write-Host "  # Open psql (Platform DB)" -ForegroundColor DarkGray
Write-Host "  docker exec -it df-dasm-postgres psql -U $(Env 'POSTGRES_USER' 'dataforge') -d $(Env 'POSTGRES_DB' 'dataforge_platform')" -ForegroundColor White
Write-Host ""
Write-Host "  # Celery worker status" -ForegroundColor DarkGray
Write-Host "  docker exec -it df-dasm-worker celery -A src.workers.celery_app inspect active" -ForegroundColor White
Write-Host ""

# =============================================================================
#  GENERATE HTML DEPLOYMENT REPORT
# =============================================================================
$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

function BuildTypeColor([string]$bt) {
    switch ($bt) {
        "Production"  { "#16a34a" }
        "Staging"     { "#0d9488" }
        "Development" { "#d97706" }
        default       { "#6b7280" }
    }
}

function ReleaseNotesHtml([string]$notes) {
    if (-not $notes -or -not $notes.Trim()) {
        return '<li style="margin-bottom:4px;color:#6b7280;font-style:italic;">No release notes for this build</li>'
    }
    $lines = $notes -split "`n" | Where-Object { $_.Trim() } | Select-Object -First 20
    $items = foreach ($line in $lines) {
        $parts = $line.Trim() -split " ", 2
        if ($parts.Count -eq 2 -and $parts[0].Length -ge 7 -and $parts[0] -match '^[a-f0-9]+$') {
            $hash = $parts[0].Substring(0, 7)
            $msg  = [System.Net.WebUtility]::HtmlEncode($parts[1])
            '<li style="margin-bottom:4px;color:#374151;"><code style="background:#f3f4f6;padding:1px 6px;border-radius:3px;font-size:12px;color:#6b7280;">{0}</code> {1}</li>' -f $hash, $msg
        } else {
            '<li style="margin-bottom:4px;color:#374151;">{0}</li>' -f [System.Net.WebUtility]::HtmlEncode($line.Trim())
        }
    }
    return ($items -join "`n        ")
}

$btColor = BuildTypeColor $BuildType
$rnHtml  = ReleaseNotesHtml $releaseNotes

# Encode logo for email embedding (read at runtime, not hardcoded)
$logoPath = Join-Path (Join-Path (Join-Path (Join-Path $ProjectRoot "frontend") "public") "logos") "DataForge-logo2-email.jpg"
if (Test-Path $logoPath) {
    $logoBytes = [System.IO.File]::ReadAllBytes($logoPath)
    $logoB64 = [Convert]::ToBase64String($logoBytes)
    $logoHtml = '<img src="data:image/jpeg;base64,' + $logoB64 + '" alt="DataForge AI" style="max-width:320px;height:auto;" />'
} else {
    $logoHtml = '<h1 style="margin:0;color:#ffffff;font-size:24px;font-weight:700;letter-spacing:-0.5px;">DataForge AI</h1>'
}

$html = @"
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>DataForge AI - Deployment Report ($Version) - $timestamp</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    @media screen and (max-width: 600px) {
      .report-wrapper { padding: 8px !important; }
      .report-card { border-radius: 8px !important; }
      .report-section { padding: 20px 16px 0 !important; }
      .report-header { padding: 24px 16px !important; }
      .report-footer { padding: 24px 16px !important; }
    }
  </style>
</head>
<body style="margin:0;padding:0;background:#f3f4f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f3f4f6;padding:24px 0;" class="report-wrapper">
<tr><td align="center">
<table width="100%" cellpadding="0" cellspacing="0" style="max-width:1100px;background:#ffffff;border-radius:12px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,0.1);" class="report-card">

  <!-- Header -->
  <tr>
    <td style="background:linear-gradient(135deg,#0f172a 0%,#1d4ed8 100%);padding:32px 40px;text-align:center;" class="report-header">
      $logoHtml
      <p style="margin:8px 0 0;color:#93c5fd;font-size:14px;">Intelligent Data Conversion &amp; Governance Workbench</p>
      <p style="margin:4px 0 0;color:#64748b;font-size:12px;">DASM Module</p>
      <div style="margin-top:16px;">
        <span style="background:$btColor;color:#ffffff;padding:4px 16px;border-radius:20px;font-size:13px;font-weight:600;">
          $BuildType
        </span>
      </div>
    </td>
  </tr>

  <!-- Deployment Summary -->
  <tr>
    <td style="padding:32px 40px 0;" class="report-section">
      <h2 style="margin:0 0 16px;color:#111827;font-size:18px;border-bottom:2px solid #e5e7eb;padding-bottom:8px;">
        Deployment Summary
      </h2>
      <table width="100%" cellpadding="6" cellspacing="0" style="font-size:14px;">
        <tr><td style="color:#6b7280;width:140px;">Version</td><td style="color:#111827;font-weight:600;">$Version</td></tr>
        <tr><td style="color:#6b7280;">Build Type</td><td style="color:#111827;">$BuildType</td></tr>
        <tr><td style="color:#6b7280;">Host</td><td style="color:#111827;font-family:monospace;">$hostAddr</td></tr>
        <tr><td style="color:#6b7280;">Timestamp</td><td style="color:#111827;">$timestamp</td></tr>
        <tr><td style="color:#6b7280;">Containers</td><td style="color:#111827;">$containerCount running</td></tr>
      </table>
    </td>
  </tr>

  <!-- Release Notes -->
  <tr>
    <td style="padding:24px 40px 0;" class="report-section">
      <h2 style="margin:0 0 12px;color:#111827;font-size:18px;border-bottom:2px solid #e5e7eb;padding-bottom:8px;">
        Release Notes
      </h2>
      <ul style="margin:0;padding-left:20px;font-size:14px;line-height:1.6;">
        $rnHtml
      </ul>
    </td>
  </tr>

  <!-- Login Credentials -->
  <tr>
    <td style="padding:24px 40px 0;" class="report-section">
      <h2 style="margin:0 0 12px;color:#111827;font-size:18px;border-bottom:2px solid #e5e7eb;padding-bottom:8px;">
        Login Credentials
      </h2>
      <table width="100%" cellpadding="6" cellspacing="0" style="font-size:13px;border:1px solid #e5e7eb;border-radius:8px;overflow:hidden;">
        <tr style="background:#f3f4f6;">
          <th style="text-align:left;color:#374151;padding:8px 12px;">Application</th>
          <th style="text-align:left;color:#374151;padding:8px 12px;">Username</th>
          <th style="text-align:left;color:#374151;padding:8px 12px;">Password</th>
        </tr>
        <tr><td style="padding:6px 12px;">DataForge AI</td><td style="padding:6px 12px;font-family:monospace;">Admin</td><td style="padding:6px 12px;font-family:monospace;">Admin</td></tr>
        <tr style="background:#f9fafb;"><td style="padding:6px 12px;">Celery Flower</td><td style="padding:6px 12px;font-family:monospace;">$(Env 'FLOWER_USER' 'admin')</td><td style="padding:6px 12px;font-family:monospace;">$(Env 'FLOWER_PASSWORD' 'change_me')</td></tr>
        <tr><td style="padding:6px 12px;">Grafana</td><td style="padding:6px 12px;font-family:monospace;">$(Env 'GRAFANA_ADMIN_USER' 'admin')</td><td style="padding:6px 12px;font-family:monospace;">$(Env 'GRAFANA_ADMIN_PASSWORD' 'change_me')</td></tr>
        <tr style="background:#f9fafb;"><td style="padding:6px 12px;">MinIO Console</td><td style="padding:6px 12px;font-family:monospace;">$(Env 'MINIO_ROOT_USER' 'minioadmin')</td><td style="padding:6px 12px;font-family:monospace;">$(Env 'MINIO_ROOT_PASSWORD' 'minioadmin')</td></tr>
        <tr><td style="padding:6px 12px;">Platform DB</td><td style="padding:6px 12px;font-family:monospace;">$(Env 'POSTGRES_USER' 'dataforge')</td><td style="padding:6px 12px;font-family:monospace;">$(Env 'POSTGRES_PASSWORD' 'change_me')</td></tr>
        <tr style="background:#f9fafb;"><td style="padding:6px 12px;">Client Data DB</td><td style="padding:6px 12px;font-family:monospace;">$(Env 'CLIENTDATA_POSTGRES_USER' 'dataforge_client')</td><td style="padding:6px 12px;font-family:monospace;">$(Env 'CLIENTDATA_POSTGRES_PASSWORD' 'change_me')</td></tr>
        <tr><td style="padding:6px 12px;">Redis</td><td style="padding:6px 12px;font-family:monospace;">&mdash;</td><td style="padding:6px 12px;font-family:monospace;">$(Env 'REDIS_PASSWORD' 'change_me')</td></tr>
      </table>
    </td>
  </tr>

  <!-- Infrastructure URLs -->
  <tr>
    <td style="padding:24px 40px 0;" class="report-section">
      <h2 style="margin:0 0 12px;color:#111827;font-size:18px;border-bottom:2px solid #e5e7eb;padding-bottom:8px;">
        Infrastructure
      </h2>
      <table width="100%" cellpadding="6" cellspacing="0" style="font-size:14px;">
        <tr><td style="color:#6b7280;width:160px;">Frontend (React)</td><td><a href="http://${hostAddr}:$($ports.Frontend)" style="color:#2563eb;">http://${hostAddr}:$($ports.Frontend)</a></td></tr>
        <tr><td style="color:#6b7280;">Backend API</td><td><a href="http://${hostAddr}:$($ports.API)" style="color:#2563eb;">http://${hostAddr}:$($ports.API)</a></td></tr>
        <tr><td style="color:#6b7280;">Swagger / OpenAPI</td><td><a href="http://${hostAddr}:$($ports.API)/docs" style="color:#2563eb;">http://${hostAddr}:$($ports.API)/docs</a></td></tr>
        <tr><td style="color:#6b7280;">DFMiner</td><td><a href="http://${hostAddr}:$($ports.DFMiner)" style="color:#2563eb;">http://${hostAddr}:$($ports.DFMiner)</a></td></tr>
        <tr><td style="color:#6b7280;">AI Gateway</td><td><a href="http://${hostAddr}:$($ports.AIGateway)" style="color:#2563eb;">http://${hostAddr}:$($ports.AIGateway)</a></td></tr>
        <tr><td style="color:#6b7280;">Celery Flower</td><td><a href="http://${hostAddr}:$($ports.Flower)" style="color:#2563eb;">http://${hostAddr}:$($ports.Flower)</a></td></tr>
        <tr><td style="color:#6b7280;">MinIO Console</td><td><a href="http://${hostAddr}:$($ports.MinioConsole)" style="color:#2563eb;">http://${hostAddr}:$($ports.MinioConsole)</a></td></tr>
        <tr><td style="color:#6b7280;">Grafana</td><td><a href="http://${hostAddr}:$($ports.Grafana)" style="color:#2563eb;">http://${hostAddr}:$($ports.Grafana)</a></td></tr>
        <tr><td style="color:#6b7280;">Prometheus</td><td><a href="http://${hostAddr}:$($ports.Prometheus)" style="color:#2563eb;">http://${hostAddr}:$($ports.Prometheus)</a></td></tr>
        <tr><td style="color:#6b7280;">Kibana</td><td><a href="http://${hostAddr}:$($ports.Kibana)" style="color:#2563eb;">http://${hostAddr}:$($ports.Kibana)</a></td></tr>
      </table>
    </td>
  </tr>

  <!-- Database Connection Strings -->
  <tr>
    <td style="padding:24px 40px 0;" class="report-section">
      <h2 style="margin:0 0 12px;color:#111827;font-size:18px;border-bottom:2px solid #e5e7eb;padding-bottom:8px;">
        Database Connections
      </h2>
      <table width="100%" cellpadding="6" cellspacing="0" style="font-size:13px;">
        <tr><td style="color:#6b7280;width:140px;">Platform DB</td><td style="font-family:monospace;color:#111827;">postgresql://$(Env 'POSTGRES_USER' 'dataforge'):***@${hostAddr}:$($ports.Postgres)/$(Env 'POSTGRES_DB' 'dataforge_platform')</td></tr>
        <tr><td style="color:#6b7280;">Client Data DB</td><td style="font-family:monospace;color:#111827;">postgresql://$(Env 'CLIENTDATA_POSTGRES_USER' 'dataforge_client'):***@${hostAddr}:$($ports.PostgresClient)/$(Env 'CLIENTDATA_POSTGRES_DB' 'dataforge_clientdata')</td></tr>
        <tr><td style="color:#6b7280;">Redis</td><td style="font-family:monospace;color:#111827;">redis://:***@${hostAddr}:$($ports.Redis)/0</td></tr>
      </table>
    </td>
  </tr>

  <!-- For Dev Teams -->
  <tr>
    <td style="padding:24px 40px 0;" class="report-section">
      <h2 style="margin:0 0 12px;color:#7c3aed;font-size:16px;border-bottom:2px solid #ede9fe;padding-bottom:8px;">
        For Dev Teams
      </h2>
      <table width="100%" cellpadding="4" cellspacing="0" style="font-size:13px;">
        <tr><td style="color:#6b7280;width:160px;">API Base URL</td><td style="color:#111827;font-family:monospace;">http://${hostAddr}:$($ports.API)/api/v1/</td></tr>
        <tr><td style="color:#6b7280;">DFMiner API</td><td style="color:#111827;font-family:monospace;">http://${hostAddr}:$($ports.DFMiner)/api/dfminer/</td></tr>
        <tr><td style="color:#6b7280;">Tech Stack</td><td style="color:#111827;">FastAPI + SQLAlchemy 2.0 + React 18 + TypeScript</td></tr>
        <tr><td style="color:#6b7280;">Task Queue</td><td style="color:#111827;">Celery + Redis</td></tr>
        <tr><td style="color:#6b7280;">Object Storage</td><td style="color:#111827;">MinIO (S3-compatible)</td></tr>
        <tr><td style="color:#6b7280;">AI Gateway</td><td style="color:#111827;">Bifrost (Claude, GPT-4, Gemini, Bedrock, Ollama)</td></tr>
      </table>
      <p style="font-size:12px;color:#6b7280;margin:8px 0 0;">
        Useful: <code>docker exec -it df-dasm-api alembic upgrade head</code>
      </p>
    </td>
  </tr>

  <!-- For Testing Teams -->
  <tr>
    <td style="padding:24px 40px 0;" class="report-section">
      <h2 style="margin:0 0 12px;color:#0891b2;font-size:16px;border-bottom:2px solid #e0f2fe;padding-bottom:8px;">
        For Testing Teams
      </h2>
      <ul style="margin:0;padding-left:20px;font-size:13px;color:#374151;line-height:1.8;">
        <li><strong>Frontend:</strong> <a href="http://${hostAddr}:$($ports.Frontend)" style="color:#2563eb;">http://${hostAddr}:$($ports.Frontend)</a></li>
        <li><strong>API Docs:</strong> <a href="http://${hostAddr}:$($ports.API)/docs" style="color:#2563eb;">http://${hostAddr}:$($ports.API)/docs</a> (interactive Swagger UI)</li>
        <li><strong>DFMiner:</strong> <a href="http://${hostAddr}:$($ports.DFMiner)" style="color:#2563eb;">http://${hostAddr}:$($ports.DFMiner)</a></li>
        <li><strong>Key Flows:</strong> File Upload, Data Profiling, Column Mapping, Qualification Scoring, Wave Management</li>
        <li><strong>Health Check:</strong> <code>GET http://${hostAddr}:$($ports.API)/health</code></li>
      </ul>
    </td>
  </tr>

  <!-- Footer -->
  <tr>
    <td style="padding:32px 40px;text-align:center;border-top:1px solid #e5e7eb;margin-top:24px;" class="report-footer">
      <p style="margin:0;font-size:12px;color:#9ca3af;">
        Automated deployment notification from DataForge AI
      </p>
      <p style="margin:4px 0 0;font-size:12px;color:#9ca3af;">
        ETHX Softcon Pvt Ltd &middot; $timestamp
      </p>
    </td>
  </tr>

</table>
</td></tr>
</table>
</body>
</html>
"@

# Write HTML file
try {
    $html | Out-File -FilePath $HtmlOutput -Encoding utf8
    Write-Host ""
    Write-Host "  HTML report saved: $HtmlOutput" -ForegroundColor Green
} catch {
    Write-Host "  WARNING: Could not save HTML file: $_" -ForegroundColor Red
}

# =============================================================================
#  SEND DEPLOYMENT EMAIL
# =============================================================================
if (-not $NoEmail -and $Recipients.Count -gt 0) {
    Write-Section "Sending Deployment Email"
    Write-Host "  From : $emailSender"
    Write-Host "  To   : $($Recipients -join ', ')"

    try {
        $subject = "DataForge AI - Deployment Report - $Version ($BuildType) - $timestamp"
        $recipientsCsv = $Recipients -join ","

        # Use Python smtplib for reliable cross-platform email delivery
        $pyScript = @"
import os, smtplib, sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

sender     = os.environ["SMTP_SENDER"]
password   = os.environ["SMTP_PASSWORD"]
recipients = [r.strip() for r in os.environ["SMTP_RECIPIENTS"].split(",") if r.strip()]
subject    = os.environ["SMTP_SUBJECT"]

with open(os.environ["SMTP_HTML_FILE"], "r", encoding="utf-8") as f:
    html_body = f.read()

msg = MIMEMultipart("alternative")
msg["From"]    = f"DataForge AI <{sender}>"
msg["To"]      = ", ".join(recipients)
msg["Subject"] = subject
msg.attach(MIMEText(html_body, "html", "utf-8"))

with smtplib.SMTP("smtp.gmail.com", 587) as server:
    server.starttls()
    server.login(sender, password)
    server.sendmail(sender, recipients, msg.as_string())

print(f"  Delivered to: {', '.join(recipients)}")
"@

        $env:SMTP_SENDER    = $emailSender
        $env:SMTP_PASSWORD  = $emailPassword
        $env:SMTP_RECIPIENTS = $recipientsCsv
        $env:SMTP_SUBJECT   = $subject
        $env:SMTP_HTML_FILE = $HtmlOutput

        $pyResult = $pyScript | python 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  Email sent successfully" -ForegroundColor Green
            Write-Host $pyResult -ForegroundColor Green
        } else {
            throw $pyResult
        }
    } catch {
        Write-Host "  WARNING: Failed to send email: $_" -ForegroundColor Red
        Write-Host "  HTML report is available at: $HtmlOutput" -ForegroundColor Yellow
    } finally {
        # Clean up env vars
        Remove-Item Env:\SMTP_SENDER    -ErrorAction SilentlyContinue
        Remove-Item Env:\SMTP_PASSWORD  -ErrorAction SilentlyContinue
        Remove-Item Env:\SMTP_RECIPIENTS -ErrorAction SilentlyContinue
        Remove-Item Env:\SMTP_SUBJECT   -ErrorAction SilentlyContinue
        Remove-Item Env:\SMTP_HTML_FILE -ErrorAction SilentlyContinue
    }
} elseif (-not $NoEmail) {
    Write-Host ""
    Write-Host "  Email skipped: no recipients configured." -ForegroundColor DarkGray
    Write-Host "  Set DEPLOY_EMAIL_RECIPIENTS in .env or use -Recipients param." -ForegroundColor DarkGray
}

# =============================================================================
#  DONE
# =============================================================================
Write-Header "Deployment Complete"
Write-Host ""
Write-Host "  Open the frontend : http://${hostAddr}:$($ports.Frontend)" -ForegroundColor Green
Write-Host "  Open Swagger docs : http://${hostAddr}:$($ports.API)/docs" -ForegroundColor Green
Write-Host "  HTML report       : $HtmlOutput" -ForegroundColor Green
Write-Host ""

