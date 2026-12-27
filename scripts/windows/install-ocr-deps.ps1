Write-Host "DOCUMENT STUDIO — OCR dependency installer" -ForegroundColor Cyan

$ErrorActionPreference = "Stop"

function Ensure-Tesseract {
    $tess = Get-Command tesseract -ErrorAction SilentlyContinue
    if (-not $tess) {
        $fallback = "C:\Program Files\Tesseract-OCR\tesseract.exe"
        if (Test-Path $fallback) {
            $env:Path = "C:\Program Files\Tesseract-OCR;" + $env:Path
            $tess = Get-Command tesseract -ErrorAction SilentlyContinue
        }
    }
    if ($tess) {
        Write-Host "Tesseract found: $($tess.Source)" -ForegroundColor Green
        & tesseract --version | Select-Object -First 2
        return
    }

    Write-Host "Installing Tesseract via winget (UB-Mannheim.TesseractOCR)..." -ForegroundColor Yellow
    winget install --id UB-Mannheim.TesseractOCR -e --accept-package-agreements --accept-source-agreements
    $env:Path = "C:\Program Files\Tesseract-OCR;" + [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
    if (-not (Get-Command tesseract -ErrorAction SilentlyContinue) -and -not (Test-Path "C:\Program Files\Tesseract-OCR\tesseract.exe")) {
        throw "Tesseract install finished but tesseract.exe was not found."
    }
    Write-Host "Tesseract installed." -ForegroundColor Green
}

function Ensure-Ocrmypdf {
    $python = Join-Path $PSScriptRoot "..\..\backend\.venv\Scripts\python.exe"
    if (-not (Test-Path $python)) {
        throw "Backend venv missing at $python — create it first."
    }
    Write-Host "Installing ocrmypdf into backend venv..." -ForegroundColor Yellow
    & $python -m pip install "ocrmypdf>=16.0,<17"
    & $python -c "import ocrmypdf; print('ocrmypdf', ocrmypdf.__version__)"
}

function Verify-Engine {
    $python = Join-Path $PSScriptRoot "..\..\backend\.venv\Scripts\python.exe"
    $env:Path = "C:\Program Files\Tesseract-OCR;" + $env:Path
    $root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
    Push-Location $root
    try {
        & $python -c "from document_engines.pdf.ocr import tesseract_available, resolve_tesseract; print('tesseract_available', tesseract_available()); print('path', resolve_tesseract())"
    }
    finally {
        Pop-Location
    }
}

Ensure-Tesseract
Ensure-Ocrmypdf
Verify-Engine

Write-Host ""
Write-Host "Optional: install Ghostscript for the ocrmypdf pipeline (otherwise pypdfium2+Tesseract is used)." -ForegroundColor DarkGray
Write-Host "OCR dependency setup complete." -ForegroundColor Green
