from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.organize.catalog import TOOL_BY_ID
from apps.processing.serializers import ProcessingJobSerializer
from apps.processing.services import create_job
from apps.processing.tasks import run_job


class ProcessThrottle(UserRateThrottle):
    scope = "process"


class OrganizeProcessView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ProcessThrottle]

    def post(self, request, tool_id: str):
        tool = TOOL_BY_ID.get(tool_id)
        if tool is None:
            return Response(
                {"error": {"code": "UNKNOWN_TOOL", "message": f"Unknown tool '{tool_id}'."}},
                status=status.HTTP_404_NOT_FOUND,
            )

        file_ids = request.data.get("file_ids") or []
        if isinstance(file_ids, str):
            file_ids = [file_ids]
        if not isinstance(file_ids, list):
            return Response(
                {"error": {"code": "INVALID_FILES", "message": "file_ids must be a list."}},
                status=400,
            )
        if len(file_ids) < tool["min_files"] or len(file_ids) > tool["max_files"]:
            return Response(
                {
                    "error": {
                        "code": "FILE_COUNT",
                        "message": f"Tool requires {tool['min_files']}–{tool['max_files']} file(s).",
                    }
                },
                status=400,
            )

        options = request.data.get("options") or {}
        if not isinstance(options, dict):
            return Response(
                {"error": {"code": "INVALID_OPTIONS", "message": "options must be an object."}},
                status=400,
            )

        idem = request.headers.get("Idempotency-Key", "") or request.data.get("idempotency_key", "")
        job = create_job(
            owner=request.user,
            tool_id=tool_id,
            file_ids=[str(x) for x in file_ids],
            options=options,
            idempotency_key=str(idem),
        )
        run_job.delay(str(job.id))
        job.refresh_from_db()
        return Response(ProcessingJobSerializer(job).data, status=status.HTTP_202_ACCEPTED)
