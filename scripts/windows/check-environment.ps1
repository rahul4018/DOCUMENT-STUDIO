Write-Host "DOCUMENT STUDIO environment check" -ForegroundColor Cyan
function Show($name, $cmd) {
  try {
    $out = Invoke-Expression $cmd 2>&1 | Select-Object -First 1
    Write-Host ("[OK] {0}: {1}" -f $name, $out)
  } catch {
    Write-Host ("[MISSING] {0}" -f $name) -ForegroundColor Yellow
  }
}
Show "Python" "python --version"
Show "Node" "node --version"
Show "npm" "npm --version"
Show "Docker" "docker --version"
Show "psql" "psql --version"
Show "redis-cli" "redis-cli --version"
Show "qpdf" "qpdf --version"
Show "tesseract" "tesseract --version"
try {
  $pong = docker exec document-studio-valkey valkey-cli ping 2>$null
  if ($pong -match "PONG") { Write-Host "[OK] Valkey container: PONG" -ForegroundColor Green }
  else { Write-Host "[MISSING] Valkey container (run scripts/windows/start-infra.ps1)" -ForegroundColor Yellow }
} catch {
  Write-Host "[MISSING] Valkey container (run scripts/windows/start-infra.ps1)" -ForegroundColor Yellow
}
try {
  docker exec document-studio-postgres pg_isready -U document_studio -d document_studio 2>$null | Out-Null
  if ($LASTEXITCODE -eq 0) { Write-Host "[OK] Postgres container: ready on :5433" -ForegroundColor Green }
  else { Write-Host "[OPTIONAL] Postgres container not running (use-postgres.ps1 -Full)" -ForegroundColor DarkGray }
} catch {
  Write-Host "[OPTIONAL] Postgres container not running" -ForegroundColor DarkGray
}
Write-Host "PostgreSQL Windows service:"
Get-Service -Name "*postgres*" -ErrorAction SilentlyContinue | Format-Table Name, Status
