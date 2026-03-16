@echo off
REM DataForge AI DASM - API Startup Script for Windows
REM This script checks prerequisites and starts the FastAPI server

echo.
echo ========================================
echo   DataForge AI - DASM API Startup
echo ========================================
echo.

REM Check if virtual environment is activated
python -c "import sys; sys.exit(0 if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix) else 1)" 2>nul
if errorlevel 1 (
    echo [ERROR] Virtual environment not activated!
    echo Please activate your virtual environment first:
    echo    .\_python-env\Scripts\Activate.ps1
    echo.
    pause
    exit /b 1
)

echo [OK] Virtual environment activated
echo.

REM Check if FastAPI is installed
python -c "import fastapi" 2>nul
if errorlevel 1 (
    echo [ERROR] FastAPI not installed!
    echo Please install dependencies:
    echo    pip install -r requirements_minimal.txt
    echo.
    pause
    exit /b 1
)

echo [OK] FastAPI installed
echo.

REM Check if src folder exists
if not exist "src\models" (
    echo [ERROR] src\models folder not found!
    echo Make sure you're in the df-DASM root directory
    echo.
    pause
    exit /b 1
)

echo [OK] Project structure verified
echo.

REM Check Docker containers
echo Checking Docker containers...
docker ps | findstr "df-dasm-postgres" >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Docker containers may not be running
    echo Starting containers...
    docker-compose up -d postgres postgres-clientdata
    timeout /t 5 /nobreak >nul
)

echo [OK] Database containers ready
echo.

REM Start the API
echo Starting FastAPI server...
echo.
echo ========================================
echo   Server will start on port 8000
echo   Swagger UI: http://localhost:8000/docs
echo   Press Ctrl+C to stop
echo ========================================
echo.

uvicorn main:app --host 0.0.0.0 --port 8000 --reload
