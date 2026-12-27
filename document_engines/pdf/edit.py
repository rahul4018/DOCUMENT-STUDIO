from __future__ import annotations

import tempfile
from io import BytesIO
from pathlib import Path
from typing import Any

from pypdf import PdfReader, PdfWriter

from document_engines.pdf.organize import EngineError, _open_reader

try:
    from reportlab.lib.colors import Color, HexColor
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas
except ImportError:  # pragma: no cover
    canvas = None
    Color = HexColor = ImageReader = None  # type: ignore[misc, assignment]


def _require_reportlab() -> None:
    if canvas is None:
        raise EngineError("ENGINE_MISSING", "reportlab is required for this editing operation.")


def _parse_color(value: str | None, *, default: str = "#000000", alpha: float = 1.0):
    _require_reportlab()
    raw = (value or default).strip() or default
    try:
        if raw.startswith("#") and len(raw) in {4, 7}:
            base = HexColor(raw)
            return Color(base.red, base.green, base.blue, alpha=alpha)
        return HexColor(raw)
    except Exception:  # noqa: BLE001
        base = HexColor(default)
        return Color(base.red, base.green, base.blue, alpha=alpha)


def _text_overlay_bytes(text: str, width: float, height: float, *, x: float, y: float, size: int = 24) -> bytes:
    _require_reportlab()
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=(width, height))
    c.setFont("Helvetica", size)
    c.setFillGray(0.45)
    c.drawString(x, y, text)
    c.save()
    return buf.getvalue()


def add_watermark(src: Path, output: Path, *, text: str) -> Path:
    if not text.strip():
        raise EngineError("MISSING_TEXT", "Watermark text is required.")
    _open_reader(src)  # validate
    writer = PdfWriter(clone_from=str(src))
    for page in writer.pages:
        box = page.mediabox
        w, h = float(box.width), float(box.height)
        overlay = PdfReader(BytesIO(_text_overlay_bytes(text, w, h, x=w * 0.18, y=h * 0.5, size=max(16, int(w / 18)))))
        page.merge_page(overlay.pages[0])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def add_page_numbers(src: Path, output: Path, *, start: int = 1) -> Path:
    _open_reader(src)  # validate
    writer = PdfWriter(clone_from=str(src))
    for i, page in enumerate(writer.pages):
        box = page.mediabox
        w, h = float(box.width), float(box.height)
        overlay = PdfReader(
            BytesIO(_text_overlay_bytes(str(start + i), w, h, x=max(24.0, w / 2 - 8), y=20, size=11))
        )
        page.merge_page(overlay.pages[0])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def electronic_sign(
    src: Path,
    output: Path,
    *,
    signature_image: Path,
    page: int = 1,
    x: float = 72,
    y: float = 72,
    width: float = 140,
) -> Path:
    """Visual/electronic image signature only — not a cryptographic digital signature."""
    _require_reportlab()
    from document_engines.imaging import open_image_safe

    reader = _open_reader(src)
    if page < 1 or page > len(reader.pages):
        raise EngineError("INVALID_PAGE", "Signature page is out of range.")
    img = open_image_safe(signature_image)

    tmp_img = Path(tempfile.mkstemp(suffix=".png")[1])
    try:
        if img.mode not in ("RGB", "RGBA"):
            converted = img.convert("RGBA")
            img.close()
            img = converted
        img.save(tmp_img, format="PNG")
        target = reader.pages[page - 1]
        box = target.mediabox
        pw, ph = float(box.width), float(box.height)
        aspect = img.height / max(img.width, 1)
        draw_h = width * aspect
        stamp_buf = BytesIO()
        c = canvas.Canvas(stamp_buf, pagesize=(pw, ph))
        c.drawImage(str(tmp_img), x, y, width=width, height=draw_h, mask="auto")
        c.save()
        stamp = PdfReader(BytesIO(stamp_buf.getvalue()))
        writer = PdfWriter(clone_from=str(src))
        writer.pages[page - 1].merge_page(stamp.pages[0])
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("wb") as fh:
            writer.write(fh)
        return output
    finally:
        img.close()
        tmp_img.unlink(missing_ok=True)


def _normalize_annotations(raw: Any) -> list[dict[str, Any]]:
    if raw is None:
        return []
    if isinstance(raw, str):
        import json

        try:
            raw = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise EngineError("INVALID_ANNOTATIONS", "annotations must be valid JSON.") from exc
    if not isinstance(raw, list):
        raise EngineError("INVALID_ANNOTATIONS", "annotations must be a list.")
    out: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            raise EngineError("INVALID_ANNOTATIONS", "Each annotation must be an object.")
        kind = str(item.get("type", "")).lower().strip()
        if kind not in {"text", "highlight", "rect"}:
            raise EngineError("INVALID_ANNOTATIONS", f"Unsupported annotation type '{kind}'.")
        try:
            page = int(item.get("page", 1))
            x = float(item.get("x", 72))
            y = float(item.get("y", 72))
        except (TypeError, ValueError) as exc:
            raise EngineError("INVALID_ANNOTATIONS", "Annotation page/x/y must be numeric.") from exc
        if page < 1:
            raise EngineError("INVALID_ANNOTATIONS", "Annotation page must be >= 1.")
        entry: dict[str, Any] = {"type": kind, "page": page, "x": x, "y": y}
        if kind == "text":
            text = str(item.get("text", "")).strip()
            if not text:
                raise EngineError("INVALID_ANNOTATIONS", "Text annotations require non-empty text.")
            entry["text"] = text[:500]
            entry["size"] = max(6, min(72, int(item.get("size", 12) or 12)))
            entry["color"] = str(item.get("color") or "#111111")
        else:
            try:
                entry["width"] = float(item.get("width", 120))
                entry["height"] = float(item.get("height", 24))
            except (TypeError, ValueError) as exc:
                raise EngineError("INVALID_ANNOTATIONS", "Highlight/rect need numeric width/height.") from exc
            if entry["width"] <= 0 or entry["height"] <= 0:
                raise EngineError("INVALID_ANNOTATIONS", "Highlight/rect size must be positive.")
            entry["color"] = str(item.get("color") or ("#ffe566" if kind == "highlight" else "#222222"))
            entry["opacity"] = float(item.get("opacity", 0.35 if kind == "highlight" else 1.0))
        out.append(entry)
    if len(out) > 200:
        raise EngineError("TOO_MANY_ANNOTATIONS", "At most 200 annotations per job.")
    return out


def apply_annotations(src: Path, output: Path, *, annotations: Any) -> Path:
    """
    Burn visual annotations into a PDF (text / highlight / rect).
    Coordinates use PDF space (origin bottom-left, points).
    """
    _require_reportlab()
    items = _normalize_annotations(annotations)
    if not items:
        raise EngineError("MISSING_ANNOTATIONS", "At least one annotation is required.")

    reader = _open_reader(src)
    page_count = len(reader.pages)
    by_page: dict[int, list[dict[str, Any]]] = {}
    for item in items:
        if item["page"] > page_count:
            raise EngineError("INVALID_PAGE", f"Annotation page {item['page']} is out of range.")
        by_page.setdefault(item["page"], []).append(item)

    writer = PdfWriter(clone_from=str(src))
    for index, page in enumerate(writer.pages, start=1):
        page_items = by_page.get(index)
        if not page_items:
            continue
        box = page.mediabox
        pw, ph = float(box.width), float(box.height)
        buf = BytesIO()
        c = canvas.Canvas(buf, pagesize=(pw, ph))
        for item in page_items:
            if item["type"] == "text":
                c.setFillColor(_parse_color(item["color"]))
                c.setFont("Helvetica", item["size"])
                c.drawString(item["x"], item["y"], item["text"])
            elif item["type"] == "highlight":
                c.setFillColor(_parse_color(item["color"], default="#ffe566", alpha=float(item["opacity"])))
                c.rect(item["x"], item["y"], item["width"], item["height"], fill=1, stroke=0)
            else:
                c.setStrokeColor(_parse_color(item["color"], default="#222222"))
                c.setLineWidth(1.5)
                c.rect(item["x"], item["y"], item["width"], item["height"], fill=0, stroke=1)
        c.save()
        overlay = PdfReader(BytesIO(buf.getvalue()))
        page.merge_page(overlay.pages[0])

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    return output


def list_form_fields(src: Path) -> list[dict[str, Any]]:
    reader = _open_reader(src)
    fields = reader.get_fields() or {}
    result: list[dict[str, Any]] = []
    for name, meta in fields.items():
        if not isinstance(meta, dict):
            continue
        result.append(
            {
                "name": name,
                "type": str(meta.get("/FT", "")).lstrip("/") or "unknown",
                "value": meta.get("/V"),
            }
        )
    return result


def fill_form_fields(src: Path, output: Path, *, fields: Any) -> Path:
    """Fill AcroForm text fields when present. Fails clearly if the PDF has no form."""
    if isinstance(fields, str):
        import json

        try:
            fields = json.loads(fields)
        except json.JSONDecodeError as exc:
            raise EngineError("INVALID_FIELDS", "fields must be valid JSON object.") from exc
    if not isinstance(fields, dict) or not fields:
        raise EngineError("INVALID_FIELDS", "fields must be a non-empty object of name→value.")

    reader = _open_reader(src)
    existing = reader.get_fields() or {}
    if not existing:
        raise EngineError("NO_FORM", "This PDF has no AcroForm fields to fill.")

    unknown = [str(k) for k in fields if str(k) not in existing]
    if unknown:
        raise EngineError("UNKNOWN_FIELD", f"Unknown form field(s): {', '.join(unknown[:8])}")

    writer = PdfWriter()
    writer.append(reader)
    try:
        writer.update_page_form_field_values(
            None,
            {str(k): str(v) for k, v in fields.items()},
            auto_regenerate=False,
        )
    except Exception as exc:  # noqa: BLE001
        raise EngineError("FORM_FILL_FAILED", f"Could not fill form fields: {exc}") from exc

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    if not output.exists() or output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "Form fill produced empty output.")
    return output


def redact_regions(src: Path, output: Path, *, regions: Any, dpi: int = 150) -> Path:
    """
    Content-removing redaction: rasterize affected pages, paint opaque black
    rectangles, and rebuild those pages as images so underlying text/images
    cannot be copied or recovered from the content stream.
    """
    _require_reportlab()
    try:
        import pypdfium2 as pdfium
        from PIL import Image, ImageDraw
    except ImportError as exc:  # pragma: no cover
        raise EngineError("ENGINE_MISSING", "pypdfium2 and Pillow are required for redaction.") from exc

    if isinstance(regions, str):
        import json

        try:
            regions = json.loads(regions)
        except json.JSONDecodeError as exc:
            raise EngineError("INVALID_REGIONS", "regions must be valid JSON.") from exc
    if not isinstance(regions, list) or not regions:
        raise EngineError("INVALID_REGIONS", "regions must be a non-empty list.")

    normalized: list[dict[str, float | int]] = []
    for item in regions:
        if not isinstance(item, dict):
            raise EngineError("INVALID_REGIONS", "Each region must be an object.")
        try:
            page = int(item.get("page", 1))
            x = float(item["x"])
            y = float(item["y"])
            width = float(item["width"])
            height = float(item["height"])
        except (KeyError, TypeError, ValueError) as exc:
            raise EngineError("INVALID_REGIONS", "Regions need page,x,y,width,height.") from exc
        if page < 1 or width <= 0 or height <= 0:
            raise EngineError("INVALID_REGIONS", "Invalid redaction region geometry.")
        normalized.append({"page": page, "x": x, "y": y, "width": width, "height": height})
    if len(normalized) > 100:
        raise EngineError("TOO_MANY_REGIONS", "At most 100 redaction regions per job.")

    reader = _open_reader(src)
    page_count = len(reader.pages)
    by_page: dict[int, list[dict[str, float | int]]] = {}
    for item in normalized:
        page_no = int(item["page"])
        if page_no > page_count:
            raise EngineError("INVALID_PAGE", f"Redaction page {page_no} is out of range.")
        by_page.setdefault(page_no, []).append(item)

    scale = max(dpi, 72) / 72.0
    writer = PdfWriter()
    try:
        pdf = pdfium.PdfDocument(str(src))
    except Exception as exc:  # noqa: BLE001
        raise EngineError("INVALID_PDF", f"Could not open PDF for redaction: {exc}") from exc

    try:
        for index in range(page_count):
            page_no = index + 1
            page_regions = by_page.get(page_no)
            if not page_regions:
                writer.add_page(reader.pages[index])
                continue

            page = pdf[index]
            try:
                bitmap = page.render(scale=scale)
                pil_image = bitmap.to_pil().convert("RGB")
            finally:
                page.close()

            draw = ImageDraw.Draw(pil_image)
            img_h = pil_image.height
            for region in page_regions:
                # PDF origin is bottom-left; PIL origin is top-left.
                left = float(region["x"]) * scale
                bottom = float(region["y"]) * scale
                right = left + float(region["width"]) * scale
                top_pdf = bottom + float(region["height"]) * scale
                top = img_h - top_pdf
                bottom_img = img_h - bottom
                draw.rectangle([left, top, right, bottom_img], fill=(0, 0, 0))

            img_buf = BytesIO()
            pil_image.save(img_buf, format="JPEG", quality=90)
            img_buf.seek(0)

            box = reader.pages[index].mediabox
            pw, ph = float(box.width), float(box.height)
            page_buf = BytesIO()
            c = canvas.Canvas(page_buf, pagesize=(pw, ph))
            c.drawImage(ImageReader(img_buf), 0, 0, width=pw, height=ph)
            c.save()
            writer.add_page(PdfReader(BytesIO(page_buf.getvalue())).pages[0])
    finally:
        pdf.close()

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        writer.write(fh)
    if not output.exists() or output.stat().st_size <= 0:
        raise EngineError("OUTPUT_INVALID", "Redaction produced empty output.")
    return output
