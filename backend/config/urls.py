from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.files.urls")),
    path("api/v1/", include("apps.processing.urls")),
    path("api/v1/", include("apps.organize.urls")),
    path("api/v1/", include("apps.developer_api.urls")),
    path("api/v1/", include("apps.ai.urls")),
    path("api/v1/", include("apps.common.urls")),
]
