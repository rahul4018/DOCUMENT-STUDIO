# Deployment

## Local Windows

```powershell
Set-Location 'E:\ilovemydocs'
.\scripts\windows\run-all.ps1
```

Optional Valkey (requires Docker Desktop running):

```powershell
docker compose up -d valkey
```

Then set in `.env`:

```env
CELERY_TASK_ALWAYS_EAGER=false
USE_REDIS_CACHE=true
```

Worker:

```powershell
.\scripts\windows\run-worker.ps1
```

## PostgreSQL

Create DB/user, then set:

```env
DATABASE_URL=postgres://USER:PASS@127.0.0.1:5432/document_studio
```

Run `python manage.py migrate`.

## Production sketch

Use `docker-compose.yml` Valkey (+ `postgres` profile). Add Gunicorn/Nginx services before public launch. Enforce `DEBUG=false`, strong `SECRET_KEY`, HTTPS, Secure cookies. See SECURITY.md.
