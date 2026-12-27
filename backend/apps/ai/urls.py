from django.urls import path

from apps.ai.views import AiChatView, AiStatusView

urlpatterns = [
    path("ai/status/", AiStatusView.as_view(), name="ai-status"),
    path("ai/chat/", AiChatView.as_view(), name="ai-chat"),
]
