$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location (Join-Path $Root "backend")
$env:DJANGO_SETTINGS_MODULE = "config.settings.development"
$env:PYTHONPATH = "$Root;$Root\backend"
if (-not (Test-Path .\.venv\Scripts\python.exe)) {
  python -m venv .venv
  .\.venv\Scripts\python -m pip install -r requirements.txt
}
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py runserver 8000
