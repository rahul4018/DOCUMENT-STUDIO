# Free public deploy (works when your PC is OFF)

The Cloudflare tunnel only works while your computer is online.  
For **24/7 public access**, deploy to **Render** (free web service).

## Deploy once (recommended)

1. Open this link (sign in with GitHub if asked):  
   **https://render.com/deploy?repo=https://github.com/rahul4018/DOCUMENT-STUDIO**
2. Click **Apply** / create the Blueprint.
3. Wait for the first Docker build (LibreOffice image — often **15–25 minutes**).
4. Your public site will be:  
   **https://document-studio.onrender.com**  
   (exact name is shown in the Render dashboard if it differs)

### What you get

- App runs in Render’s cloud — **your host machine can be offline**
- Free plan may **sleep after ~15 minutes idle**; first visit after sleep takes ~30–60s to wake
- SQLite on a 1 GB disk (demo data); for production Postgres later, set `DATABASE_URL`

## Temporary demo (PC must stay ON)

Cloudflare quick tunnel → `https://*.trycloudflare.com` (local only).
