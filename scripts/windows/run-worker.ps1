$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location (Join-Path $Root "backend")
$env:DJANGO_SETTINGS_MODULE = "config.settings.development"
$env:PYTHONPATH = "$Root;$Root\backend"
Write-Host "Starting Celery worker (requires Valkey/Redis and CELERY_TASK_ALWAYS_EAGER=false)" -ForegroundColor Cyan
.\.venv\Scripts\celery.exe -A config worker -l info -P solo
