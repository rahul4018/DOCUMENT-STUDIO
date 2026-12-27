from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        from django.conf import settings

        message = "Unexpected server error."
        if getattr(settings, "DEBUG", False):
            message = f"{type(exc).__name__}: {exc}"
        return Response(
            {"error": {"code": "SERVER_ERROR", "message": message}},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    message = response.data
    if isinstance(message, dict) and "detail" in message:
        payload = {"code": "ERROR", "message": str(message["detail"])}
    else:
        payload = {"code": "VALIDATION_ERROR", "message": message}
    response.data = {"error": payload}
    return response
