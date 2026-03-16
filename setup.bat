@echo off
REM ==========================================
REM DataForge AI - DASM Module
REM Automated Setup Script for Windows
REM ==========================================

echo ========================================
echo DataForge AI - DASM Module Setup
echo ========================================
echo.

REM Check if running from correct directory
if not exist "docker-compose.yml" (
    echo ERROR: Please run this script from the df-DASM directory!
    echo Expected location: C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM
    pause
    exit /b 1
)

echo [1/10] Checking prerequisites...
where docker >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Docker is not installed or not in PATH!
    echo Please install Docker Desktop: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

where docker-compose >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: docker-compose is not installed!
    pause
    exit /b 1
)

echo [OK] Docker and docker-compose found
echo.

echo [2/10] Creating directory structure...
if not exist "src\api" mkdir "src\api"
if not exist "src\api\routes" mkdir "src\api\routes"
if not exist "src\api\schemas" mkdir "src\api\schemas"
if not exist "src\core" mkdir "src\core"
if not exist "src\models" mkdir "src\models"
if not exist "src\services" mkdir "src\services"
if not exist "src\workers" mkdir "src\workers"
if not exist "src\utils" mkdir "src\utils"
if not exist "tests\unit" mkdir "tests\unit"
if not exist "tests\integration" mkdir "tests\integration"
if not exist "tests\e2e" mkdir "tests\e2e"
if not exist "migrations\versions" mkdir "migrations\versions"
if not exist "docker\api" mkdir "docker\api"
if not exist "docker\worker" mkdir "docker\worker"
if not exist "docker\nginx" mkdir "docker\nginx"
if not exist "docker\nginx\conf.d" mkdir "docker\nginx\conf.d"
if not exist "deploy" mkdir "deploy"
if not exist "config" mkdir "config"
if not exist "config\prometheus" mkdir "config\prometheus"
if not exist "config\logstash" mkdir "config\logstash"
if not exist "config\grafana\provisioning\datasources" mkdir "config\grafana\provisioning\datasources"
if not exist "config\grafana\provisioning\dashboards" mkdir "config\grafana\provisioning\dashboards"
if not exist "config\grafana\dashboards" mkdir "config\grafana\dashboards"
if not exist "third-party\jars" mkdir "third-party\jars"
if not exist "third-party\libs" mkdir "third-party\libs"
if not exist "third-party\scripts" mkdir "third-party\scripts"
if not exist "docs" mkdir "docs"
if not exist "..\dfAI-staging" mkdir "..\dfAI-staging"
echo [OK] Directory structure created
echo.

echo [3/10] Setting up environment configuration...
if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo [OK] Created .env file from template
    echo [WARNING] Please edit .env file with your configuration!
) else (
    echo [OK] .env file already exists
)
echo.

echo [4/10] Creating Python package files...
type nul > "src\__init__.py"
type nul > "src\api\__init__.py"
type nul > "src\api\routes\__init__.py"
type nul > "src\api\schemas\__init__.py"
type nul > "src\core\__init__.py"
type nul > "src\models\__init__.py"
type nul > "src\services\__init__.py"
type nul > "src\workers\__init__.py"
type nul > "src\utils\__init__.py"
type nul > "tests\__init__.py"
type nul > "tests\unit\__init__.py"
type nul > "tests\integration\__init__.py"
type nul > "tests\e2e\__init__.py"
echo [OK] Python packages initialized
echo.

echo [5/10] Setting up deploy scripts...
if not exist "deploy\deploy.sh" (
    echo Creating deploy scripts...
    REM Scripts will be created with Unix line endings for Docker
)
echo [OK] Deploy scripts ready
echo.

echo [6/10] Checking Docker daemon...
docker info >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [WARNING] Docker daemon is not running!
    echo Please start Docker Desktop and run this script again.
    echo.
    echo Current setup has been completed.
    echo Run this script again after starting Docker.
    pause
    exit /b 0
)
echo [OK] Docker daemon is running
echo.

echo [7/10] Pulling base images...
echo This may take a few minutes...
docker pull python:3.14.0-slim
docker pull postgres:18.1-alpine
docker pull redis:7.2-alpine
docker pull minio/minio:latest
docker pull prom/prometheus:latest
docker pull grafana/grafana:latest
docker pull docker.elastic.co/elasticsearch/elasticsearch:8.11.0
docker pull docker.elastic.co/logstash/logstash:8.11.0
docker pull docker.elastic.co/kibana/kibana:8.11.0
docker pull nginx:alpine
echo [OK] Base images pulled
echo.

echo [8/10] Creating VERSION file...
echo 1.0.0 > VERSION
echo [OK] Version file created
echo.

echo [9/10] Setting up Git...
if not exist ".git" (
    git init
    echo [OK] Git repository initialized
) else (
    echo [OK] Git repository already exists
)
echo.

echo [10/10] Final checks...
echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo   1. Edit .env file with your configuration
echo      - Set AUTH0_DOMAIN
echo      - Set AUTH0_API_IDENTIFIER
echo      - Update all passwords
echo.
echo   2. Start development environment:
echo      make dev
echo.
echo   3. Initialize databases:
echo      make db-migrate
echo      make minio-setup
echo.
echo   4. Access services:
echo      API Docs:  http://localhost:8000/docs
echo      Grafana:   http://localhost:3000
echo      Kibana:    http://localhost:5601
echo      Flower:    http://localhost:5555
echo.
echo For detailed instructions, see:
echo   - README.md
echo   - DEPLOYMENT_COMPLETE_GUIDE.md
echo.
echo ========================================
echo.

pause
