from __future__ import annotations

from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.ai.services import AiUnavailable, ai_status, chat_completion
from apps.files.models import StoredFile
from apps.files.services import absolute_path
from document_engines.pdf.extract import pdf_to_txt


class AiThrottle(UserRateThrottle):
    scope = "ai"


class AiStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(ai_status())


class AiChatView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [AiThrottle]

    def post(self, request):
        prompt = str(request.data.get("prompt", "") or "")
        system = str(request.data.get("system", "") or "") or None
        file_id = request.data.get("file_id")

        if file_id:
            try:
                stored = StoredFile.objects.get(id=file_id, owner=request.user, deleted_at__isnull=True)
            except StoredFile.DoesNotExist:
                return Response(
                    {"error": {"code": "FILE_NOT_FOUND", "message": "File not found."}},
                    status=status.HTTP_404_NOT_FOUND,
                )
            path = absolute_path(stored)
            if path.suffix.lower() != ".pdf":
                return Response(
                    {"error": {"code": "UNSUPPORTED_FILE", "message": "AI file context currently supports PDF only."}},
                    status=400,
                )
            import tempfile
            from pathlib import Path

            with tempfile.TemporaryDirectory(prefix="ds-ai-") as tmp:
                txt_path = Path(tmp) / "extract.txt"
                try:
                    pdf_to_txt(path, txt_path)
                    excerpt = txt_path.read_text(encoding="utf-8", errors="ignore")[:8000]
                except Exception as exc:  # noqa: BLE001
                    return Response(
                        {"error": {"code": "EXTRACT_FAILED", "message": f"Could not extract PDF text: {exc}"}},
                        status=400,
                    )
            prompt = (
                f"Document excerpt:\n{excerpt}\n\nUser question:\n{prompt or 'Summarize this document briefly.'}"
            )
            system = system or "You are a helpful document assistant. Be concise and factual."

        try:
            answer = chat_completion(prompt=prompt, system=system)
        except AiUnavailable as exc:
            return Response(
                {"error": {"code": exc.code, "message": exc.message}},
                status=status.HTTP_503_SERVICE_UNAVAILABLE if exc.code != "EMPTY_PROMPT" else 400,
            )
        return Response({"answer": answer, "model": ai_status().get("model")})
