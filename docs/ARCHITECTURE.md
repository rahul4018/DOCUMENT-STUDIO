# Architecture — DOCUMENT STUDIO

## Style

Modular monolith: one Django codebase, multiple apps, Celery workers for heavy PDF jobs. React SPA talks to versioned REST (`/api/v1/`).

## Runtime topology

```text
Browser (React + Vite)
    │ HTTPS / session cookies (prod)
    ▼
Django + DRF (stateless API)
    ├── PostgreSQL (source of truth)
    ├── Valkey/Redis (cache, broker, rate limits, idempotency)
    └── Celery workers → document_engines/* → private storage
```

## Design rules

1. HTTP handlers never run heavy PDF/OCR/Office work inline (except tiny sync ops in tests with `CELERY_TASK_ALWAYS_EAGER`).
2. Files live under `storage/` with UUID names; DB stores metadata only.
3. Auth: session cookies for browser; hashed API keys for developers.
4. Passwords: Argon2id first in `PASSWORD_HASHERS`.
5. Redis is not permanent storage and never holds raw PDFs or secrets.
6. Multi-instance ready: shared DB + Redis + shared storage path/object store.

## Apps (backend)

| App | Responsibility |
|-----|----------------|
| accounts | Users, auth, Argon2, MFA hooks |
| organizations | Tenants, membership, RBAC |
| files | Uploads, versions, retention |
| processing | Jobs, steps, events, idempotency |
| organize | Merge/split/rotate/organize tools |
| optimize | Compress/OCR/repair orchestration |
| convert | Format conversions |
| editor | Annotation/edit job types |
| security_tools | Protect/unlock/redact/sign |
| extraction | Tables/OCR extract |
| ai | Optional Ollama |
| workflows | Multi-step pipelines |
| developer_api | API keys, usage |
| administration | Admin APIs |

## Document engines

Pure Python packages under `document_engines/` callable from Celery tasks. Prefer pypdf/Pillow first; optional qpdf/Tesseract/LibreOffice when installed.
