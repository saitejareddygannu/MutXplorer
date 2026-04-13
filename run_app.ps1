# MutXplorer Startup Script

Write-Host "Starting MutXplorer Setup and Launch..." -ForegroundColor Cyan

# 1. Install Python Dependencies
Write-Host "Installing Python dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error installing Python dependencies. Please check requirements.txt." -ForegroundColor Red
    exit
}

# 2. Install Frontend Dependencies
Write-Host "Installing Frontend dependencies..." -ForegroundColor Yellow
cd frontend
npm install
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error installing frontend dependencies." -ForegroundColor Red
    cd ..
    exit
}
cd ..

# 3. Start Backend
Write-Host "Starting Backend Server..." -ForegroundColor Green
Start-Process -NoNewWindow -FilePath "python" -ArgumentList "start.py"
Write-Host "Backend started in background." -ForegroundColor Gray

# 4. Start Frontend
Write-Host "Starting Frontend..." -ForegroundColor Green
cd frontend
npm run dev
