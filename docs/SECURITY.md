# Security (current baseline)

Implemented:

- Argon2id preferred password hasher.
- Session cookies HttpOnly; Secure flags env-driven.
- CSRF middleware enabled; SPA fetches CSRF cookie via `/api/v1/auth/csrf/`.
- CORS allowlist (not `*` with credentials).
- Upload validation (type, size, PDF header, page cap).
- Owner checks on job download.
- Request IDs; structured logs (no passwords).
- DRF throttling scopes for anon/user/login/upload/process.
- `.env` gitignored; `.env.example` placeholders only.

Also now:

- API keys hashed (SHA-256), shown once, revocable; `Authorization: Api-Key …`.
- File delete ownership-checked.
- Electronic signature clearly labeled as visual-only (not certificate digital signature).
- pdfjs-dist pinned to patched 5.5.207 (`npm audit` clean for prod deps).
- pypdf/cryptography upgraded after `pip-audit` findings.

Not yet:

- Full RBAC enforcement matrix, MFA, malware scan, CSP hardening pass, Gitleaks CI, production HSTS on live host.
- Remaining pip-audit advisories may still exist for transitive/dev packages — re-run before public launch.

