from __future__ import annotations

import mimetypes
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.views.decorators.http import require_GET


def _spa_root() -> Path:
    configured = getattr(settings, "SPA_ROOT", None)
    if configured:
        return Path(configured)
    return settings.ROOT_DIR / "frontend" / "dist"


@require_GET
def spa_index(_request):
    index = _spa_root() / "index.html"
    if not index.is_file():
        return HttpResponse(
            "Frontend build missing. Run `npm run build` in frontend/.",
            status=503,
            content_type="text/plain",
        )
    return FileResponse(index.open("rb"), content_type="text/html")


@require_GET
def spa_fallback(request, path: str = ""):
    """Serve built SPA files when present; otherwise return index.html for client routes."""
    root = _spa_root().resolve()
    if path:
        target = (root / path).resolve()
        if str(target).startswith(str(root)) and target.is_file():
            content_type, _ = mimetypes.guess_type(str(target))
            return FileResponse(target.open("rb"), content_type=content_type or "application/octet-stream")
    return spa_index(request)
