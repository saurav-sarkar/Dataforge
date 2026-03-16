# 🚀 IMMEDIATE ACTION - TEST DORSE FILE NOW

## ✅ YOUR SETUP IS COMPLETE!

Everything is ready:
- ✅ OSM validation disabled
- ✅ API healthy
- ✅ MinIO buckets created
- ✅ No errors in logs

---

## ⚡ OPTION 1: AUTOMATED SCRIPT (FASTEST)

### **Run this PowerShell script:**

```powershell
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM

# Download the DORSE-Customers.xlsx to your current directory
# (or update $FILE_PATH in the script to point to your file)

.\test-dorse-api.ps1
```

**What it does:**
1. ✅ Login (get token)
2. ✅ Create project
3. ✅ Upload DORSE-Customers.xlsx
4. ✅ Save session info
5. ✅ Display monitoring commands

---

## ⚡ OPTION 2: MANUAL COMMANDS (STEP-BY-STEP)

### **1. Login and Get Token**
```powershell
$loginBody = @{username="Admin"; password="Admin"} | ConvertTo-Json
$login = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/users/login" -Method POST -Body $loginBody -ContentType "application/json"
$token = $login.access_token
$authHeaders = @{"Authorization"="Bearer $token"; "Content-Type"="application/json"}

Write-Host "✅ Token: $($token.Substring(0,20))..." -ForegroundColor Green
```

### **2. Create Project**
```powershell
$projectBody = @{
    project_code = "DORSE_TEST"
    project_name = "DORSE Customer Testing"
    description = "Testing 11,987 customer records"
    status = "planning"
} | ConvertTo-Json

$project = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/projects" -Method POST -Body $projectBody -Headers $authHeaders
$projectId = $project.id

Write-Host "✅ Project ID: $projectId" -ForegroundColor Green
```

### **3. Upload File**
```powershell
# Update this path to your file location
$filePath = "C:\path\to\DORSE-Customers.xlsx"

$form = @{
    file = Get-Item $filePath
    project_id = $projectId
    entity_type = "CUSTOMER"
    file_category = "SOURCE_DATA"
}

$upload = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/files/upload" -Method POST -Form $form -Headers @{"Authorization"="Bearer $token"}
$fileId = $upload.file_id

Write-Host "✅ File ID: $fileId" -ForegroundColor Green
Write-Host "   Rows: $($upload.row_count)" -ForegroundColor Cyan
```

### **4. Monitor Processing**
```powershell
# Watch API logs
docker logs df-dasm-api -f
```

### **5. Check File Status**
```powershell
$status = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/files/$fileId" -Method GET -Headers $authHeaders
$status | ConvertTo-Json -Depth 3
```

### **6. Download Results (when ready)**
```powershell
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/files/$fileId/download?version=cleaned" -Headers @{"Authorization"="Bearer $token"} -OutFile "DORSE-CLEANED.xlsx"
```

---

## 📊 YOUR TEST FILE INFO

**DORSE-Customers.xlsx:**
- ✅ **11,987 rows** (customer records)
- ✅ **23 columns**
- ✅ Address fields: address1_original, city_original, state_original, zip_original
- ✅ ~99% data completeness (excellent for testing)

**Expected Processing Time:** 3-5 minutes

---

## 🔍 AVAILABLE API ENDPOINTS

Browse interactively:
```
http://localhost:8000/docs
```

Or explore with curl:
```powershell
# List all projects
curl -H "Authorization: Bearer $token" http://localhost:8000/api/v1/projects | ConvertFrom-Json

# Get file details
curl -H "Authorization: Bearer $token" http://localhost:8000/api/v1/files/$fileId | ConvertFrom-Json

# List cleaning rules
curl -H "Authorization: Bearer $token" http://localhost:8000/api/v1/cleaning-rules | ConvertFrom-Json
```

---

## 🎯 QUICK START (COPY & PASTE)

**All-in-one command block:**
```powershell
# 1. Login
$login = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/users/login" -Method POST -Body '{"username":"Admin","password":"Admin"}' -ContentType "application/json"
$token = $login.access_token
$auth = @{"Authorization"="Bearer $token"; "Content-Type"="application/json"}

# 2. Create Project
$proj = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/projects" -Method POST -Body '{"project_code":"DORSE_TEST","project_name":"DORSE Testing","status":"planning"}' -Headers $auth
Write-Host "Project: $($proj.id)" -ForegroundColor Green

# 3. Upload File (UPDATE FILE PATH!)
$file = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/files/upload" -Method POST -Form @{file=Get-Item "DORSE-Customers.xlsx"; project_id=$proj.id; entity_type="CUSTOMER"} -Headers @{"Authorization"="Bearer $token"}
Write-Host "File: $($file.file_id)" -ForegroundColor Green

# 4. Save IDs
"PROJECT_ID=$($proj.id)`nFILE_ID=$($file.file_id)`nTOKEN=$token" | Out-File session.txt
Write-Host "✅ Saved to session.txt" -ForegroundColor Green

# 5. Monitor
Write-Host "`n📊 Monitor: docker logs df-dasm-api -f" -ForegroundColor Yellow
```

---

## ⚠️ IMPORTANT NOTES

1. **File Path:** Make sure `DORSE-Customers.xlsx` is in the correct location
2. **Token:** Tokens expire - if you get 401 errors, login again
3. **Processing:** File processing happens asynchronously - monitor logs
4. **OSM:** OSM validation is disabled as requested ✅

---

## 📋 NEXT STEPS AFTER UPLOAD

1. **Monitor logs:**
   ```powershell
   docker logs df-dasm-api -f
   ```

2. **Check status periodically:**
   ```powershell
   curl -H "Authorization: Bearer $token" http://localhost:8000/api/v1/files/$fileId
   ```

3. **Look for these log messages:**
   - ✅ "File uploaded successfully"
   - ✅ "Starting data profiling"
   - ✅ "Applying cleaning rules"
   - ✅ "Processing complete"

4. **Download results when done:**
   ```powershell
   curl -H "Authorization: Bearer $token" http://localhost:8000/api/v1/files/$fileId/download?version=cleaned -o DORSE-CLEANED.xlsx
   ```

---

## 🎉 YOU'RE READY TO TEST!

Choose your method:
- **FASTEST:** Run `.\test-dorse-api.ps1`
- **MANUAL:** Copy/paste the commands above
- **EXPLORE:** Open http://localhost:8000/docs

**Happy testing!** 🚀
