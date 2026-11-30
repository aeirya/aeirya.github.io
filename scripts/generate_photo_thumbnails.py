#!/usr/bin/env python3
"""Generate static WebP previews for the photo gallery (requires Pillow)."""
import json
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
PHOTOS = ROOT / "assets/images/photos"
THUMBS = PHOTOS / "thumbnails"
MANIFEST = ROOT / "_data/photo_thumbnails.json"
MAX_EDGE = 800
QUALITY = 80
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}


def main():
    THUMBS.mkdir(parents=True, exist_ok=True)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for source in sorted(PHOTOS.iterdir()):
        if not source.is_file() or source.suffix.lower() not in EXTENSIONS:
            continue
        target = THUMBS / (source.name + ".webp")
        with Image.open(source) as image:
            preview = ImageOps.exif_transpose(image)
            preview.thumbnail((MAX_EDGE, MAX_EDGE), Image.Resampling.LANCZOS)
            preview = preview.convert("RGBA" if "A" in preview.getbands() else "RGB")
            preview.save(target, "WEBP", quality=QUALITY, method=6)
            manifest["/" + source.relative_to(ROOT).as_posix()] = {
                "src": "/" + target.relative_to(ROOT).as_posix(),
                "width": preview.width,
                "height": preview.height,
            }
        print(f"{source.name}: {source.stat().st_size:,} -> {target.stat().st_size:,} bytes")
    for stale in THUMBS.glob("*.webp"):
        if "/" + stale.relative_to(ROOT).as_posix() not in {v["src"] for v in manifest.values()}:
            stale.unlink()
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
