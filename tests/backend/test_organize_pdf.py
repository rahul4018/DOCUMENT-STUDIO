import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from pypdf import PdfReader, PdfWriter


def _pdf_bytes(pages: int = 1) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _auth_client(email: str = "pdf@example.com", username: str = "pdfuser") -> Client:
    client = Client()
    res = client.post(
        "/api/v1/auth/register/",
        data={
            "email": email,
            "username": username,
            "password": "Str0ng-Passw0rd!",
        },
        content_type="application/json",
    )
    assert res.status_code == 201, res.content
    return client


def _upload(client: Client, name: str, data: bytes):
    uploaded = SimpleUploadedFile(name, data, content_type="application/pdf")
    res = client.post("/api/v1/files/upload/", data={"file": uploaded})
    assert res.status_code == 201, res.content
    return res.json()["id"]


@pytest.mark.django_db
def test_merge_pdf_job():
    client = _auth_client()
    a = _upload(client, "a.pdf", _pdf_bytes(2))
    b = _upload(client, "b.pdf", _pdf_bytes(3))
    res = client.post(
        "/api/v1/organize/merge_pdf/process/",
        data={"file_ids": [a, b], "options": {}},
        content_type="application/json",
    )
    assert res.status_code == 202, res.content
    job = res.json()
    assert job["status"] == "succeeded"
    assert job["output_file"] is not None
    download = client.get(f"/api/v1/jobs/{job['id']}/download/")
    assert download.status_code == 200
    reader = PdfReader(io.BytesIO(b"".join(download.streaming_content)))
    assert len(reader.pages) == 5


@pytest.mark.django_db
def test_split_rotate_compress():
    client = _auth_client()
    fid = _upload(client, "doc.pdf", _pdf_bytes(4))

    split = client.post(
        "/api/v1/organize/split_pdf/process/",
        data={"file_ids": [fid], "options": {"ranges": "2-3"}},
        content_type="application/json",
    )
    assert split.status_code == 202, split.content
    assert split.json()["status"] == "succeeded"

    rotate = client.post(
        "/api/v1/organize/rotate_pdf/process/",
        data={"file_ids": [fid], "options": {"angle": 90}},
        content_type="application/json",
    )
    assert rotate.status_code == 202, rotate.content
    assert rotate.json()["status"] == "succeeded"

    compress = client.post(
        "/api/v1/organize/compress_pdf/process/",
        data={"file_ids": [fid], "options": {}},
        content_type="application/json",
    )
    assert compress.status_code == 202, compress.content
    assert compress.json()["status"] == "succeeded"


@pytest.mark.django_db
def test_tenant_isolation_download():
    c1 = _auth_client("owner1@example.com", "owner1")
    fid = _upload(c1, "secret.pdf", _pdf_bytes(1))
    job_res = c1.post(
        "/api/v1/organize/rotate_pdf/process/",
        data={"file_ids": [fid], "options": {"angle": 180}},
        content_type="application/json",
    )
    assert job_res.status_code == 202, job_res.content
    job = job_res.json()
    assert job["status"] == "succeeded"

    c2 = _auth_client("other@example.com", "other")
    denied = c2.get(f"/api/v1/jobs/{job['id']}/download/")
    assert denied.status_code == 404

