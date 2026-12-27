from django.urls import path

from apps.processing import views

urlpatterns = [
    path("jobs/", views.list_jobs, name="jobs-list"),
    path("jobs/<uuid:job_id>/", views.job_detail, name="jobs-detail"),
    path("jobs/<uuid:job_id>/download/", views.download_job_output, name="jobs-download"),
]
