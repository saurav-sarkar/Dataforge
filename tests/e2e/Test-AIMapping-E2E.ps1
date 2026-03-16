# ═══════════════════════════════════════════════════════════════
# AI MAPPING & CROSS-SYSTEM E2E TEST (Week 23 — Task 23.6)
# ═══════════════════════════════════════════════════════════════
# Tests the cross-system integration + unified dashboard:
#   Login -> Bridge Status -> DFMiner Ref Tables ->
#   Unified Dashboard -> DASM Metrics -> DFMiner Metrics
# ═══════════════════════════════════════════════════════════════

Write-Host "" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "  AI MAPPING & CROSS-SYSTEM E2E TEST" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host ""

$API_BASE = "http://localhost:8000/api/v1"

$results = @()

function Add-Result {
    param(
        [string]$Step,
        [bool]$Passed,
        [string]$Detail = ""
    )
    $script:results += [PSCustomObject]@{
        Step    = $Step
        Passed  = $Passed
        Detail  = $Detail
    }
    if ($Passed) {
        Write-Host "  PASS  $Step" -ForegroundColor Green
    } else {
        Write-Host "  FAIL  $Step" -ForegroundColor Red
    }
    if ($Detail) {
        Write-Host "         $Detail" -ForegroundColor Gray
    }
}


# ═══════════════════════════════════════════════════════════════
# STEP 1: AUTHENTICATION
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 1: Login as Admin" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $loginBody = @{ username = "Admin"; password = "Admin" } | ConvertTo-Json
    $loginResp = Invoke-RestMethod -Uri "$API_BASE/auth/login" -Method POST -Body $loginBody -ContentType "application/json"
    $token = $loginResp.access_token
    $headers = @{ Authorization = "Bearer $token" }
    Add-Result -Step "Login as admin" -Passed ($null -ne $token) -Detail "Token: $($token.Substring(0,20))..."
} catch {
    Add-Result -Step "Login as admin" -Passed $false -Detail $_.Exception.Message
    Write-Host "Cannot continue without auth. Exiting." -ForegroundColor Red
    exit 1
}


# ═══════════════════════════════════════════════════════════════
# STEP 2: CROSS-SYSTEM BRIDGE STATUS
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 2: Bridge Status" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $bridgeResp = Invoke-RestMethod -Uri "$API_BASE/cross-system/bridge-status" -Headers $headers
    Add-Result -Step "Bridge status" -Passed ($bridgeResp.bridge_healthy -eq $true) -Detail "DFMiner refs: $($bridgeResp.dfminer_ref_tables_active), Mappings using: $($bridgeResp.dasm_mappings_using_dfminer_refs)"
} catch {
    Add-Result -Step "Bridge status" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 3: LIST DFMINER REF TABLES
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 3: DFMiner Ref Tables" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $refsResp = Invoke-RestMethod -Uri "$API_BASE/cross-system/dfminer-ref-tables" -Headers $headers
    Add-Result -Step "List DFMiner ref tables" -Passed ($refsResp.total -ge 0) -Detail "Total: $($refsResp.total)"
} catch {
    Add-Result -Step "List DFMiner ref tables" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 4: UNIFIED DASHBOARD
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 4: Unified AI Dashboard" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $dashResp = Invoke-RestMethod -Uri "$API_BASE/ai-dashboard/unified?days=30" -Headers $headers
    Add-Result -Step "Unified dashboard" -Passed ($null -ne $dashResp.generated_at) -Detail "Combined requests: $($dashResp.combined_ai_requests), Accuracy: $($dashResp.combined_accuracy)"
} catch {
    Add-Result -Step "Unified dashboard" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 5: DASM MAPPING METRICS
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 5: DASM Mapping Metrics" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $dasmResp = Invoke-RestMethod -Uri "$API_BASE/ai-dashboard/dasm-mapping-metrics?days=30" -Headers $headers
    Add-Result -Step "DASM mapping metrics" -Passed ($dasmResp.total_suggestions -ge 0) -Detail "Suggestions: $($dasmResp.total_suggestions), Acceptance: $($dasmResp.acceptance_rate)"
} catch {
    Add-Result -Step "DASM mapping metrics" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 6: DFMINER METRICS
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 6: DFMiner Metrics" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $dfmResp = Invoke-RestMethod -Uri "$API_BASE/ai-dashboard/dfminer-metrics?days=30" -Headers $headers
    Add-Result -Step "DFMiner metrics" -Passed ($dfmResp.total_queries -ge 0) -Detail "Queries: $($dfmResp.total_queries), Confidence: $($dfmResp.avg_confidence)"
} catch {
    Add-Result -Step "DFMiner metrics" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "  RESULTS SUMMARY" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host ""

$passed = ($results | Where-Object Passed).Count
$total = $results.Count
$results | Format-Table -AutoSize

Write-Host ""
if ($passed -eq $total) {
    Write-Host "  ALL $total TESTS PASSED" -ForegroundColor Green
} else {
    Write-Host "  $passed / $total TESTS PASSED" -ForegroundColor Yellow
}
Write-Host ""
