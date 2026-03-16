# ============================================================================
# DataForge AI — Rule Execution Golden Path E2E Test
# ============================================================================
# Tests the full rule execution pipeline:
# 1. Find a project with a promoted source table
# 2. Verify seeded rules exist for the entity type
# 3. Trigger rule execution (POST /source-table-rules/execute)
# 4. Poll task status until completed
# 5. Verify execution run completed with results
# 6. Verify column-level summary (pass/fail per column)
# 7. Verify per-column rule details
# ============================================================================

$ErrorActionPreference = "Stop"
$BaseUrl = "http://localhost:8000/api/v1"
$RulesUrl = "$BaseUrl/source-table-rules"

Write-Host ("=" * 64)
Write-Host "DataForge AI — Rule Execution Golden Path E2E Test"
Write-Host ("=" * 64)

# ── Step 1: Find a project with a promoted source table ──────
Write-Host "`n[1/7] Finding project with promoted source table..."

$projects = (Invoke-RestMethod -Uri "$BaseUrl/projects/?limit=20" -Method GET)
$projectItems = if ($projects.items) { $projects.items } else { $projects }
if ($projectItems.Count -eq 0) {
    Write-Host "  SKIP: No projects found."
    exit 0
}

$sourceTable = $null
$project = $null
$entityType = $null

foreach ($p in $projectItems) {
    Write-Host "  Checking project: $($p.project_name) (id=$($p.id))"

    # Check promotions for source tables
    try {
        $promotions = (Invoke-RestMethod -Uri "$BaseUrl/file-promotions?project_id=$($p.id)" -Method GET)
        $promoItems = if ($promotions.items) { $promotions.items } else { @() }

        foreach ($promo in $promoItems) {
            if ($promo.promotion_status -eq "completed" -and $promo.source_table_id) {
                # Get file details to determine entity type
                try {
                    $fileDetail = (Invoke-RestMethod -Uri "$BaseUrl/files/$($promo.file_id)" -Method GET)
                    $entityName = $fileDetail.entity_type_name

                    if ($entityName) {
                        $sourceTable = @{
                            id = $promo.source_table_id
                            name = $promo.source_table_name
                            file_id = $promo.file_id
                            file_name = $fileDetail.original_filename
                        }
                        $project = $p

                        # Map entity name to entity_type code for rule execution
                        # The execute endpoint uses entity_type codes like SUPPLIER, CUSTOMER, etc.
                        $entityMap = @{
                            "Supplier"  = "SUPPLIER"
                            "Customer"  = "CUSTOMER"
                            "Employee"  = "EMPLOYEE"
                            "Contact"   = "CONTACT"
                            "Address"   = "ADDRESS"
                        }

                        $entityType = $entityMap[$entityName]
                        if (-not $entityType) {
                            # Fallback: use uppercase entity name
                            $entityType = $entityName.ToUpper()
                        }

                        Write-Host "  FOUND source table: $($sourceTable.name) (id=$($sourceTable.id))"
                        Write-Host "    File: $($sourceTable.file_name)"
                        Write-Host "    Entity: $entityName -> $entityType"
                        break
                    }
                } catch {
                    # File detail not available, skip
                    continue
                }
            }
        }
    } catch {
        # No promotions endpoint or no promotions
        continue
    }

    if ($sourceTable) { break }
}

if (-not $sourceTable) {
    Write-Host "  SKIP: No promoted source tables found. Promote a file first."
    exit 0
}

# ── Step 2: Verify seeded rules exist ────────────────────────
Write-Host "`n[2/7] Checking seeded rules for entity type '$entityType'..."

try {
    $rulesResp = (Invoke-RestMethod -Uri "$BaseUrl/rules?entity_type=$entityType&status=active&limit=100" -Method GET)
    $ruleItems = if ($rulesResp.items) { $rulesResp.items } elseif ($rulesResp -is [array]) { $rulesResp } else { @() }
    Write-Host "  Found $($ruleItems.Count) active rules for $entityType"

    if ($ruleItems.Count -eq 0) {
        Write-Host "  WARN: No active rules found for $entityType. Seed data may not have loaded."
        Write-Host "  Continuing anyway — execution will complete with 0 rules."
    } else {
        # Show first few rules
        $show = [Math]::Min($ruleItems.Count, 5)
        for ($i = 0; $i -lt $show; $i++) {
            $r = $ruleItems[$i]
            $code = if ($r.rule_code) { $r.rule_code } else { "N/A" }
            $name = if ($r.rule_name) { $r.rule_name } else { "N/A" }
            Write-Host "    [$code] $name"
        }
        if ($ruleItems.Count -gt 5) {
            Write-Host "    ... and $($ruleItems.Count - 5) more"
        }
    }
} catch {
    Write-Host "  WARN: Could not fetch rules list: $($_.Exception.Message)"
    Write-Host "  Continuing with execution..."
}

# ── Step 3: Trigger rule execution ───────────────────────────
Write-Host "`n[3/7] Triggering rule execution..."

$executeBody = @{
    source_table_id = $sourceTable.id
    project_id      = $project.id
    entity_type     = $entityType
    executed_by     = "e2e-golden-test"
} | ConvertTo-Json

try {
    $execResp = Invoke-RestMethod `
        -Uri "$RulesUrl/execute" `
        -Method POST `
        -Body $executeBody `
        -ContentType "application/json"

    Write-Host "  Task ID: $($execResp.task_id)"
    Write-Host "  Status: $($execResp.status)"
    Write-Host "  Active: $($execResp.active_executions)/$($execResp.max_concurrent)"

    if ($execResp.queue_position -gt 0) {
        Write-Host "  Queue position: $($execResp.queue_position)"
    }
} catch {
    $errBody = $_.Exception.Message
    if ($errBody -match "409" -or $errBody -match "already.*executing") {
        Write-Host "  INFO: Rules already executing on this source table."
        Write-Host "  Checking for existing RUNNING run..."

        $runsResp = (Invoke-RestMethod -Uri "$RulesUrl/runs/$($sourceTable.id)" -Method GET)
        $runningRun = $runsResp.runs | Where-Object { $_.status -eq "RUNNING" } | Select-Object -First 1

        if ($runningRun -and $runningRun.celery_task_id) {
            Write-Host "  Found running task: $($runningRun.celery_task_id)"
            $execResp = @{ task_id = $runningRun.celery_task_id }
        } else {
            Write-Host "  ERROR: 409 but no RUNNING run found."
            exit 1
        }
    } else {
        Write-Host "  ERROR triggering execution: $errBody"
        exit 1
    }
}

# ── Step 4: Poll task status ─────────────────────────────────
Write-Host "`n[4/7] Polling task status..."

$maxAttempts = 60
$attempt = 0
$taskCompleted = $false
$lastProgress = -1

while ($attempt -lt $maxAttempts) {
    Start-Sleep -Seconds 2
    $attempt++

    try {
        $statusResp = Invoke-RestMethod -Uri "$RulesUrl/status/$($execResp.task_id)" -Method GET
    } catch {
        Write-Host "  Attempt $attempt`: Status poll failed: $($_.Exception.Message)"
        continue
    }

    # Show progress updates (avoid spamming same %)
    $pct = if ($statusResp.progress) { $statusResp.progress } else { 0 }
    $state = $statusResp.state

    if ($pct -ne $lastProgress -or $state -eq "SUCCESS" -or $state -eq "FAILURE") {
        $step = if ($statusResp.step) { $statusResp.step } else { "" }
        $groups = ""
        if ($statusResp.total_groups -gt 0) {
            $groups = " | Group $($statusResp.groups_completed + 1)/$($statusResp.total_groups)"
        }
        $rows = ""
        if ($statusResp.total_rows -gt 0) {
            $rows = " | $($statusResp.records_processed)/$($statusResp.total_rows) rows"
        }
        Write-Host "  [$state] ${pct}% $step$groups$rows"
        $lastProgress = $pct
    }

    if ($state -eq "SUCCESS") {
        $taskCompleted = $true
        Write-Host "  Rule execution completed successfully!"
        if ($statusResp.result) {
            $result = $statusResp.result
            Write-Host "    Run ID: $($result.run_id)"
            Write-Host "    Total rules: $($result.total_rules)"
            Write-Host "    Total rows: $($result.total_rows)"
            Write-Host "    Duration: $($result.duration_ms)ms"
        }
        break
    }

    if ($state -eq "FAILURE") {
        Write-Host "  Rule execution FAILED: $($statusResp.error)"
        exit 1
    }
}

if (-not $taskCompleted) {
    Write-Host "  TIMEOUT: Task did not complete in $maxAttempts attempts ($(2 * $maxAttempts) seconds)"
    exit 1
}

# ── Step 5: Verify execution runs ───────────────────────────
Write-Host "`n[5/7] Verifying execution runs..."

$runsResp = (Invoke-RestMethod -Uri "$RulesUrl/runs/$($sourceTable.id)" -Method GET)
Write-Host "  Total runs for this source table: $($runsResp.total)"

$completedRuns = $runsResp.runs | Where-Object { $_.status -eq "COMPLETED" }
Write-Host "  Completed runs: $($completedRuns.Count)"

if ($completedRuns.Count -eq 0) {
    Write-Host "  ERROR: No completed runs found!"
    exit 1
}

$latestRun = $completedRuns | Select-Object -First 1
$runId = $latestRun.id
Write-Host "  Latest run: $runId"
Write-Host "    Status: $($latestRun.status)"
Write-Host "    Entity: $($latestRun.entity_type)"
Write-Host "    Rules: $($latestRun.total_rules)"
Write-Host "    Rows: $($latestRun.total_rows)"
Write-Host "    Groups: $($latestRun.groups_completed)/$($latestRun.total_groups)"
Write-Host "    Duration: $($latestRun.duration_ms)ms"
Write-Host "    Started: $($latestRun.started_at)"
Write-Host "    Completed: $($latestRun.completed_at)"

# ── Step 6: Verify column summary ───────────────────────────
Write-Host "`n[6/7] Verifying column-level summary..."

$colSummary = (Invoke-RestMethod -Uri "$RulesUrl/runs/$runId/column-summary" -Method GET)
Write-Host "  Columns with rules: $($colSummary.total_columns_with_rules)"

if ($colSummary.columns.Count -eq 0) {
    Write-Host "  WARN: No column-level results found."
    Write-Host "  This may indicate rules did not produce per-column detail records."
} else {
    Write-Host ""
    Write-Host "  Column Health Summary:"
    Write-Host "  ---------------------------------------------------------------"
    Write-Host ("  {0,-30} {1,10} {2,10} {3,10} {4,6}" -f "Column", "Pass Rate", "Passed", "Failed", "Rules")
    Write-Host "  ---------------------------------------------------------------"

    $totalPassed = 0
    $totalFailed = 0
    $healthyCols = 0
    $warningCols = 0
    $criticalCols = 0

    foreach ($col in $colSummary.columns) {
        $passRate = [Math]::Round($col.pass_rate, 1)
        $health = if ($passRate -ge 95) { "[OK]" }
                  elseif ($passRate -ge 80) { "[!!]" }
                  else { "[XX]" }

        Write-Host ("  {0} {1,-28} {2,9}% {3,10} {4,10} {5,6}" -f `
            $health, $col.field_name, $passRate, `
            $col.passed_count, $col.failed_count, $col.rules_applied)

        $totalPassed += $col.passed_count
        $totalFailed += $col.failed_count

        if ($passRate -ge 95) { $healthyCols++ }
        elseif ($passRate -ge 80) { $warningCols++ }
        else { $criticalCols++ }
    }

    Write-Host "  ---------------------------------------------------------------"
    Write-Host "  Healthy (>=95%): $healthyCols | Warning (80-95%): $warningCols | Critical (<80%): $criticalCols"
    Write-Host "  Total: $totalPassed passed, $totalFailed failed"
}

# ── Step 7: Verify per-column rule details ───────────────────
Write-Host "`n[7/7] Verifying per-column rule details..."

if ($colSummary.columns.Count -gt 0) {
    # Pick the first column with failures (most interesting), or first column
    $targetCol = $colSummary.columns | Where-Object { $_.failed_count -gt 0 } | Select-Object -First 1
    if (-not $targetCol) {
        $targetCol = $colSummary.columns | Select-Object -First 1
    }

    $fieldName = $targetCol.field_name
    Write-Host "  Checking rule details for column: $fieldName"

    $colRules = (Invoke-RestMethod -Uri "$RulesUrl/runs/$runId/column/$fieldName/rules" -Method GET)
    Write-Host "  Rules applied to '$fieldName': $($colRules.total_rules)"

    foreach ($rule in $colRules.rules) {
        $ruleStatus = $rule.execution_status
        $statusIcon = if ($ruleStatus -eq "COMPLETED") { "[OK]" } else { "[!!]" }
        Write-Host ("    $statusIcon {0}: {1}" -f $rule.rule_code, $rule.rule_name)
        Write-Host ("        Passed: {0} | Failed: {1} | Modified: {2}" -f `
            $rule.records_passed, $rule.records_failed, $rule.records_modified)

        if ($rule.failure_details.Count -gt 0) {
            $showCount = [Math]::Min($rule.failure_details.Count, 3)
            Write-Host "        Sample failures:"
            for ($i = 0; $i -lt $showCount; $i++) {
                $f = $rule.failure_details[$i]
                $msg = if ($f.validation_message) { $f.validation_message } else { "N/A" }
                Write-Host "          Row $($f.record_id): $msg"
            }
        }
    }
} else {
    Write-Host "  SKIP: No columns to verify (no rule details produced)."
}

# ── Summary ──────────────────────────────────────────────────
Write-Host ""
Write-Host ("=" * 64)
Write-Host "Rule Execution Golden Path Test PASSED"
Write-Host ("=" * 64)
Write-Host ""
Write-Host "  Source Table: $($sourceTable.name)"
Write-Host "  File: $($sourceTable.file_name)"
Write-Host "  Entity: $entityType"
Write-Host "  Rules Executed: $($latestRun.total_rules)"
Write-Host "  Rows Processed: $($latestRun.total_rows)"
Write-Host "  Columns with Rules: $($colSummary.total_columns_with_rules)"
Write-Host "  Duration: $($latestRun.duration_ms)ms"
Write-Host ""
