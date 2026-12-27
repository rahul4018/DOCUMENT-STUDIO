from django.urls import path

from apps.common.views import health, readiness, tools_catalog

urlpatterns = [
    path("health/", health, name="health"),
    path("ready/", readiness, name="ready"),
    path("tools/", tools_catalog, name="tools-catalog"),
]
