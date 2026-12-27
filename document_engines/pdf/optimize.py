from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader, PdfWriter

from document_engines.pdf.organize import EngineError, _open_reader


def sanitize_metadata(src: Path, output: Path) -> Path:
    reader = _open_reader(src)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    # Clear document info / metadata
    writer.add_metadata({})
    if hasattr(writer, "metadata"):
        try:
            writer.metadata.clear()  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001
            pass
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def validate_pdf(src: Path) -> dict:
    try:
        reader = PdfReader(str(src))
    except Exception as exc:  # noqa: BLE001
        return {"valid": False, "error": str(exc), "pages": 0, "encrypted": False}
    encrypted = bool(getattr(reader, "is_encrypted", False))
    pages = 0 if encrypted else len(reader.pages)
    return {
        "valid": True,
        "pages": pages,
        "encrypted": encrypted,
        "metadata": {k: str(v) for k, v in (reader.metadata or {}).items()} if reader.metadata else {},
    }


def inspect_encryption(src: Path) -> dict:
    try:
        reader = PdfReader(str(src))
    except Exception as exc:  # noqa: BLE001
        raise EngineError("INVALID_PDF", f"Could not read PDF: {exc}") from exc
    return {
        "encrypted": bool(getattr(reader, "is_encrypted", False)),
        "pages": 0 if getattr(reader, "is_encrypted", False) else len(reader.pages),
    }
