# Starts the backend (port 8000) and frontend (port 3000) in two new windows.
# Usage:  powershell -ExecutionPolicy Bypass -File scripts\dev.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$venvPy = Join-Path $Backend ".venv\Scripts\python.exe"

if (-not (Test-Path $venvPy) -or -not (Test-Path (Join-Path $Frontend "node_modules"))) {
    Write-Host "Dependencies missing. Run scripts\setup.ps1 first." -ForegroundColor Yellow
    exit 1
}

Start-Process powershell -WorkingDirectory $Backend -ArgumentList @(
    "-NoExit", "-Command",
    "`$host.UI.RawUI.WindowTitle='Threadelle backend'; & '$venvPy' -m alembic upgrade head; & '$venvPy' -m uvicorn app.main:app --reload --port 8000"
)
Start-Process powershell -WorkingDirectory $Frontend -ArgumentList @(
    "-NoExit", "-Command",
    "`$host.UI.RawUI.WindowTitle='Threadelle frontend'; npm run dev"
)

Write-Host "Backend:  http://localhost:8000/api/health  (API docs at /docs)"
Write-Host "Frontend: http://localhost:3000"
