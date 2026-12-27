from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from document_engines.pdf.organize import EngineError

_TESSERACT_CANDIDATES = (
    Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
)

_GS_NAMES = ("gswin64c", "gswin32c", "gs")


def resolve_tesseract() -> Path | None:
    which = shutil.which("tesseract")
    if which:
        return Path(which)
    for candidate in _TESSERACT_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


def tesseract_available() -> bool:
    return resolve_tesseract() is not None


def resolve_ghostscript() -> Path | None:
    for name in _GS_NAMES:
        which = shutil.which(name)
        if which:
            return Path(which)
    for root in (Path(r"C:\Program Files\gs"), Path(r"C:\Program Files (x86)\gs")):
        if not root.is_dir():
            continue
        for exe_name in ("gswin64c.exe", "gswin32c.exe"):
            matches = sorted(root.rglob(exe_name))
            if matches:
                return matches[-1]
    return None


def ghostscript_available() -> bool:
    return resolve_ghostscript() is not None


def _env_with_engines(*, tesseract: Path, ghostscript: Path | None = None) -> dict[str, str]:
    env = os.environ.copy()
    prefixes = [str(tesseract.parent)]
    if ghostscript is not None:
        prefixes.append(str(ghostscript.parent))
    env["PATH"] = os.pathsep.join(prefixes + [env.get("PATH", "")])
    # Point at the tessdata directory itself (Windows UB-Mannheim builds).
    tessdata = tesseract.parent / "tessdata"
    if tessdata.is_dir():
        env["TESSDATA_PREFIX"] = str(tessdata)
    return env


def _page_has_text(reader: PdfReader, index: int) -> bool:
    try:
        text = reader.pages[index].extract_text() or ""
    except Exception:  # noqa: BLE001
        return False
    return len(text.strip()) >= 8


def _ocr_via_ocrmypdf(src: Path, output: Path, *, language: str, tesseract: Path) -> Path:
    try:
        import ocrmypdf
    except ImportError as exc:
        raise EngineError(
            "ENGINE_MISSING",
            "ocrmypdf is not available. pip install ocrmypdf and install Tesseract.",
        ) from exc

    gs = resolve_ghostscript()
    env = _env_with_engines(tesseract=tesseract, ghostscript=gs)
    old_path = os.environ.get("PATH")
    old_tess = os.environ.get("TESSDATA_PREFIX")
    try:
        os.environ.update({k: v for k, v in env.items() if k in {"PATH", "TESSDATA_PREFIX"}})
        ocrmypdf.ocr(
            str(src),
            str(output),
            language=language,
            skip_text=True,
            progress_bar=False,
        )
    except Exception as exc:  # noqa: BLE001
        message = str(exc).strip() or "OCR failed"
        if "PriorOcrFoundError" in type(exc).__name__ or "page already has" in message.lower():
            shutil.copyfile(src, output)
            return output
        raise EngineError("OCR_FAILED", message[:500]) from exc
    finally:
        if old_path is None:
            os.environ.pop("PATH", None)
        else:
            os.environ["PATH"] = old_path
        if old_tess is None:
            os.environ.pop("TESSDATA_PREFIX", None)
        else:
            os.environ["TESSDATA_PREFIX"] = old_tess

    if not output.exists() or output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "OCR produced empty output.")
    return output


def _ocr_via_tesseract(
    src: Path,
    output: Path,
    *,
    language: str,
    tesseract: Path,
    dpi: int,
) -> Path:
    try:
        import pypdfium2 as pdfium
    except ImportError as exc:  # pragma: no cover
        raise EngineError("ENGINE_MISSING", "pypdfium2 is required for OCR without Ghostscript.") from exc

    try:
        reader = PdfReader(str(src))
    except Exception as exc:  # noqa: BLE001
        raise EngineError("INVALID_PDF", f"Could not open PDF: {exc}") from exc
    if len(reader.pages) == 0:
        raise EngineError("EMPTY_PDF", "PDF has no pages.")

    scale = max(dpi, 72) / 72.0
    writer = PdfWriter()
    env = _env_with_engines(tesseract=tesseract)

    with tempfile.TemporaryDirectory(prefix="ds-ocr-") as tmp:
        tmp_path = Path(tmp)
        try:
            pdf = pdfium.PdfDocument(str(src))
        except Exception as exc:  # noqa: BLE001
            raise EngineError("INVALID_PDF", f"Could not open PDF: {exc}") from exc

        try:
            page_count = len(pdf)
            for index in range(page_count):
                if _page_has_text(reader, index):
                    writer.add_page(reader.pages[index])
                    continue

                page = pdf[index]
                try:
                    bitmap = page.render(scale=scale)
                    pil_image = bitmap.to_pil()
                    if pil_image.mode not in {"RGB", "L"}:
                        pil_image = pil_image.convert("RGB")
                    img_path = tmp_path / f"page_{index + 1:04d}.png"
                    pil_image.save(img_path, format="PNG")
                finally:
                    page.close()

                out_base = tmp_path / f"ocr_{index + 1:04d}"
                cmd = [
                    str(tesseract),
                    str(img_path),
                    str(out_base),
                    "-l",
                    language,
                    "--psm",
                    "3",
                    "pdf",
                ]
                try:
                    proc = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        timeout=180,
                        check=False,
                        env=env,
                    )
                except subprocess.TimeoutExpired as exc:
                    raise EngineError("OCR_TIMEOUT", f"OCR exceeded time limit on page {index + 1}.") from exc
                if proc.returncode != 0:
                    detail = (proc.stderr or proc.stdout or "OCR failed").strip()[:500]
                    raise EngineError("OCR_FAILED", f"Page {index + 1}: {detail}")

                ocr_page_pdf = Path(str(out_base) + ".pdf")
                if not ocr_page_pdf.exists() or ocr_page_pdf.stat().st_size <= 0:
                    raise EngineError("OUTPUT_INVALID", f"OCR produced empty page {index + 1}.")
                ocr_reader = PdfReader(str(ocr_page_pdf))
                writer.add_page(ocr_reader.pages[0])
        finally:
            pdf.close()

        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("wb") as handle:
            writer.write(handle)

    if not output.exists() or output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "OCR produced empty output.")
    return output


def ocr_pdf(src: Path, output: Path, *, language: str = "eng", dpi: int = 200) -> Path:
    """
    Create a searchable PDF using Tesseract.

    Prefers ocrmypdf when Ghostscript is installed; otherwise rasterizes with
    pypdfium2 and builds a searchable PDF page-by-page via Tesseract.
    Never fakes OCR when Tesseract is missing.
    """
    tesseract = resolve_tesseract()
    if tesseract is None:
        raise EngineError(
            "ENGINE_MISSING",
            "Tesseract is not installed. Run scripts/windows/install-ocr-deps.ps1 then retry.",
        )

    language = (language or "eng").strip() or "eng"
    if not language.replace("+", "").replace("_", "").isalnum():
        raise EngineError("INVALID_LANGUAGE", "Language must be a Tesseract language code (e.g. eng).")

    output.parent.mkdir(parents=True, exist_ok=True)

    if ghostscript_available():
        try:
            return _ocr_via_ocrmypdf(src, output, language=language, tesseract=tesseract)
        except EngineError:
            # Fall through to the Ghostscript-free path when ocrmypdf fails.
            pass

    return _ocr_via_tesseract(
        src,
        output,
        language=language,
        tesseract=tesseract,
        dpi=dpi,
    )
