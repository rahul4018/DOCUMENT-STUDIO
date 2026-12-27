from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.developer_api.models import APIKey


@api_view(["GET", "POST"])
@permission_classes([permissions.IsAuthenticated])
def api_keys(request):
    if request.method == "GET":
        keys = APIKey.objects.filter(owner=request.user, revoked_at__isnull=True).order_by("-created_at")
        return Response(
            {
                "results": [
                    {
                        "id": str(k.id),
                        "name": k.name,
                        "prefix": k.prefix,
                        "created_at": k.created_at,
                        "last_used_at": k.last_used_at,
                    }
                    for k in keys
                ]
            }
        )
    name = (request.data.get("name") or "default").strip()[:100]
    obj, raw = APIKey.issue(owner=request.user, name=name)
    return Response(
        {
            "id": str(obj.id),
            "name": obj.name,
            "prefix": obj.prefix,
            "api_key": raw,
            "warning": "Store this key now. It will not be shown again.",
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["DELETE"])
@permission_classes([permissions.IsAuthenticated])
def revoke_api_key(request, key_id):
    try:
        key = APIKey.objects.get(id=key_id, owner=request.user, revoked_at__isnull=True)
    except APIKey.DoesNotExist:
        return Response({"error": {"code": "NOT_FOUND", "message": "API key not found."}}, status=404)
    key.revoked_at = timezone.now()
    key.save(update_fields=["revoked_at"])
    return Response(status=status.HTTP_204_NO_CONTENT)
