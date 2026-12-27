# DOCUMENT STUDIO

Secure PDF & document productivity suite — merge, protect, unlock, OCR, Office convert, and more.

![DOCUMENT STUDIO banner](docs/screenshots/00-banner.png)

## Live site (works when your PC is OFF)

Deploy once to free Render cloud hosting:

**[Deploy to Render — free](https://render.com/deploy?repo=https://github.com/rahul4018/DOCUMENT-STUDIO)**

After deploy finishes, the public URL is:

**https://document-studio.onrender.com**

(Confirm the exact URL in your Render dashboard.)

> Cloudflare tunnel demos only work while your computer is on. Render runs in the cloud — your host can be offline. Free tier may sleep after idle and wake on the next visit (~30–60s).

**Repo:** [github.com/rahul4018/DOCUMENT-STUDIO](https://github.com/rahul4018/DOCUMENT-STUDIO) · details in [`docs/FREE_DEPLOY.md`](docs/FREE_DEPLOY.md)

---

## Screenshots

### Home / tools

![Home](docs/screenshots/01-home.png)

### Login / register

![Login](docs/screenshots/02-login.png)

### Product preview

![Product](docs/screenshots/03-product.png)

### Tools catalog

![Tools](docs/screenshots/04-tools.png)

---

## What works

- Django 5.2 + DRF API (`/api/v1/`)
- Argon2id auth, session + CSRF
- PDF tools: organize / convert / OCR / Office / protect / unlock / redact / digital sign
- PDF → Word / PowerPoint / Spreadsheet
- React + Vite + Tailwind UI
- Celery jobs (eager for free single-service deploy)
- Backend tests + Playwright smoke

## Quick start (local Windows)

```powershell
.\scripts\windows\start-infra.ps1 -Full
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example ..\.env
python manage.py migrate
python manage.py runserver 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

- Frontend: http://127.0.0.1:5173  
- API health: http://127.0.0.1:8000/api/v1/health/

## Free public deploy

See [`docs/FREE_DEPLOY.md`](docs/FREE_DEPLOY.md) — Render Blueprint (`render.yaml`) or Cloudflare tunnel.

One-click Render: [Deploy to Render](https://render.com/deploy?repo=https://github.com/rahul4018/DOCUMENT-STUDIO)

## Docs

`docs/BUILD_STATUS.md` · `docs/ARCHITECTURE.md` · `docs/TOOLS_CATALOG.md` · `docs/KNOWN_LIMITATIONS.md`
