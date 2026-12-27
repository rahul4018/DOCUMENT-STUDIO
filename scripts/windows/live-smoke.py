"""Live API smoke against a running DOCUMENT STUDIO stack."""
from __future__ import annotations

import io
import sys
import time
import uuid
from pathlib import Path

import requests
from pypdf import PdfWriter

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"


def pdf_bytes() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def wait_job(session: requests.Session, job_id: str, timeout: float = 120.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        res = session.get(f"{BASE}/api/v1/jobs/{job_id}/", timeout=20)
        res.raise_for_status()
        body = res.json()
        if body["status"] not in {"queued", "running"}:
            return body
        time.sleep(0.5)
    raise TimeoutError(f"Job {job_id} did not finish")


def main() -> int:
    session = requests.Session()
    health = session.get(f"{BASE}/api/v1/health/", timeout=10).json()
    assert health.get("status") == "ok", health
    print("HEALTH ok")

    csrf = session.get(f"{BASE}/api/v1/auth/csrf/", timeout=10).json()["csrfToken"]
    email = f"live_{uuid.uuid4().hex[:10]}@example.com"
    username = f"u{uuid.uuid4().hex[:8]}"
    reg = session.post(
        f"{BASE}/api/v1/auth/register/",
        json={"email": email, "username": username, "password": "Str0ng-Passw0rd!"},
        headers={"X-CSRFToken": csrf},
        timeout=20,
    )
    assert reg.status_code == 201, reg.text
    print("REGISTER 201")

    tools = session.get(f"{BASE}/api/v1/tools/", timeout=10).json()["tools"]
    ids = {t["id"] for t in tools}
    for required in (
        "merge_pdf",
        "protect_pdf",
        "unlock_pdf",
        "pdf_to_word",
        "pdf_to_powerpoint",
        "pdf_to_spreadsheet",
        "word_to_pdf",
    ):
        assert required in ids, f"missing tool {required}"
    print(f"TOOLS_OK count={len(ids)}")

    csrf = session.get(f"{BASE}/api/v1/auth/csrf/", timeout=10).json()["csrfToken"]
    uploads = []
    for name in ("a.pdf", "b.pdf"):
        res = session.post(
            f"{BASE}/api/v1/files/upload/",
            files={"file": (name, pdf_bytes(), "application/pdf")},
            headers={"X-CSRFToken": csrf},
            timeout=30,
        )
        assert res.status_code == 201, res.text
        uploads.append(res.json()["id"])
        csrf = session.get(f"{BASE}/api/v1/auth/csrf/", timeout=10).json()["csrfToken"]

    merge = session.post(
        f"{BASE}/api/v1/organize/merge_pdf/process/",
        json={"file_ids": uploads, "options": {}},
        headers={"X-CSRFToken": csrf},
        timeout=30,
    )
    assert merge.status_code == 202, merge.text
    merge_job = wait_job(session, merge.json()["id"])
    assert merge_job["status"] == "succeeded", merge_job
    print("MERGE succeeded")

    csrf = session.get(f"{BASE}/api/v1/auth/csrf/", timeout=10).json()["csrfToken"]
    protect = session.post(
        f"{BASE}/api/v1/organize/protect_pdf/process/",
        json={"file_ids": [uploads[0]], "options": {"password": "Lock1!"}},
        headers={"X-CSRFToken": csrf},
        timeout=30,
    )
    assert protect.status_code == 202, protect.text
    protect_job = wait_job(session, protect.json()["id"])
    assert protect_job["status"] == "succeeded", protect_job
    print("PROTECT succeeded")

    dl = session.get(f"{BASE}/api/v1/jobs/{protect_job['id']}/download/", timeout=30)
    assert dl.status_code == 200 and len(dl.content) > 64, dl.status_code
    locked = Path("locked_live.pdf")
    locked.write_bytes(dl.content)

    csrf = session.get(f"{BASE}/api/v1/auth/csrf/", timeout=10).json()["csrfToken"]
    up_locked = session.post(
        f"{BASE}/api/v1/files/upload/",
        files={"file": ("locked.pdf", locked.read_bytes(), "application/pdf")},
        headers={"X-CSRFToken": csrf},
        timeout=30,
    )
    assert up_locked.status_code == 201, up_locked.text
    csrf = session.get(f"{BASE}/api/v1/auth/csrf/", timeout=10).json()["csrfToken"]
    unlock = session.post(
        f"{BASE}/api/v1/organize/unlock_pdf/process/",
        json={"file_ids": [up_locked.json()["id"]], "options": {"password": "Lock1!"}},
        headers={"X-CSRFToken": csrf},
        timeout=30,
    )
    assert unlock.status_code == 202, unlock.text
    unlock_job = wait_job(session, unlock.json()["id"])
    assert unlock_job["status"] == "succeeded", unlock_job
    print("UNLOCK succeeded")

    csrf = session.get(f"{BASE}/api/v1/auth/csrf/", timeout=10).json()["csrfToken"]
    word = session.post(
        f"{BASE}/api/v1/organize/pdf_to_word/process/",
        json={"file_ids": [uploads[0]], "options": {}},
        headers={"X-CSRFToken": csrf},
        timeout=30,
    )
    assert word.status_code == 202, word.text
    word_job = wait_job(session, word.json()["id"], timeout=180)
    assert word_job["status"] == "succeeded", word_job
    print("PDF_TO_WORD succeeded")

    csrf = session.get(f"{BASE}/api/v1/auth/csrf/", timeout=10).json()["csrfToken"]
    sheet = session.post(
        f"{BASE}/api/v1/organize/pdf_to_spreadsheet/process/",
        json={"file_ids": [uploads[0]], "options": {}},
        headers={"X-CSRFToken": csrf},
        timeout=30,
    )
    assert sheet.status_code == 202, sheet.text
    sheet_job = wait_job(session, sheet.json()["id"])
    assert sheet_job["status"] == "succeeded", sheet_job
    print("PDF_TO_SPREADSHEET succeeded")

    print("API_LIVE_SMOKE_OK")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"API_LIVE_SMOKE_FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
