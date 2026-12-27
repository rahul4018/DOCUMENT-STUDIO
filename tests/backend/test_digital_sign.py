import io
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from reportlab.pdfgen import canvas

from document_engines.pdf.digital import digital_sign_pdf, has_signature_fields


def _pdf_bytes() -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(300, 200))
    c.drawString(40, 100, "Sign me")
    c.save()
    return buf.getvalue()


def test_digital_sign_self_signed(tmp_path: Path):
    src = tmp_path / "doc.pdf"
    out = tmp_path / "signed.pdf"
    src.write_bytes(_pdf_bytes())
    digital_sign_pdf(src, out, common_name="Test Signer", reason="Unit test")
    assert out.stat().st_size > src.stat().st_size
    assert has_signature_fields(out)


@pytest.mark.django_db
def test_digital_sign_job_api():
    client = Client()
    assert (
        client.post(
            "/api/v1/auth/register/",
            data={"email": "sign@example.com", "username": "signuser", "password": "Str0ng-Passw0rd!"},
            content_type="application/json",
        ).status_code
        == 201
    )
    up = client.post(
        "/api/v1/files/upload/",
        data={"file": SimpleUploadedFile("doc.pdf", _pdf_bytes(), content_type="application/pdf")},
    )
    assert up.status_code == 201, up.content
    job = client.post(
        "/api/v1/organize/digital_sign/process/",
        data={
            "file_ids": [up.json()["id"]],
            "options": {"common_name": "API Signer", "reason": "Approval"},
        },
        content_type="application/json",
    )
    assert job.status_code == 202, job.content
    body = job.json()
    assert body["status"] == "succeeded", body
    dl = client.get(f"/api/v1/jobs/{body['id']}/download/")
    data = b"".join(dl.streaming_content)
    assert data.startswith(b"%PDF")
    assert b"ByteRange" in data or b"/Type /Sig" in data or b"/Type/Sig" in data
