# ═══════════════════════════════════════════════════════════
# DataForge AI — Dev-Lite Build Script
# Builds and starts only essential services (~3.5 GB RAM).
# Skips: ELK stack, Prometheus, Grafana, Flower, Nginx.
# ═══════════════════════════════════════════════════════════
#
# Usage:
#   .\dev-lite-build.ps1              # Smart build (uses cache)
#   .\dev-lite-build.ps1 -Clean       # Full clean rebuild (no cache, wipes volumes & data)
#   .\dev-lite-build.ps1 -BaseOnly    # Rebuild just the base image
#   .\dev-lite-build.ps1 -Service api # Rebuild a single service
#
# ═══════════════════════════════════════════════════════════

param(
    [switch]$Clean,       # Full clean: stop containers, remove volumes, rebuild without cache
    [switch]$BaseOnly,    # Only rebuild the base image
    [string]$Service,     # Rebuild a specific service (api, worker, frontend)
    [switch]$Help
)

# ── Constants ─────────────────────────────────────────────
$ComposeFiles = @("-f", "docker-compose.yml", "-f", "docker-compose.dev-lite.yml")
$CoreServices = @("postgres", "postgres-clientdata", "redis", "minio", "ai-gateway", "api", "worker", "frontend")
$BuildServices = @("api", "worker", "frontend")

# ── Help ──────────────────────────────────────────────────
if ($Help) {
    Write-Host ""
    Write-Host "DataForge AI — Dev-Lite Build Script" -ForegroundColor Cyan
    Write-Host "════════════════════════════════════" -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "  Builds and runs only essential services (~3.5 GB RAM)." -ForegroundColor DarkGray
    Write-Host "  Skips: ELK stack, Prometheus, Grafana, Flower, Nginx." -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "  .\dev-lite-build.ps1              " -NoNewline -ForegroundColor Yellow; Write-Host "Smart build (cached)"
    Write-Host "  .\dev-lite-build.ps1 -Clean       " -NoNewline -ForegroundColor Yellow; Write-Host "Full clean rebuild (wipes volumes & data)"
    Write-Host "  .\dev-lite-build.ps1 -BaseOnly    " -NoNewline -ForegroundColor Yellow; Write-Host "Rebuild base image only"
    Write-Host "  .\dev-lite-build.ps1 -Service api " -NoNewline -ForegroundColor Yellow; Write-Host "Rebuild single service"
    Write-Host ""
    Write-Host "  Core services:" -ForegroundColor DarkGray
    Write-Host "    postgres, postgres-clientdata, redis, minio," -ForegroundColor DarkGray
    Write-Host "    ai-gateway, api, worker, frontend" -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "  Memory limits (per container):" -ForegroundColor DarkGray
    Write-Host "    postgres: 512M    postgres-clientdata: 512M" -ForegroundColor DarkGray
    Write-Host "    redis: 384M       minio: 512M" -ForegroundColor DarkGray
    Write-Host "    ai-gateway: 256M     api: 768M" -ForegroundColor DarkGray
    Write-Host "    worker: 768M      frontend: 128M" -ForegroundColor DarkGray
    Write-Host ""
    exit 0
}

# ── Enable BuildKit ───────────────────────────────────────
$env:DOCKER_BUILDKIT = 1
$env:COMPOSE_DOCKER_CLI_BUILD = 1

$stopwatch = [System.Diagnostics.Stopwatch]::StartNew()

Write-Host ""
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  DataForge AI — Dev-Lite Build" -ForegroundColor Cyan
Write-Host "  Mode: $(if ($Clean) { 'CLEAN (no cache, wipe volumes)' } else { 'SMART (cached)' })" -ForegroundColor $(if ($Clean) { "Yellow" } else { "Green" })
Write-Host "  Services: $($CoreServices -join ', ')" -ForegroundColor DarkGray
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# ── Step 0 (Clean only): Stop containers & remove volumes ─
if ($Clean) {
    Write-Host "[Step 0] Stopping containers and removing volumes..." -ForegroundColor Yellow

    # Stop and remove containers using dev-lite overlay
    docker compose @ComposeFiles down 2>$null

    # Remove all project volumes
    $projectName = (docker compose @ComposeFiles config --format json 2>$null | ConvertFrom-Json).name
    if (-not $projectName) { $projectName = "df-dasm" }

    $volumes = docker volume ls --filter "name=${projectName}_" --format "{{.Name}}" 2>$null
    if ($volumes) {
        foreach ($vol in $volumes) {
            Write-Host "    Removing volume: $vol" -ForegroundColor DarkGray
            docker volume rm $vol 2>$null
        }
        Write-Host "  All volumes removed (fresh databases on next start)" -ForegroundColor Green
    } else {
        Write-Host "  No volumes to remove" -ForegroundColor Green
    }
    Write-Host ""
}

# ── Step 1: Build Shared Base Image ──────────────────────
Write-Host "[Step 1] Building shared base image (dasm-base)..." -ForegroundColor Yellow
$baseStart = $stopwatch.Elapsed

if ($Clean) {
    docker compose @ComposeFiles --progress=plain build --no-cache base
} else {
    docker compose @ComposeFiles --progress=plain build base
}

if ($LASTEXITCODE -ne 0) {
    Write-Host "  Base image build FAILED!" -ForegroundColor Red
    exit 1
}

$baseDuration = ($stopwatch.Elapsed - $baseStart).TotalSeconds
Write-Host "  Base image built in $([math]::Round($baseDuration))s" -ForegroundColor Green
Write-Host ""

if ($BaseOnly) {
    Write-Host "Base-only build complete." -ForegroundColor Green
    exit 0
}

# ── Step 2: Build Application Services ───────────────────
if ($Service) {
    # Validate service is in the dev-lite set
    if ($Service -notin ($BuildServices + $CoreServices)) {
        Write-Host "  Service '$Service' is not part of dev-lite." -ForegroundColor Red
        Write-Host "  Available: $($BuildServices -join ', ')" -ForegroundColor DarkGray
        exit 1
    }

    Write-Host "[Step 2] Building service '$Service'..." -ForegroundColor Yellow
    $svcStart = $stopwatch.Elapsed

    if ($Clean) {
        docker compose @ComposeFiles --progress=plain build --no-cache $Service
    } else {
        docker compose @ComposeFiles --progress=plain build $Service
    }

    if ($LASTEXITCODE -ne 0) {
        Write-Host "  Service '$Service' build FAILED!" -ForegroundColor Red
        exit 1
    }

    $svcDuration = ($stopwatch.Elapsed - $svcStart).TotalSeconds
    Write-Host "  '$Service' built in $([math]::Round($svcDuration))s" -ForegroundColor Green
} else {
    Write-Host "[Step 2] Building dev-lite services ($($BuildServices -join ', '))..." -ForegroundColor Yellow
    $svcStart = $stopwatch.Elapsed

    if ($Clean) {
        docker compose @ComposeFiles --progress=plain build --no-cache @BuildServices
    } else {
        docker compose @ComposeFiles --progress=plain build @BuildServices
    }

    if ($LASTEXITCODE -ne 0) {
        Write-Host "  Service builds FAILED!" -ForegroundColor Red
        exit 1
    }

    $svcDuration = ($stopwatch.Elapsed - $svcStart).TotalSeconds
    Write-Host "  All dev-lite services built in $([math]::Round($svcDuration))s" -ForegroundColor Green
}

# ── Summary ───────────────────────────────────────────────
$stopwatch.Stop()
$total = [math]::Round($stopwatch.Elapsed.TotalSeconds)

Write-Host ""
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  Build complete in ${total}s" -ForegroundColor Green
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Next steps:" -ForegroundColor DarkGray
Write-Host "    docker compose -f docker-compose.yml -f docker-compose.dev-lite.yml up -d" -ForegroundColor DarkGray
Write-Host "    docker compose -f docker-compose.yml -f docker-compose.dev-lite.yml ps" -ForegroundColor DarkGray
Write-Host "    docker logs df-dasm-api -f" -ForegroundColor DarkGray
Write-Host ""
Write-Host "  Shortcuts:" -ForegroundColor DarkGray
Write-Host "    docker compose -f docker-compose.yml -f docker-compose.dev-lite.yml down    # Stop all" -ForegroundColor DarkGray
Write-Host "    docker compose -f docker-compose.yml -f docker-compose.dev-lite.yml logs -f  # Tail logs" -ForegroundColor DarkGray
Write-Host ""
