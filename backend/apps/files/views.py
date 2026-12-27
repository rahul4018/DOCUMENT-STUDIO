from django.http import FileResponse
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.common.pagination import StandardPagination
from apps.files.models import StoredFile
from apps.files.serializers import StoredFileSerializer
from apps.files.services import absolute_path, validate_and_store_upload


class UploadThrottle(UserRateThrottle):
    scope = "upload"


class FileUploadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    throttle_classes = [UploadThrottle]

    def post(self, request):
        uploaded = request.FILES.get("file")
        if uploaded is None:
            return Response(
                {"error": {"code": "NO_FILE", "message": "Multipart field 'file' is required."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        record = validate_and_store_upload(uploaded=uploaded, owner=request.user)
        return Response(StoredFileSerializer(record).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def list_files(request):
    qs = StoredFile.objects.filter(owner=request.user, deleted_at__isnull=True).order_by("-created_at")
    paginator = StandardPagination()
    page = paginator.paginate_queryset(qs, request)
    return paginator.get_paginated_response(StoredFileSerializer(page, many=True).data)


@api_view(["DELETE"])
@permission_classes([permissions.IsAuthenticated])
def delete_file(request, file_id):
    try:
        record = StoredFile.objects.get(id=file_id, owner=request.user, deleted_at__isnull=True)
    except StoredFile.DoesNotExist:
        return Response({"error": {"code": "NOT_FOUND", "message": "File not found."}}, status=404)
    path = absolute_path(record)
    try:
        if path.exists():
            path.unlink()
    except OSError:
        pass
    record.deleted_at = timezone.now()
    record.save(update_fields=["deleted_at"])
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def download_file(request, file_id):
    try:
        record = StoredFile.objects.get(id=file_id, owner=request.user, deleted_at__isnull=True)
    except StoredFile.DoesNotExist:
        return Response({"error": {"code": "NOT_FOUND", "message": "File not found."}}, status=404)
    path = absolute_path(record)
    if not path.exists():
        return Response({"error": {"code": "MISSING_FILE", "message": "File missing on disk."}}, status=404)
    return FileResponse(
        path.open("rb"),
        as_attachment=True,
        filename=record.original_name,
        content_type=record.content_type or "application/octet-stream",
    )
