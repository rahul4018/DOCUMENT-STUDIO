import io
import json

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from pypdf import PdfReader, PdfWriter


def _pdf_bytes(pages: int = 2) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _client() -> Client:
    c = Client()
    assert (
        c.post(
            "/api/v1/auth/register/",
            data={"email": "ext@example.com", "username": "ext", "password": "Str0ng-Passw0rd!"},
            content_type="application/json",
        ).status_code
        == 201
    )
    return c


def _upload(client: Client, pages: int = 2, name: str = "a.pdf") -> str:
    up = client.post(
        "/api/v1/files/upload/",
        data={"file": SimpleUploadedFile(name, _pdf_bytes(pages), content_type="application/pdf")},
    )
    assert up.status_code == 201, up.content
    return up.json()["id"]


@pytest.mark.django_db
def test_insert_blank_and_duplicate():
    client = _client()
    fid = _upload(client, pages=2)
    blank = client.post(
        "/api/v1/organize/insert_blank_pages/process/",
        data={"file_ids": [fid], "options": {"after_page": 1, "count": 2}},
        content_type="application/json",
    )
    assert blank.status_code == 202, blank.content
    assert blank.json()["status"] == "succeeded"
    dl = client.get(f"/api/v1/jobs/{blank.json()['id']}/download/")
    assert len(PdfReader(io.BytesIO(b"".join(dl.streaming_content))).pages) == 4

    dup = client.post(
        "/api/v1/organize/duplicate_pages/process/",
        data={"file_ids": [fid], "options": {"ranges": "1"}},
        content_type="application/json",
    )
    assert dup.status_code == 202
    assert dup.json()["status"] == "succeeded"


@pytest.mark.django_db
def test_insert_from_pdf_and_validate_and_txt():
    client = Client()
    client.post(
        "/api/v1/auth/register/",
        data={"email": "ext2@example.com", "username": "ext2", "password": "Str0ng-Passw0rd!"},
        content_type="application/json",
    )
    base = _upload(client, 2, "base.pdf")
    donor = _upload(client, 1, "donor.pdf")
    inserted = client.post(
        "/api/v1/organize/insert_pages_from_pdf/process/",
        data={"file_ids": [base, donor], "options": {"after_page": 1}},
        content_type="application/json",
    )
    assert inserted.status_code == 202, inserted.content
    assert inserted.json()["status"] == "succeeded"

    validate = client.post(
        "/api/v1/organize/validate_pdf/process/",
        data={"file_ids": [base], "options": {}},
        content_type="application/json",
    )
    assert validate.status_code == 202
    assert validate.json()["status"] == "succeeded"
    dl = client.get(f"/api/v1/jobs/{validate.json()['id']}/download/")
    report = json.loads(b"".join(dl.streaming_content).decode("utf-8"))
    assert report["valid"] is True

    txt = client.post(
        "/api/v1/organize/pdf_to_txt/process/",
        data={"file_ids": [base], "options": {}},
        content_type="application/json",
    )
    assert txt.status_code == 202
    assert txt.json()["status"] == "succeeded"


@pytest.mark.django_db
def test_ocr_blocked_without_tesseract():
    client = Client()
    client.post(
        "/api/v1/auth/register/",
        data={"email": "ocr@example.com", "username": "ocr", "password": "Str0ng-Passw0rd!"},
        content_type="application/json",
    )
    fid = _upload(client, 1, "ocr.pdf")
    res = client.post(
        "/api/v1/organize/ocr_pdf/process/",
        data={"file_ids": [fid], "options": {"language": "eng"}},
        content_type="application/json",
    )
    assert res.status_code == 202
    body = res.json()
    # Either engine missing (expected on this host) or succeeded if user installed tesseract
    assert body["status"] in {"failed", "succeeded"}
    if body["status"] == "failed":
        assert body["error_code"] in {"ENGINE_MISSING", "OCR_FAILED"}
