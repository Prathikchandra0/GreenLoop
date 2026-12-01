"""
Make web-sized copies of the background photos (app/static/img/photos/)
======================================================================

For every NAME.jpg this writes:
  NAME.webp      at most 1920 px wide (desktop), WebP quality ~75
  NAME-900.webp  900 px wide (phones, used under 600 px)
If a desktop file comes out above 250 KB, the quality is lowered step by step
(75 -> 70 -> ... -> 50) until it fits. Phone files use the same quality.

The original JPGs stay where they are but are git-ignored (.gitignore); only
the .webp files are committed. Re-run after adding or replacing a photo:

    python tools/optimise_photos.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps

PHOTOS = Path(__file__).resolve().parents[1] / "app" / "static" / "img" / "photos"
DESKTOP_W, PHONE_W = 1920, 900
TARGET_BYTES = 250 * 1024


def resized(im: Image.Image, width: int) -> Image.Image:
    """Scale down to `width` (never up), keeping the shape."""
    if im.width <= width:
        return im.copy()
    return im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)


def save_webp(im: Image.Image, path: Path, quality: int) -> int:
    im.save(path, "WEBP", quality=quality, method=6)     # method 6 = slowest, smallest
    return path.stat().st_size


def main():
    for jpg in sorted(PHOTOS.glob("*.jpg")):
        im = ImageOps.exif_transpose(Image.open(jpg)).convert("RGB")   # respect camera rotation
        big = resized(im, DESKTOP_W)
        quality = 75
        size = save_webp(big, jpg.with_suffix(".webp"), quality)
        while size > TARGET_BYTES and quality > 50:
            quality -= 5
            size = save_webp(big, jpg.with_suffix(".webp"), quality)
        small = PHOTOS / f"{jpg.stem}-900.webp"
        size_s = save_webp(resized(im, PHONE_W), small, quality)
        print(f"{jpg.stem:10s} q={quality}  {big.width}x{big.height} {size / 1024:6.1f} KB   "
              f"phone {size_s / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
