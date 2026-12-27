$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $Root

Write-Host "DOCUMENT STUDIO — switch local .env to Postgres 18 (compose)" -ForegroundColor Cyan

& "$PSScriptRoot\start-infra.ps1" -Full

$envFile = Join-Path $Root ".env"
if (-not (Test-Path $envFile)) {
  Copy-Item (Join-Path $Root ".env.example") $envFile
}

$content = Get-Content $envFile -Raw
$url = "postgres://document_studio:document_studio@127.0.0.1:5433/document_studio"
if ($content -match "(?m)^DATABASE_URL=.*$") {
  $content = [regex]::Replace($content, "(?m)^DATABASE_URL=.*$", "DATABASE_URL=$url")
} else {
  $content += "`nDATABASE_URL=$url`n"
}
if ($content -match "(?m)^CELERY_TASK_ALWAYS_EAGER=.*$") {
  $content = [regex]::Replace($content, "(?m)^CELERY_TASK_ALWAYS_EAGER=.*$", "CELERY_TASK_ALWAYS_EAGER=false")
} else {
  $content += "CELERY_TASK_ALWAYS_EAGER=false`n"
}
if ($content -notmatch "(?m)^USE_REDIS_CACHE=") {
  $content += "USE_REDIS_CACHE=true`n"
} else {
  $content = [regex]::Replace($content, "(?m)^USE_REDIS_CACHE=.*$", "USE_REDIS_CACHE=true")
}
Set-Content -Path $envFile -Value $content -NoNewline

$py = Join-Path $Root "backend\.venv\Scripts\python.exe"
Push-Location (Join-Path $Root "backend")
& $py manage.py migrate
Pop-Location

Write-Host "DATABASE_URL pointed at Postgres 18; migrations applied." -ForegroundColor Green
Write-Host "Start worker: .\scripts\windows\run-worker.ps1"
