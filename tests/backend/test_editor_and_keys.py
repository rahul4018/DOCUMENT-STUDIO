import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from PIL import Image
from pypdf import PdfReader, PdfWriter


def _pdf(pages=1):
    w = PdfWriter()
    for _ in range(pages):
        w.add_blank_page(200, 200)
    b = io.BytesIO()
    w.write(b)
    return b.getvalue()


def _png():
    img = Image.new("RGB", (80, 40), (10, 10, 10))
    b = io.BytesIO()
    img.save(b, format="PNG")
    return b.getvalue()


@pytest.mark.django_db
def test_watermark_and_api_key():
    c = Client()
    assert (
        c.post(
            "/api/v1/auth/register/",
            data={"email": "ed@example.com", "username": "ed", "password": "Str0ng-Passw0rd!"},
            content_type="application/json",
        ).status_code
        == 201
    )
    up = c.post(
        "/api/v1/files/upload/",
        data={"file": SimpleUploadedFile("a.pdf", _pdf(2), content_type="application/pdf")},
    )
    assert up.status_code == 201
    job = c.post(
        "/api/v1/organize/watermark_pdf/process/",
        data={"file_ids": [up.json()["id"]], "options": {"text": "DRAFT"}},
        content_type="application/json",
    )
    assert job.status_code == 202, job.content
    assert job.json()["status"] == "succeeded"

    key = c.post(
        "/api/v1/developer/api-keys/",
        data={"name": "ci"},
        content_type="application/json",
    )
    assert key.status_code == 201
    raw = key.json()["api_key"]
    assert raw.startswith("ds_")

    # API key can hit health? health is AllowAny. Hit tools with Api-Key via me requires session.
    # Hit files list with API key header:
    c2 = Client()
    listed = c2.get("/api/v1/files/", HTTP_AUTHORIZATION=f"Api-Key {raw}")
    assert listed.status_code == 200


@pytest.mark.django_db
def test_page_numbers_and_delete_file():
    c = Client()
    c.post(
        "/api/v1/auth/register/",
        data={"email": "del@example.com", "username": "del", "password": "Str0ng-Passw0rd!"},
        content_type="application/json",
    )
    up = c.post(
        "/api/v1/files/upload/",
        data={"file": SimpleUploadedFile("b.pdf", _pdf(2), content_type="application/pdf")},
    )
    fid = up.json()["id"]
    numbered = c.post(
        "/api/v1/organize/page_numbers/process/",
        data={"file_ids": [fid], "options": {"start": 1}},
        content_type="application/json",
    )
    assert numbered.status_code == 202
    assert numbered.json()["status"] == "succeeded"
    dl = c.get(f"/api/v1/jobs/{numbered.json()['id']}/download/")
    assert len(PdfReader(io.BytesIO(b"".join(dl.streaming_content))).pages) == 2

    deleted = c.delete(f"/api/v1/files/{fid}/")
    assert deleted.status_code == 204
