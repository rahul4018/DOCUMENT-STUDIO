from rest_framework import serializers

from apps.files.serializers import StoredFileSerializer
from apps.processing.models import ProcessingJob


class ProcessingJobSerializer(serializers.ModelSerializer):
    output_file = StoredFileSerializer(read_only=True)

    class Meta:
        model = ProcessingJob
        fields = (
            "id",
            "tool_id",
            "status",
            "options",
            "error_code",
            "error_message",
            "output_file",
            "created_at",
            "started_at",
            "finished_at",
        )
