"""Image bytes in, RGBA values of a 48px copy out. Needs Pillow; everything else in fe-inspire does not.

Nothing is written: the image is decoded in memory, shrunk, measured and dropped.
"""
from __future__ import annotations

import io
import os

MAX_BYTES = 12 * 1024 * 1024
EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".bmp")
INSTALL = "python3 -m pip install --user pillow"


def available():
    try:
        import PIL  # noqa: F401
        return True
    except Exception:
        return False


def decode(data, size=48):
    """Bytes of one image -> (flat RGBA list, width, height) of the original. None when it cannot be read."""
    if not data or len(data) > MAX_BYTES:
        return None
    try:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = 60_000_000  # a larger file is refused, not decoded
        with Image.open(io.BytesIO(data)) as image:
            width, height = image.size
            image.seek(0)
            rgba = image.convert("RGBA")
            scale = min(1.0, float(size) / max(width, height))
            small = rgba.resize((max(1, int(round(width * scale))), max(1, int(round(height * scale)))), Image.BILINEAR)
            return list(small.tobytes()), width, height
    except Exception:
        return None


def decode_file(path, size=48):
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return None
        with open(path, "rb") as handle:
            return decode(handle.read(), size)
    except OSError:
        return None


def list_images(folder):
    return sorted(name for name in os.listdir(folder) if name.lower().endswith(EXTENSIONS) and os.path.isfile(os.path.join(folder, name)))
