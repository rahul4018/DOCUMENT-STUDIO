# Backups

## Postgres (production compose)

Requires `.\.env.production` (copy from `.env.production.example` and set secrets).

One-shot dump (requires Docker Desktop and `docker-compose.prod.yml` stack):

```powershell
docker compose -p document-studio-prod -f docker-compose.prod.yml --profile backup run --rm backup
```

Use project name `document-studio-prod` so this does not recreate the local `document-studio-postgres` container from `docker-compose.yml`.

Dumps land in `backups/` on the host (bind-mounted).

## Local stack (dev compose)

If you are using `document-studio-postgres` from `docker-compose.yml`:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\windows\backup-postgres-local.ps1
```

## Windows schedule

Register a daily 02:15 task (prod compose path):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\windows\schedule-backup.ps1
```

Requires Docker available to the scheduled-task user and `.\.env.production` present.

## Ops notes

1. Store dumps offline / encrypted when used for real data.
2. Test restore on a staging instance before relying on a dump.
3. Expire temporary uploads with `python manage.py cleanup_expired_files` (`FILE_RETENTION_HOURS`).
