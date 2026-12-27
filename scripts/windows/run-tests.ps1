Set-Location (Join-Path $PSScriptRoot "..\..")
.\backend\.venv\Scripts\python -m pytest tests/backend -q
