import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from PIL import Image
from pypdf import PdfReader, PdfWriter


def _pdf_bytes(pages: int = 1) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _png_bytes() -> bytes:
    img = Image.new("RGB", (48, 32), (12, 90, 160))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _auth_client(email: str = "more@example.com", username: str = "moreuser") -> Client:
    client = Client()
    res = client.post(
        "/api/v1/auth/register/",
        data={"email": email, "username": username, "password": "Str0ng-Passw0rd!"},
        content_type="application/json",
    )
    assert res.status_code == 201, res.content
    return client


def _upload_pdf(client: Client, pages: int = 3, name: str = "doc.pdf") -> str:
    uploaded = SimpleUploadedFile(name, _pdf_bytes(pages), content_type="application/pdf")
    res = client.post("/api/v1/files/upload/", data={"file": uploaded})
    assert res.status_code == 201, res.content
    return res.json()["id"]


@pytest.mark.django_db
def test_remove_extract_organize_reverse():
    client = _auth_client()
    fid = _upload_pdf(client, pages=4)

    remove = client.post(
        "/api/v1/organize/remove_pages/process/",
        data={"file_ids": [fid], "options": {"ranges": "2"}},
        content_type="application/json",
    )
    assert remove.status_code == 202, remove.content
    assert remove.json()["status"] == "succeeded"
    dl = client.get(f"/api/v1/jobs/{remove.json()['id']}/download/")
    assert len(PdfReader(io.BytesIO(b"".join(dl.streaming_content))).pages) == 3

    extract = client.post(
        "/api/v1/organize/extract_pages/process/",
        data={"file_ids": [fid], "options": {"ranges": "1,4"}},
        content_type="application/json",
    )
    assert extract.status_code == 202
    assert extract.json()["status"] == "succeeded"

    organize = client.post(
        "/api/v1/organize/organize_pdf/process/",
        data={"file_ids": [fid], "options": {"order": "4,3,2,1"}},
        content_type="application/json",
    )
    assert organize.status_code == 202
    assert organize.json()["status"] == "succeeded"

    reverse = client.post(
        "/api/v1/organize/reverse_pdf/process/",
        data={"file_ids": [fid], "options": {}},
        content_type="application/json",
    )
    assert reverse.status_code == 202
    assert reverse.json()["status"] == "succeeded"


@pytest.mark.django_db
def test_images_to_pdf_and_pdf_to_images():
    client = _auth_client("img@example.com", "imguser")
    img = SimpleUploadedFile("a.png", _png_bytes(), content_type="image/png")
    up = client.post("/api/v1/files/upload/", data={"file": img})
    assert up.status_code == 201, up.content

    to_pdf = client.post(
        "/api/v1/organize/images_to_pdf/process/",
        data={"file_ids": [up.json()["id"]], "options": {}},
        content_type="application/json",
    )
    assert to_pdf.status_code == 202, to_pdf.content
    assert to_pdf.json()["status"] == "succeeded"

    pdf_id = _upload_pdf(client, pages=2, name="raster.pdf")
    to_img = client.post(
        "/api/v1/organize/pdf_to_images/process/",
        data={"file_ids": [pdf_id], "options": {"format": "png", "dpi": 72}},
        content_type="application/json",
    )
    assert to_img.status_code == 202, to_img.content
    body = to_img.json()
    assert body["status"] == "succeeded"
    assert body["output_file"]["original_name"].endswith(".zip")


@pytest.mark.django_db
def test_protect_and_authorized_unlock():
    client = _auth_client("sec@example.com", "secuser")
    fid = _upload_pdf(client, pages=1, name="plain.pdf")

    protect = client.post(
        "/api/v1/organize/protect_pdf/process/",
        data={"file_ids": [fid], "options": {"password": "secret1"}},
        content_type="application/json",
    )
    assert protect.status_code == 202, protect.content
    assert protect.json()["status"] == "succeeded"

    # Re-upload protected bytes as a new file for unlock
    dl = client.get(f"/api/v1/jobs/{protect.json()['id']}/download/")
    protected_bytes = b"".join(dl.streaming_content)
    uploaded = SimpleUploadedFile("protected.pdf", protected_bytes, content_type="application/pdf")
    up = client.post("/api/v1/files/upload/", data={"file": uploaded})
    assert up.status_code == 201, up.content

    unlock = client.post(
        "/api/v1/organize/unlock_pdf/process/",
        data={"file_ids": [up.json()["id"]], "options": {"password": "secret1"}},
        content_type="application/json",
    )
    assert unlock.status_code == 202, unlock.content
    assert unlock.json()["status"] == "succeeded"

    bad = client.post(
        "/api/v1/organize/unlock_pdf/process/",
        data={"file_ids": [up.json()["id"]], "options": {"password": "wrong"}},
        content_type="application/json",
    )
    assert bad.status_code == 202
    assert bad.json()["status"] == "failed"
    assert bad.json()["error_code"] == "BAD_PASSWORD"
