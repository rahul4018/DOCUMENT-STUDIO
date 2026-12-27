from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from document_engines.pdf.organize import EngineError

_SOFFICE_CANDIDATES = (
    Path(r"C:\Program Files\LibreOffice\program\soffice.exe"),
    Path(r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"),
    Path("/usr/bin/soffice"),
    Path("/usr/lib/libreoffice/program/soffice"),
    Path("/Applications/LibreOffice.app/Contents/MacOS/soffice"),
)

_OFFICE_TO_PDF_EXT = {
    ".doc": "pdf",
    ".docx": "pdf",
    ".odt": "pdf",
    ".rtf": "pdf",
    ".xls": "pdf",
    ".xlsx": "pdf",
    ".ods": "pdf",
    ".ppt": "pdf",
    ".pptx": "pdf",
    ".odp": "pdf",
}


def resolve_soffice() -> Path | None:
    which = shutil.which("soffice") or shutil.which("libreoffice")
    if which:
        return Path(which)
    for candidate in _SOFFICE_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


def libreoffice_available() -> bool:
    return resolve_soffice() is not None


def _run_soffice(args: list[str], *, timeout: int = 180) -> subprocess.CompletedProcess[str]:
    soffice = resolve_soffice()
    if soffice is None:
        raise EngineError(
            "ENGINE_MISSING",
            "LibreOffice is not installed. Install LibreOffice (soffice) then retry.",
        )
    try:
        return subprocess.run(
            [str(soffice), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            env=os.environ.copy(),
        )
    except subprocess.TimeoutExpired as exc:
        raise EngineError("OFFICE_TIMEOUT", "LibreOffice conversion exceeded time limit.") from exc
    except FileNotFoundError as exc:
        raise EngineError(
            "ENGINE_MISSING",
            "LibreOffice is not installed. Install LibreOffice (soffice) then retry.",
        ) from exc


def office_to_pdf(src: Path, output: Path) -> Path:
    """
    Convert Word/Excel/PowerPoint (and ODF) documents to PDF via LibreOffice.
    """
    ext = src.suffix.lower()
    if ext not in _OFFICE_TO_PDF_EXT:
        raise EngineError(
            "UNSUPPORTED_TYPE",
            f"Unsupported Office extension '{ext}'. Use doc/docx/xls/xlsx/ppt/pptx/odt/ods/odp/rtf.",
        )
    if not src.exists() or src.stat().st_size <= 0:
        raise EngineError("INVALID_INPUT", "Input Office file is missing or empty.")

    soffice = resolve_soffice()
    if soffice is None:
        raise EngineError(
            "ENGINE_MISSING",
            "LibreOffice is not installed. Install LibreOffice (soffice) then retry.",
        )

    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ds-office-") as tmp:
        tmp_path = Path(tmp)
        profile = tmp_path / "profile"
        profile.mkdir(parents=True, exist_ok=True)
        work_input = tmp_path / f"input{ext}"
        shutil.copyfile(src, work_input)

        # Unique UserInstallation avoids Windows lock/profile collisions.
        profile_uri = profile.resolve().as_uri()
        out_dir = tmp_path / "out"
        out_dir.mkdir(parents=True, exist_ok=True)

        proc = _run_soffice(
            [
                "--headless",
                "--nologo",
                "--nolockcheck",
                "--nodefault",
                "--norestore",
                f"-env:UserInstallation={profile_uri}",
                "--convert-to",
                "pdf",
                "--outdir",
                str(out_dir),
                str(work_input),
            ],
            timeout=240,
        )
        produced = out_dir / f"{work_input.stem}.pdf"
        if proc.returncode != 0 or not produced.exists() or produced.stat().st_size <= 0:
            detail = (proc.stderr or proc.stdout or "LibreOffice conversion failed").strip()[:500]
            raise EngineError("OFFICE_CONVERT_FAILED", detail or "LibreOffice conversion failed.")

        shutil.copyfile(produced, output)

    if not output.exists() or output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "Office conversion produced empty output.")
    return output


def word_to_pdf(src: Path, output: Path) -> Path:
    if src.suffix.lower() not in {".doc", ".docx", ".odt", ".rtf"}:
        raise EngineError("UNSUPPORTED_TYPE", "word_to_pdf expects .doc/.docx/.odt/.rtf")
    return office_to_pdf(src, output)


def excel_to_pdf(src: Path, output: Path) -> Path:
    if src.suffix.lower() not in {".xls", ".xlsx", ".ods"}:
        raise EngineError("UNSUPPORTED_TYPE", "excel_to_pdf expects .xls/.xlsx/.ods")
    return office_to_pdf(src, output)


def ppt_to_pdf(src: Path, output: Path) -> Path:
    if src.suffix.lower() not in {".ppt", ".pptx", ".odp"}:
        raise EngineError("UNSUPPORTED_TYPE", "ppt_to_pdf expects .ppt/.pptx/.odp")
    return office_to_pdf(src, output)


# PDF must be opened with the matching import filter or LO lacks an export filter.
_PDF_TO_OFFICE = {
    "docx": ("writer_pdf_import", "docx", ".docx"),
    "pptx": ("impress_pdf_import", "pptx", ".pptx"),
}


def pdf_to_office(src: Path, output: Path, *, target: str) -> Path:
    """
    Convert a PDF to Word/PowerPoint via LibreOffice PDF import filters.

    Layout fidelity varies by PDF complexity; this is best-effort export, not OCR.
    """
    key = (target or "").lower().strip()
    if key not in _PDF_TO_OFFICE:
        raise EngineError("UNSUPPORTED_TYPE", "target must be one of: docx, pptx")
    infilter, convert_to, expected_ext = _PDF_TO_OFFICE[key]

    if src.suffix.lower() != ".pdf":
        raise EngineError("UNSUPPORTED_TYPE", "pdf_to_office expects a .pdf input")
    if not src.exists() or src.stat().st_size <= 0:
        raise EngineError("INVALID_INPUT", "Input PDF is missing or empty.")
    if resolve_soffice() is None:
        raise EngineError(
            "ENGINE_MISSING",
            "LibreOffice is not installed. Install LibreOffice (soffice) then retry.",
        )

    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ds-pdf2office-") as tmp:
        tmp_path = Path(tmp)
        profile = tmp_path / "profile"
        profile.mkdir(parents=True, exist_ok=True)
        work_input = tmp_path / "input.pdf"
        shutil.copyfile(src, work_input)
        profile_uri = profile.resolve().as_uri()
        out_dir = tmp_path / "out"
        out_dir.mkdir(parents=True, exist_ok=True)

        proc = _run_soffice(
            [
                "--headless",
                "--nologo",
                "--nolockcheck",
                "--nodefault",
                "--norestore",
                f"-env:UserInstallation={profile_uri}",
                f"--infilter={infilter}",
                "--convert-to",
                convert_to,
                "--outdir",
                str(out_dir),
                str(work_input),
            ],
            timeout=300,
        )
        produced = out_dir / f"{work_input.stem}{expected_ext}"
        if not produced.exists():
            candidates = sorted(out_dir.glob("input.*"))
            produced = next(
                (c for c in candidates if c.suffix.lower() != ".pdf" and c.stat().st_size > 0),
                produced,
            )

        if proc.returncode != 0 or not produced.exists() or produced.stat().st_size <= 0:
            detail = (proc.stderr or proc.stdout or "LibreOffice conversion failed").strip()[:500]
            raise EngineError("OFFICE_CONVERT_FAILED", detail or "LibreOffice PDF→Office conversion failed.")

        if output.suffix.lower() != produced.suffix.lower():
            output = output.with_suffix(produced.suffix.lower())
        shutil.copyfile(produced, output)

    if not output.exists() or output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "PDF→Office conversion produced empty output.")
    return output


def pdf_to_word(src: Path, output: Path) -> Path:
    return pdf_to_office(src, output, target="docx")


def pdf_to_spreadsheet(src: Path, output: Path) -> Path:
    """
    Export PDF content into an XLSX workbook.

    LibreOffice has no reliable Calc PDF→XLSX filter on Windows, so we:
    1) Prefer detected tables (pdfplumber) when present.
    2) Otherwise place page text lines into a Text sheet.
    """
    if src.suffix.lower() != ".pdf":
        raise EngineError("UNSUPPORTED_TYPE", "pdf_to_spreadsheet expects a .pdf input")
    if not src.exists() or src.stat().st_size <= 0:
        raise EngineError("INVALID_INPUT", "Input PDF is missing or empty.")

    output = output.with_suffix(".xlsx")
    output.parent.mkdir(parents=True, exist_ok=True)

    try:
        from openpyxl import Workbook
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover
        raise EngineError("ENGINE_MISSING", "openpyxl and pypdf are required.") from exc

    wb = Workbook()
    default = wb.active
    wb.remove(default)
    wrote_tables = False

    try:
        import pdfplumber
    except ImportError:
        pdfplumber = None  # type: ignore[assignment]

    if pdfplumber is not None:
        try:
            with pdfplumber.open(str(src)) as pdf:
                table_idx = 0
                for page_no, page in enumerate(pdf.pages, start=1):
                    tables = page.extract_tables() or []
                    for table in tables:
                        table_idx += 1
                        ws = wb.create_sheet(title=f"Table{table_idx}"[:31])
                        for row in table:
                            ws.append([(cell if cell is not None else "") for cell in row])
                        wrote_tables = True
                        ws.append([])
                        ws.append([f"(from page {page_no})"])
        except Exception:  # noqa: BLE001
            wrote_tables = False

    if not wrote_tables:
        ws = wb.create_sheet(title="Text")
        try:
            reader = PdfReader(str(src))
            for page_no, page in enumerate(reader.pages, start=1):
                text = (page.extract_text() or "").strip()
                ws.append([f"--- Page {page_no} ---"])
                if text:
                    for line in text.splitlines():
                        ws.append([line])
                else:
                    ws.append([""])
                ws.append([])
        except Exception as exc:  # noqa: BLE001
            raise EngineError("EXTRACT_FAILED", f"Could not read PDF text: {exc}") from exc

    if not wb.sheetnames:
        raise EngineError("OUTPUT_INVALID", "PDF→spreadsheet produced no sheets.")

    wb.save(output)
    if not output.exists() or output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "PDF→spreadsheet produced empty output.")
    return output


def pdf_to_powerpoint(src: Path, output: Path) -> Path:
    return pdf_to_office(src, output, target="pptx")
