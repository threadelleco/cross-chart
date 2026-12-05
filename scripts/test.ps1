# Runs every automated check: backend tests and lint, frontend typecheck, lint and build.
# Usage:  powershell -ExecutionPolicy Bypass -File scripts\test.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$venvPy = Join-Path $Root "backend\.venv\Scripts\python.exe"
$failed = @()

Push-Location (Join-Path $Root "backend")
Write-Host "== Backend tests" -ForegroundColor Cyan
& $venvPy -m pytest; if ($LASTEXITCODE -ne 0) { $failed += "backend tests" }
Write-Host "== Backend lint" -ForegroundColor Cyan
& $venvPy -m ruff check app tests; if ($LASTEXITCODE -ne 0) { $failed += "backend lint" }
Pop-Location

Push-Location (Join-Path $Root "frontend")
Write-Host "== Frontend typecheck" -ForegroundColor Cyan
npx next typegen | Out-Null  # generates route types (LayoutProps etc.) that tsc needs
npx tsc --noEmit; if ($LASTEXITCODE -ne 0) { $failed += "frontend typecheck" }
Write-Host "== Frontend lint" -ForegroundColor Cyan
npm run lint; if ($LASTEXITCODE -ne 0) { $failed += "frontend lint" }
Write-Host "== Frontend build" -ForegroundColor Cyan
npm run build; if ($LASTEXITCODE -ne 0) { $failed += "frontend build" }
Pop-Location

if ($failed.Count) { Write-Host "FAILED: $($failed -join ', ')" -ForegroundColor Red; exit 1 }
Write-Host "All checks passed." -ForegroundColor Green
