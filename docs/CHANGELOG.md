# Changelog

## 0.6.0 — 2026-12-27

- PDF→Office: `pdf_to_word`, `pdf_to_powerpoint` (LibreOffice import filters), `pdf_to_spreadsheet` (tables/text → XLSX).

## 0.5.3 — 2026-12-26

- Postgres backup path verified (local script + prod-compose profile); `backup-postgres.sh` forced LF.
- `.env.production` gitignored; `start-infra.ps1` Valkey/profile fix.

## 0.5.2 — 2026-12-26

- CONTINUATION closeout: `open_image_safe` hardens Pillow mode-I/F loads (CVE-2026-137940 until 13.1.0).
- Windows backup schedule script; BACKUPS/SRS/BUILD_STATUS/CONTINUATION updated.
- E2E covers merge → protect → download → unlock; backend tests at 28 passed.

## 0.5.1 — 2026-12-26

- Live Playwright E2E passed (register, protect, merge, unlock UI).
- Trusted origins include `http://127.0.0.1:5173` for Vite/Playwright.
- DEBUG API errors surface exception type/message for faster diagnosis.

## 0.5.0 — 2026-12-26

- Docker Desktop + Valkey + Postgres 18 (compose volume fix for PG18).
- Non-eager Celery verified against Valkey; redis-py ≥6.1.
- pip-audit: DRF 3.18.3, pypdf 7.4.2, pytest 9.2, Pillow 13.0; pypdf7 merge API fixes.
- Scripts: `start-infra.ps1`, `use-postgres.ps1`.

## 0.4.0 — 2026-12-26

- Certificate digital signatures via pyHanko (`digital_sign`, optional PKCS#12).
- Optional Ollama AI workspace (`/ai`, `/api/v1/ai/status|chat`).
- Production compose: Gunicorn + Nginx + Valkey + Postgres 18 + backup script.
- Playwright smoke E2E scaffold for login/merge/protect/unlock.

## 0.3.0 — 2026-12-26

- OCR PDF via Tesseract (pypdfium2 path; ocrmypdf when Ghostscript present).
- Office→PDF: `word_to_pdf`, `excel_to_pdf`, `ppt_to_pdf` (LibreOffice).
- Editor: `annotate_pdf`, `fill_pdf_form`; viewer undo/redo + save.
- Security: content-removing `redact_pdf` (rasterize + blackout).

## 0.2.0 — 2026-12-26

- Extended organize/optimize/convert/extract/security tools.
- Protect permission flags; pdfplumber table export; metadata sanitize/validate.
- UI: search/filter, toast stack, dark mode wipe.
- Scripts: run-all, stop-all, OCR install helper.
- Tests: 12 passed.

## 0.1.0 — 2026-12-25

- Initial DOCUMENT STUDIO foundation at `E:\ilovemydocs`.
- Auth, files, jobs, core PDF tools, React UI.
