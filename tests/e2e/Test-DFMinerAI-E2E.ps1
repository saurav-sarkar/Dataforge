# ═══════════════════════════════════════════════════════════════
# DFMINER AI E2E TESTING WORKFLOW (Week 23 — Task 23.6)
# ═══════════════════════════════════════════════════════════════
# Tests the DFMiner AI SQL generation lifecycle:
#   Login -> Generate SQL -> Validate SQL -> Explain SQL ->
#   Submit Feedback -> Verify Stats -> Admin Dashboard
# ═══════════════════════════════════════════════════════════════

Write-Host "" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "  DFMINER AI E2E TEST" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host ""

$DASM_API = "http://localhost:8000/api/v1"
$DFMINER_API = "http://localhost:8001/api/dfminer"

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
    $loginResp = Invoke-RestMethod -Uri "$DASM_API/auth/login" -Method POST -Body $loginBody -ContentType "application/json"
    $token = $loginResp.access_token
    $headers = @{ Authorization = "Bearer $token" }
    Add-Result -Step "Login as admin" -Passed ($null -ne $token) -Detail "Token: $($token.Substring(0,20))..."
} catch {
    Add-Result -Step "Login as admin" -Passed $false -Detail $_.Exception.Message
    Write-Host "Cannot continue without auth. Exiting." -ForegroundColor Red
    exit 1
}


# ═══════════════════════════════════════════════════════════════
# STEP 2: LIST CONNECTIONS
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 2: List Connections" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

$connId = $null
try {
    $conns = Invoke-RestMethod -Uri "$DFMINER_API/connections" -Headers $headers
    $activeConns = $conns | Where-Object { $_.is_active -eq $true }
    if ($activeConns.Count -gt 0) {
        $connId = $activeConns[0].id
        Add-Result -Step "List connections" -Passed $true -Detail "Found $($activeConns.Count) active, using: $connId"
    } else {
        Add-Result -Step "List connections" -Passed $true -Detail "No active connections (AI tests will use mock)"
    }
} catch {
    Add-Result -Step "List connections" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 3: AI GENERATE SQL
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 3: Generate SQL" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

$generatedSQL = $null
$queryId = $null
try {
    $genBody = @{
        prompt = "Show all active employees"
        connection_id = if ($connId) { $connId } else { "test-conn" }
    } | ConvertTo-Json
    $genResp = Invoke-RestMethod -Uri "$DFMINER_API/ai/generate-sql" -Method POST -Body $genBody -ContentType "application/json" -Headers $headers
    $generatedSQL = $genResp.generated_sql
    $queryId = $genResp.query_id
    Add-Result -Step "Generate SQL" -Passed ($null -ne $generatedSQL) -Detail "SQL: $($generatedSQL.Substring(0, [Math]::Min(60, $generatedSQL.Length)))... Confidence: $($genResp.confidence)"
} catch {
    Add-Result -Step "Generate SQL" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 4: VALIDATE SQL
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 4: Validate SQL" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

if ($generatedSQL) {
    try {
        $valBody = @{
            sql = $generatedSQL
            connection_id = if ($connId) { $connId } else { "test-conn" }
        } | ConvertTo-Json
        $valResp = Invoke-RestMethod -Uri "$DFMINER_API/ai/validate-sql" -Method POST -Body $valBody -ContentType "application/json" -Headers $headers
        Add-Result -Step "Validate SQL" -Passed ($valResp.score -ge 0) -Detail "Score: $($valResp.score), Valid: $($valResp.valid)"
    } catch {
        Add-Result -Step "Validate SQL" -Passed $false -Detail $_.Exception.Message
    }
} else {
    Add-Result -Step "Validate SQL" -Passed $false -Detail "Skipped — no SQL generated"
}


# ═══════════════════════════════════════════════════════════════
# STEP 5: STRUCTURED EXPLAIN
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 5: Structured Explain" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

if ($generatedSQL) {
    try {
        $explBody = @{
            sql = $generatedSQL
            connection_id = if ($connId) { $connId } else { "test-conn" }
        } | ConvertTo-Json
        $explResp = Invoke-RestMethod -Uri "$DFMINER_API/ai/explain" -Method POST -Body $explBody -ContentType "application/json" -Headers $headers
        Add-Result -Step "Structured explain" -Passed ($null -ne $explResp.explanation) -Detail "Tables: $($explResp.tables_referenced -join ', ')"
    } catch {
        Add-Result -Step "Structured explain" -Passed $false -Detail $_.Exception.Message
    }
} else {
    Add-Result -Step "Structured explain" -Passed $false -Detail "Skipped — no SQL generated"
}


# ═══════════════════════════════════════════════════════════════
# STEP 6: SUBMIT FEEDBACK
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 6: Submit Feedback" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

if ($queryId) {
    try {
        $fbBody = @{
            ai_query_id = $queryId
            rating = 5
            comment = "E2E test — positive feedback"
        } | ConvertTo-Json
        $fbResp = Invoke-RestMethod -Uri "$DFMINER_API/ai/feedback" -Method POST -Body $fbBody -ContentType "application/json" -Headers $headers
        Add-Result -Step "Submit feedback" -Passed ($null -ne $fbResp.id) -Detail "Feedback ID: $($fbResp.id)"
    } catch {
        Add-Result -Step "Submit feedback" -Passed $false -Detail $_.Exception.Message
    }
} else {
    Add-Result -Step "Submit feedback" -Passed $false -Detail "Skipped — no query_id"
}


# ═══════════════════════════════════════════════════════════════
# STEP 7: FEEDBACK STATS
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 7: Feedback Stats" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $statsResp = Invoke-RestMethod -Uri "$DFMINER_API/ai/feedback-stats" -Headers $headers
    Add-Result -Step "Feedback stats" -Passed ($statsResp.total_feedback -ge 0) -Detail "Total: $($statsResp.total_feedback)"
} catch {
    Add-Result -Step "Feedback stats" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 8: ADMIN DASHBOARD
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 8: Admin Dashboard" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $dashResp = Invoke-RestMethod -Uri "$DFMINER_API/admin/dashboard" -Headers $headers
    Add-Result -Step "Admin dashboard" -Passed ($null -ne $dashResp) -Detail "Total queries: $($dashResp.total_queries)"
} catch {
    Add-Result -Step "Admin dashboard" -Passed $false -Detail $_.Exception.Message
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
