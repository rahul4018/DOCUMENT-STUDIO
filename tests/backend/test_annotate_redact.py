import io
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from pypdf import PdfReader
from reportlab.pdfgen import canvas

from document_engines.pdf.edit import apply_annotations, redact_regions


def _text_pdf_bytes(text: str = "SECRET VALUE HERE") -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(400, 200))
    c.setFont("Helvetica", 18)
    c.drawString(40, 100, text)
    c.save()
    return buf.getvalue()


def test_apply_annotations_engine(tmp_path: Path):
    src = tmp_path / "in.pdf"
    out = tmp_path / "annotated.pdf"
    src.write_bytes(_text_pdf_bytes())
    apply_annotations(
        src,
        out,
        annotations=[
            {"type": "text", "page": 1, "x": 40, "y": 40, "text": "NOTE", "size": 14},
            {"type": "highlight", "page": 1, "x": 30, "y": 90, "width": 200, "height": 24},
        ],
    )
    assert out.stat().st_size > 0
    assert len(PdfReader(str(out)).pages) == 1


def test_redact_removes_extractable_text(tmp_path: Path):
    src = tmp_path / "secret.pdf"
    out = tmp_path / "redacted.pdf"
    src.write_bytes(_text_pdf_bytes("SECRET VALUE HERE"))
    redact_regions(
        src,
        out,
        regions=[{"page": 1, "x": 30, "y": 80, "width": 220, "height": 40}],
    )
    text = (PdfReader(str(out)).pages[0].extract_text() or "").upper()
    assert "SECRET" not in text


@pytest.mark.django_db
def test_annotate_pdf_job_api():
    client = Client()
    assert (
        client.post(
            "/api/v1/auth/register/",
            data={"email": "ann@example.com", "username": "annuser", "password": "Str0ng-Passw0rd!"},
            content_type="application/json",
        ).status_code
        == 201
    )
    up = client.post(
        "/api/v1/files/upload/",
        data={"file": SimpleUploadedFile("a.pdf", _text_pdf_bytes(), content_type="application/pdf")},
    )
    assert up.status_code == 201, up.content
    job = client.post(
        "/api/v1/organize/annotate_pdf/process/",
        data={
            "file_ids": [up.json()["id"]],
            "options": {
                "annotations": [
                    {"type": "rect", "page": 1, "x": 20, "y": 20, "width": 80, "height": 40},
                ]
            },
        },
        content_type="application/json",
    )
    assert job.status_code == 202, job.content
    body = job.json()
    assert body["status"] == "succeeded", body
    dl = client.get(f"/api/v1/jobs/{body['id']}/download/")
    assert b"".join(dl.streaming_content).startswith(b"%PDF")
