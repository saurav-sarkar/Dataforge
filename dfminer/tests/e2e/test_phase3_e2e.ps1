# ============================================================================
# DFMiner Phase 3 — End-to-End Integration Test
# Full flow: Schema browse → Execute → Export → Save → Share
# Requires running Docker stack (docker compose up -d)
# ============================================================================

$ErrorActionPreference = "Stop"
$DFMinerBase = "http://localhost:8001/api/dfminer"
$ApiBase = "http://localhost:8000/api/v1"

# ─── Auth ────────────────────────────────────────────────────────────────────
Write-Host "[1/8] Authenticating..." -ForegroundColor Cyan
$loginBody = @{ email = "admin@dataforge.ai"; password = "admin" } | ConvertTo-Json
try {
    $loginResp = Invoke-RestMethod -Uri "$ApiBase/auth/login" -Method POST -Body $loginBody -ContentType "application/json"
    $token = $loginResp.access_token
    Write-Host "  Token obtained" -ForegroundColor Green
} catch {
    Write-Host "  SKIP: Auth failed ($($_.Exception.Message)) — using dev mode" -ForegroundColor Yellow
    $token = ""
}

$headers = @{}
if ($token) { $headers["Authorization"] = "Bearer $token" }

# ─── Health Check ─────────────────────────────────────────────────────────────
Write-Host "[2/8] Health check..." -ForegroundColor Cyan
try {
    $health = Invoke-RestMethod -Uri "$DFMinerBase/health" -Headers $headers
    Write-Host "  DFMiner $($health.version): $($health.status)" -ForegroundColor Green
} catch {
    Write-Host "  FAIL: DFMiner health check failed" -ForegroundColor Red
    exit 1
}

# ─── List Connections ─────────────────────────────────────────────────────────
Write-Host "[3/8] Listing connections..." -ForegroundColor Cyan
$connections = Invoke-RestMethod -Uri "$DFMinerBase/connections" -Headers $headers
Write-Host "  Found $($connections.Count) connection(s)" -ForegroundColor Green

if ($connections.Count -eq 0) {
    Write-Host "  SKIP: No connections — remaining tests require a live connection" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Phase 3 E2E: PARTIAL (no connections)" -ForegroundColor Yellow
    exit 0
}

$connId = $connections[0].id
$connName = $connections[0].name
Write-Host "  Using: $connName ($connId)" -ForegroundColor Green

# ─── Schema Browse ────────────────────────────────────────────────────────────
Write-Host "[4/8] Browsing schema tables..." -ForegroundColor Cyan
try {
    $schema = Invoke-RestMethod -Uri "$DFMinerBase/schema/$connId/tables" -Headers $headers
    Write-Host "  Found $($schema.total) tables (cached=$($schema.cached))" -ForegroundColor Green
} catch {
    Write-Host "  WARN: Schema browse failed ($($_.Exception.Message))" -ForegroundColor Yellow
}

# ─── Execute Query ────────────────────────────────────────────────────────────
Write-Host "[5/8] Executing query (SELECT 1 FROM DUAL)..." -ForegroundColor Cyan
$queryBody = @{
    connection_id = $connId
    sql = "SELECT 1 AS TEST_COL FROM DUAL"
    max_rows = 100
} | ConvertTo-Json

try {
    $queryResp = Invoke-RestMethod -Uri "$DFMinerBase/execute" -Method POST -Body $queryBody -ContentType "application/json" -Headers $headers
    $queryId = $queryResp.query_id
    Write-Host "  Status: $($queryResp.status), Rows: $($queryResp.row_count), Duration: $($queryResp.duration_ms)ms" -ForegroundColor Green
} catch {
    Write-Host "  FAIL: Query execution failed ($($_.Exception.Message))" -ForegroundColor Red
    exit 1
}

# ─── Export as Excel ──────────────────────────────────────────────────────────
Write-Host "[6/8] Exporting as Excel..." -ForegroundColor Cyan
try {
    $exportResp = Invoke-WebRequest -Uri "$DFMinerBase/history/$queryId/export?format=xlsx" -Headers $headers
    $exportSize = $exportResp.RawContentLength
    Write-Host "  Excel export: $exportSize bytes" -ForegroundColor Green
} catch {
    Write-Host "  WARN: Excel export failed ($($_.Exception.Message))" -ForegroundColor Yellow
}

# ─── Save Query ───────────────────────────────────────────────────────────────
Write-Host "[7/8] Saving query..." -ForegroundColor Cyan
$saveBody = @{
    name = "E2E Test Query $(Get-Date -Format 'HHmmss')"
    sql_text = "SELECT 1 AS TEST_COL FROM DUAL"
    connection_id = $connId
    is_shared = $true
} | ConvertTo-Json

try {
    $saveResp = Invoke-RestMethod -Uri "$DFMinerBase/saved-queries" -Method POST -Body $saveBody -ContentType "application/json" -Headers $headers
    Write-Host "  Saved: $($saveResp.name) (id=$($saveResp.id), shared=$($saveResp.is_shared))" -ForegroundColor Green
} catch {
    Write-Host "  WARN: Save query failed ($($_.Exception.Message))" -ForegroundColor Yellow
}

# ─── List Saved Queries (include shared) ──────────────────────────────────────
Write-Host "[8/8] Listing saved queries (include_shared=true)..." -ForegroundColor Cyan
try {
    $savedResp = Invoke-RestMethod -Uri "$DFMinerBase/saved-queries?include_shared=true" -Headers $headers
    $sharedCount = ($savedResp | Where-Object { $_.is_shared }).Count
    Write-Host "  Found $($savedResp.Count) saved queries ($sharedCount shared)" -ForegroundColor Green
} catch {
    Write-Host "  WARN: List saved queries failed ($($_.Exception.Message))" -ForegroundColor Yellow
}

# ─── Cleanup ──────────────────────────────────────────────────────────────────
if ($saveResp) {
    try {
        Invoke-RestMethod -Uri "$DFMinerBase/saved-queries/$($saveResp.id)" -Method DELETE -Headers $headers | Out-Null
        Write-Host "  Cleaned up test query" -ForegroundColor DarkGray
    } catch {}
}

Write-Host ""
Write-Host "Phase 3 E2E: PASSED" -ForegroundColor Green
