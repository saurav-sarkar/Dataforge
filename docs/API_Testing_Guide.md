# DataForge AI - DASM API Testing Guide

**Version:** 1.0  
**Date:** December 29, 2025  
**Status:** Ready for Testing  

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Test Environment Setup](#test-environment-setup)
3. [API Documentation Access](#api-documentation-access)
4. [Testing Prerequisites](#testing-prerequisites)
5. [Testing Sequence](#testing-sequence)
6. [Test Scenarios by Priority](#test-scenarios-by-priority)
7. [Sample Test Cases](#sample-test-cases)
8. [Expected Results](#expected-results)
9. [Troubleshooting](#troubleshooting)

---

## 1. Overview

### System Information
- **API Base URL:** `http://localhost:8000`
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **OpenAPI Spec:** `http://localhost:8000/openapi.json`
- **Health Check:** `http://localhost:8000/health`

### Test Credentials
- **Username:** `Admin`
- **Password:** `Admin`
- **Role:** Project Manager (PM)
- **Permissions:** Full access (superuser)

### Available Endpoints
- **Total Endpoints:** 83+
- **Authentication:** JWT Bearer Token
- **Format:** JSON
- **Rate Limits:** None (development)

---

## 2. Test Environment Setup

### Prerequisites
- API is running at `http://localhost:8000`
- PostgreSQL databases are healthy
- All 13 Docker containers are running
- Network connectivity to localhost:8000

### Tools Needed
1. **PowerShell** (for Windows) or **curl** (for Linux/Mac)
2. **Postman** or **Insomnia** (optional, for GUI testing)
3. **Browser** (for Swagger UI testing)
4. **JSON formatter** (optional)

### Verification Commands

```powershell
# Test API is accessible
Invoke-RestMethod -Uri "http://localhost:8000/health"

# Check Swagger UI
Start-Process "http://localhost:8000/docs"

# Get OpenAPI specification
Invoke-RestMethod -Uri "http://localhost:8000/openapi.json" | ConvertTo-Json -Depth 10
```

---

## 3. API Documentation Access

### Swagger UI (Interactive)
**URL:** `http://localhost:8000/docs`

**Features:**
- Try out endpoints directly from browser
- View request/response schemas
- See all available endpoints organized by tags
- Execute test requests with authentication

**How to use:**
1. Open `http://localhost:8000/docs` in browser
2. Click "Authorize" button (top right)
3. Enter JWT token after login
4. Click any endpoint to expand
5. Click "Try it out" to test
6. Fill parameters and click "Execute"

### ReDoc (Read-Only Documentation)
**URL:** `http://localhost:8000/redoc`

**Features:**
- Clean, searchable documentation
- Detailed schema information
- Better for reading and reference
- No interactive testing

### OpenAPI Specification
**URL:** `http://localhost:8000/openapi.json`

**Use for:**
- Importing into Postman
- Generating client SDKs
- Automated testing tools
- API contract validation

---

## 4. Testing Prerequisites

### Required Steps Before Testing

1. **Verify System Health**
   ```powershell
   $health = Invoke-RestMethod -Uri "http://localhost:8000/health"
   $health | ConvertTo-Json
   ```
   
   **Expected:** All databases show "connected" status

2. **Obtain Authentication Token**
   ```powershell
   $body = @{
       username = "Admin"
       password = "Admin"
   } | ConvertTo-Json
   
   $response = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/users/login" -Method POST -Body $body -ContentType "application/json"
   
   $token = $response.token.access_token
   ```

3. **Set Authorization Header**
   ```powershell
   $headers = @{
       "Authorization" = "Bearer $token"
   }
   ```

---

## 5. Testing Sequence

### Phase 1: Core Infrastructure (Priority 1)
**Goal:** Verify basic system functionality

| Order | Test Area | Endpoints | Why First |
|-------|-----------|-----------|-----------|
| 1 | Health Check | `/health` | Verify system is up |
| 2 | Authentication | `/api/v1/users/login` | Required for all other tests |
| 3 | Current User | `/api/v1/users/me` | Verify token works |
| 4 | Roles List | `/api/v1/roles` | Verify RBAC data |

**Estimated Time:** 15 minutes

---

### Phase 2: Master Data Setup (Priority 2)
**Goal:** Create foundational data structures

| Order | Test Area | Endpoints | Dependencies |
|-------|-----------|-----------|--------------|
| 5 | ERP Systems | `/api/v1/erp-systems` | None |
| 6 | ERP Modules | `/api/v1/erp-modules` | ERP Systems |
| 7 | Entity Types | `/api/v1/entity-types` | ERP Modules |
| 8 | Operating Companies | `/api/v1/operating-companies` | None |
| 9 | Projects | `/api/v1/projects` | None |
| 10 | Waves | `/api/v1/waves` | Projects |

**Estimated Time:** 30 minutes

---

### Phase 3: Data Management (Priority 3)
**Goal:** Test data handling workflows

| Order | Test Area | Endpoints | Dependencies |
|-------|-----------|-----------|--------------|
| 11 | Batches | `/api/v1/batches` | Projects, Waves |
| 12 | Datasets | `/api/v1/datasets` | Batches |
| 13 | Dataset Versions | `/api/v1/dataset-versions` | Datasets |
| 14 | File Upload | `/api/v1/files` | Datasets |

**Estimated Time:** 45 minutes

---

### Phase 4: Rules Engine (Priority 3)
**Goal:** Validate business rules functionality

| Order | Test Area | Endpoints | Dependencies |
|-------|-----------|-----------|--------------|
| 15 | Rule Categories | `/api/v1/rule-categories` | None |
| 16 | Rule Scopes | `/api/v1/rule-scopes` | None |
| 17 | Rules | `/api/v1/rules` | Categories, Scopes |
| 18 | Project Rules | `/api/v1/project-rules` | Projects, Rules |
| 19 | Rule Executions | `/api/v1/rule-executions` | Rules, Datasets |
| 20 | Rule Simulator | `/api/v1/rule-simulator` | Rules |

**Estimated Time:** 1 hour

---

### Phase 5: Oracle Integration (Priority 4)
**Goal:** Test ERP integration capabilities

| Order | Test Area | Endpoints | Dependencies |
|-------|-----------|-----------|--------------|
| 21 | Oracle Configs | `/api/v1/oracle-configs` | Entity Types |
| 22 | Oracle Templates | `/api/v1/oracle-templates` | Entity Types |
| 23 | Oracle Payloads | `/api/v1/oracle-payloads` | Templates, Datasets |
| 24 | Oracle Loads | `/api/v1/oracle-loads` | Payloads |
| 25 | Load Monitoring | `/api/v1/oracle-loads/{job_id}/monitor` | Oracle Loads |

**Estimated Time:** 1 hour

---

### Phase 6: Governance & Tracking (Priority 3)
**Goal:** Test governance workflows

| Order | Test Area | Endpoints | Dependencies |
|-------|-----------|-----------|--------------|
| 26 | Issues | `/api/v1/issues` | Projects |
| 27 | Decisions | `/api/v1/decisions` | Projects |
| 28 | Sign-offs | `/api/v1/sign-offs` | Projects |
| 29 | Reconciliations | `/api/v1/reconciliations` | Datasets, Oracle Loads |

**Estimated Time:** 45 minutes

---

### Phase 7: Reporting & Analytics (Priority 4)
**Goal:** Verify reporting capabilities

| Order | Test Area | Endpoints | Dependencies |
|-------|-----------|-----------|--------------|
| 30 | Dashboard | `/api/v1/reports/dashboard` | All data |
| 31 | Quality Metrics | `/api/v1/reports/quality-metrics` | Rule Executions |
| 32 | Load Statistics | `/api/v1/reports/load-statistics` | Oracle Loads |
| 33 | Exports | `/api/v1/reports/export/*` | All data |

**Estimated Time:** 30 minutes

---

### Phase 8: User Management (Priority 2)
**Goal:** Test user and role management

| Order | Test Area | Endpoints | Dependencies |
|-------|-----------|-----------|--------------|
| 34 | User CRUD | `/api/v1/users` | Roles |
| 35 | Role Management | `/api/v1/roles` | None |
| 36 | Permissions Check | `/api/v1/users/check-permission` | Users, Roles |
| 37 | Password Change | `/api/v1/users/{id}/change-password` | Users |

**Estimated Time:** 30 minutes

---

## 6. Test Scenarios by Priority

### Priority 1: Critical Path (Must Pass)

#### 1.1 Health Check
```powershell
# Test: System health check
$health = Invoke-RestMethod -Uri "http://localhost:8000/health"
```

**Expected Result:**
```json
{
  "status": "healthy",
  "databases": {
    "platform": "connected",
    "client_data": "connected"
  }
}
```

#### 1.2 User Login
```powershell
# Test: User authentication
$loginBody = @{
    username = "Admin"
    password = "Admin"
} | ConvertTo-Json

$loginResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/users/login" -Method POST -Body $loginBody -ContentType "application/json"
```

**Expected Result:**
```json
{
  "user": {
    "id": "...",
    "username": "admin",
    "email": "admin@dataforgeai.com",
    "is_active": true,
    "is_superuser": true
  },
  "token": {
    "access_token": "eyJ...",
    "token_type": "bearer",
    "expires_in": 3600
  }
}
```

#### 1.3 Get Current User
```powershell
# Test: Token validation and user profile
$headers = @{ "Authorization" = "Bearer $($loginResponse.token.access_token)" }
$currentUser = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/users/me" -Headers $headers
```

**Expected Result:** User profile with roles and permissions

---

### Priority 2: Core Functionality

#### 2.1 Create Project
```powershell
# Test: Project creation
$projectBody = @{
    project_name = "Test Project - Oracle Fusion Migration"
    project_code = "TEST-OFM-001"
    description = "Test project for API validation"
    client_name = "Test Client Corp"
    start_date = "2025-01-01"
    target_go_live_date = "2025-06-30"
    project_manager = "admin"
    status = "active"
} | ConvertTo-Json

$project = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/projects" -Method POST -Body $projectBody -ContentType "application/json" -Headers $headers
```

**Validation:**
- Response contains project ID
- Status is "active"
- All fields match input

#### 2.2 Create Wave
```powershell
# Test: Wave creation
$waveBody = @{
    wave_name = "Wave 1 - GL and AP"
    wave_number = 1
    project_id = $project.id
    planned_start_date = "2025-01-15"
    planned_end_date = "2025-03-31"
    status = "planning"
} | ConvertTo-Json

$wave = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/waves" -Method POST -Body $waveBody -ContentType "application/json" -Headers $headers
```

#### 2.3 List All Projects
```powershell
# Test: Project listing with pagination
$projects = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/projects?skip=0&limit=10" -Headers $headers
```

**Validation:**
- Response includes pagination metadata
- Total count is accurate
- Items array contains projects

---

### Priority 3: Business Logic

#### 3.1 Create Rule
```powershell
# Test: Business rule creation
$ruleBody = @{
    rule_code = "VAL-001"
    rule_name = "Supplier Name Required"
    description = "Validate supplier name is not empty"
    rule_type = "validation"
    category_id = $categoryId
    scope_id = $scopeId
    severity = "error"
    rule_logic = @{
        field = "supplier_name"
        operator = "is_not_empty"
    }
    is_active = $true
} | ConvertTo-Json

$rule = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/rules" -Method POST -Body $ruleBody -ContentType "application/json" -Headers $headers
```

#### 3.2 Execute Rule
```powershell
# Test: Rule execution on dataset
$executionBody = @{
    rule_id = $rule.id
    dataset_id = $datasetId
    execution_mode = "validate"
} | ConvertTo-Json

$execution = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/rule-executions" -Method POST -Body $executionBody -ContentType "application/json" -Headers $headers
```

---

### Priority 4: Integration Testing

#### 4.1 End-to-End Data Flow
```
1. Create Project
2. Create Wave
3. Create Batch
4. Create Dataset
5. Upload File
6. Create Rules
7. Execute Rules
8. Generate Oracle Payload
9. Execute Load
10. Reconcile
11. Sign-off
```

#### 4.2 Oracle Integration Flow
```
1. Configure Oracle connection
2. Create FBDI template
3. Map dataset to template
4. Generate payload
5. Validate payload
6. Execute load job
7. Monitor progress
8. Check results
9. Handle errors
10. Reconcile
```

---

## 7. Sample Test Cases

### Test Case 1: Complete Project Workflow

**Objective:** Test end-to-end project creation and management

**Steps:**
```powershell
# 1. Login
$token = (Invoke-RestMethod -Uri "http://localhost:8000/api/v1/users/login" -Method POST -Body (@{username="Admin";password="Admin"} | ConvertTo-Json) -ContentType "application/json").token.access_token
$headers = @{"Authorization" = "Bearer $token"}

# 2. Create Project
$project = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/projects" -Method POST -Body (@{
    project_name = "Automated Test Project"
    project_code = "ATP-001"
    client_name = "Test Corp"
    start_date = "2025-01-01"
    target_go_live_date = "2025-06-30"
} | ConvertTo-Json) -ContentType "application/json" -Headers $headers

# 3. Get Project
$retrieved = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/projects/$($project.id)" -Headers $headers

# 4. Update Project
$update = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/projects/$($project.id)" -Method PUT -Body (@{
    description = "Updated description"
} | ConvertTo-Json) -ContentType "application/json" -Headers $headers

# 5. Get Statistics
$stats = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/projects/$($project.id)/statistics" -Headers $headers
```

**Expected Results:**
- ✅ Project created successfully
- ✅ Project retrievable by ID
- ✅ Project updated successfully
- ✅ Statistics returned

---

### Test Case 2: Issue Management Workflow

**Objective:** Test JIRA-style issue tracking

**Steps:**
```powershell
# 1. Create Issue
$issue = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/issues" -Method POST -Body (@{
    project_id = $projectId
    title = "Data validation failure in supplier file"
    description = "Supplier names contain special characters"
    issue_type = "bug"
    priority = "high"
    severity = "major"
} | ConvertTo-Json) -ContentType "application/json" -Headers $headers

# 2. Add Comment
$comment = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/issues/$($issue.id)/comments" -Method POST -Body (@{
    comment_text = "Investigating root cause"
} | ConvertTo-Json) -ContentType "application/json" -Headers $headers

# 3. Assign Issue
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/issues/$($issue.id)/assign" -Method POST -Body (@{
    assigned_to_id = $userId
} | ConvertTo-Json) -ContentType "application/json" -Headers $headers

# 4. Resolve Issue
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/issues/$($issue.id)/resolve" -Method POST -Body (@{
    resolution = "Data cleansed and re-validated"
} | ConvertTo-Json) -ContentType "application/json" -Headers $headers
```

---

### Test Case 3: Reconciliation Workflow

**Objective:** Test data reconciliation after load

**Steps:**
```powershell
# 1. Trigger Reconciliation
$recon = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/reconciliations/trigger" -Method POST -Body (@{
    dataset_id = $datasetId
    oracle_load_job_id = $jobId
    reconciliation_type = "count_and_attribute"
} | ConvertTo-Json) -ContentType "application/json" -Headers $headers

# 2. Check Status
$status = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/reconciliations/$($recon.id)/status" -Headers $headers

# 3. Get Discrepancies
$discrepancies = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/reconciliations/$($recon.id)/discrepancies" -Headers $headers

# 4. Generate Report
$report = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/reconciliations/$($recon.id)/report" -Headers $headers
```

---

## 8. Expected Results

### Success Criteria

| Test Area | Success Metric | Threshold |
|-----------|----------------|-----------|
| Authentication | Login success rate | 100% |
| CRUD Operations | Response time | < 500ms |
| Data Validation | Rule execution accuracy | 100% |
| Oracle Integration | Load success rate | > 95% |
| API Availability | Uptime | > 99% |
| Error Handling | Proper error codes | 100% |

### Response Time Benchmarks

| Operation Type | Expected Time |
|----------------|---------------|
| Simple GET | < 100ms |
| List with pagination | < 200ms |
| Create/Update | < 300ms |
| Complex queries | < 500ms |
| File upload | < 2s per MB |
| Rule execution | < 5s per 1000 records |
| Oracle load | Variable (async) |

---

## 9. Troubleshooting

### Common Issues

#### Issue 1: 401 Unauthorized
**Cause:** Token expired or invalid  
**Solution:** 
```powershell
# Re-authenticate
$token = (Invoke-RestMethod -Uri "http://localhost:8000/api/v1/users/login" -Method POST -Body (@{username="Admin";password="Admin"} | ConvertTo-Json) -ContentType "application/json").token.access_token
$headers = @{"Authorization" = "Bearer $token"}
```

#### Issue 2: 403 Forbidden
**Cause:** Insufficient permissions  
**Solution:** Check user roles and permissions
```powershell
$user = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/users/me" -Headers $headers
$user.active_roles
```

#### Issue 3: 404 Not Found
**Cause:** Resource doesn't exist or wrong endpoint  
**Solution:** Verify endpoint in Swagger UI: `http://localhost:8000/docs`

#### Issue 4: 422 Validation Error
**Cause:** Invalid request body  
**Solution:** Check required fields and data types in API docs

#### Issue 5: 500 Internal Server Error
**Cause:** Server-side error  
**Solution:** Check API logs
```powershell
docker logs df-dasm-api --tail 50
```

---

## 10. Test Report Template

### Test Execution Summary

| Metric | Value |
|--------|-------|
| Test Date | [Date] |
| Tester | [Name] |
| Total Test Cases | [Number] |
| Passed | [Number] |
| Failed | [Number] |
| Blocked | [Number] |
| Pass Rate | [Percentage] |

### Failed Test Cases

| Test ID | Test Name | Expected | Actual | Notes |
|---------|-----------|----------|--------|-------|
| TC-001 | ... | ... | ... | ... |

### Recommendations

1. [Recommendation 1]
2. [Recommendation 2]
3. [Recommendation 3]

---

## Appendix A: Complete Endpoint List

### Authentication & Users
- `POST /api/v1/users/login` - User login
- `POST /api/v1/users/logout` - User logout
- `GET /api/v1/users/me` - Current user profile
- `GET /api/v1/users` - List users
- `POST /api/v1/users` - Create user
- `GET /api/v1/users/{id}` - Get user
- `PUT /api/v1/users/{id}` - Update user
- `DELETE /api/v1/users/{id}` - Delete user

### Roles & Permissions
- `GET /api/v1/roles` - List roles
- `POST /api/v1/roles` - Create role
- `GET /api/v1/roles/{id}` - Get role
- `PUT /api/v1/roles/{id}` - Update role

### Projects & Waves
- `GET /api/v1/projects` - List projects
- `POST /api/v1/projects` - Create project
- `GET /api/v1/projects/{id}` - Get project
- `PUT /api/v1/projects/{id}` - Update project
- `GET /api/v1/projects/{id}/statistics` - Project statistics
- `GET /api/v1/waves` - List waves
- `POST /api/v1/waves` - Create wave
- `GET /api/v1/waves/{id}` - Get wave

### Batches & Datasets
- `GET /api/v1/batches` - List batches
- `POST /api/v1/batches` - Create batch
- `GET /api/v1/datasets` - List datasets
- `POST /api/v1/datasets` - Create dataset
- `GET /api/v1/dataset-versions` - List versions

### Rules Engine
- `GET /api/v1/rules` - List rules
- `POST /api/v1/rules` - Create rule
- `POST /api/v1/rule-executions` - Execute rule
- `GET /api/v1/rule-simulator/{id}/simulate` - Simulate rule

### Oracle Integration
- `GET /api/v1/oracle-configs` - List configs
- `POST /api/v1/oracle-configs` - Create config
- `POST /api/v1/oracle-loads` - Execute load
- `GET /api/v1/oracle-loads/{id}/monitor` - Monitor load

### Governance
- `GET /api/v1/issues` - List issues
- `POST /api/v1/issues` - Create issue
- `GET /api/v1/decisions` - List decisions
- `GET /api/v1/sign-offs` - List sign-offs
- `POST /api/v1/sign-offs` - Create sign-off

### Reporting
- `GET /api/v1/reports/dashboard` - Dashboard
- `GET /api/v1/reports/quality-metrics` - Quality metrics
- `GET /api/v1/reports/load-statistics` - Load statistics

---

## Appendix B: Sample PowerShell Test Script

```powershell
# Complete test automation script
$baseUrl = "http://localhost:8000"
$results = @()

# Test 1: Health Check
try {
    $health = Invoke-RestMethod -Uri "$baseUrl/health"
    $results += @{Test="Health Check"; Status="PASS"; Time=(Get-Date)}
} catch {
    $results += @{Test="Health Check"; Status="FAIL"; Error=$_.Exception.Message}
}

# Test 2: Login
try {
    $login = Invoke-RestMethod -Uri "$baseUrl/api/v1/users/login" -Method POST -Body (@{username="Admin";password="Admin"} | ConvertTo-Json) -ContentType "application/json"
    $token = $login.token.access_token
    $headers = @{"Authorization" = "Bearer $token"}
    $results += @{Test="Login"; Status="PASS"; Time=(Get-Date)}
} catch {
    $results += @{Test="Login"; Status="FAIL"; Error=$_.Exception.Message}
}

# Test 3: Get Current User
try {
    $user = Invoke-RestMethod -Uri "$baseUrl/api/v1/users/me" -Headers $headers
    $results += @{Test="Get Current User"; Status="PASS"; Time=(Get-Date)}
} catch {
    $results += @{Test="Get Current User"; Status="FAIL"; Error=$_.Exception.Message}
}

# Display Results
$results | Format-Table -AutoSize
```

---

**Document Version:** 1.0  
**Last Updated:** December 29, 2025  
**Contact:** DataForge AI Support Team
