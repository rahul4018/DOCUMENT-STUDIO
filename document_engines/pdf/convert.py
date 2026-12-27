from __future__ import annotations

import zipfile
from pathlib import Path

from PIL import Image

from document_engines.imaging import open_image_safe
from document_engines.pdf.organize import EngineError


def images_to_pdf(inputs: list[Path], output: Path) -> Path:
    if not inputs:
        raise EngineError("NO_FILES", "At least one image is required.")
    rgb_images: list[Image.Image] = []
    try:
        for path in inputs:
            img = open_image_safe(path)
            if img.mode != "RGB":
                converted = img.convert("RGB")
                img.close()
            else:
                converted = img.copy()
                img.close()
            rgb_images.append(converted)
        output.parent.mkdir(parents=True, exist_ok=True)
        first, rest = rgb_images[0], rgb_images[1:]
        first.save(output, "PDF", save_all=True, append_images=rest)
        if not output.exists() or output.stat().st_size <= 0:
            raise EngineError("OUTPUT_INVALID", "Image conversion produced empty output.")
        return output
    finally:
        for im in rgb_images:
            try:
                im.close()
            except Exception:  # noqa: BLE001
                pass


def pdf_to_images(src: Path, output_dir: Path, *, fmt: str = "png", dpi: int = 150) -> Path:
    fmt = fmt.lower().strip()
    if fmt in {"jpg", "jpeg"}:
        fmt = "jpeg"
    if fmt not in {"png", "jpeg"}:
        raise EngineError("INVALID_FORMAT", "Format must be png or jpeg.")
    if dpi < 72 or dpi > 300:
        raise EngineError("INVALID_DPI", "DPI must be between 72 and 300.")

    try:
        import pypdfium2 as pdfium
    except ImportError as exc:  # pragma: no cover
        raise EngineError("ENGINE_MISSING", "pypdfium2 is required for PDF to images.") from exc

    output_dir.mkdir(parents=True, exist_ok=True)
    scale = dpi / 72.0
    image_paths: list[Path] = []
    try:
        pdf = pdfium.PdfDocument(str(src))
    except Exception as exc:  # noqa: BLE001
        raise EngineError("INVALID_PDF", f"Could not open PDF: {exc}") from exc

    try:
        if len(pdf) == 0:
            raise EngineError("EMPTY_PDF", "PDF has no pages.")
        for index in range(len(pdf)):
            page = pdf[index]
            try:
                bitmap = page.render(scale=scale)
                pil_image = bitmap.to_pil()
                ext = "jpg" if fmt == "jpeg" else "png"
                path = output_dir / f"page_{index + 1:03d}.{ext}"
                if fmt == "jpeg":
                    if pil_image.mode != "RGB":
                        pil_image = pil_image.convert("RGB")
                    pil_image.save(path, format="JPEG", quality=85)
                else:
                    pil_image.save(path, format="PNG")
                if path.stat().st_size <= 0:
                    raise EngineError("OUTPUT_INVALID", f"Empty image for page {index + 1}.")
                image_paths.append(path)
            finally:
                page.close()
    finally:
        pdf.close()

    if len(image_paths) == 1:
        return image_paths[0]

    zip_path = output_dir / "pages.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in image_paths:
            zf.write(path, arcname=path.name)
    return zip_path
