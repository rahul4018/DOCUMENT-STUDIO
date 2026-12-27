from .base import *  # noqa: F403

DEBUG = False

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
REFERRER_POLICY = "same-origin"

# Free PaaS (Render/Railway): prefer env; allow generated key only when DEMO_MODE=true.
if not SECRET_KEY or SECRET_KEY.startswith("dev-only"):  # noqa: F405
    if env.bool("DEMO_MODE", default=False):  # noqa: F405
        import secrets

        SECRET_KEY = secrets.token_urlsafe(48)  # noqa: F405
    else:
        raise RuntimeError("SECRET_KEY must be set to a strong value in production.")

# Single-service free deploy: no separate Celery worker required.
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=True)  # noqa: F405

SPA_ROOT = ROOT_DIR / "frontend" / "dist"  # noqa: F405

# Free hosts without managed Postgres: keep a durable-ish SQLite file under /var/data when mounted.
if not DATABASE_URL:  # noqa: F405
    sqlite_path = Path(env("SQLITE_PATH", default=str(BASE_DIR / "db.sqlite3")))  # noqa: F405
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    DATABASES = {  # noqa: F405
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": str(sqlite_path),
        }
    }

# Behind Render/Cloudflare TLS terminators.
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)  # noqa: F405
SESSION_COOKIE_SECURE = True  # noqa: F405
CSRF_COOKIE_SECURE = True  # noqa: F405

ALLOWED_HOSTS = list({*ALLOWED_HOSTS, ".onrender.com", ".trycloudflare.com"})  # noqa: F405
TRUST_PUBLIC_DEMO_ORIGINS = True
MIDDLEWARE = [  # noqa: F405
    "apps.common.middleware.TrustPublicDemoOriginMiddleware",
    *MIDDLEWARE,  # noqa: F405
]
