# /// script
# dependencies = ["Pillow>=11.0.0"]
# ///
"""Optimize images; run with ``uv run --script tools/optimize_images.py``."""

from pathlib import Path

from PIL import Image, ImageOps

PROJECT_ROOT = Path(r"D:\reposground\personal\sergiocappae-site")
OBRAS_RAW_DIR = PROJECT_ROOT / "raw_assets_obras"
THUMBS_DIR = PROJECT_ROOT / "site/assets/img/obras/thumbs"
FULL_DIR = PROJECT_ROOT / "site/assets/img/obras/full"

RASTER_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}


def save_resized_webp(
    img: Image.Image, dest: Path, max_side: int, quality: int
) -> None:
    """Resize an image to fit within a maximum side length and save it as WebP."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    copy = img.copy()
    copy.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    copy.save(dest, format="WEBP", quality=quality, method=6)


def process_obra(src_path: Path, rel_path: Path) -> None:
    """Create optimized thumbnail and full-size WebP images for an obra."""
    with Image.open(src_path) as raw_img:
        img = ImageOps.exif_transpose(raw_img)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA" if "A" in img.getbands() else "RGB")

        out_rel = rel_path.with_suffix(".webp")
        save_resized_webp(img, THUMBS_DIR / out_rel, max_side=900, quality=82)
        save_resized_webp(img, FULL_DIR / out_rel, max_side=2200, quality=88)


def main() -> None:
    """Process each raster image in the raw obras directory."""
    if not OBRAS_RAW_DIR.exists():
        raise SystemExit(f"Pasta de origem não encontrada: {OBRAS_RAW_DIR}")

    count = 0
    for src_path in sorted(OBRAS_RAW_DIR.rglob("*")):
        if not src_path.is_file() or src_path.suffix.lower() not in RASTER_EXTENSIONS:
            continue
        rel_path = src_path.relative_to(OBRAS_RAW_DIR)
        process_obra(src_path, rel_path)
        count += 1

    print(f"Obras (.webp) processadas: {count}")


if __name__ == "__main__":
    main()
