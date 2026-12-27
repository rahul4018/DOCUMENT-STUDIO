from django.utils import timezone
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from apps.developer_api.models import APIKey


class APIKeyAuthentication(BaseAuthentication):
    keyword = "Api-Key"

    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if not header.startswith(f"{self.keyword} "):
            return None
        raw = header[len(self.keyword) + 1 :].strip()
        if not raw:
            return None
        prefix = raw[:10]
        key_hash = APIKey.hash_key(raw)
        try:
            record = APIKey.objects.select_related("owner").get(
                prefix=prefix, key_hash=key_hash, revoked_at__isnull=True
            )
        except APIKey.DoesNotExist as exc:
            raise AuthenticationFailed("Invalid API key.") from exc
        record.last_used_at = timezone.now()
        record.save(update_fields=["last_used_at"])
        return (record.owner, record)
