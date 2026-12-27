from rest_framework import serializers

from apps.files.models import StoredFile


class StoredFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoredFile
        fields = (
            "id",
            "original_name",
            "content_type",
            "size_bytes",
            "kind",
            "page_count",
            "created_at",
            "expires_at",
        )
