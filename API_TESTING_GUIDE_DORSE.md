# 🧪 API TESTING GUIDE - DORSE Customer Data

## 📊 YOUR TEST FILE ANALYSIS

**File:** DORSE-Customers.xlsx
- ✅ **Rows:** 11,987 customers
- ✅ **Columns:** 23 fields
- ✅ **Address Fields:** address1_original, city_original, state_original, zip_original, country_original
- ✅ **Entity Names:** entity_name_original
- ✅ **Contact Info:** PhoneNumber1, EmailAddress1, ContactPerson1

**Data Quality:**
- ✅ ~99% of addresses have street, city, state, zip
- ⚠️ Only 26 rows have country (most are US, can be inferred)
- ✅ Good test dataset for standardization

---

## 🚀 COMPLETE API TESTING WORKFLOW

### **PREREQUISITES**
```powershell
# Set base URL
$BASE_URL = "http://localhost:8000"
$API_BASE = "$BASE_URL/api/v1"

# Set headers for JSON
$headers = @{
    "Content-Type" = "application/json"
}
```

---

## STEP 1: AUTHENTICATION

### **Login to Get Token**
```powershell
# Login
$loginBody = @{
    username = "Admin"
    password = "Admin"
} | ConvertTo-Json

$loginResponse = Invoke-RestMethod `
    -Uri "$API_BASE/users/login" `
    -Method POST `
    -Body $loginBody `
    -ContentType "application/json"

# Extract token
$token = $loginResponse.access_token
Write-Host "✅ Token: $token" -ForegroundColor Green

# Set auth header for future requests
$authHeaders = @{
    "Authorization" = "Bearer $token"
    "Content-Type" = "application/json"
}
```

**curl equivalent:**
```bash
curl -X POST "$API_BASE/users/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"Admin","password":"Admin"}'
```

---

## STEP 2: CREATE PROJECT

### **Create Test Project**
```powershell
$projectBody = @{
    project_code = "DORSE_TEST_001"
    project_name = "DORSE Customer Address Testing"
    description = "Testing address standardization with 11,987 DORSE customer records"
    source_system = "Legacy CRM"
    target_erp_system = "Oracle Fusion"
    start_date = (Get-Date).ToString("yyyy-MM-dd")
    status = "planning"
} | ConvertTo-Json

$project = Invoke-RestMethod `
    -Uri "$API_BASE/projects" `
    -Method POST `
    -Body $projectBody `
    -Headers $authHeaders

$projectId = $project.id
Write-Host "✅ Project Created: $projectId" -ForegroundColor Green
Write-Host "   Name: $($project.project_name)" -ForegroundColor Cyan
```

**curl equivalent:**
```bash
curl -X POST "$API_BASE/projects" \
  -H "Authorization: Bearer $token" \
  -H "Content-Type: application/json" \
  -d '{
    "project_code": "DORSE_TEST_001",
    "project_name": "DORSE Customer Address Testing",
    "description": "Testing with 11,987 customer records",
    "source_system": "Legacy CRM",
    "target_erp_system": "Oracle Fusion",
    "start_date": "2026-01-13",
    "status": "planning"
  }'
```

---

## STEP 3: CREATE WAVE (Optional)

### **Create Conversion Wave**
```powershell
$waveBody = @{
    project_id = $projectId
    wave_code = "WAVE_001"
    wave_name = "Customer Master Data - Wave 1"
    wave_sequence = 1
    description = "Initial customer address data load"
    planned_start_date = (Get-Date).ToString("yyyy-MM-dd")
    status = "planning"
} | ConvertTo-Json

$wave = Invoke-RestMethod `
    -Uri "$API_BASE/waves" `
    -Method POST `
    -Body $waveBody `
    -Headers $authHeaders

$waveId = $wave.id
Write-Host "✅ Wave Created: $waveId" -ForegroundColor Green
```

**curl equivalent:**
```bash
curl -X POST "$API_BASE/waves" \
  -H "Authorization: Bearer $token" \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "'$projectId'",
    "wave_code": "WAVE_001",
    "wave_name": "Customer Master Data - Wave 1",
    "wave_sequence": 1,
    "status": "planning"
  }'
```

---

## STEP 4: CREATE BATCH

### **Create Batch for File Upload**
```powershell
$batchBody = @{
    project_id = $projectId
    wave_id = $waveId  # Optional
    batch_name = "DORSE Customer Address Batch"
    description = "11,987 customer records from DORSE system"
    source_system = "DORSE Legacy"
    entity_type = "CUSTOMER"
    expected_record_count = 11987
} | ConvertTo-Json

$batch = Invoke-RestMethod `
    -Uri "$API_BASE/batches" `
    -Method POST `
    -Body $batchBody `
    -Headers $authHeaders

$batchId = $batch.id
Write-Host "✅ Batch Created: $batchId" -ForegroundColor Green
```

---

## STEP 5: UPLOAD FILE

### **Upload DORSE Excel File**
```powershell
# Path to your file
$filePath = "C:\path\to\DORSE-Customers.xlsx"

# Prepare multipart form data
$form = @{
    file = Get-Item -Path $filePath
    project_id = $projectId
    batch_id = $batchId
    entity_type = "CUSTOMER"
    file_category = "SOURCE_DATA"
    description = "DORSE customer master data with addresses"
}

# Upload file
$upload = Invoke-RestMethod `
    -Uri "$API_BASE/files/upload" `
    -Method POST `
    -Form $form `
    -Headers @{"Authorization" = "Bearer $token"}

$fileId = $upload.file_id
Write-Host "✅ File Uploaded: $fileId" -ForegroundColor Green
Write-Host "   Filename: $($upload.original_filename)" -ForegroundColor Cyan
Write-Host "   Size: $($upload.file_size_formatted)" -ForegroundColor Cyan
Write-Host "   Rows: $($upload.row_count)" -ForegroundColor Cyan
```

**curl equivalent:**
```bash
curl -X POST "$API_BASE/files/upload" \
  -H "Authorization: Bearer $token" \
  -F "file=@DORSE-Customers.xlsx" \
  -F "project_id=$projectId" \
  -F "batch_id=$batchId" \
  -F "entity_type=CUSTOMER" \
  -F "file_category=SOURCE_DATA" \
  -F "description=DORSE customer master data"
```

---

## STEP 6: CREATE DATASET (If Required)

### **Create Dataset from File**
```powershell
$datasetBody = @{
    project_id = $projectId
    dataset_code = "DORSE_CUSTOMERS"
    dataset_name = "DORSE Customer Master"
    domain = "CUSTOMER"
    source_system = "DORSE"
    entity_type_code = "CUSTOMER_MASTER"
    description = "Customer master data with addresses"
} | ConvertTo-Json

$dataset = Invoke-RestMethod `
    -Uri "$API_BASE/datasets" `
    -Method POST `
    -Body $datasetBody `
    -Headers $authHeaders

$datasetId = $dataset.id
Write-Host "✅ Dataset Created: $datasetId" -ForegroundColor Green
```

---

## STEP 7: TRIGGER DATA CLEANING

### **Start Address Standardization**
```powershell
# Trigger cleaning for the uploaded file
$cleaningBody = @{
    file_id = $fileId
    cleaning_rules = @(
        "DC_ADDR_001",  # Parse Multi-line Addresses
        "DC_ADDR_002",  # Extract Suite/Unit
        "DC_ADDR_003",  # Standardize Country Codes
        "DC_ADDR_004"   # Address Validation
        # DC_GEO_001 (OSM) is disabled - won't run
    )
    apply_all_active_rules = $true
} | ConvertTo-Json

$cleaningTask = Invoke-RestMethod `
    -Uri "$API_BASE/cleaning/start" `
    -Method POST `
    -Body $cleaningBody `
    -Headers $authHeaders

$taskId = $cleaningTask.task_id
Write-Host "✅ Cleaning Started: $taskId" -ForegroundColor Green
```

**Alternative - Use specific endpoint:**
```powershell
# If there's a file-specific cleaning endpoint
$cleaningResponse = Invoke-RestMethod `
    -Uri "$API_BASE/files/$fileId/clean" `
    -Method POST `
    -Headers $authHeaders

Write-Host "✅ Cleaning triggered for file: $fileId" -ForegroundColor Green
```

---

## STEP 8: MONITOR PROCESSING

### **Check Task Status**
```powershell
# Poll task status
do {
    Start-Sleep -Seconds 5
    
    $status = Invoke-RestMethod `
        -Uri "$API_BASE/cleaning/status/$taskId" `
        -Method GET `
        -Headers $authHeaders
    
    Write-Host "Status: $($status.status) - Progress: $($status.progress)%" -ForegroundColor Yellow
    
} while ($status.status -in @("pending", "running", "processing"))

if ($status.status -eq "completed") {
    Write-Host "✅ Processing Complete!" -ForegroundColor Green
} else {
    Write-Host "❌ Processing Failed: $($status.error_message)" -ForegroundColor Red
}
```

**curl equivalent:**
```bash
# Check status
curl -X GET "$API_BASE/cleaning/status/$taskId" \
  -H "Authorization: Bearer $token"
```

---

## STEP 9: RETRIEVE RESULTS

### **Get Cleaning Results**
```powershell
$results = Invoke-RestMethod `
    -Uri "$API_BASE/cleaning/results/$fileId" `
    -Method GET `
    -Headers $authHeaders

Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "📊 CLEANING RESULTS SUMMARY" -ForegroundColor Cyan
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "Total Records: $($results.total_records)" -ForegroundColor White
Write-Host "Records Processed: $($results.records_processed)" -ForegroundColor Green
Write-Host "Records with Errors: $($results.records_with_errors)" -ForegroundColor Red
Write-Host "Cleaning Rules Applied: $($results.rules_applied.Count)" -ForegroundColor Yellow
Write-Host ""
Write-Host "Quality Scores:" -ForegroundColor Cyan
Write-Host "  Completeness: $($results.quality_scores.completeness)%" -ForegroundColor White
Write-Host "  Accuracy: $($results.quality_scores.accuracy)%" -ForegroundColor White
Write-Host "  Consistency: $($results.quality_scores.consistency)%" -ForegroundColor White
```

---

## STEP 10: DOWNLOAD CLEANED DATA

### **Download Standardized File**
```powershell
# Download cleaned data
$outputPath = "C:\temp\DORSE-Customers-CLEANED.xlsx"

Invoke-WebRequest `
    -Uri "$API_BASE/files/$fileId/download?version=cleaned" `
    -Headers @{"Authorization" = "Bearer $token"} `
    -OutFile $outputPath

Write-Host "✅ Cleaned file downloaded: $outputPath" -ForegroundColor Green
```

**curl equivalent:**
```bash
curl -X GET "$API_BASE/files/$fileId/download?version=cleaned" \
  -H "Authorization: Bearer $token" \
  -o DORSE-Customers-CLEANED.xlsx
```

---

## 🔍 ADDITIONAL QUERIES

### **List All Projects**
```powershell
$projects = Invoke-RestMethod `
    -Uri "$API_BASE/projects" `
    -Method GET `
    -Headers $authHeaders

$projects | Format-Table project_code, project_name, status
```

### **Get File Details**
```powershell
$fileDetails = Invoke-RestMethod `
    -Uri "$API_BASE/files/$fileId" `
    -Method GET `
    -Headers $authHeaders

$fileDetails | ConvertTo-Json -Depth 3
```

### **List Cleaning Rules**
```powershell
$rules = Invoke-RestMethod `
    -Uri "$API_BASE/cleaning-rules" `
    -Method GET `
    -Headers $authHeaders

# Show active address rules
$rules | Where-Object { $_.is_active -and $_.domain -eq "ADDRESS" } | 
    Format-Table rule_code, rule_name, priority
```

### **Get File Statistics**
```powershell
$stats = Invoke-RestMethod `
    -Uri "$API_BASE/files/$fileId/statistics" `
    -Method GET `
    -Headers $authHeaders

Write-Host "File Statistics:" -ForegroundColor Cyan
$stats | ConvertTo-Json -Depth 2
```

---

## 📊 EXPECTED RESULTS FOR DORSE FILE

Based on your file analysis:

### **Address Standardization:**
- ✅ **11,919 addresses** will be parsed and standardized
- ✅ **Suite/Unit extraction** applied where applicable
- ✅ **Country codes** standardized (US inferred for missing countries)
- ⏭️ **OSM Geocoding SKIPPED** (disabled as requested)

### **Quality Metrics:**
- **Completeness:** ~99% (most fields populated)
- **Accuracy:** TBD (depends on standardization rules)
- **Consistency:** TBD (format standardization)

### **Processing Time:**
- **Expected:** 2-5 minutes for 11,987 records
- **Depends on:** Number of cleaning rules, server resources

---

## 🆘 TROUBLESHOOTING

### **Issue: Token Expired**
```powershell
# Login again to get new token
$loginResponse = Invoke-RestMethod `
    -Uri "$API_BASE/users/login" `
    -Method POST `
    -Body $loginBody `
    -ContentType "application/json"
$token = $loginResponse.access_token
```

### **Issue: File Upload Fails**
```powershell
# Check file exists
Test-Path "C:\path\to\DORSE-Customers.xlsx"

# Check file size
(Get-Item "C:\path\to\DORSE-Customers.xlsx").Length / 1MB

# Check MinIO connection
curl http://localhost:9001
```

### **Issue: Processing Stuck**
```powershell
# Check worker logs
docker logs df-dasm-worker -f

# Check API logs
docker logs df-dasm-api -f

# Check Celery tasks
docker exec df-dasm-redis redis-cli KEYS "celery*"
```

---

## 📝 COMPLETE TESTING SCRIPT

Save this as `test-dorse-api.ps1`:

```powershell
# Complete API Testing Script
$BASE_URL = "http://localhost:8000"
$API_BASE = "$BASE_URL/api/v1"

# 1. Login
$loginBody = @{username="Admin"; password="Admin"} | ConvertTo-Json
$loginResponse = Invoke-RestMethod -Uri "$API_BASE/users/login" -Method POST -Body $loginBody -ContentType "application/json"
$token = $loginResponse.access_token
$authHeaders = @{"Authorization"="Bearer $token"; "Content-Type"="application/json"}
Write-Host "✅ Logged in" -ForegroundColor Green

# 2. Create Project
$projectBody = @{
    project_code="DORSE_TEST"; project_name="DORSE Testing"; 
    description="API Testing"; status="planning"
} | ConvertTo-Json
$project = Invoke-RestMethod -Uri "$API_BASE/projects" -Method POST -Body $projectBody -Headers $authHeaders
Write-Host "✅ Project: $($project.id)" -ForegroundColor Green

# 3. Upload File
$form = @{
    file=Get-Item "DORSE-Customers.xlsx"; project_id=$project.id; 
    entity_type="CUSTOMER"
}
$upload = Invoke-RestMethod -Uri "$API_BASE/files/upload" -Method POST -Form $form -Headers @{"Authorization"="Bearer $token"}
Write-Host "✅ File uploaded: $($upload.file_id)" -ForegroundColor Green

# 4. Monitor logs
Write-Host "📊 Monitor processing with: docker logs df-dasm-api -f" -ForegroundColor Yellow
```

---

## 🎉 YOU'RE READY!

Run these commands to test your DORSE file processing via API!
