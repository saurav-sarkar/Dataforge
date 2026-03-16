# Fresh deployment script
param(
    [switch]$CleanAll = $false
)

Write-Host "Starting fresh deployment..." -ForegroundColor Cyan

if ($CleanAll) {
    Write-Host "Cleaning existing data..." -ForegroundColor Yellow
    docker-compose down -v
}

Write-Host "Starting containers..." -ForegroundColor Yellow
docker-compose up -d

Write-Host "Waiting for PostgreSQL..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

Write-Host "Running migrations..." -ForegroundColor Yellow
alembic upgrade head

Write-Host "Loading seed data..." -ForegroundColor Yellow
docker cp migrations/seed_data.sql df-dasm-postgres:/tmp/
docker exec df-dasm-postgres psql -U dataforge -d dataforge_platform -f /tmp/seed_data.sql

Write-Host "Deployment complete!" -ForegroundColor Green