from django.conf import settings
from django.core.cache import cache
from django.db import connection
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from apps.organize.catalog import ORGANIZE_TOOLS


@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([AnonRateThrottle])
def health(request):
    return Response(
        {
            "status": "ok",
            "service": "document-studio",
            "env": "development" if settings.DEBUG else "production",
            "request_id": getattr(request, "request_id", None),
        }
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def readiness(request):
    checks = {"database": False, "cache": False}
    try:
        connection.ensure_connection()
        checks["database"] = True
    except Exception:  # noqa: BLE001
        checks["database"] = False
    try:
        cache.set("ready_probe", "1", 5)
        checks["cache"] = cache.get("ready_probe") == "1"
    except Exception:  # noqa: BLE001
        checks["cache"] = False
    ok = all(checks.values())
    return Response({"status": "ready" if ok else "degraded", "checks": checks}, status=200 if ok else 503)


@api_view(["GET"])
@permission_classes([AllowAny])
def tools_catalog(request):
    cached = cache.get("tools_catalog_v4")
    if cached is not None:
        return Response({"tools": cached})
    tools = ORGANIZE_TOOLS
    cache.set("tools_catalog_v4", tools, 300)
    return Response({"tools": tools})
