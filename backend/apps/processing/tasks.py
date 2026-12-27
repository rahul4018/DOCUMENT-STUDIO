from __future__ import annotations

import json
import uuid
from datetime import timedelta
from pathlib import Path

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from apps.files.models import StoredFile
from apps.files.services import absolute_path
from apps.processing.models import JobEvent, ProcessingJob
from document_engines.pdf.convert import images_to_pdf, pdf_to_images
from document_engines.pdf.edit import (
    add_page_numbers,
    add_watermark,
    apply_annotations,
    electronic_sign,
    fill_form_fields,
    redact_regions,
)
from document_engines.pdf.extract import pdf_tables_to_csv, pdf_tables_to_xlsx, pdf_to_txt
from document_engines.pdf.ocr import ocr_pdf
from document_engines.pdf.digital import digital_sign_pdf
from document_engines.pdf.office import (
    excel_to_pdf,
    pdf_to_powerpoint,
    pdf_to_spreadsheet,
    pdf_to_word,
    ppt_to_pdf,
    word_to_pdf,
)
from document_engines.pdf.optimize import inspect_encryption, sanitize_metadata, validate_pdf
from document_engines.pdf.organize import (
    EngineError,
    compress_pdf,
    detect_blank_pages,
    duplicate_pages,
    extract_pages,
    insert_blank_pages,
    insert_pages_from_pdf,
    merge_pdfs,
    organize_pdf,
    remove_blank_pages,
    remove_pages,
    reverse_pdf,
    rotate_pdf,
    split_pdf,
)
from document_engines.pdf.security import protect_pdf, unlock_pdf


def _register_output(job: ProcessingJob, path: Path, original_name: str, content_type: str) -> StoredFile:
    stored_name = path.name
    relative = f"outputs/{stored_name}"
    target = settings.OUTPUT_STORAGE / stored_name
    if path.resolve() != target.resolve():
        settings.OUTPUT_STORAGE.mkdir(parents=True, exist_ok=True)
        target.write_bytes(path.read_bytes())
        path = target
    return StoredFile.objects.create(
        owner=job.owner,
        organization=job.organization,
        original_name=original_name,
        stored_name=stored_name,
        relative_path=relative,
        content_type=content_type,
        size_bytes=path.stat().st_size,
        kind=StoredFile.Kind.OUTPUT,
        expires_at=timezone.now() + timedelta(hours=settings.FILE_RETENTION_HOURS),
    )


def _media_for(path: Path) -> str:
    return {
        ".pdf": "application/pdf",
        ".zip": "application/zip",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".txt": "text/plain",
        ".csv": "text/csv",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".json": "application/json",
    }.get(path.suffix.lower(), "application/octet-stream")


def _bool(options: dict, key: str, default: bool) -> bool:
    val = options.get(key, default)
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.lower() in {"1", "true", "yes", "on"}
    return bool(val)


@shared_task(bind=True, name="processing.run_job")
def run_job(self, job_id: str) -> dict:
    job = ProcessingJob.objects.prefetch_related("input_files").get(id=job_id)
    job.status = ProcessingJob.Status.RUNNING
    job.started_at = timezone.now()
    job.save(update_fields=["status", "started_at"])
    JobEvent.objects.create(job=job, message="Job started")

    work = settings.TEMP_STORAGE / f"job_{job.id.hex}"
    work.mkdir(parents=True, exist_ok=True)
    settings.OUTPUT_STORAGE.mkdir(parents=True, exist_ok=True)

    try:
        inputs = [absolute_path(f) for f in job.input_files.all().order_by("created_at")]
        options = job.options or {}
        tool = job.tool_id
        out_name = "output.bin"
        result_path: Path

        if tool == "merge_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_merged.pdf"
            merge_pdfs(inputs, result_path)
            out_name = "merged.pdf"
        elif tool == "split_pdf":
            raw = split_pdf(inputs[0], work / "split", str(options.get("ranges", "")))
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_{raw.name}"
            result_path.write_bytes(raw.read_bytes())
            out_name = raw.name
        elif tool == "remove_pages":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_removed.pdf"
            remove_pages(inputs[0], result_path, str(options.get("ranges", "")))
            out_name = "removed_pages.pdf"
        elif tool == "extract_pages":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_extracted.pdf"
            extract_pages(inputs[0], result_path, str(options.get("ranges", "")))
            out_name = "extracted_pages.pdf"
        elif tool == "organize_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_organized.pdf"
            organize_pdf(inputs[0], result_path, str(options.get("order", "")))
            out_name = "organized.pdf"
        elif tool == "reverse_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_reversed.pdf"
            reverse_pdf(inputs[0], result_path)
            out_name = "reversed.pdf"
        elif tool == "rotate_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_rotated.pdf"
            rotate_pdf(inputs[0], result_path, int(options.get("angle", 90)))
            out_name = "rotated.pdf"
        elif tool == "insert_blank_pages":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_blank_insert.pdf"
            insert_blank_pages(
                inputs[0],
                result_path,
                after_page=int(options.get("after_page", 0)),
                count=int(options.get("count", 1)),
            )
            out_name = "blank_pages_inserted.pdf"
        elif tool == "duplicate_pages":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_duplicated.pdf"
            duplicate_pages(inputs[0], result_path, str(options.get("ranges", "")))
            out_name = "duplicated_pages.pdf"
        elif tool == "insert_pages_from_pdf":
            if len(inputs) != 2:
                raise EngineError("INVALID_INPUT", "Requires base PDF then donor PDF.")
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_inserted.pdf"
            insert_pages_from_pdf(
                inputs[0],
                inputs[1],
                result_path,
                after_page=int(options.get("after_page", 0)),
                ranges=str(options.get("ranges", "")),
            )
            out_name = "pages_inserted.pdf"
        elif tool == "detect_blank_pages":
            blanks = detect_blank_pages(inputs[0])
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_blanks.json"
            result_path.write_text(json.dumps({"blank_pages": blanks}, indent=2), encoding="utf-8")
            out_name = "blank_pages.json"
        elif tool == "remove_blank_pages":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_no_blanks.pdf"
            remove_blank_pages(inputs[0], result_path)
            out_name = "blank_pages_removed.pdf"
        elif tool == "compress_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_compressed.pdf"
            compress_pdf(inputs[0], result_path)
            out_name = "compressed.pdf"
        elif tool == "sanitize_metadata":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_sanitized.pdf"
            sanitize_metadata(inputs[0], result_path)
            out_name = "metadata_sanitized.pdf"
        elif tool == "validate_pdf":
            report = validate_pdf(inputs[0])
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_validate.json"
            result_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
            out_name = "validation.json"
        elif tool == "images_to_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_images.pdf"
            images_to_pdf(inputs, result_path)
            out_name = "images.pdf"
        elif tool == "pdf_to_images":
            raw = pdf_to_images(
                inputs[0],
                work / "pages",
                fmt=str(options.get("format", "png")),
                dpi=int(options.get("dpi", 150)),
            )
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_{raw.name}"
            result_path.write_bytes(raw.read_bytes())
            out_name = raw.name
        elif tool == "pdf_to_txt":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_text.txt"
            pdf_to_txt(inputs[0], result_path)
            out_name = "extracted.txt"
        elif tool == "pdf_to_csv":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_tables.csv"
            pdf_tables_to_csv(inputs[0], result_path)
            out_name = "tables.csv"
        elif tool == "pdf_to_excel":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_tables.xlsx"
            pdf_tables_to_xlsx(inputs[0], result_path)
            out_name = "tables.xlsx"
        elif tool == "protect_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_protected.pdf"
            protect_pdf(
                inputs[0],
                result_path,
                user_password=str(options.get("password", "")),
                owner_password=str(options.get("owner_password") or "") or None,
                allow_print=_bool(options, "allow_print", True),
                allow_copy=_bool(options, "allow_copy", True),
                allow_modify=_bool(options, "allow_modify", False),
                allow_annotate=_bool(options, "allow_annotate", False),
                allow_forms=_bool(options, "allow_forms", False),
                allow_assemble=_bool(options, "allow_assemble", False),
            )
            out_name = "protected.pdf"
        elif tool == "unlock_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_unlocked.pdf"
            unlock_pdf(inputs[0], result_path, password=str(options.get("password", "")))
            out_name = "unlocked.pdf"
        elif tool == "inspect_encryption":
            report = inspect_encryption(inputs[0])
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_encryption.json"
            result_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
            out_name = "encryption.json"
        elif tool == "ocr_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_ocr.pdf"
            ocr_pdf(inputs[0], result_path, language=str(options.get("language", "eng")))
            out_name = "ocr.pdf"
        elif tool == "word_to_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_word.pdf"
            word_to_pdf(inputs[0], result_path)
            out_name = f"{Path(inputs[0]).stem}.pdf"
        elif tool == "excel_to_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_excel.pdf"
            excel_to_pdf(inputs[0], result_path)
            out_name = f"{Path(inputs[0]).stem}.pdf"
        elif tool == "ppt_to_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_ppt.pdf"
            ppt_to_pdf(inputs[0], result_path)
            out_name = f"{Path(inputs[0]).stem}.pdf"
        elif tool == "pdf_to_word":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_export.docx"
            result_path = pdf_to_word(inputs[0], result_path)
            out_name = f"{Path(inputs[0]).stem}{result_path.suffix.lower()}"
        elif tool == "pdf_to_spreadsheet":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_export.xlsx"
            result_path = pdf_to_spreadsheet(inputs[0], result_path)
            out_name = f"{Path(inputs[0]).stem}{result_path.suffix.lower()}"
        elif tool == "pdf_to_powerpoint":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_export.pptx"
            result_path = pdf_to_powerpoint(inputs[0], result_path)
            out_name = f"{Path(inputs[0]).stem}{result_path.suffix.lower()}"
        elif tool == "watermark_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_watermarked.pdf"
            add_watermark(inputs[0], result_path, text=str(options.get("text", "")))
            out_name = "watermarked.pdf"
        elif tool == "page_numbers":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_numbered.pdf"
            add_page_numbers(inputs[0], result_path, start=int(options.get("start", 1)))
            out_name = "page_numbers.pdf"
        elif tool == "annotate_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_annotated.pdf"
            apply_annotations(inputs[0], result_path, annotations=options.get("annotations"))
            out_name = "annotated.pdf"
        elif tool == "fill_pdf_form":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_filled.pdf"
            fill_form_fields(inputs[0], result_path, fields=options.get("fields"))
            out_name = "filled.pdf"
        elif tool == "redact_pdf":
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_redacted.pdf"
            redact_regions(inputs[0], result_path, regions=options.get("regions"))
            out_name = "redacted.pdf"
        elif tool == "electronic_sign":
            if len(inputs) != 2:
                raise EngineError("INVALID_INPUT", "Upload PDF first, then signature image.")
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_signed.pdf"
            electronic_sign(
                inputs[0],
                result_path,
                signature_image=inputs[1],
                page=int(options.get("page", 1)),
                x=float(options.get("x", 72)),
                y=float(options.get("y", 72)),
            )
            out_name = "electronically_signed.pdf"
        elif tool == "digital_sign":
            pdf_inputs = [p for p in inputs if p.suffix.lower() == ".pdf"]
            p12_inputs = [p for p in inputs if p.suffix.lower() in {".p12", ".pfx"}]
            if len(pdf_inputs) != 1:
                raise EngineError("INVALID_INPUT", "digital_sign requires exactly one PDF.")
            if len(p12_inputs) > 1:
                raise EngineError("INVALID_INPUT", "Provide at most one PKCS#12 credential.")
            result_path = settings.OUTPUT_STORAGE / f"{uuid.uuid4().hex}_digitally_signed.pdf"
            digital_sign_pdf(
                pdf_inputs[0],
                result_path,
                pkcs12_path=p12_inputs[0] if p12_inputs else None,
                pkcs12_password=str(options.get("p12_password", "") or ""),
                common_name=str(options.get("common_name", "Document Studio Signer") or "Document Studio Signer"),
                field_name=str(options.get("field_name", "Signature1") or "Signature1"),
                reason=str(options.get("reason", "Document approval") or "Document approval"),
                location=str(options.get("location", "") or ""),
            )
            out_name = "digitally_signed.pdf"
        else:
            raise EngineError("UNKNOWN_TOOL", f"Unsupported tool '{tool}'.")

        output = _register_output(job, result_path, out_name, _media_for(result_path))
        job.output_file = output
        job.status = ProcessingJob.Status.SUCCEEDED
        job.finished_at = timezone.now()
        job.save(update_fields=["output_file", "status", "finished_at"])
        JobEvent.objects.create(job=job, message="Job succeeded")
        return {"job_id": str(job.id), "status": job.status}
    except EngineError as exc:
        job.status = ProcessingJob.Status.FAILED
        job.error_code = exc.code
        job.error_message = exc.message
        job.finished_at = timezone.now()
        job.save(update_fields=["status", "error_code", "error_message", "finished_at"])
        JobEvent.objects.create(job=job, level="error", message=exc.message)
        return {"job_id": str(job.id), "status": job.status, "error": exc.code}
    except Exception as exc:  # noqa: BLE001
        job.status = ProcessingJob.Status.FAILED
        job.error_code = "PROCESS_FAILED"
        job.error_message = str(exc)
        job.finished_at = timezone.now()
        job.save(update_fields=["status", "error_code", "error_message", "finished_at"])
        JobEvent.objects.create(job=job, level="error", message=str(exc))
        return {"job_id": str(job.id), "status": job.status, "error": "PROCESS_FAILED"}
