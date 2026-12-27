$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $Root

Write-Host "DOCUMENT STUDIO — run-all" -ForegroundColor Cyan
Write-Host "Project: $Root"

& "$PSScriptRoot\check-environment.ps1"

# Prefer real Celery when Valkey is already healthy.
try {
  $pong = docker exec document-studio-valkey valkey-cli ping 2>$null
  if ($pong -match "PONG") {
    Write-Host "Valkey healthy — use .\scripts\windows\run-worker.ps1 with CELERY_TASK_ALWAYS_EAGER=false" -ForegroundColor Green
  }
} catch { }

$BackendPy = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $BackendPy)) {
  Write-Host "Creating backend venv..." -ForegroundColor Yellow
  Push-Location (Join-Path $Root "backend")
  python -m venv .venv
  .\.venv\Scripts\python -m pip install -r requirements.txt
  Pop-Location
}

Push-Location (Join-Path $Root "backend")
& $BackendPy manage.py migrate
Pop-Location

if (-not (Test-Path (Join-Path $Root "frontend\node_modules"))) {
  Push-Location (Join-Path $Root "frontend")
  npm.cmd install
  Pop-Location
}

Write-Host "Starting backend on :8000 ..." -ForegroundColor Green
$backend = Start-Process -PassThru -WindowStyle Minimized -FilePath $BackendPy -ArgumentList @("manage.py", "runserver", "8000") -WorkingDirectory (Join-Path $Root "backend")

Write-Host "Starting frontend on :5173 ..." -ForegroundColor Green
$frontend = Start-Process -PassThru -WindowStyle Minimized -FilePath "npm.cmd" -ArgumentList @("run", "dev") -WorkingDirectory (Join-Path $Root "frontend")

Start-Sleep -Seconds 3
try {
  $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health/" -TimeoutSec 5
  Write-Host ("API health: {0}" -f $health.status) -ForegroundColor Green
} catch {
  Write-Host "API health check failed (backend may still be starting): $_" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Frontend: http://localhost:5173"
Write-Host "API:      http://127.0.0.1:8000/api/v1/health/"
Write-Host "Admin:    http://127.0.0.1:8000/admin/"
Write-Host "PIDs backend=$($backend.Id) frontend=$($frontend.Id)"
Write-Host "Stop with scripts/windows/stop-all.ps1 or close the started windows."
