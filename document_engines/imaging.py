from __future__ import annotations

from pathlib import Path

from PIL import Image

# Pillow CVE-2026-137940 affects ImageMath integer ops on mode-I images.
# We never call ImageMath; still normalize risky modes at the load boundary.
_UNSAFE_MODES = {"I", "I;16", "I;16L", "I;16B", "F"}


def open_image_safe(path: Path) -> Image.Image:
    """Open an image and normalize modes that are unsafe for ImageMath-style ops."""
    # Lazy import avoids circular: imaging ↔ pdf.convert via pdf.__init__
    from document_engines.pdf.organize import EngineError

    try:
        img = Image.open(path)
        img.load()
    except Exception as exc:  # noqa: BLE001
        raise EngineError("INVALID_IMAGE", f"Could not read image '{path.name}': {exc}") from exc

    mode = img.mode
    if mode in _UNSAFE_MODES or mode.startswith("I;"):
        # Drop to 8-bit RGB/L so INT32_MIN / -1 ImageMath traps cannot apply.
        converted = img.convert("RGB" if mode.startswith("I") or mode == "F" else "L")
        img.close()
        return converted
    return img
