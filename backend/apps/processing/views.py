from django.http import FileResponse
from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.common.pagination import StandardPagination
from apps.files.services import absolute_path
from apps.processing.models import ProcessingJob
from apps.processing.serializers import ProcessingJobSerializer


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def list_jobs(request):
    qs = (
        ProcessingJob.objects.filter(owner=request.user)
        .select_related("output_file")
        .order_by("-created_at")
    )
    paginator = StandardPagination()
    page = paginator.paginate_queryset(qs, request)
    return paginator.get_paginated_response(ProcessingJobSerializer(page, many=True).data)


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def job_detail(request, job_id):
    try:
        job = ProcessingJob.objects.select_related("output_file").get(id=job_id, owner=request.user)
    except ProcessingJob.DoesNotExist:
        return Response({"error": {"code": "NOT_FOUND", "message": "Job not found."}}, status=404)
    return Response(ProcessingJobSerializer(job).data)


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def download_job_output(request, job_id):
    try:
        job = ProcessingJob.objects.select_related("output_file").get(id=job_id, owner=request.user)
    except ProcessingJob.DoesNotExist:
        return Response({"error": {"code": "NOT_FOUND", "message": "Job not found."}}, status=404)
    if job.status != ProcessingJob.Status.SUCCEEDED or not job.output_file:
        return Response(
            {"error": {"code": "NOT_READY", "message": "Job output is not ready."}},
            status=status.HTTP_409_CONFLICT,
        )
    path = absolute_path(job.output_file)
    if not path.exists():
        return Response({"error": {"code": "MISSING_FILE", "message": "Output file missing."}}, status=404)
    return FileResponse(
        path.open("rb"),
        as_attachment=True,
        filename=job.output_file.original_name,
        content_type=job.output_file.content_type or "application/octet-stream",
    )
