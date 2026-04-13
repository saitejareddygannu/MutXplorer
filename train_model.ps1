# MutXplorer Native DuckDB Training Helper

Write-Host "MutXplorer Offline Training (Native DuckDB)" -ForegroundColor Cyan
Write-Host "==========================================="

Write-Host "1. Ingesting Real Data (Strict Mode)..." -ForegroundColor Yellow
try {
    python -m backend.data_ingestion.ingest
    if ($LASTEXITCODE -ne 0) { throw "Ingestion failed" }
} catch {
    Write-Host "Ingestion Failed. Ensure files are in data/raw/." -ForegroundColor Red
    exit 1
}

Write-Host "2. Bootstrapping Database (Schema Check)..." -ForegroundColor Yellow
try {
    python -m backend.data_ingestion.bootstrap
    if ($LASTEXITCODE -ne 0) { throw "Bootstrap failed" }
} catch {
    Write-Host "Bootstrap Failed. Please check logs." -ForegroundColor Red
    exit 1
}

Write-Host "2. Running Offline Training..." -ForegroundColor Yellow
try {
    python -m backend.ml.train
} catch {
    Write-Host "Training Failed." -ForegroundColor Red
    exit 1
}

Write-Host "Success! Models generated in backend/models/" -ForegroundColor Green
Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
