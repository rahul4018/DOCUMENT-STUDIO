$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$BackupDir = Join-Path $Root "backups"
New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null

$stamp = [DateTime]::UtcNow.ToString("yyyyMMddTHHmmssZ")
$hostOut = Join-Path $BackupDir "document_studio_${stamp}.sql.gz"
$tmpSql = Join-Path $env:TEMP "ds_backup_$stamp.sql"
$py = Join-Path $Root "backend\.venv\Scripts\python.exe"

Write-Host "Backing up local document-studio-postgres -> $hostOut" -ForegroundColor Cyan
docker exec document-studio-postgres pg_isready -U document_studio -d document_studio | Out-Null
docker exec document-studio-postgres pg_dump -U document_studio -d document_studio | Set-Content -Path $tmpSql -Encoding utf8
& $py -c "import gzip, pathlib; src=pathlib.Path(r'''$tmpSql'''); dst=pathlib.Path(r'''$hostOut'''); dst.write_bytes(gzip.compress(src.read_bytes())); src.unlink(missing_ok=True)"
if (-not (Test-Path $hostOut) -or (Get-Item $hostOut).Length -lt 32) {
  throw "Backup failed or produced an empty file."
}
Get-Item $hostOut | Format-List FullName, Length, LastWriteTime
Write-Host "Backup complete" -ForegroundColor Green
