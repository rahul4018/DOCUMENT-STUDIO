from __future__ import annotations

import hashlib
import json
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.files.models import StoredFile
from apps.processing.models import IdempotencyRecord, JobEvent, ProcessingJob


def create_job(
    *,
    owner,
    tool_id: str,
    file_ids: list[str],
    options: dict,
    idempotency_key: str = "",
) -> ProcessingJob:
    files = list(StoredFile.objects.filter(id__in=file_ids, owner=owner, deleted_at__isnull=True))
    if len(files) != len(set(file_ids)):
        raise ValidationError({"code": "FILE_NOT_FOUND", "detail": "One or more files were not found."})

    fingerprint = hashlib.sha256(
        json.dumps({"tool": tool_id, "files": sorted(file_ids), "options": options}, sort_keys=True).encode()
    ).hexdigest()

    if idempotency_key:
        existing = IdempotencyRecord.objects.filter(owner=owner, key=idempotency_key).select_related("job").first()
        if existing:
            if existing.request_fingerprint != fingerprint:
                raise ValidationError(
                    {"code": "IDEMPOTENCY_CONFLICT", "detail": "Idempotency key reused with different payload."}
                )
            if existing.job_id:
                return existing.job

    with transaction.atomic():
        job = ProcessingJob.objects.create(
            owner=owner,
            tool_id=tool_id,
            options=options or {},
            idempotency_key=idempotency_key or "",
        )
        job.input_files.set(files)
        JobEvent.objects.create(job=job, message="Job queued")
        if idempotency_key:
            IdempotencyRecord.objects.create(
                owner=owner,
                key=idempotency_key,
                operation=tool_id,
                request_fingerprint=fingerprint,
                job=job,
                expires_at=timezone.now() + timedelta(hours=24),
            )
    return job
