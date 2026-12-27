# Free public deploy

## Option A — Render (always-on free tier, sleeps when idle)

1. Open: https://render.com/deploy?repo=https://github.com/rahul4018/DOCUMENT-STUDIO  
2. Sign in with GitHub, create the Blueprint (`render.yaml`).  
3. Wait for the first Docker build (LibreOffice image is large; 10–20+ minutes).  
4. Public URL: `https://document-studio.onrender.com` (or the name Render assigns).

Uses SQLite-free Postgres (Render free DB), eager Celery (no worker), SPA served by Django.

## Option B — Cloudflare quick tunnel (this machine)

While your PC is on:

```powershell
.\scripts\windows\start-infra.ps1 -Full
# API with TRUST_CLOUDFLARE_TUNNEL=true serving frontend/dist
# then: cloudflared tunnel --url http://127.0.0.1:8000
```

Anyone can open the printed `https://*.trycloudflare.com` URL.
