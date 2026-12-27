from __future__ import annotations

import re
import zipfile
from pathlib import Path

from pypdf import PdfReader, PdfWriter

try:
    import pikepdf
    from pikepdf import Pdf
except ImportError:  # pragma: no cover
    pikepdf = None
    Pdf = None


class EngineError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


_RANGE_RE = re.compile(r"^(\d+)(?:-(\d+))?$")


def _open_reader(path: Path) -> PdfReader:
    try:
        reader = PdfReader(str(path))
    except Exception as exc:  # noqa: BLE001
        raise EngineError("INVALID_PDF", f"Could not read PDF: {exc}") from exc
    if getattr(reader, "is_encrypted", False):
        raise EngineError("ENCRYPTED_PDF", "Encrypted PDF not supported for this operation.")
    if len(reader.pages) == 0:
        raise EngineError("EMPTY_PDF", "PDF has no pages.")
    return reader


def merge_pdfs(inputs: list[Path], output: Path) -> Path:
    if len(inputs) < 2:
        raise EngineError("TOO_FEW_FILES", "Merge requires at least two PDF files.")
    writer = PdfWriter()
    for path in inputs:
        reader = _open_reader(path)
        for page in reader.pages:
            writer.add_page(page)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    if output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "Merge produced empty output.")
    return output


def _parse_ranges(raw: str, page_count: int) -> list[list[int]]:
    text = (raw or "").strip()
    if not text:
        raise EngineError("MISSING_RANGES", "Option 'ranges' is required.")
    groups: list[list[int]] = []
    for part in text.split(","):
        token = part.strip()
        if not token:
            continue
        match = _RANGE_RE.match(token)
        if not match:
            raise EngineError("INVALID_RANGES", f"Invalid range token: '{token}'")
        start = int(match.group(1))
        end = int(match.group(2) or match.group(1))
        if start < 1 or end < start or end > page_count:
            raise EngineError("INVALID_RANGES", f"Range '{token}' is out of bounds.")
        groups.append(list(range(start - 1, end)))
    if not groups:
        raise EngineError("MISSING_RANGES", "No valid page ranges provided.")
    return groups


def split_pdf(src: Path, output_dir: Path, ranges: str) -> Path:
    reader = _open_reader(src)
    groups = _parse_ranges(ranges, len(reader.pages))
    output_dir.mkdir(parents=True, exist_ok=True)
    if len(groups) == 1:
        writer = PdfWriter()
        for idx in groups[0]:
            writer.add_page(reader.pages[idx])
        out = output_dir / "split.pdf"
        with out.open("wb") as fh:
            writer.write(fh)
        return out
    parts: list[Path] = []
    for i, group in enumerate(groups, start=1):
        writer = PdfWriter()
        for idx in group:
            writer.add_page(reader.pages[idx])
        part = output_dir / f"part_{i}.pdf"
        with part.open("wb") as fh:
            writer.write(fh)
        parts.append(part)
    zip_path = output_dir / "split_parts.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for part in parts:
            zf.write(part, arcname=part.name)
    return zip_path


def rotate_pdf(src: Path, output: Path, angle: int) -> Path:
    if angle not in {90, 180, 270}:
        raise EngineError("INVALID_ANGLE", "Angle must be 90, 180, or 270.")
    reader = _open_reader(src)
    writer = PdfWriter()
    for page in reader.pages:
        page.rotate(angle)
        writer.add_page(page)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def compress_pdf(src: Path, output: Path) -> Path:
    if Pdf is None:
        raise EngineError("ENGINE_MISSING", "pikepdf is not installed.")
    try:
        with Pdf.open(src) as pdf:
            pdf.remove_unreferenced_resources()
            pdf.save(
                output,
                compress_streams=True,
                object_stream_mode=pikepdf.ObjectStreamMode.generate,
                recompress_flate=True,
            )
    except Exception as exc:  # noqa: BLE001
        if "password" in str(exc).lower():
            raise EngineError("ENCRYPTED_PDF", "Encrypted PDF not supported.") from exc
        raise EngineError("INVALID_PDF", f"Could not compress PDF: {exc}") from exc
    if not output.exists() or output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "Compression produced empty output.")
    return output


def _flat_pages(ranges: str, page_count: int) -> list[int]:
    pages: list[int] = []
    for group in _parse_ranges(ranges, page_count):
        pages.extend(group)
    # preserve order, drop duplicates
    seen: set[int] = set()
    ordered: list[int] = []
    for idx in pages:
        if idx not in seen:
            seen.add(idx)
            ordered.append(idx)
    return ordered


def remove_pages(src: Path, output: Path, ranges: str) -> Path:
    reader = _open_reader(src)
    remove = set(_flat_pages(ranges, len(reader.pages)))
    keep = [i for i in range(len(reader.pages)) if i not in remove]
    if not keep:
        raise EngineError("NO_PAGES_LEFT", "Removing these pages would leave an empty PDF.")
    writer = PdfWriter()
    for idx in keep:
        writer.add_page(reader.pages[idx])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def extract_pages(src: Path, output: Path, ranges: str) -> Path:
    reader = _open_reader(src)
    pages = _flat_pages(ranges, len(reader.pages))
    writer = PdfWriter()
    for idx in pages:
        writer.add_page(reader.pages[idx])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def organize_pdf(src: Path, output: Path, order: str) -> Path:
    """Reorder pages. `order` is comma-separated 1-based page numbers, e.g. 3,1,2."""
    reader = _open_reader(src)
    page_count = len(reader.pages)
    text = (order or "").strip()
    if not text:
        raise EngineError("MISSING_ORDER", "Option 'order' is required (e.g. 3,1,2).")
    indices: list[int] = []
    for part in text.split(","):
        token = part.strip()
        if not token.isdigit():
            raise EngineError("INVALID_ORDER", f"Invalid page number: '{token}'")
        n = int(token)
        if n < 1 or n > page_count:
            raise EngineError("INVALID_ORDER", f"Page {n} is out of bounds ({page_count}).")
        indices.append(n - 1)
    if len(indices) != page_count or len(set(indices)) != page_count:
        raise EngineError(
            "INVALID_ORDER",
            "Order must list each page exactly once (full reorganization).",
        )
    writer = PdfWriter()
    for idx in indices:
        writer.add_page(reader.pages[idx])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def reverse_pdf(src: Path, output: Path) -> Path:
    reader = _open_reader(src)
    writer = PdfWriter()
    for page in reversed(list(reader.pages)):
        writer.add_page(page)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def insert_blank_pages(src: Path, output: Path, *, after_page: int, count: int = 1) -> Path:
    reader = _open_reader(src)
    page_count = len(reader.pages)
    if after_page < 0 or after_page > page_count:
        raise EngineError("INVALID_PAGE", f"after_page must be 0..{page_count} (0 = before first).")
    if count < 1 or count > 50:
        raise EngineError("INVALID_COUNT", "Blank page count must be 1–50.")
    # Use first page size when available, else letter-ish
    if page_count:
        box = reader.pages[0].mediabox
        width, height = float(box.width), float(box.height)
    else:
        width, height = 612.0, 792.0
    writer = PdfWriter()
    for i in range(after_page):
        writer.add_page(reader.pages[i])
    for _ in range(count):
        writer.add_blank_page(width=width, height=height)
    for i in range(after_page, page_count):
        writer.add_page(reader.pages[i])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def duplicate_pages(src: Path, output: Path, ranges: str) -> Path:
    reader = _open_reader(src)
    pages = _flat_pages(ranges, len(reader.pages))
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    for idx in pages:
        writer.add_page(reader.pages[idx])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def insert_pages_from_pdf(base: Path, other: Path, output: Path, *, after_page: int, ranges: str = "") -> Path:
    base_reader = _open_reader(base)
    other_reader = _open_reader(other)
    page_count = len(base_reader.pages)
    if after_page < 0 or after_page > page_count:
        raise EngineError("INVALID_PAGE", f"after_page must be 0..{page_count}.")
    if ranges.strip():
        insert_idxs = _flat_pages(ranges, len(other_reader.pages))
    else:
        insert_idxs = list(range(len(other_reader.pages)))
    writer = PdfWriter()
    for i in range(after_page):
        writer.add_page(base_reader.pages[i])
    for idx in insert_idxs:
        writer.add_page(other_reader.pages[idx])
    for i in range(after_page, page_count):
        writer.add_page(base_reader.pages[i])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def detect_blank_pages(src: Path, *, min_chars: int = 1) -> list[int]:
    """Return 1-based page numbers that appear blank (no extractable text)."""
    reader = _open_reader(src)
    blanks: list[int] = []
    for i, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
        except Exception:  # noqa: BLE001
            text = ""
        if len(text.strip()) < min_chars:
            blanks.append(i + 1)
    return blanks


def remove_blank_pages(src: Path, output: Path) -> Path:
    reader = _open_reader(src)
    blanks = set(p - 1 for p in detect_blank_pages(src))
    keep = [i for i in range(len(reader.pages)) if i not in blanks]
    if not keep:
        raise EngineError("NO_PAGES_LEFT", "All pages were detected as blank.")
    if len(keep) == len(reader.pages):
        # Still write a copy so output validates
        pass
    writer = PdfWriter()
    for idx in keep:
        writer.add_page(reader.pages[idx])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


