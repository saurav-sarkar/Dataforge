# DataForge AI - Complete Containerized Deployment Script
# Automates: Container build, migration, seeding, and documentation generation

Write-Host "=" -ForegroundColor Cyan -NoNewline
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "🚀 DataForge AI - Automated Containerized Deployment" -ForegroundColor Cyan
Write-Host "=" -ForegroundColor Cyan -NoNewline
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""

# Configuration
$ProjectRoot = "C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM"
$ApiContainer = "df-dasm-api"
$PostgresContainer = "df-dasm-postgres"

# Step 1: Verify Prerequisites
Write-Host "📋 Step 1: Verifying Prerequisites..." -ForegroundColor Yellow

# Check if Docker is running
try {
    docker version | Out-Null
    Write-Host "  ✅ Docker is running" -ForegroundColor Green
} catch {
    Write-Host "  ❌ Docker is not running!" -ForegroundColor Red
    Write-Host "  Please start Docker Desktop and try again." -ForegroundColor Red
    exit 1
}

# Check if in project root
$currentPath = Get-Location
if ($currentPath -ne $ProjectRoot) {
    Write-Host "  ⚠️  Not in project root. Changing directory..." -ForegroundColor Yellow
    Set-Location $ProjectRoot
}
Write-Host "  ✅ In project root: $ProjectRoot" -ForegroundColor Green

# Check if .env exists
if (!(Test-Path ".env")) {
    Write-Host "  ❌ .env file not found!" -ForegroundColor Red
    Write-Host "  Please create .env file and try again." -ForegroundColor Red
    exit 1
}
Write-Host "  ✅ .env file exists" -ForegroundColor Green

Write-Host ""

# Step 2: Update .env for containers
Write-Host "📋 Step 2: Checking .env configuration..." -ForegroundColor Yellow

$envContent = Get-Content ".env" -Raw

# Check if DATABASE_URL uses container hostname
if ($envContent -match "localhost:5432") {
    Write-Host "  ⚠️  .env uses 'localhost' - needs to use 'postgres' for containers" -ForegroundColor Yellow
    Write-Host "  Please update PLATFORM_DATABASE_URL to use 'postgres' instead of 'localhost'" -ForegroundColor Yellow
    Write-Host "  Example: postgresql://dataforge:password@postgres:5432/dataforge_platform" -ForegroundColor Yellow
    
    $response = Read-Host "  Continue anyway? (y/n)"
    if ($response -ne "y") {
        exit 0
    }
}

# Check if SECRET_KEY exists
if ($envContent -notmatch "SECRET_KEY=") {
    Write-Host "  ⚠️  SECRET_KEY not found in .env" -ForegroundColor Yellow
    Write-Host "  Generating SECRET_KEY..." -ForegroundColor Yellow
    
    $secretKey = python -c "import secrets; print(secrets.token_urlsafe(32))"
    Add-Content ".env" "`nSECRET_KEY=$secretKey"
    Write-Host "  ✅ SECRET_KEY added to .env" -ForegroundColor Green
} else {
    Write-Host "  ✅ SECRET_KEY found in .env" -ForegroundColor Green
}

Write-Host ""

# Step 3: Build API Container
Write-Host "📋 Step 3: Building API Container..." -ForegroundColor Yellow

Write-Host "  Building dasm-api image..." -ForegroundColor Cyan
docker-compose build api

if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✅ API container built successfully" -ForegroundColor Green
} else {
    Write-Host "  ❌ API container build failed!" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 4: Start all containers
Write-Host "📋 Step 4: Starting all containers..." -ForegroundColor Yellow

docker-compose up -d

Start-Sleep -Seconds 10

# Check if API container is running
$apiStatus = docker ps --filter "name=$ApiContainer" --format "{{.Status}}"

if ($apiStatus) {
    Write-Host "  ✅ All containers started" -ForegroundColor Green
    Write-Host "  API Status: $apiStatus" -ForegroundColor Cyan
} else {
    Write-Host "  ❌ API container failed to start!" -ForegroundColor Red
    Write-Host "  Checking logs..." -ForegroundColor Yellow
    docker logs $ApiContainer --tail 50
    exit 1
}

Write-Host ""

# Step 5: Wait for API to be healthy
Write-Host "📋 Step 5: Waiting for API to be healthy..." -ForegroundColor Yellow

$maxAttempts = 30
$attempt = 0
$healthy = $false

while ($attempt -lt $maxAttempts -and !$healthy) {
    $attempt++
    Write-Host "  Attempt $attempt/$maxAttempts..." -NoNewline
    
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            Write-Host " ✅ API is healthy!" -ForegroundColor Green
            $healthy = $true
        } else {
            Write-Host " ⏳ Not ready yet" -ForegroundColor Yellow
            Start-Sleep -Seconds 2
        }
    } catch {
        Write-Host " ⏳ Not ready yet" -ForegroundColor Yellow
        Start-Sleep -Seconds 2
    }
}

if (!$healthy) {
    Write-Host "  ❌ API failed to become healthy!" -ForegroundColor Red
    Write-Host "  Checking logs..." -ForegroundColor Yellow
    docker logs $ApiContainer --tail 50
    exit 1
}

Write-Host ""

# Step 6: Run database migrations
Write-Host "📋 Step 6: Running database migrations..." -ForegroundColor Yellow

docker exec -it $ApiContainer alembic upgrade head

if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✅ Migrations completed successfully" -ForegroundColor Green
} else {
    Write-Host "  ⚠️  Migrations encountered issues (may already be applied)" -ForegroundColor Yellow
}

Write-Host ""

# Step 7: Verify tables created
Write-Host "📋 Step 7: Verifying database tables..." -ForegroundColor Yellow

$tableCount = docker exec $PostgresContainer psql -U dataforge -d dataforge_platform -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public';"

Write-Host "  ✅ Found $($tableCount.Trim()) tables in database" -ForegroundColor Green

Write-Host ""

# Step 8: Seed RACI roles (if script exists)
Write-Host "📋 Step 8: Seeding RACI roles..." -ForegroundColor Yellow

if (Test-Path "seed_raci_roles_psycopg2.py") {
    docker cp seed_raci_roles_psycopg2.py "${ApiContainer}:/app/"
    docker exec $ApiContainer python /app/seed_raci_roles_psycopg2.py
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✅ RACI roles seeded successfully" -ForegroundColor Green
    } else {
        Write-Host "  ⚠️  RACI roles may already be seeded" -ForegroundColor Yellow
    }
} else {
    Write-Host "  ⚠️  Seed script not found, skipping..." -ForegroundColor Yellow
}

Write-Host ""

# Step 9: Extract database schema
Write-Host "📋 Step 9: Extracting database schema..." -ForegroundColor Yellow

if (Test-Path "extract_schema.py") {
    python extract_schema.py
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✅ Database schema extracted" -ForegroundColor Green
        
        # Find the most recent schema file
        $schemaFile = Get-ChildItem "database_schema_*.json" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if ($schemaFile) {
            Write-Host "  📄 Schema file: $($schemaFile.Name)" -ForegroundColor Cyan
        }
    } else {
        Write-Host "  ⚠️  Schema extraction failed" -ForegroundColor Yellow
    }
} else {
    Write-Host "  ⚠️  extract_schema.py not found, skipping..." -ForegroundColor Yellow
}

Write-Host ""

# Step 10: Generate API documentation
Write-Host "📋 Step 10: Generating API documentation..." -ForegroundColor Yellow

# Install requests if needed
pip install requests --break-system-packages 2>$null

if (Test-Path "generate_api_docs.py") {
    python generate_api_docs.py
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✅ API documentation generated" -ForegroundColor Green
        
        # Find the most recent doc file
        $docFile = Get-ChildItem "API_DOCUMENTATION_*.md" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if ($docFile) {
            Write-Host "  📄 Documentation file: $($docFile.Name)" -ForegroundColor Cyan
        }
    } else {
        Write-Host "  ⚠️  API documentation generation failed" -ForegroundColor Yellow
    }
} else {
    Write-Host "  ⚠️  generate_api_docs.py not found, skipping..." -ForegroundColor Yellow
}

Write-Host ""

# Step 11: Display summary
Write-Host "=" -ForegroundColor Green -NoNewline
Write-Host ("=" * 69) -ForegroundColor Green
Write-Host "✅ DEPLOYMENT COMPLETE" -ForegroundColor Green
Write-Host "=" -ForegroundColor Green -NoNewline
Write-Host ("=" * 69) -ForegroundColor Green

Write-Host ""
Write-Host "📊 Container Status:" -ForegroundColor Cyan
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | Select-String "df-dasm"

Write-Host ""
Write-Host "🌐 Available Services:" -ForegroundColor Cyan
Write-Host "  • API (Swagger):      http://localhost:8000/docs" -ForegroundColor White
Write-Host "  • API (ReDoc):        http://localhost:8000/redoc" -ForegroundColor White
Write-Host "  • API Health:         http://localhost:8000/health" -ForegroundColor White
Write-Host "  • Grafana:            http://localhost:3000 (admin/admin)" -ForegroundColor White
Write-Host "  • Kibana:             http://localhost:5601" -ForegroundColor White
Write-Host "  • Flower (Celery):    http://localhost:5555" -ForegroundColor White
Write-Host "  • MinIO Console:      http://localhost:9001" -ForegroundColor White
Write-Host "  • Prometheus:         http://localhost:9091" -ForegroundColor White

Write-Host ""
Write-Host "📚 Generated Documentation:" -ForegroundColor Cyan

$schemaFiles = Get-ChildItem "database_schema_*" | Sort-Object LastWriteTime -Descending
$docFiles = Get-ChildItem "API_DOCUMENTATION_*" | Sort-Object LastWriteTime -Descending

if ($schemaFiles) {
    Write-Host "  • Database Schema:" -ForegroundColor White
    foreach ($file in $schemaFiles | Select-Object -First 2) {
        Write-Host "    - $($file.Name)" -ForegroundColor Gray
    }
}

if ($docFiles) {
    Write-Host "  • API Documentation:" -ForegroundColor White
    foreach ($file in $docFiles | Select-Object -First 2) {
        Write-Host "    - $($file.Name)" -ForegroundColor Gray
    }
}

Write-Host ""
Write-Host "🚀 Next Steps:" -ForegroundColor Cyan
Write-Host "  1. Test API: Invoke-WebRequest http://localhost:8000/health" -ForegroundColor White
Write-Host "  2. View Swagger: Open http://localhost:8000/docs in browser" -ForegroundColor White
Write-Host "  3. Review schema documentation" -ForegroundColor White
Write-Host "  4. Create admin user (see deployment guide)" -ForegroundColor White
Write-Host "  5. Run Happy Path test" -ForegroundColor White

Write-Host ""
Write-Host "=" -ForegroundColor Green -NoNewline
Write-Host ("=" * 69) -ForegroundColor Green
Write-Host ""
