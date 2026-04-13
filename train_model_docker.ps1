# MutXplorer Training Helper Script (Docker Mode)

Write-Host "MutXplorer Offline Training Wrapper (Docker Mode)" -ForegroundColor Cyan
Write-Host "================================================="

# Check if Docker container is running
$containerName = "mutxplorer_db_strict"
$status = docker ps --filter "name=$containerName" --format "{{.Status}}"

if (-not $status) {
    Write-Host "Starting Dockerized PostgreSQL (Clean Slate)..." -ForegroundColor Yellow
    # Force removal of old volumes to ensure password env var takes effect
    docker-compose down --volumes
    docker-compose up -d
    Write-Host "Waiting for Database to initialize..." -ForegroundColor Yellow
    Start-Sleep -Seconds 10 # Give Postgres time to initdb
    
    # Trust mode enabled, no manual reset needed.
} else {
    Write-Host "Dockerized PostgreSQL is running." -ForegroundColor Green
}

# Set Environment Variable for Docker Port (5433) - No password needed for TRUST
$env:DATABASE_URL = "postgresql://postgres@127.0.0.1:5433/mutxplorer"
Write-Host "Using DATABASE_URL: $env:DATABASE_URL" -ForegroundColor Gray

# Run Bootstrap (Seed Data)
Write-Host "Seeding Database with ClinVar sample..." -ForegroundColor Yellow

# Temporarily rename .env to avoid conflicts if present
if (Test-Path ".env") {
    Rename-Item ".env" ".env.bak"
}

try {
    python -m backend.data_ingestion.bootstrap
} catch {
    Write-Host "Bootstrap failed. Check logs." -ForegroundColor Red
    if (Test-Path ".env.bak") { Rename-Item ".env.bak" ".env" }
    exit 1
}

# Run Training Module
Write-Host "Starting Python Training Module..." -ForegroundColor Yellow
try {
    python -m backend.ml.train
} catch {
    Write-Host "Error executing python command. Ensure python is in your PATH and dependencies are installed." -ForegroundColor Red
}

# Restore .env
if (Test-Path ".env.bak") {
    Rename-Item ".env.bak" ".env"
}

Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
