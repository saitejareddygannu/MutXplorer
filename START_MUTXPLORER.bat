@echo off
REM ============================================
REM MutXplorer Complete Startup Script
REM Automatically starts Docker, PostgreSQL, and Backend
REM ============================================

echo.
echo ========================================
echo    MutXplorer - Automated Startup
echo ========================================
echo.

REM Step 1: Check if Docker Desktop is running
echo [1/4] Checking Docker Desktop...
docker info >nul 2>&1
if errorlevel 1 (
    echo.
    echo *** Docker Desktop is NOT running! ***
    echo.
    echo Please start Docker Desktop manually:
    echo 1. Open Docker Desktop application
    echo 2. Wait for it to fully start (whale icon stable)
    echo 3. Run this script again
    echo.
    pause
    exit /b 1
) else (
    echo ✓ Docker Desktop is running
)

echo.
echo [2/4] Starting PostgreSQL container...
docker ps | findstr mutxplorerstep2-copy-db-1 >nul 2>&1
if errorlevel 1 (
    echo Starting PostgreSQL...
    docker-compose up -d db
    echo Waiting 10 seconds for PostgreSQL to initialize...
    timeout /t 10 /nobreak >nul
    echo ✓ PostgreSQL started
) else (
    echo ✓ PostgreSQL already running
)

echo.
echo [3/4] Verifying database connection...
docker exec mutxplorerstep2-copy-db-1 psql -U mutxplorer -d mutxplorer -c "SELECT 1" >nul 2>&1
if errorlevel 1 (
    echo ⚠ Database not ready yet, waiting 5 more seconds...
    timeout /t 5 /nobreak >nul
)
echo ✓ Database ready

echo.
echo [4/4] Starting MutXplorer backend...
echo.
echo ========================================
echo   MutXplorer is Starting!
echo ========================================
echo.
echo Backend API:    http://localhost:5000
echo API Docs:       http://localhost:5000/docs
echo Frontend:       http://localhost:5000/index.html
echo.
echo For React UI:   cd frontend ^&^& npm run dev
echo                 Then open http://localhost:5173
echo.
echo Press CTRL+C to stop the server
echo ========================================
echo.

REM Set PostgreSQL connection
set DATABASE_URL=postgresql://mutxplorer:mutxplorer@localhost:5432/mutxplorer

REM Start the application
python start.py
