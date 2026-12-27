from .base import *  # noqa: F403

DEBUG = True
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=True)  # noqa: F405

# Local Windows: eager Celery so tools work without Redis by default.
# Start Valkey via docker compose and set CELERY_TASK_ALWAYS_EAGER=false for real workers.
