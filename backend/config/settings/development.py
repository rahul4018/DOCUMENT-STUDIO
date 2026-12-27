from .base import *  # noqa: F403

DEBUG = True
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=True)  # noqa: F405

# Local Windows: eager Celery so tools work without Redis by default.
# Start Valkey via docker compose and set CELERY_TASK_ALWAYS_EAGER=false for real workers.

TRUST_CLOUDFLARE_TUNNEL = env.bool("TRUST_CLOUDFLARE_TUNNEL", default=False)  # noqa: F405
TRUST_PUBLIC_DEMO_ORIGINS = TRUST_CLOUDFLARE_TUNNEL
SPA_ROOT = ROOT_DIR / "frontend" / "dist"  # noqa: F405

if TRUST_CLOUDFLARE_TUNNEL:
    ALLOWED_HOSTS = list({*ALLOWED_HOSTS, ".trycloudflare.com"})  # noqa: F405
    MIDDLEWARE = [  # noqa: F405
        "apps.common.middleware.TrustPublicDemoOriginMiddleware",
        *MIDDLEWARE,  # noqa: F405
    ]
