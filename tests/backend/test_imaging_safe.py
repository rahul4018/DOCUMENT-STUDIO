from pathlib import Path

from PIL import Image

from document_engines.imaging import open_image_safe


def test_open_image_safe_converts_mode_i(tmp_path: Path):
    src = tmp_path / "mode_i.tif"
    Image.new("I", (8, 8), 0).save(src)
    img = open_image_safe(src)
    try:
        assert img.mode == "RGB"
    finally:
        img.close()
