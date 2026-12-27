import io
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from docx import Document
from openpyxl import Workbook
from pptx import Presentation
from pypdf import PdfReader, PdfWriter

from document_engines.pdf.office import (
    excel_to_pdf,
    libreoffice_available,
    pdf_to_powerpoint,
    pdf_to_spreadsheet,
    pdf_to_word,
    ppt_to_pdf,
    word_to_pdf,
)


def _docx_bytes(text: str = "Hello LibreOffice Word") -> bytes:
    buf = io.BytesIO()
    doc = Document()
    doc.add_paragraph(text)
    doc.save(buf)
    return buf.getvalue()


def _xlsx_bytes() -> bytes:
    buf = io.BytesIO()
    wb = Workbook()
    ws = wb.active
    ws["A1"] = "Hello"
    ws["B1"] = "Excel"
    wb.save(buf)
    return buf.getvalue()


def _pptx_bytes(text: str = "Hello LibreOffice PPT") -> bytes:
    buf = io.BytesIO()
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = text
    prs.save(buf)
    return buf.getvalue()


@pytest.mark.skipif(not libreoffice_available(), reason="LibreOffice not installed")
def test_word_to_pdf_engine(tmp_path: Path):
    src = tmp_path / "sample.docx"
    out = tmp_path / "sample.pdf"
    src.write_bytes(_docx_bytes())
    result = word_to_pdf(src, out)
    assert result.exists()
    assert result.stat().st_size > 0
    assert len(PdfReader(str(result)).pages) >= 1


@pytest.mark.skipif(not libreoffice_available(), reason="LibreOffice not installed")
def test_excel_to_pdf_engine(tmp_path: Path):
    src = tmp_path / "sheet.xlsx"
    out = tmp_path / "sheet.pdf"
    src.write_bytes(_xlsx_bytes())
    result = excel_to_pdf(src, out)
    assert result.exists()
    assert result.stat().st_size > 0
    assert len(PdfReader(str(result)).pages) >= 1


@pytest.mark.skipif(not libreoffice_available(), reason="LibreOffice not installed")
def test_ppt_to_pdf_engine(tmp_path: Path):
    src = tmp_path / "deck.pptx"
    out = tmp_path / "deck.pdf"
    src.write_bytes(_pptx_bytes())
    result = ppt_to_pdf(src, out)
    assert result.exists()
    assert result.stat().st_size > 0
    assert len(PdfReader(str(result)).pages) >= 1


@pytest.mark.django_db
@pytest.mark.skipif(not libreoffice_available(), reason="LibreOffice not installed")
def test_word_to_pdf_job_api():
    client = Client()
    reg = client.post(
        "/api/v1/auth/register/",
        data={"email": "office@example.com", "username": "officeuser", "password": "Str0ng-Passw0rd!"},
        content_type="application/json",
    )
    assert reg.status_code == 201, reg.content

    uploaded = SimpleUploadedFile(
        "memo.docx",
        _docx_bytes(),
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    up = client.post("/api/v1/files/upload/", data={"file": uploaded})
    assert up.status_code == 201, up.content

    job = client.post(
        "/api/v1/organize/word_to_pdf/process/",
        data={"file_ids": [up.json()["id"]], "options": {}},
        content_type="application/json",
    )
    assert job.status_code == 202, job.content
    body = job.json()
    assert body["status"] == "succeeded", body

    dl = client.get(f"/api/v1/jobs/{body['id']}/download/")
    assert dl.status_code == 200
    pdf_bytes = b"".join(dl.streaming_content)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(PdfReader(io.BytesIO(pdf_bytes)).pages) >= 1


def _mini_pdf(tmp_path: Path, name: str = "sample.pdf") -> Path:
    path = tmp_path / name
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    with path.open("wb") as fh:
        writer.write(fh)
    return path


@pytest.mark.skipif(not libreoffice_available(), reason="LibreOffice not installed")
def test_pdf_to_word_engine(tmp_path: Path):
    src = _mini_pdf(tmp_path)
    out = tmp_path / "sample.docx"
    result = pdf_to_word(src, out)
    assert result.exists()
    assert result.stat().st_size > 64
    assert result.suffix.lower() in {".docx", ".odt", ".doc"}


@pytest.mark.skipif(not libreoffice_available(), reason="LibreOffice not installed")
def test_pdf_to_spreadsheet_engine(tmp_path: Path):
    src = _mini_pdf(tmp_path, "sheet.pdf")
    out = tmp_path / "sheet.xlsx"
    result = pdf_to_spreadsheet(src, out)
    assert result.exists()
    assert result.stat().st_size > 64


@pytest.mark.skipif(not libreoffice_available(), reason="LibreOffice not installed")
def test_pdf_to_powerpoint_engine(tmp_path: Path):
    src = _mini_pdf(tmp_path, "deck.pdf")
    out = tmp_path / "deck.pptx"
    result = pdf_to_powerpoint(src, out)
    assert result.exists()
    assert result.stat().st_size > 64


@pytest.mark.django_db
@pytest.mark.skipif(not libreoffice_available(), reason="LibreOffice not installed")
def test_pdf_to_word_job_api():
    client = Client()
    reg = client.post(
        "/api/v1/auth/register/",
        data={"email": "pdf2word@example.com", "username": "pdf2word", "password": "Str0ng-Passw0rd!"},
        content_type="application/json",
    )
    assert reg.status_code == 201, reg.content

    buf = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.write(buf)
    uploaded = SimpleUploadedFile("note.pdf", buf.getvalue(), content_type="application/pdf")
    up = client.post("/api/v1/files/upload/", data={"file": uploaded})
    assert up.status_code == 201, up.content

    job = client.post(
        "/api/v1/organize/pdf_to_word/process/",
        data={"file_ids": [up.json()["id"]], "options": {}},
        content_type="application/json",
    )
    assert job.status_code == 202, job.content
    body = job.json()
    assert body["status"] == "succeeded", body

    dl = client.get(f"/api/v1/jobs/{body['id']}/download/")
    assert dl.status_code == 200
    data = b"".join(dl.streaming_content)
    assert len(data) > 64
