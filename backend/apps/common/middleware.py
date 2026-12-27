import uuid

from django.conf import settings


class RequestIDMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.request_id = request_id
        response = self.get_response(request)
        response["X-Request-ID"] = request_id
        return response


_DEMO_ORIGIN_SUFFIXES = (".trycloudflare.com", ".onrender.com")


class TrustPublicDemoOriginMiddleware:
    """Trust CSRF/hosts for free public demo hosts (Cloudflare tunnel / Render)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        enabled = getattr(settings, "TRUST_PUBLIC_DEMO_ORIGINS", False) or getattr(
            settings, "TRUST_CLOUDFLARE_TUNNEL", False
        )
        if enabled:
            origin = request.META.get("HTTP_ORIGIN") or ""
            host = request.get_host().split(":")[0]
            if any(origin.endswith(sfx) for sfx in _DEMO_ORIGIN_SUFFIXES):
                if origin not in settings.CSRF_TRUSTED_ORIGINS:
                    settings.CSRF_TRUSTED_ORIGINS = [*settings.CSRF_TRUSTED_ORIGINS, origin]
            if any(host.endswith(sfx) for sfx in _DEMO_ORIGIN_SUFFIXES):
                if host not in settings.ALLOWED_HOSTS:
                    settings.ALLOWED_HOSTS = [*settings.ALLOWED_HOSTS, host]
        return self.get_response(request)


# Back-compat alias
TrustCloudflareTunnelOriginMiddleware = TrustPublicDemoOriginMiddleware
