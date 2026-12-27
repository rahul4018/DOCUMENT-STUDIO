# Testing

```powershell
Set-Location 'E:\ilovemydocs'
.\backend\.venv\Scripts\python -m pytest tests/backend -q
cd frontend
npm run build
```

Latest executed backend result: **12 passed**.

Playwright E2E: not yet implemented.

Throttle rates are raised/disabled under `config.settings.test` so suites are not flaky.
