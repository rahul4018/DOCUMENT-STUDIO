$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$TaskName = "DocumentStudio-PostgresBackup"
$BackupDir = Join-Path $Root "backups"
New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null

# Isolate from the local docker-compose.yml stack via project name.
$action = New-ScheduledTaskAction -Execute "docker.exe" -Argument "compose -p document-studio-prod -f `"$Root\docker-compose.prod.yml`" --profile backup run --rm backup" -WorkingDirectory $Root
$trigger = New-ScheduledTaskTrigger -Daily -At 2:15am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Host "Scheduled task '$TaskName' registered (daily 02:15)." -ForegroundColor Green
Write-Host "Backups land in: $BackupDir"
Write-Host "One-shot now: docker compose -p document-studio-prod -f docker-compose.prod.yml --profile backup run --rm backup"
