from django.contrib import admin

from apps.files.models import StoredFile


@admin.register(StoredFile)
class StoredFileAdmin(admin.ModelAdmin):
    list_display = ("id", "original_name", "owner", "kind", "size_bytes", "created_at")
    search_fields = ("original_name", "stored_name")
    list_filter = ("kind",)
