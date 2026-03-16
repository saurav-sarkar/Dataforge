# ═══════════════════════════════════════════════════════════
# DataForge AI — Docker Build Script
# Builds shared base image first, then all services
# ═══════════════════════════════════════════════════════════
#
# Usage:
#   .\build.ps1              # Smart build (uses cache)
#   .\build.ps1 -Clean       # Full clean rebuild (no cache, wipes volumes & data)
#   .\build.ps1 -BaseOnly    # Rebuild just the base image
#   .\build.ps1 -Service api # Rebuild a single service
#
# ═══════════════════════════════════════════════════════════

param(
    [switch]$Clean,       # Full clean: stop containers, remove volumes, rebuild without cache
    [switch]$BaseOnly,    # Only rebuild the base image
    [string]$Service,     # Rebuild a specific service (api, worker, frontend, nginx)
    [switch]$Help
)

# ── Help ───────────────────────────────────────────────────
if ($Help) {
    Write-Host ""
    Write-Host "DataForge AI — Docker Build Script" -ForegroundColor Cyan
    Write-Host "═══════════════════════════════════" -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "  .\build.ps1              " -NoNewline -ForegroundColor Yellow; Write-Host "Smart build (cached)"
    Write-Host "  .\build.ps1 -Clean       " -NoNewline -ForegroundColor Yellow; Write-Host "Full clean rebuild (wipes volumes & data)"
    Write-Host "  .\build.ps1 -BaseOnly    " -NoNewline -ForegroundColor Yellow; Write-Host "Rebuild base image only"
    Write-Host "  .\build.ps1 -Service api " -NoNewline -ForegroundColor Yellow; Write-Host "Rebuild single service"
    Write-Host ""
    exit 0
}

# ── Enable BuildKit ────────────────────────────────────────
$env:DOCKER_BUILDKIT = 1
$env:COMPOSE_DOCKER_CLI_BUILD = 1

$cacheFlag = if ($Clean) { "--no-cache" } else { "" }
$stopwatch = [System.Diagnostics.Stopwatch]::StartNew()

Write-Host ""
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  DataForge AI — Docker Build" -ForegroundColor Cyan
Write-Host "  Mode: $(if ($Clean) { 'CLEAN (no cache)' } else { 'SMART (cached)' })" -ForegroundColor $(if ($Clean) { "Yellow" } else { "Green" })
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# ── Step 0 (Clean only): Stop containers & remove volumes ─
if ($Clean) {
    Write-Host "🧹 Step 0: Stopping containers and removing volumes..." -ForegroundColor Yellow

    # Stop and remove containers, networks
    docker compose down 2>$null

    # Remove all project volumes (databases, redis, minio, etc.)
    $projectName = (docker compose config --format json 2>$null | ConvertFrom-Json).name
    if (-not $projectName) { $projectName = "df-dasm" }

    $volumes = docker volume ls --filter "name=${projectName}_" --format "{{.Name}}" 2>$null
    if ($volumes) {
        foreach ($vol in $volumes) {
            Write-Host "    Removing volume: $vol" -ForegroundColor DarkGray
            docker volume rm $vol 2>$null
        }
        Write-Host "  ✅ All DASM volumes removed (fresh database on next start)" -ForegroundColor Green
    } else {
        Write-Host "  ✅ No volumes to remove" -ForegroundColor Green
    }
    Write-Host ""
}

# ── Step 1: Build Shared Base Image ───────────────────────
Write-Host "📦 Step 1: Building shared base image (dasm-base)..." -ForegroundColor Yellow
$baseStart = $stopwatch.Elapsed

if ($Clean) {
    docker compose --progress=plain build --no-cache base
} else {
    docker compose --progress=plain build base
}

if ($LASTEXITCODE -ne 0) {
    Write-Host "  ❌ Base image build FAILED!" -ForegroundColor Red
    exit 1
}

$baseDuration = ($stopwatch.Elapsed - $baseStart).TotalSeconds
Write-Host "  ✅ Base image built in $([math]::Round($baseDuration))s" -ForegroundColor Green
Write-Host ""

if ($BaseOnly) {
    Write-Host "✅ Base-only build complete." -ForegroundColor Green
    exit 0
}

# ── Step 2: Build Application Services ────────────────────
if ($Service) {
    Write-Host "📦 Step 2: Building service '$Service'..." -ForegroundColor Yellow
    $svcStart = $stopwatch.Elapsed

    if ($Clean) {
        docker compose --progress=plain build --no-cache $Service
    } else {
        docker compose --progress=plain build $Service
    }

    if ($LASTEXITCODE -ne 0) {
        Write-Host "  ❌ Service '$Service' build FAILED!" -ForegroundColor Red
        exit 1
    }

    $svcDuration = ($stopwatch.Elapsed - $svcStart).TotalSeconds
    Write-Host "  ✅ '$Service' built in $([math]::Round($svcDuration))s" -ForegroundColor Green
} else {
    Write-Host "📦 Step 2: Building all application services..." -ForegroundColor Yellow
    $svcStart = $stopwatch.Elapsed

    # Build api, worker, frontend, nginx in parallel (BuildKit handles this)
    if ($Clean) {
        docker compose --progress=plain build --no-cache api worker frontend nginx
    } else {
        docker compose --progress=plain build api worker frontend nginx
    }

    if ($LASTEXITCODE -ne 0) {
        Write-Host "  ❌ Service builds FAILED!" -ForegroundColor Red
        exit 1
    }

    $svcDuration = ($stopwatch.Elapsed - $svcStart).TotalSeconds
    Write-Host "  ✅ All services built in $([math]::Round($svcDuration))s" -ForegroundColor Green
}

# ── Summary ────────────────────────────────────────────────
$stopwatch.Stop()
$total = [math]::Round($stopwatch.Elapsed.TotalSeconds)

Write-Host ""
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  ✅ Build complete in ${total}s" -ForegroundColor Green
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Next steps:" -ForegroundColor DarkGray
Write-Host "    docker compose up -d          # Start all services" -ForegroundColor DarkGray
Write-Host "    docker compose ps             # Check status" -ForegroundColor DarkGray
Write-Host "    docker logs df-dasm-api -f    # Watch API logs" -ForegroundColor DarkGray
Write-Host ""
