"""Audit and visualize image border widths."""

import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageStat

RAW_DIR = Path(r"D:\reposground\personal\sergiocappae-site\raw_assets_obras")
PREVIEW_DIR = Path(r"D:\reposground\personal\sergiocappae-site\tmp_border_preview")
EXTS = {".jpg", ".jpeg", ".png", ".webp"}


@dataclass(frozen=True)
class BorderMetrics:
    """Measured border widths for each side of an image."""

    top: int
    bottom: int
    left: int
    right: int


def border_run_length(img: Image.Image, side: str, tolerance: float = 18.0) -> int:
    """Return the length of a flat border strip on the requested side.

    The scan stops as soon as the sampled 1px strip is not flat or is not near
    pure white/black, which identifies uniform frame borders.
    """
    w, h = img.size
    rgb = img.convert("RGB")
    max_scan = h if side in ("top", "bottom") else w
    run = 0

    for i in range(max_scan):
        if side == "top":
            box = (0, i, w, i + 1)
        elif side == "bottom":
            box = (0, h - 1 - i, w, h - i)
        elif side == "left":
            box = (i, 0, i + 1, h)
        elif side == "right":
            box = (w - 1 - i, 0, w - i, h)
        else:
            raise ValueError(f"Lado inválido: {side}")

        stats = ImageStat.Stat(rgb.crop(box))
        spread = sum(stats.stddev) / 3.0
        if spread >= tolerance:
            break

        mean_rgb = stats.mean
        if all(c >= 238 for c in mean_rgb) or all(c <= 18 for c in mean_rgb):
            run += 1
        else:
            break

    return run


def save_preview(img_path: Path, border: BorderMetrics, out_root: Path) -> Path:
    """Save a preview image highlighting the detected border frame."""
    top = border.top
    bot = border.bottom
    left = border.left
    right = border.right

    with Image.open(img_path) as im:
        w, h = im.size
        canvas = im.convert("RGB").copy()
        draw = ImageDraw.Draw(canvas)

        # Desenha linhas guias onde seria o recorte de cada borda sinalizada
        if top > 0:
            draw.line([(0, top), (w, top)], fill=(220, 30, 30), width=3)
        if bot > 0:
            y_bot = h - bot
            draw.line([(0, y_bot), (w, y_bot)], fill=(220, 30, 30), width=3)
        if left > 0:
            draw.line([(left, 0), (left, h)], fill=(220, 30, 30), width=3)
        if right > 0:
            x_right = w - right
            draw.line([(x_right, 0), (x_right, h)], fill=(220, 30, 30), width=3)

        rel = img_path.relative_to(RAW_DIR)
        out_path = out_root / rel.with_suffix(".png")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_path)
        return out_path


def main() -> None:
    """Audit JPG border widths and flag suspiciously large frame margins."""
    target_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else RAW_DIR
    save_previews = "--preview" in sys.argv

    files = sorted(
        p for p in target_dir.rglob("*") if p.is_file() and p.suffix.lower() in EXTS
    )

    if not files:
        print(f"Nenhum arquivo de imagem encontrado em: {target_dir}")
        return

    print(f"{'ARQUIVO':36} {'RES':12} {'TOP':>5} {'BOT':>5} {'LEFT':>5} {'RIGHT':>5}")
    print("-" * 76)

    flagged_count = 0
    for p in files:
        with Image.open(p) as im:
            rgb = im.convert("RGB")
            top = border_run_length(rgb, "top")
            bottom = border_run_length(rgb, "bottom")
            left = border_run_length(rgb, "left")
            right = border_run_length(rgb, "right")

            result = "OK"
            if max(top, bottom, left, right) >= 8:
                result = "FLAG"
                flagged_count += 1

            print(f"{str(p.name):36} {result:12} {top:>5} {bottom:>5} {left:>5} {right:>5}")

            if save_previews and result == "FLAG":
                preview_dir = PREVIEW_DIR / p.parent.relative_to(target_dir)
                preview_dir.mkdir(parents=True, exist_ok=True)
                preview_path = preview_dir / f"{p.stem}_border_preview{p.suffix}"
                im.copy().save(preview_path)

    print("-" * 76)
    if flagged_count:
        print(f"Arquivos sinalizados: {flagged_count}")


if __name__ == "__main__":
    main()
