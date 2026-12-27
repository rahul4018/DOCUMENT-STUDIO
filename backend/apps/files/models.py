from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models

from apps.organizations.models import Organization


class StoredFile(models.Model):
    class Kind(models.TextChoices):
        UPLOAD = "upload", "Upload"
        OUTPUT = "output", "Output"
        TEMP = "temp", "Temporary"
        QUARANTINE = "quarantine", "Quarantine"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="files",
        null=True,
        blank=True,
    )
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="files",
        null=True,
        blank=True,
    )
    original_name = models.CharField(max_length=255)
    stored_name = models.CharField(max_length=255)
    relative_path = models.CharField(max_length=512)
    content_type = models.CharField(max_length=128, blank=True)
    size_bytes = models.BigIntegerField(default=0)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.UPLOAD)
    checksum_sha256 = models.CharField(max_length=64, blank=True)
    page_count = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["owner", "created_at"]),
            models.Index(fields=["organization", "created_at"]),
            models.Index(fields=["kind", "created_at"]),
            models.Index(fields=["expires_at"]),
        ]
