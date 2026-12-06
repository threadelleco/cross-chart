# One-click start for the Threadelle studio, opening the Cross Stitch page.
# Used by "Start Cross Stitch.bat" and the desktop icon.
# - First run: installs everything (scripts\setup.ps1).
# - Builds the frontend when the code changed since the last build.
# - Starts backend (port 8000) and frontend (port 3000) in THIS window and opens the browser.
# Close this window to stop the app.

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$venvPy = Join-Path $Backend ".venv\Scripts\python.exe"
$Url = "http://localhost:3000/cross-stitch"
$host.UI.RawUI.WindowTitle = "Threadelle Cross Stitch (keep open while you work)"

# Windows PowerShell 5.1 turns any stderr line of a native program into an error when
# ErrorActionPreference is Stop (alembic and pip log to stderr). Run native tools with
# Continue and judge them by their exit code only.
function Invoke-Native([scriptblock]$Block) {
    $old = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try { & $Block } finally { $ErrorActionPreference = $old }
}

function Test-Port([int]$Port) {
    $c = New-Object System.Net.Sockets.TcpClient
    try { $c.Connect("127.0.0.1", $Port); return $true } catch { return $false } finally { $c.Close() }
}

function Wait-Port([int]$Port, [int]$Seconds, [string]$Name) {
    for ($i = 0; $i -lt $Seconds; $i++) {
        if (Test-Port $Port) { return }
        Start-Sleep -Seconds 1
    }
    throw "$Name did not start on port $Port within $Seconds seconds."
}

try {
    if ((Test-Port 8000) -and (Test-Port 3000)) {
        Write-Host "The studio is already running. Opening $Url"
        Start-Process $Url
        Start-Sleep -Seconds 3
        exit 0
    }
    foreach ($p in 8000, 3000) {
        if (Test-Port $p) { throw "Port $p is used by another program. Close it (or restart the PC) and try again." }
    }

    # 1. First-time install
    $needSetup = -not (Test-Path $venvPy) -or -not (Test-Path (Join-Path $Frontend "node_modules"))
    if (-not $needSetup) {
        Invoke-Native { & $venvPy -c "import ssl, uvicorn, fastapi, multipart, sqlalchemy.orm, PIL, numpy, reportlab, pypdf" 2>$null }
        if ($LASTEXITCODE -ne 0) {
            # Usually Windows Smart App Control blocking a file of the Python install.
            # Keep the old environment aside (not deleted) and let setup build a fresh one.
            Write-Host "The Python environment is blocked or broken - rebuilding it..." -ForegroundColor Yellow
            Rename-Item (Join-Path $Backend ".venv") (".venv_old_blocked_" + (Get-Date -Format "yyyyMMdd_HHmmss"))
            $needSetup = $true
        }
    }
    if ($needSetup) {
        Write-Host "First start: installing, this takes a few minutes, only once..." -ForegroundColor Cyan
        Invoke-Native { & (Join-Path $PSScriptRoot "setup.ps1") }
        if (-not (Test-Path $venvPy)) { throw "Setup did not finish. See the messages above." }
    }

    # 2. Database up to date
    Push-Location $Backend
    try {
        Invoke-Native { & $venvPy -m alembic upgrade head 2>&1 | Out-Null }
        if ($LASTEXITCODE -ne 0) { throw "Database update (alembic) failed." }
    } finally { Pop-Location }

    # 3. Build the frontend if it was never built or the code changed after the last build
    $buildId = Join-Path $Frontend ".next\BUILD_ID"
    $needBuild = -not (Test-Path $buildId)
    if (-not $needBuild) {
        $built = (Get-Item $buildId).LastWriteTime
        $newer = Get-ChildItem (Join-Path $Frontend "src"), (Join-Path $Frontend "package.json") -Recurse -File |
            Where-Object { $_.LastWriteTime -gt $built } | Select-Object -First 1
        $needBuild = [bool]$newer
    }
    if ($needBuild) {
        Write-Host "Preparing the studio pages (about a minute)..." -ForegroundColor Cyan
        Push-Location $Frontend
        try {
            Invoke-Native { npm run build }
            if ($LASTEXITCODE -ne 0) { throw "Frontend build failed." }
        } finally { Pop-Location }
    }

    # 4. Start both servers inside this window (closing the window stops them)
    Write-Host "Starting backend..." -ForegroundColor Cyan
    $api = Start-Process -FilePath $venvPy -ArgumentList "-m", "uvicorn", "app.main:app", "--port", "8000" `
        -WorkingDirectory $Backend -NoNewWindow -PassThru
    Write-Host "Starting frontend..." -ForegroundColor Cyan
    $web = Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "npm run start -- --port 3000" `
        -WorkingDirectory $Frontend -NoNewWindow -PassThru

    Wait-Port 8000 60 "Backend"
    Wait-Port 3000 90 "Frontend"
    Start-Process $Url
    Write-Host ""
    Write-Host "  Threadelle is running: $Url" -ForegroundColor Green
    Write-Host "  Keep this window open while you work. Close it to stop." -ForegroundColor Green
    Write-Host ""
    while (-not $api.HasExited -and -not $web.HasExited) { Start-Sleep -Seconds 2 }
    Write-Host "A server stopped. See the messages above." -ForegroundColor Yellow
} catch {
    Write-Host ""
    Write-Host "Problem: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Send a screenshot of this window to Claude."
}
Read-Host "Press Enter to close"
