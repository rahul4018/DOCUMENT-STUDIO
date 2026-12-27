from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from apps.accounts.models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ("email",)
    list_display = ("email", "username", "is_staff", "email_verified", "date_joined")
    search_fields = ("email", "username")
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("Document Studio", {"fields": ("display_name", "email_verified")}),
    )
