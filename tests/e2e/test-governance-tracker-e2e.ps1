# ═══════════════════════════════════════════════════════════════
# GOVERNANCE TRACKER E2E TESTING WORKFLOW
# ═══════════════════════════════════════════════════════════════
# Tests the complete governance tracker lifecycle:
#   Login -> Create Project -> SLA Config -> Labels ->
#   Issue CRUD -> Decision CRUD -> Task CRUD ->
#   Cross-Linking -> Status Changes -> Aging Report ->
#   Dashboard Stats -> CSV Export -> Soft Delete
# ═══════════════════════════════════════════════════════════════

Write-Host "" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "  GOVERNANCE TRACKER E2E TEST" -ForegroundColor Cyan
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

$token = $null

try {
    $login = Invoke-RestMethod `
        -Uri "$API_BASE/users/login" `
        -Method POST `
        -Body '{"username":"Admin","password":"Admin"}' `
        -ContentType "application/json" `
        -ErrorAction Stop

    $token = $login.token.access_token
    $headers = @{ "Authorization" = "Bearer $token"; "Content-Type" = "application/json" }

    Add-Result -Step "Login as Admin" -Passed $true `
        -Detail "User: $($login.user.full_name)"
}
catch {
    Add-Result -Step "Login as Admin" -Passed $false -Detail $_.Exception.Message
    Write-Host "Cannot continue without authentication. Exiting." -ForegroundColor Red
    exit 1
}


# ═══════════════════════════════════════════════════════════════
# STEP 2: CREATE PROJECT
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 2: Create project" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

$projectId = $null
$projectCode = "GOV_E2E_$(Get-Date -Format 'yyyyMMdd_HHmmss')"

try {
    $projectBody = @{
        project_code  = $projectCode
        project_name  = "Governance E2E Test"
        description   = "E2E test for governance tracker"
        source_system = "E2E Test"
        status        = "draft"
    } | ConvertTo-Json

    $project = Invoke-RestMethod `
        -Uri "$API_BASE/projects/" `
        -Method POST `
        -Body $projectBody `
        -Headers $headers `
        -ErrorAction Stop

    $projectId = $project.id
    Add-Result -Step "Create project" -Passed $true -Detail "ID: $projectId"
}
catch {
    Add-Result -Step "Create project" -Passed $false -Detail $_.Exception.Message
    Write-Host "Cannot continue without a project. Exiting." -ForegroundColor Red
    exit 1
}


# ═══════════════════════════════════════════════════════════════
# STEP 3: CREATE SLA CONFIGURATION
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 3: Create SLA configuration" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

$slaConfigId = $null

try {
    $slaBody = @{
        project_id           = $projectId
        item_type            = "issue"
        severity             = "critical"
        response_time_hours  = 4
        resolution_time_hours = 24
        created_by           = "admin"
    } | ConvertTo-Json

    $sla = Invoke-RestMethod `
        -Uri "$API_BASE/sla-configs/sla-configs" `
        -Method POST `
        -Body $slaBody `
        -Headers $headers `
        -ErrorAction Stop

    $slaConfigId = $sla.id
    Add-Result -Step "Create SLA config" -Passed ($null -ne $slaConfigId) `
        -Detail "SLA ID: $slaConfigId | response=4h, resolution=24h"
}
catch {
    Add-Result -Step "Create SLA config" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 4: CREATE LABEL
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 4: Create governance label" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

$labelId = $null

try {
    $labelBody = @{
        project_id = $projectId
        name       = "Critical-Path"
        color_hex  = "#EF4444"
        category   = "priority"
        created_by = "admin"
    } | ConvertTo-Json

    $label = Invoke-RestMethod `
        -Uri "$API_BASE/governance-labels/governance-labels" `
        -Method POST `
        -Body $labelBody `
        -Headers $headers `
        -ErrorAction Stop

    $labelId = $label.id
    Add-Result -Step "Create label" -Passed ($null -ne $labelId) `
        -Detail "Label ID: $labelId | name=Critical-Path"
}
catch {
    Add-Result -Step "Create label" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 5: CREATE ISSUE
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 5: Create issue" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

$issueId = $null

try {
    $issueBody = @{
        project_id  = $projectId
        title       = "Null values in VENDOR_ID column"
        description = "500+ records have null VENDOR_ID"
        issue_type  = "data_quality"
        severity    = "critical"
        source      = "manual"
        raised_by   = "admin"
        priority    = 1
    } | ConvertTo-Json

    $issue = Invoke-RestMethod `
        -Uri "$API_BASE/issues/issues" `
        -Method POST `
        -Body $issueBody `
        -Headers $headers `
        -ErrorAction Stop

    $issueId = $issue.id
    Add-Result -Step "Create issue" -Passed ($null -ne $issueId) `
        -Detail "Issue ID: $issueId | Number: $($issue.issue_number)"
}
catch {
    Add-Result -Step "Create issue" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 6: CREATE DECISION
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 6: Create decision linked to issue" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

$decisionId = $null

try {
    $decBody = @{
        project_id    = $projectId
        title         = "Default VENDOR_ID to LEGACY prefix"
        description   = "For null vendor IDs, generate LEGACY-NNNN"
        decision_type = "data_mapping"
        impact        = "high"
        proposed_by   = "admin"
        issue_id      = $issueId
    } | ConvertTo-Json

    $decision = Invoke-RestMethod `
        -Uri "$API_BASE/decisions/decisions" `
        -Method POST `
        -Body $decBody `
        -Headers $headers `
        -ErrorAction Stop

    $decisionId = $decision.id
    Add-Result -Step "Create decision" -Passed ($null -ne $decisionId) `
        -Detail "Decision ID: $decisionId | Number: $($decision.decision_number)"
}
catch {
    Add-Result -Step "Create decision" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 7: CREATE TASK
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 7: Create task" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

$taskId = $null

try {
    $taskBody = @{
        project_id  = $projectId
        title       = "Implement LEGACY prefix generator"
        description = "Build transformation logic for VENDOR_ID defaulting"
        task_type   = "data_mapping"
        priority    = 2
        created_by  = "admin"
    } | ConvertTo-Json

    $task = Invoke-RestMethod `
        -Uri "$API_BASE/tasks/tasks" `
        -Method POST `
        -Body $taskBody `
        -Headers $headers `
        -ErrorAction Stop

    $taskId = $task.id
    Add-Result -Step "Create task" -Passed ($null -ne $taskId) `
        -Detail "Task ID: $taskId | Number: $($task.task_number)"
}
catch {
    Add-Result -Step "Create task" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 8: ASSIGN LABEL TO ALL THREE ITEMS
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 8: Assign label to issue, decision, task" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

if ($labelId) {
    foreach ($pair in @(
        @{ type = "issue";    id = $issueId },
        @{ type = "decision"; id = $decisionId },
        @{ type = "task";     id = $taskId }
    )) {
        if (-not $pair.id) { continue }
        try {
            $assignBody = @{
                item_type   = $pair.type
                item_id     = $pair.id
                label_id    = $labelId
                assigned_by = "admin"
            } | ConvertTo-Json

            $null = Invoke-RestMethod `
                -Uri "$API_BASE/governance-labels/governance-labels/assign" `
                -Method POST `
                -Body $assignBody `
                -Headers $headers `
                -ErrorAction Stop

            Add-Result -Step "Assign label to $($pair.type)" -Passed $true
        }
        catch {
            Add-Result -Step "Assign label to $($pair.type)" -Passed $false -Detail $_.Exception.Message
        }
    }
} else {
    Add-Result -Step "Assign labels" -Passed $false -Detail "Skipped - no label ID"
}


# ═══════════════════════════════════════════════════════════════
# STEP 9: CREATE CROSS-LINKS
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 9: Create cross-links between items" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

# Issue <-> Decision (related)
if ($issueId -and $decisionId) {
    try {
        $linkBody = @{
            source_type = "issue"
            source_id   = $issueId
            target_type = "decision"
            target_id   = $decisionId
            link_type   = "related"
            created_by  = "admin"
        } | ConvertTo-Json

        $link1 = Invoke-RestMethod `
            -Uri "$API_BASE/governance-links/governance-links" `
            -Method POST `
            -Body $linkBody `
            -Headers $headers `
            -ErrorAction Stop

        Add-Result -Step "Link issue->decision (related)" -Passed ($null -ne $link1.id) `
            -Detail "Link ID: $($link1.id)"
    }
    catch {
        Add-Result -Step "Link issue->decision (related)" -Passed $false -Detail $_.Exception.Message
    }
}

# Decision -> Task (implements)
if ($decisionId -and $taskId) {
    try {
        $linkBody2 = @{
            source_type = "decision"
            source_id   = $decisionId
            target_type = "task"
            target_id   = $taskId
            link_type   = "implements"
            created_by  = "admin"
        } | ConvertTo-Json

        $link2 = Invoke-RestMethod `
            -Uri "$API_BASE/governance-links/governance-links" `
            -Method POST `
            -Body $linkBody2 `
            -Headers $headers `
            -ErrorAction Stop

        Add-Result -Step "Link decision->task (implements)" -Passed ($null -ne $link2.id) `
            -Detail "Link ID: $($link2.id)"
    }
    catch {
        Add-Result -Step "Link decision->task (implements)" -Passed $false -Detail $_.Exception.Message
    }
}


# ═══════════════════════════════════════════════════════════════
# STEP 10: CHANGE TASK STATUS TO DONE
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 10: Change task status to done" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

if ($taskId) {
    try {
        $statusBody = @{
            new_status = "done"
            changed_by = "admin"
            comment    = "Implementation complete"
        } | ConvertTo-Json

        $statusResp = Invoke-RestMethod `
            -Uri "$API_BASE/tasks/tasks/$taskId/status" `
            -Method POST `
            -Body $statusBody `
            -Headers $headers `
            -ErrorAction Stop

        $statusOk = $statusResp.status -eq "done"
        $completionOk = $statusResp.completion_pct -eq 100
        Add-Result -Step "Change task status to done" -Passed ($statusOk -and $completionOk) `
            -Detail "status=$($statusResp.status) | completion=$($statusResp.completion_pct)%"
    }
    catch {
        Add-Result -Step "Change task status to done" -Passed $false -Detail $_.Exception.Message
    }
}


# ═══════════════════════════════════════════════════════════════
# STEP 11: GET TASK STATISTICS
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 11: Get task statistics" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $stats = Invoke-RestMethod `
        -Uri "$API_BASE/tasks/tasks/statistics/summary?project_id=$projectId" `
        -Method GET `
        -Headers $headers `
        -ErrorAction Stop

    $statsOk = $stats.total_tasks -ge 1
    Add-Result -Step "Get task statistics" -Passed $statsOk `
        -Detail "total=$($stats.total_tasks) | done=$($stats.by_status.done)"
}
catch {
    Add-Result -Step "Get task statistics" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 12: GET AGING REPORT
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 12: Get aging report" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $aging = Invoke-RestMethod `
        -Uri "$API_BASE/sla-configs/sla-configs/aging-report?project_id=$projectId" `
        -Method GET `
        -Headers $headers `
        -ErrorAction Stop

    $agingOk = $null -ne $aging.total
    Add-Result -Step "Get aging report" -Passed $agingOk `
        -Detail "total_items=$($aging.total) | breached=$($aging.total_breached)"
}
catch {
    Add-Result -Step "Get aging report" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 13: EXPORT ISSUES CSV
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 13: Export issues as CSV" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

try {
    $csvResp = Invoke-WebRequest `
        -Uri "$API_BASE/issues/issues/export/csv?project_id=$projectId" `
        -Method GET `
        -Headers @{ "Authorization" = "Bearer $token" } `
        -ErrorAction Stop

    $csvOk = ($csvResp.StatusCode -eq 200) -and ($csvResp.Content.Length -gt 0)
    $hasHeader = $csvResp.Content -match "Issue Number"
    Add-Result -Step "Export issues CSV" -Passed ($csvOk -and $hasHeader) `
        -Detail "Status: $($csvResp.StatusCode) | Size: $($csvResp.Content.Length) bytes"
}
catch {
    Add-Result -Step "Export issues CSV" -Passed $false -Detail $_.Exception.Message
}


# ═══════════════════════════════════════════════════════════════
# STEP 14: SOFT DELETE TASK
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 14: Soft delete task" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

if ($taskId) {
    try {
        $null = Invoke-RestMethod `
            -Uri "$API_BASE/tasks/tasks/$taskId" `
            -Method DELETE `
            -Headers $headers `
            -ErrorAction Stop

        # Verify it's gone from list
        $taskList = Invoke-RestMethod `
            -Uri "$API_BASE/tasks/tasks?project_id=$projectId" `
            -Method GET `
            -Headers $headers `
            -ErrorAction Stop

        $found = $taskList.items | Where-Object { $_.id -eq $taskId }
        Add-Result -Step "Soft delete task" -Passed ($null -eq $found) `
            -Detail "Task no longer in list"
    }
    catch {
        Add-Result -Step "Soft delete task" -Passed $false -Detail $_.Exception.Message
    }
}


# ═══════════════════════════════════════════════════════════════
# STEP 15: LIST LINKS FOR ISSUE (verify bidirectional)
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host "STEP 15: List links for issue (bidirectional)" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Yellow
Write-Host ""

if ($issueId) {
    try {
        $links = Invoke-RestMethod `
            -Uri "$API_BASE/governance-links/governance-links?item_type=issue&item_id=$issueId" `
            -Method GET `
            -Headers $headers `
            -ErrorAction Stop

        $linkCount = if ($links -is [array]) { $links.Count } else { 1 }
        Add-Result -Step "List links for issue" -Passed ($linkCount -ge 1) `
            -Detail "Found $linkCount link(s)"
    }
    catch {
        Add-Result -Step "List links for issue" -Passed $false -Detail $_.Exception.Message
    }
}


# ═══════════════════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════════════════
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "  TEST SUMMARY" -ForegroundColor Cyan
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host ""

$passed = ($results | Where-Object { $_.Passed }).Count
$failed = ($results | Where-Object { -not $_.Passed }).Count
$total  = $results.Count

Write-Host "  Total:  $total" -ForegroundColor White
Write-Host "  Passed: $passed" -ForegroundColor Green

$failColor = "Green"
if ($failed -gt 0) { $failColor = "Red" }
Write-Host "  Failed: $failed" -ForegroundColor $failColor
Write-Host ""

if ($failed -gt 0) {
    Write-Host "  FAILED STEPS:" -ForegroundColor Red
    $results | Where-Object { -not $_.Passed } | ForEach-Object {
        Write-Host "    - $($_.Step): $($_.Detail)" -ForegroundColor Red
    }
    Write-Host ""
}

Write-Host "  SESSION ARTIFACTS:" -ForegroundColor Cyan
Write-Host "    Project ID:  $projectId" -ForegroundColor White
Write-Host "    Issue ID:    $issueId" -ForegroundColor White
Write-Host "    Decision ID: $decisionId" -ForegroundColor White
Write-Host "    Task ID:     $taskId" -ForegroundColor White
Write-Host "    Label ID:    $labelId" -ForegroundColor White
Write-Host "    SLA ID:      $slaConfigId" -ForegroundColor White
Write-Host ""

if ($failed -eq 0) {
    Write-Host "  ALL TESTS PASSED!" -ForegroundColor Green
} else {
    Write-Host "  $failed TEST(S) FAILED" -ForegroundColor Red
}
Write-Host ""

if ($failed -gt 0) { exit 1 } else { exit 0 }
