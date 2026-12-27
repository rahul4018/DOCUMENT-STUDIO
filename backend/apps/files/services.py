from __future__ import annotations

import hashlib
import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import ValidationError

ALLOWED_UPLOAD_EXT = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".tif",
    ".tiff",
    ".doc",
    ".docx",
    ".odt",
    ".rtf",
    ".xls",
    ".xlsx",
    ".ods",
    ".ppt",
    ".pptx",
    ".odp",
    ".p12",
    ".pfx",
}
PDF_MAGIC = b"%PDF"
ZIP_MAGIC = b"PK"


def _safe_ext(name: str) -> str:
    return Path(name).suffix.lower()


def validate_and_store_upload(*, uploaded, owner, kind: str = "upload"):
    original = uploaded.name or "upload.bin"
    ext = _safe_ext(original)
    if ext not in ALLOWED_UPLOAD_EXT:
        raise ValidationError({"code": "INVALID_TYPE", "detail": f"Unsupported file type: {ext}"})

    size = 0
    digest = hashlib.sha256()
    chunks: list[bytes] = []
    for chunk in uploaded.chunks():
        size += len(chunk)
        if size > settings.MAX_UPLOAD_BYTES:
            raise ValidationError({"code": "FILE_TOO_LARGE", "detail": "File exceeds upload size limit."})
        digest.update(chunk)
        chunks.append(chunk)
    data = b"".join(chunks)
    if size == 0:
        raise ValidationError({"code": "EMPTY_FILE", "detail": "Empty uploads are not allowed."})
    if ext == ".pdf" and not data.startswith(PDF_MAGIC):
        raise ValidationError({"code": "INVALID_PDF", "detail": "File is not a valid PDF signature."})
    # OOXML formats are ZIP containers.
    if ext in {".docx", ".xlsx", ".pptx"} and not data.startswith(ZIP_MAGIC):
        raise ValidationError({"code": "INVALID_OFFICE", "detail": f"File is not a valid {ext} archive."})

    stored_name = f"{uuid.uuid4().hex}{ext}"
    root = settings.PRIVATE_STORAGE if kind == "upload" else settings.TEMP_STORAGE
    root.mkdir(parents=True, exist_ok=True)
    abs_path = root / stored_name
    abs_path.write_bytes(data)

    from apps.files.models import StoredFile

    page_count = None
    if ext == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(abs_path))
            if getattr(reader, "is_encrypted", False):
                # Allow upload of encrypted PDFs for authorized unlock; page count unknown.
                page_count = None
            else:
                page_count = len(reader.pages)
                if page_count > settings.MAX_PDF_PAGES:
                    abs_path.unlink(missing_ok=True)
                    raise ValidationError({"code": "TOO_MANY_PAGES", "detail": "PDF exceeds page limit."})
        except ValidationError:
            raise
        except Exception as exc:  # noqa: BLE001
            abs_path.unlink(missing_ok=True)
            raise ValidationError({"code": "INVALID_PDF", "detail": f"Could not read PDF: {exc}"}) from exc

    relative = f"private/{stored_name}" if kind == "upload" else f"temporary/{stored_name}"
    expires = timezone.now() + timedelta(hours=settings.FILE_RETENTION_HOURS)
    record = StoredFile.objects.create(
        owner=owner,
        original_name=Path(original).name,
        stored_name=stored_name,
        relative_path=relative,
        content_type=getattr(uploaded, "content_type", "") or "",
        size_bytes=size,
        kind=kind,
        checksum_sha256=digest.hexdigest(),
        page_count=page_count,
        expires_at=expires,
    )
    return record


def absolute_path(file_record) -> Path:
    return settings.STORAGE_ROOT / file_record.relative_path
