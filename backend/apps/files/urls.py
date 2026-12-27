from django.urls import path

from apps.files.views import FileUploadView, delete_file, download_file, list_files

urlpatterns = [
    path("files/upload/", FileUploadView.as_view(), name="files-upload"),
    path("files/", list_files, name="files-list"),
    path("files/<uuid:file_id>/", delete_file, name="files-delete"),
    path("files/<uuid:file_id>/download/", download_file, name="files-download"),
]
