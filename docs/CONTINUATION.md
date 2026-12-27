# Continuation — remaining work after ready-to-use core

1. ~~Install Tesseract and verify `ocr_pdf`.~~ Done.
2. ~~Install LibreOffice; add Word/Excel/PPT conversions.~~ Done.
3. ~~Full PDF editor (annotations persistence, forms, undo/redo).~~ Done.
4. ~~Content-removing redaction + cert digital signatures.~~ Done.
5. ~~Optional Ollama AI workspace.~~ Done.
6. ~~Start Docker Desktop → Valkey → non-eager Celery worker.~~ Done.
7. ~~Point `DATABASE_URL` at PostgreSQL 18 and migrate.~~ Done.
8. ~~Playwright E2E for login/merge/protect/unlock.~~ Done (live: register → merge → protect → download → unlock).
9. ~~Production Gunicorn/Nginx compose + backup cron.~~ Done (`scripts/backup-postgres.sh`, `scripts/windows/schedule-backup.ps1`).
10. ~~pip-audit + Pillow residual~~ Done for product closeout: all other bumps applied; **CVE-2026-137940** mitigated via `open_image_safe` (mode-I/F normalize). Upgrade to Pillow **≥13.1.0** when PyPI publishes it.

**CONTINUATION complete** for the original product milestones.

## Post-continuation

11. ~~PDF→Office export~~ Done: `pdf_to_word` (DOCX via LibreOffice Writer PDF import), `pdf_to_powerpoint` (PPTX via Impress PDF import), `pdf_to_spreadsheet` (XLSX tables/text).
