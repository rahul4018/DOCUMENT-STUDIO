# Known Limitations

1. **Tool coverage** — Core PDF/Office/OCR/editor/redact/digital-sign tools are wired; payments and advanced workflows remain incomplete.
2. **Redis / Celery** — With Valkey up and `CELERY_TASK_ALWAYS_EAGER=false`, real workers are supported (`run-worker.ps1`). Eager mode remains fine for tests.
3. **OCR / Office** — OCR works with local Tesseract (optional Ghostscript enables ocrmypdf). Office→PDF and PDF→Word/PPT use LibreOffice; PDF→spreadsheet uses table/text extraction (Calc has no reliable PDF→XLSX filter on Windows).
4. **Unlock** — Authorized password only; never brute-force or bypass.
5. **Protect** — Opening password + optional owner password; advanced permission bit UI not complete.
6. **Digital signatures** — Real CMS signatures via pyHanko; without a PKCS#12 upload an ephemeral self-signed cert is generated (not CA-trusted).
7. **AI** — Optional; requires `ENABLE_LOCAL_AI=true` and a reachable Ollama daemon.
8. **Storage** — Local `storage/` only (bind-mounted in prod compose).
9. **DB** — `.env` can target Postgres 18 on `localhost:5433`; SQLite still used for pytest.
10. **pdf_to_images** — Multi-page outputs ZIP; single-page returns one image file.
11. **Compression** — Gains vary; text-only PDFs may shrink little.
12. **Redaction** — Affected pages are rasterized so content cannot be copied from those pages.
13. **Pillow CVE-2026-137940** — Fixed in 13.1.0, not yet on PyPI; project is on 13.0.0. Engines load images via `open_image_safe`, which normalizes mode-I/F (and related) to 8-bit RGB/L before further processing. Upgrade when 13.1.0 is published.
