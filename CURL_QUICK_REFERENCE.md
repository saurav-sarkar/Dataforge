# 🚀 DORSE API TESTING - CURL QUICK REFERENCE

## 📊 YOUR FILE: DORSE-Customers.xlsx
- **Rows:** 11,987 customer records
- **Key Fields:** entity_name, address1, city, state, zip, country
- **Test Scope:** Address standardization and validation

---

## ⚡ QUICK START (Copy & Paste)

### **1. Login**
```bash
TOKEN=$(curl -s -X POST "http://localhost:8000/api/v1/users/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"Admin","password":"Admin"}' | \
  jq -r '.access_token')

echo "Token: $TOKEN"
```

### **2. Create Project**
```bash
PROJECT_ID=$(curl -s -X POST "http://localhost:8000/api/v1/projects" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "project_code": "DORSE_TEST_001",
    "project_name": "DORSE Customer Address Testing",
    "description": "Testing with 11,987 customer records",
    "source_system": "DORSE Legacy",
    "target_erp_system": "Oracle Fusion",
    "start_date": "2026-01-13",
    "status": "planning"
  }' | jq -r '.id')

echo "Project ID: $PROJECT_ID"
```

### **3. Upload File**
```bash
FILE_ID=$(curl -s -X POST "http://localhost:8000/api/v1/files/upload" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@DORSE-Customers.xlsx" \
  -F "project_id=$PROJECT_ID" \
  -F "entity_type=CUSTOMER" \
  -F "file_category=SOURCE_DATA" \
  -F "description=DORSE customer data" | jq -r '.file_id')

echo "File ID: $FILE_ID"
```

### **4. Check File Status**
```bash
curl -X GET "http://localhost:8000/api/v1/files/$FILE_ID" \
  -H "Authorization: Bearer $TOKEN" | jq
```

### **5. Monitor Logs**
```bash
# Watch API logs
docker logs df-dasm-api -f

# Watch worker logs
docker logs df-dasm-worker -f
```

### **6. Download Results**
```bash
curl -X GET "http://localhost:8000/api/v1/files/$FILE_ID/download?version=cleaned" \
  -H "Authorization: Bearer $TOKEN" \
  -o DORSE-Customers-CLEANED.xlsx
```

---

## 📋 ADDITIONAL QUERIES

### **List All Projects**
```bash
curl -X GET "http://localhost:8000/api/v1/projects" \
  -H "Authorization: Bearer $TOKEN" | jq
```

### **Get Project Details**
```bash
curl -X GET "http://localhost:8000/api/v1/projects/$PROJECT_ID" \
  -H "Authorization: Bearer $TOKEN" | jq
```

### **List Files in Project**
```bash
curl -X GET "http://localhost:8000/api/v1/files?project_id=$PROJECT_ID" \
  -H "Authorization: Bearer $TOKEN" | jq
```

### **Get Cleaning Rules**
```bash
curl -X GET "http://localhost:8000/api/v1/cleaning-rules" \
  -H "Authorization: Bearer $TOKEN" | jq
```

### **Check Active Address Rules**
```bash
curl -X GET "http://localhost:8000/api/v1/cleaning-rules" \
  -H "Authorization: Bearer $TOKEN" | \
  jq '.[] | select(.is_active == true and .domain == "ADDRESS")'
```

### **API Health Check**
```bash
curl http://localhost:8000/health | jq
```

---

## 🔍 EXPLORE API DOCUMENTATION

### **Swagger UI (Interactive)**
```
http://localhost:8000/docs
```

### **ReDoc (Documentation)**
```
http://localhost:8000/redoc
```

### **OpenAPI JSON Spec**
```bash
curl http://localhost:8000/openapi.json | jq
```

---

## 🧪 COMPLETE TEST SCRIPT

Save as `test-dorse.sh`:

```bash
#!/bin/bash
set -e

echo "═══════════════════════════════════════════════"
echo "🧪 DORSE API Testing"
echo "═══════════════════════════════════════════════"
echo ""

# 1. Login
echo "📝 Step 1: Login..."
TOKEN=$(curl -s -X POST "http://localhost:8000/api/v1/users/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"Admin","password":"Admin"}' | jq -r '.access_token')
echo "✅ Token obtained: ${TOKEN:0:20}..."
echo ""

# 2. Create Project
echo "📝 Step 2: Create Project..."
PROJECT_ID=$(curl -s -X POST "http://localhost:8000/api/v1/projects" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "project_code": "DORSE_TEST",
    "project_name": "DORSE Customer Testing",
    "description": "API Testing",
    "status": "planning"
  }' | jq -r '.id')
echo "✅ Project created: $PROJECT_ID"
echo ""

# 3. Upload File
echo "📝 Step 3: Upload File..."
FILE_ID=$(curl -s -X POST "http://localhost:8000/api/v1/files/upload" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@DORSE-Customers.xlsx" \
  -F "project_id=$PROJECT_ID" \
  -F "entity_type=CUSTOMER" | jq -r '.file_id')
echo "✅ File uploaded: $FILE_ID"
echo ""

# 4. Save info
echo "PROJECT_ID=$PROJECT_ID" > dorse-test-ids.txt
echo "FILE_ID=$FILE_ID" >> dorse-test-ids.txt
echo "TOKEN=$TOKEN" >> dorse-test-ids.txt

echo "═══════════════════════════════════════════════"
echo "✅ Upload Complete!"
echo "═══════════════════════════════════════════════"
echo ""
echo "Project ID: $PROJECT_ID"
echo "File ID: $FILE_ID"
echo ""
echo "📊 Monitor processing:"
echo "  docker logs df-dasm-api -f"
echo ""
echo "📥 Download results (when ready):"
echo "  curl -H 'Authorization: Bearer $TOKEN' \\"
echo "    http://localhost:8000/api/v1/files/$FILE_ID/download?version=cleaned \\"
echo "    -o DORSE-Customers-CLEANED.xlsx"
echo ""
```

Make executable:
```bash
chmod +x test-dorse.sh
./test-dorse.sh
```

---

## 📊 EXPECTED PROCESSING

**For DORSE-Customers.xlsx (11,987 rows):**

1. **File Upload:** ~10 seconds
2. **Profiling:** ~30 seconds
3. **Address Standardization:** ~2-3 minutes
   - Parse multi-line addresses
   - Extract suite/unit numbers
   - Standardize country codes (US inference)
   - Validate required fields
   - **OSM Geocoding SKIPPED** ✅
4. **Quality Scoring:** ~30 seconds
5. **Total Time:** ~3-5 minutes

---

## ⚠️ TROUBLESHOOTING

### **Token Expires**
```bash
# Get new token
TOKEN=$(curl -s -X POST "http://localhost:8000/api/v1/users/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"Admin","password":"Admin"}' | jq -r '.access_token')
```

### **File Upload Fails**
```bash
# Check MinIO
docker ps | grep minio

# Check file size
ls -lh DORSE-Customers.xlsx

# Test MinIO directly
curl http://localhost:9001
```

### **Processing Stuck**
```bash
# Check API logs
docker logs df-dasm-api --tail 100

# Check worker logs
docker logs df-dasm-worker --tail 100

# Check Redis
docker exec df-dasm-redis redis-cli PING
```

---

## 🎯 QUICK COMMANDS

```bash
# Save these for easy reference:
export BASE_URL="http://localhost:8000/api/v1"
export TOKEN="<your-token>"

# Quick health check
curl http://localhost:8000/health | jq

# Quick file status
curl -H "Authorization: Bearer $TOKEN" $BASE_URL/files/$FILE_ID | jq

# Quick project list
curl -H "Authorization: Bearer $TOKEN" $BASE_URL/projects | jq

# Quick rules check
curl -H "Authorization: Bearer $TOKEN" $BASE_URL/cleaning-rules | \
  jq '.[] | select(.is_active == true) | {code: .rule_code, name: .rule_name}'
```

---

## 🎉 YOU'RE READY!

Use these curl commands to test your DORSE file processing via API!

**Next:** Run the commands above and monitor with `docker logs df-dasm-api -f`
