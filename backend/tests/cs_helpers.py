"""Test images with known colours (exact DMC RGB values, so the expected result is certain)."""

import io

from PIL import Image, ImageDraw

BLACK = (0, 0, 0)            # DMC 310
RED = (199, 43, 59)          # DMC 321 Red
WHITE = (252, 251, 248)      # DMC White


def three_band_image(w: int = 60, h: int = 30) -> Image.Image:
    img = Image.new("RGBA", (w, h), WHITE + (255,))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w // 3 - 1, h), fill=BLACK + (255,))
    d.rectangle((w // 3, 0, 2 * w // 3 - 1, h), fill=RED + (255,))
    return img


def png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()
