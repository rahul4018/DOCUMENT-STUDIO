#!/bin/sh
set -eu
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT="/backups/document_studio_${STAMP}.sql.gz"
echo "Backing up to ${OUT}"
pg_dump -h postgres -U document_studio -d document_studio | gzip > "${OUT}"
# Keep last 14 dumps
ls -1t /backups/document_studio_*.sql.gz 2>/dev/null | tail -n +15 | xargs -r rm -f
echo "Backup complete"
ls -lh "${OUT}"
