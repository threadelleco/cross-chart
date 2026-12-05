# Threadelle one-time setup (safe to re-run).
# Creates the backend virtual environment, installs dependencies, creates the
# SQLite database with Alembic, and installs frontend packages.
#
# Usage (from the project folder):  powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
# Optional:  -Python "C:\path\to\python.exe"  to choose a specific Python 3.11+.

param([string]$Python = "")

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"

function Find-Python {
    if ($Python) { return $Python }
    $candidates = @()
    $uvRoot = Join-Path $env:APPDATA "uv\python"
    if (Test-Path $uvRoot) {
        $candidates += Get-ChildItem $uvRoot -Directory -Filter "cpython-3.1*" |
            Sort-Object Name -Descending | ForEach-Object { Join-Path $_.FullName "python.exe" }
    }
    $candidates += (Get-Command python -All -ErrorAction SilentlyContinue | ForEach-Object Source)
    foreach ($c in $candidates) {
        if (-not (Test-Path $c)) { continue }
        try {
            $v = & $c -c "import sys; print(sys.version_info >= (3, 11))" 2>$null
            if ($v -eq "True") { return $c }
        } catch { }
    }
    throw "No working Python 3.11+ found. Install Python 3.11+ or pass -Python <path>."
}

Write-Host "== Backend" -ForegroundColor Cyan
$venvPy = Join-Path $Backend ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    $py = Find-Python
    Write-Host "Creating virtual environment with $py"
    & $py -m venv (Join-Path $Backend ".venv")
}
& $venvPy -m pip install --disable-pip-version-check -q -r (Join-Path $Backend "requirements-dev.txt")
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }

# Windows Smart App Control can block SQLAlchemy's compiled speedups (unsigned
# .pyd files). Detect that and reinstall SQLAlchemy as pure Python if needed.
& $venvPy -c "import sqlalchemy.orm" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "SQLAlchemy compiled extension blocked; reinstalling as pure Python (takes a few minutes)" -ForegroundColor Yellow
    $ver = & $venvPy -c "from importlib.metadata import version; print(version('sqlalchemy'))"
    $env:DISABLE_SQLALCHEMY_CEXT = "1"
    & $venvPy -m pip install --disable-pip-version-check -q --force-reinstall --no-deps --no-binary sqlalchemy "sqlalchemy==$ver"
    Remove-Item Env:DISABLE_SQLALCHEMY_CEXT
    & $venvPy -c "import sqlalchemy.orm"
    if ($LASTEXITCODE -ne 0) { throw "SQLAlchemy still cannot be imported" }
}

Push-Location $Backend
try {
    & $venvPy -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw "alembic upgrade failed" }
} finally { Pop-Location }

Write-Host "== Frontend" -ForegroundColor Cyan
Push-Location $Frontend
try {
    npm install --no-fund --no-audit
    if ($LASTEXITCODE -ne 0) { throw "npm install failed" }
} finally { Pop-Location }

if (-not (Test-Path (Join-Path $Root ".env"))) {
    Copy-Item (Join-Path $Root ".env.example") (Join-Path $Root ".env")
    Write-Host "Created .env from .env.example"
}

Write-Host "Setup complete. Start the studio with: scripts\dev.ps1" -ForegroundColor Green
