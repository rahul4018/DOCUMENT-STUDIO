import io
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from PIL import Image, ImageDraw
from pypdf import PdfReader
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from document_engines.pdf.ocr import ocr_pdf, tesseract_available


def _image_pdf_bytes(text: str = "HELLO OCR WORLD") -> bytes:
    img = Image.new("RGB", (640, 160), "white")
    draw = ImageDraw.Draw(img)
    draw.text((36, 60), text, fill="black")
    img_buf = io.BytesIO()
    img.save(img_buf, format="PNG")
    img_buf.seek(0)

    pdf_buf = io.BytesIO()
    c = canvas.Canvas(pdf_buf, pagesize=(640, 160))
    c.drawImage(ImageReader(img_buf), 0, 0, width=640, height=160)
    c.save()
    return pdf_buf.getvalue()


@pytest.mark.skipif(not tesseract_available(), reason="Tesseract not installed")
def test_ocr_pdf_engine_makes_searchable(tmp_path: Path):
    src = tmp_path / "scan.pdf"
    out = tmp_path / "searchable.pdf"
    src.write_bytes(_image_pdf_bytes())

    result = ocr_pdf(src, out, language="eng")
    assert result.exists()
    assert result.stat().st_size > 0

    text = (PdfReader(str(result)).pages[0].extract_text() or "").upper()
    assert "HELLO" in text or "OCR" in text or "WORLD" in text


@pytest.mark.django_db
@pytest.mark.skipif(not tesseract_available(), reason="Tesseract not installed")
def test_ocr_pdf_job_api():
    client = Client()
    reg = client.post(
        "/api/v1/auth/register/",
        data={"email": "ocr@example.com", "username": "ocruser", "password": "Str0ng-Passw0rd!"},
        content_type="application/json",
    )
    assert reg.status_code == 201, reg.content

    uploaded = SimpleUploadedFile("scan.pdf", _image_pdf_bytes(), content_type="application/pdf")
    up = client.post("/api/v1/files/upload/", data={"file": uploaded})
    assert up.status_code == 201, up.content
    fid = up.json()["id"]

    job = client.post(
        "/api/v1/organize/ocr_pdf/process/",
        data={"file_ids": [fid], "options": {"language": "eng"}},
        content_type="application/json",
    )
    assert job.status_code == 202, job.content
    body = job.json()
    assert body["status"] == "succeeded", body

    dl = client.get(f"/api/v1/jobs/{body['id']}/download/")
    assert dl.status_code == 200
    pdf_bytes = b"".join(dl.streaming_content)
    text = (PdfReader(io.BytesIO(pdf_bytes)).pages[0].extract_text() or "").upper()
    assert "HELLO" in text or "OCR" in text or "WORLD" in text
