# Document Studio

A web app for organizing, converting, and protecting PDFs and Office documents. Merge PDFs, make scanned pages searchable with OCR, and convert PDFs to Word, PowerPoint, or Excel.

![Document Studio workspace](docs/screenshots/01-home.png)

## Features

- Organize and merge PDFs.
- Run OCR on scanned documents.
- Convert documents between PDF and Office formats.
- Password-protect PDFs or unlock them with the existing password.
- Redact sensitive content and digitally sign PDFs.

## Try it online

[Open Document Studio](https://document-studio.onrender.com)

The hosted demo may take a moment to start after being idle. To host your own instance, see the [Render deployment guide](docs/FREE_DEPLOY.md).

## Run locally on Windows

From the repository root, start the backend:

```powershell
.\scripts\windows\start-infra.ps1 -Full
Copy-Item .env.example .env
Set-Location backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver 8000
```

In a second terminal, from the repository root, start the frontend:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open the [local app](http://127.0.0.1:5173) or check the [API health endpoint](http://127.0.0.1:8000/api/v1/health/).

## Technical overview

The backend uses Django and Django REST Framework. The frontend uses React, Vite, and Tailwind CSS. Document processing uses Celery, with eager mode for single-service deployment. The repository includes backend tests and Playwright smoke tests.

[Architecture](docs/ARCHITECTURE.md) · [Tools catalog](docs/TOOLS_CATALOG.md) · [Known limitations](docs/KNOWN_LIMITATIONS.md)
