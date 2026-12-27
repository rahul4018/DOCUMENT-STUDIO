Write-Host "DOCUMENT STUDIO — LibreOffice installer helper" -ForegroundColor Cyan

$ErrorActionPreference = "Stop"

function Resolve-Soffice {
    $cmd = Get-Command soffice -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $fallback = "C:\Program Files\LibreOffice\program\soffice.exe"
    if (Test-Path $fallback) { return $fallback }
    return $null
}

$existing = Resolve-Soffice
if ($existing) {
    Write-Host "LibreOffice found: $existing" -ForegroundColor Green
} else {
    Write-Host "Installing LibreOffice via winget..." -ForegroundColor Yellow
    winget install --id TheDocumentFoundation.LibreOffice -e --accept-package-agreements --accept-source-agreements
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
    $existing = Resolve-Soffice
    if (-not $existing) {
        throw "LibreOffice install finished but soffice.exe was not found."
    }
    Write-Host "LibreOffice installed: $existing" -ForegroundColor Green
}

& $existing --version --headless

$python = Join-Path $PSScriptRoot "..\..\backend\.venv\Scripts\python.exe"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Push-Location $root
try {
    & $python -c "from document_engines.pdf.office import libreoffice_available, resolve_soffice; print('libreoffice_available', libreoffice_available()); print('path', resolve_soffice())"
}
finally {
    Pop-Location
}

Write-Host "Office conversion dependency setup complete." -ForegroundColor Green
