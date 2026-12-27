# DOCUMENT STUDIO

Production-oriented PDF and document productivity platform (modular Django monolith + React SPA).

## What works now (verified)

- Django 5.2 + DRF API (`/api/v1/`)
- Argon2id password hashing
- Session auth + CSRF cookie endpoint
- File upload with signature/size/page checks (encrypted PDFs allowed for unlock)
- Celery job pipeline (eager mode for local Windows without Redis)
- Real PDF tools: organize/optimize/convert/extract/security set (see `docs/TOOLS_CATALOG.md`)
- Job download with owner isolation
- React + Vite + Tailwind UI (catalog search/filter, auth, toasts, dark mode)
- Dashboard (files/jobs/API keys), PDF viewer, watermark/page numbers/e-sign
- Backend tests: **14 passed**
- Startup: `.\scripts\windows\run-all.ps1`

## Quick start (Windows)

```powershell
# Optional Valkey/Redis
docker compose up -d valkey

# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example ..\.env   # if needed
python manage.py migrate
python manage.py runserver 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

- Frontend: http://localhost:5173  
- API: http://127.0.0.1:8000/api/v1/health/  
- Admin: http://127.0.0.1:8000/admin/

## Tests

```powershell
cd E:\ilovemydocs
.\backend\.venv\Scripts\python -m pytest tests/backend -q
```

## Docs

See `docs/` — start with `BUILD_STATUS.md`, `ARCHITECTURE.md`, `KNOWN_LIMITATIONS.md`.

## Stack notes

- Local default DB: SQLite (`DATABASE_URL` empty). PostgreSQL 18 is installed on this machine; set `DATABASE_URL` when ready.
- Redis/Valkey: Docker Compose service `valkey` (BSD-friendly Valkey image). Local `CELERY_TASK_ALWAYS_EAGER=true` by default so processing works without Redis.
- Node on this host is **20.19.6** (not 24); project uses the installed runtime.
