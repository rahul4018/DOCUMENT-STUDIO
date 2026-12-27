from django.contrib import admin

from apps.developer_api.models import APIKey


@admin.register(APIKey)
class APIKeyAdmin(admin.ModelAdmin):
    list_display = ("prefix", "name", "owner", "created_at", "revoked_at")
    search_fields = ("prefix", "name", "owner__email")
