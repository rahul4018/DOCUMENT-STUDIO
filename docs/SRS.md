# SRS — DOCUMENT STUDIO (living document)

## Vision

Secure, performance-oriented PDF/document SaaS with real processing engines, RBAC, background jobs, and optional local AI.

## Current release slice

### Must work

1. Register/login with Argon2id.
2. Upload PDF/Office/images with validation.
3. Create processing jobs across organize/convert/edit/security/OCR/Office tools.
4. Download own outputs only.
5. Health + tools catalog APIs.
6. Responsive UI for tools, viewer/editor, optional AI workspace.
7. Background jobs via Celery + Valkey (non-eager local/prod).
8. Postgres 18 for durable local/prod data; SQLite for pytest.

### Deferred

Payments/billing, advanced multi-tenant org RBAC UI, horizontal multi-node object storage, Pillow ≥13.1.0 when published.

## Acceptance

- [x] Backend tests for auth hashing, catalog, merge, split/rotate/compress, isolation, editor, security tools
- [x] Frontend builds
- [x] E2E Playwright (register → merge → protect → download → unlock)
- [x] Redis/Valkey-backed Celery in non-eager mode
- [x] Production compose (Gunicorn/Nginx) + Postgres backup script/schedule
- [x] Pillow mode-I load hardening until 13.1.0 is on PyPI
