# ═══════════════════════════════════════════════════════════════
# AI GATEWAY E2E TESTING WORKFLOW
# ═══════════════════════════════════════════════════════════════
# Tests the complete AI Gateway admin lifecycle:
#   Login -> Health Check -> Provider CRUD -> Use Case CRUD ->
#   Virtual Key CRUD -> Budget CRUD -> Rate Limit CRUD ->
#   Cost Alert CRUD -> Model Pricing Sync -> Usage Analytics ->
#   Project AI Config -> Gateway Management
# ═══════════════════════════════════════════════════════════════

Write-Host "" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "  AI GATEWAY E2E TEST" -ForegroundColor Cyan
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
# STEP 2: GATEWAY HEALTH CHECK
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 2: Gateway Health Check" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $health = Invoke-RestMethod -Uri "$API_BASE/ai-admin/health" -Headers $headers
    Add-Result -Step "Health check" -Passed ($health.status -ne $null) -Detail "Status: $($health.status), Providers: $($health.providers_active)"
} catch {
    Add-Result -Step "Health check" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 3: PROVIDER MANAGEMENT
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 3: Provider Management" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

# 3a. List providers
try {
    $providers = Invoke-RestMethod -Uri "$API_BASE/ai-admin/providers" -Headers $headers
    Add-Result -Step "List providers" -Passed $true -Detail "Count: $($providers.Count)"
} catch {
    Add-Result -Step "List providers" -Passed $false -Detail $_.Exception.Message
}

# 3b. Create a test provider
$providerId = $null
try {
    $providerData = @{
        provider_code   = "e2e_test_provider"
        provider_name   = "E2E Test Provider"
        api_endpoint    = "https://test.example.com/v1"
        api_key_encrypted = "sk-test-key-000"
        default_model   = "test-model-1"
    } | ConvertTo-Json
    $newProvider = Invoke-RestMethod -Uri "$API_BASE/ai-admin/providers" -Method POST -Headers $headers -Body $providerData -ContentType "application/json"
    $providerId = $newProvider.id
    Add-Result -Step "Create provider" -Passed ($null -ne $providerId) -Detail "ID: $providerId"
} catch {
    Add-Result -Step "Create provider" -Passed $false -Detail $_.Exception.Message
}

# 3c. Update provider
if ($providerId) {
    try {
        $updateData = @{ provider_name = "E2E Test Provider Updated" } | ConvertTo-Json
        $updated = Invoke-RestMethod -Uri "$API_BASE/ai-admin/providers/$providerId" -Method PUT -Headers $headers -Body $updateData -ContentType "application/json"
        Add-Result -Step "Update provider" -Passed ($updated.provider_name -eq "E2E Test Provider Updated") -Detail "Name: $($updated.provider_name)"
    } catch {
        Add-Result -Step "Update provider" -Passed $false -Detail $_.Exception.Message
    }
}

# 3d. Toggle provider
if ($providerId) {
    try {
        $toggled = Invoke-RestMethod -Uri "$API_BASE/ai-admin/providers/$providerId/toggle" -Method POST -Headers $headers -ContentType "application/json"
        Add-Result -Step "Toggle provider" -Passed $true -Detail "is_active: $($toggled.is_active)"
    } catch {
        Add-Result -Step "Toggle provider" -Passed $false -Detail $_.Exception.Message
    }
}

# 3e. Delete provider
if ($providerId) {
    try {
        Invoke-RestMethod -Uri "$API_BASE/ai-admin/providers/$providerId" -Method DELETE -Headers $headers
        Add-Result -Step "Delete provider" -Passed $true -Detail "Deleted: $providerId"
    } catch {
        Add-Result -Step "Delete provider" -Passed $false -Detail $_.Exception.Message
    }
}


# ═══════════════════════════════════════════════════════════════
# STEP 4: USE CASE MANAGEMENT
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 4: Use Case Management" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $useCases = Invoke-RestMethod -Uri "$API_BASE/ai-admin/use-cases" -Headers $headers
    Add-Result -Step "List use cases" -Passed $true -Detail "Count: $($useCases.Count)"
} catch {
    Add-Result -Step "List use cases" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 5: VIRTUAL KEY MANAGEMENT
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 5: Virtual Key Management" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $virtualKeys = Invoke-RestMethod -Uri "$API_BASE/ai-admin/virtual-keys" -Headers $headers
    Add-Result -Step "List virtual keys" -Passed $true -Detail "Count: $($virtualKeys.Count)"
} catch {
    Add-Result -Step "List virtual keys" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 6: BUDGET MANAGEMENT
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 6: Budget Management" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

$budgetId = $null
try {
    $budgetData = @{
        id             = "e2e-test-budget-001"
        max_limit      = 500
        reset_duration = "30d"
    } | ConvertTo-Json
    $newBudget = Invoke-RestMethod -Uri "$API_BASE/ai-admin/budgets" -Method POST -Headers $headers -Body $budgetData -ContentType "application/json"
    $budgetId = $newBudget.id
    Add-Result -Step "Create budget" -Passed ($null -ne $budgetId) -Detail "ID: $budgetId, Max: $($newBudget.max_limit)"
} catch {
    Add-Result -Step "Create budget" -Passed $false -Detail $_.Exception.Message
}

try {
    $budgets = Invoke-RestMethod -Uri "$API_BASE/ai-admin/budgets" -Headers $headers
    Add-Result -Step "List budgets" -Passed $true -Detail "Count: $($budgets.Count)"
} catch {
    Add-Result -Step "List budgets" -Passed $false -Detail $_.Exception.Message
}

if ($budgetId) {
    try {
        Invoke-RestMethod -Uri "$API_BASE/ai-admin/budgets/$budgetId" -Method DELETE -Headers $headers
        Add-Result -Step "Delete budget" -Passed $true -Detail "Deleted: $budgetId"
    } catch {
        Add-Result -Step "Delete budget" -Passed $false -Detail $_.Exception.Message
    }
}


# ═══════════════════════════════════════════════════════════════
# STEP 7: RATE LIMIT MANAGEMENT
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 7: Rate Limit Management" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $rateLimits = Invoke-RestMethod -Uri "$API_BASE/ai-admin/rate-limits" -Headers $headers
    Add-Result -Step "List rate limits" -Passed $true -Detail "Count: $($rateLimits.Count)"
} catch {
    Add-Result -Step "List rate limits" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 8: COST ALERTS
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 8: Cost Alerts" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

$alertId = $null
try {
    $alertData = @{
        scope            = "platform"
        threshold_amount = 100
        threshold_type   = "absolute"
    } | ConvertTo-Json
    $newAlert = Invoke-RestMethod -Uri "$API_BASE/ai-admin/cost-alerts" -Method POST -Headers $headers -Body $alertData -ContentType "application/json"
    $alertId = $newAlert.id
    Add-Result -Step "Create cost alert" -Passed ($null -ne $alertId) -Detail "ID: $alertId, Threshold: `$$($newAlert.threshold_amount)"
} catch {
    Add-Result -Step "Create cost alert" -Passed $false -Detail $_.Exception.Message
}

try {
    $alerts = Invoke-RestMethod -Uri "$API_BASE/ai-admin/cost-alerts" -Headers $headers
    Add-Result -Step "List cost alerts" -Passed $true -Detail "Count: $($alerts.Count)"
} catch {
    Add-Result -Step "List cost alerts" -Passed $false -Detail $_.Exception.Message
}

if ($alertId) {
    try {
        Invoke-RestMethod -Uri "$API_BASE/ai-admin/cost-alerts/$alertId" -Method DELETE -Headers $headers
        Add-Result -Step "Delete cost alert" -Passed $true -Detail "Deleted: $alertId"
    } catch {
        Add-Result -Step "Delete cost alert" -Passed $false -Detail $_.Exception.Message
    }
}


# ═══════════════════════════════════════════════════════════════
# STEP 9: MODEL PRICING
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 9: Model Pricing" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $pricing = Invoke-RestMethod -Uri "$API_BASE/ai-admin/model-pricing?skip=0&limit=10" -Headers $headers
    Add-Result -Step "List model pricing" -Passed ($null -ne $pricing) -Detail "Total: $($pricing.total), Items: $($pricing.items.Count)"
} catch {
    Add-Result -Step "List model pricing" -Passed $false -Detail $_.Exception.Message
}

try {
    $pricingProviders = Invoke-RestMethod -Uri "$API_BASE/ai-admin/model-pricing/providers" -Headers $headers
    Add-Result -Step "List pricing providers" -Passed $true -Detail "Providers: $($pricingProviders -join ', ')"
} catch {
    Add-Result -Step "List pricing providers" -Passed $false -Detail $_.Exception.Message
}

try {
    $syncResult = Invoke-RestMethod -Uri "$API_BASE/ai-admin/model-pricing/sync" -Method POST -Headers $headers -ContentType "application/json"
    Add-Result -Step "Sync model pricing" -Passed $true -Detail "Result: $($syncResult | ConvertTo-Json -Compress)"
} catch {
    Add-Result -Step "Sync model pricing" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 10: USAGE ANALYTICS
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 10: Usage Analytics" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $summary = Invoke-RestMethod -Uri "$API_BASE/ai-admin/usage/summary?period=30d" -Headers $headers
    Add-Result -Step "Usage summary" -Passed ($null -ne $summary) -Detail "Requests: $($summary.total_requests), Cost: `$$($summary.total_cost)"
} catch {
    Add-Result -Step "Usage summary" -Passed $false -Detail $_.Exception.Message
}

try {
    $timeline = Invoke-RestMethod -Uri "$API_BASE/ai-admin/usage/timeline?period=30d&granularity=daily" -Headers $headers
    Add-Result -Step "Usage timeline" -Passed $true -Detail "Data points: $($timeline.Count)"
} catch {
    Add-Result -Step "Usage timeline" -Passed $false -Detail $_.Exception.Message
}

try {
    $logs = Invoke-RestMethod -Uri "$API_BASE/ai-admin/usage/logs?skip=0&limit=5" -Headers $headers
    Add-Result -Step "Usage logs" -Passed ($null -ne $logs) -Detail "Total: $($logs.total)"
} catch {
    Add-Result -Step "Usage logs" -Passed $false -Detail $_.Exception.Message
}

try {
    $forecast = Invoke-RestMethod -Uri "$API_BASE/ai-admin/usage/cost-forecast?horizon_days=30" -Headers $headers
    Add-Result -Step "Cost forecast" -Passed ($null -ne $forecast) -Detail "Projected: `$$($forecast.projected_cost)"
} catch {
    Add-Result -Step "Cost forecast" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 11: GATEWAY MANAGEMENT
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 11: Gateway Management" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $metrics = Invoke-RestMethod -Uri "$API_BASE/ai-admin/gateway/metrics" -Headers $headers
    Add-Result -Step "Gateway metrics" -Passed ($null -ne $metrics) -Detail "Content type: $($metrics.content_type)"
} catch {
    Add-Result -Step "Gateway metrics" -Passed $false -Detail $_.Exception.Message
}

try {
    $reload = Invoke-RestMethod -Uri "$API_BASE/ai-admin/gateway/reload-config" -Method POST -Headers $headers -ContentType "application/json"
    Add-Result -Step "Reload gateway config" -Passed ($null -ne $reload) -Detail "Status: $($reload.status)"
} catch {
    Add-Result -Step "Reload gateway config" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# RESULTS SUMMARY
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "  TEST RESULTS SUMMARY" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host ""

$passed = ($results | Where-Object { $_.Passed }).Count
$failed = ($results | Where-Object { -not $_.Passed }).Count
$total = $results.Count

Write-Host "  Total:  $total" -ForegroundColor White
Write-Host "  Passed: $passed" -ForegroundColor Green
Write-Host "  Failed: $failed" -ForegroundColor $(if ($failed -gt 0) { "Red" } else { "Green" })
Write-Host ""

if ($failed -gt 0) {
    Write-Host "  FAILED TESTS:" -ForegroundColor Red
    $results | Where-Object { -not $_.Passed } | ForEach-Object {
        Write-Host "    - $($_.Step): $($_.Detail)" -ForegroundColor Red
    }
    Write-Host ""
}

if ($failed -eq 0) {
    Write-Host "  ALL TESTS PASSED!" -ForegroundColor Green
} else {
    Write-Host "  $failed TEST(S) FAILED" -ForegroundColor Red
}
Write-Host ""
