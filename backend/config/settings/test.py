from copy import deepcopy

from .base import *  # noqa: F403

DEBUG = True
CELERY_TASK_ALWAYS_EAGER = True
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]  # noqa: F405

# Keep Argon2 first so auth security tests reflect production hashing.
_RF = deepcopy(REST_FRAMEWORK)  # noqa: F405
_RF["DEFAULT_THROTTLE_CLASSES"] = []
_RF["DEFAULT_THROTTLE_RATES"] = {
    "anon": "10000/min",
    "user": "10000/min",
    "login": "10000/min",
    "upload": "10000/min",
    "process": "10000/min",
    "ai": "10000/min",
}
REST_FRAMEWORK = _RF

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "test-cache",
    }
}
DATABASES = {  # noqa: F405
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}
