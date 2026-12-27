from django.urls import path

from apps.organize.views import OrganizeProcessView

urlpatterns = [
    path("organize/<str:tool_id>/process/", OrganizeProcessView.as_view(), name="organize-process"),
]
