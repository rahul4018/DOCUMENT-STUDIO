$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $Root

Write-Host "DOCUMENT STUDIO — start infra (Valkey + optional Postgres)" -ForegroundColor Cyan

function Wait-Docker {
  param([int]$TimeoutSec = 180)
  $deadline = (Get-Date).AddSeconds($TimeoutSec)
  while ((Get-Date) -lt $deadline) {
    try {
      docker info 2>$null | Out-Null
      if ($LASTEXITCODE -eq 0) { return $true }
    } catch { }
    Start-Sleep -Seconds 3
  }
  return $false
}

if (-not (Wait-Docker -TimeoutSec 5)) {
  $dd = "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"
  if (Test-Path $dd) {
    Write-Host "Starting Docker Desktop..." -ForegroundColor Yellow
    Start-Process $dd
  }
  Write-Host "Waiting for Docker engine..." -ForegroundColor Yellow
  if (-not (Wait-Docker -TimeoutSec 180)) {
    throw "Docker engine did not become ready. Start Docker Desktop manually and retry."
  }
}

$wantPostgres = $args -contains "-Full"
if ($wantPostgres) {
  Write-Host "Including Postgres (profile=full)" -ForegroundColor Yellow
}

# Always start Valkey without a profile flag (compose rejects unknown flags on some CLIs).
docker compose up -d valkey
if ($wantPostgres) {
  docker compose --profile full up -d postgres
}

Write-Host "Waiting for Valkey health..." -ForegroundColor Yellow
$ok = $false
for ($i = 0; $i -lt 30; $i++) {
  try {
    $ping = docker exec document-studio-valkey valkey-cli ping 2>$null
    if ($ping -match "PONG") { $ok = $true; break }
  } catch { }
  Start-Sleep -Seconds 2
}
if (-not $ok) { throw "Valkey did not become healthy." }
Write-Host "Valkey: PONG" -ForegroundColor Green

if ($args -contains "-Full") {
  for ($i = 0; $i -lt 30; $i++) {
    $ready = docker exec document-studio-postgres pg_isready -U document_studio -d document_studio 2>$null
    if ($LASTEXITCODE -eq 0) {
      Write-Host "Postgres: ready on localhost:5433" -ForegroundColor Green
      break
    }
    Start-Sleep -Seconds 2
  }
  Write-Host "Set DATABASE_URL=postgres://document_studio:document_studio@127.0.0.1:5433/document_studio"
}

Write-Host ""
Write-Host "Next:"
Write-Host "  1) Set CELERY_TASK_ALWAYS_EAGER=false (and USE_REDIS_CACHE=true) in .env"
Write-Host "  2) .\scripts\windows\run-worker.ps1"
Write-Host "  3) .\scripts\windows\run-all.ps1"
