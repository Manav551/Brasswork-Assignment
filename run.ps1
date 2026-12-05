$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $RootDir

Write-Host "==> Brasswork Makerspace: Starting Offline Pipeline + Backend + Frontend" -ForegroundColor Cyan

if (-not (Test-Path "output\drafts.jsonl") -or -not (Test-Path "output\rule_checks.csv")) {
    Write-Host "==> Generating initial offline pipeline outputs..."
    python scripts/run_pipeline.py --input data --output output --offline
}

if (-not (Test-Path "frontend\node_modules")) {
    Write-Host "==> Installing frontend dependencies..."
    Push-Location frontend
    npm install
    Pop-Location
}

$backendProc = Start-Process -FilePath "python" -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000" -WorkingDirectory "$RootDir\backend" -PassThru
$frontendProc = Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "npm run dev" -WorkingDirectory "$RootDir\frontend" -PassThru

Write-Host "==> Backend running at http://localhost:8000 (Docs: http://localhost:8000/docs)" -ForegroundColor Green
Write-Host "==> Frontend running at http://localhost:3000" -ForegroundColor Green
Write-Host "==> Press Enter to stop both servers..." -ForegroundColor Yellow

try {
    Read-Host | Out-Null
} finally {
    if ($backendProc -and -not $backendProc.HasExited) { Stop-Process -Id $backendProc.Id -Force }
    if ($frontendProc -and -not $frontendProc.HasExited) { Stop-Process -Id $frontendProc.Id -Force }
}
