"""
Gera um QR Code limpo com os dados de contato e insere nos banners de cartazes.
"""

from pathlib import Path

try:
    import qrcode  # type: ignore[import-not-found,import-untyped]
except ImportError:  # pragma: no cover
    qrcode = None  # type: ignore[assignment]

from PIL import Image, ImageDraw

try:
    from qrcode.constants import ERROR_CORRECT_H, ERROR_CORRECT_M  # type: ignore[import-not-found,import-untyped]
except ImportError:  # pragma: no cover
    ERROR_CORRECT_H = 2
    ERROR_CORRECT_M = 1

BASE_DIR = Path(".")
IMG_PRESENTE = (
    BASE_DIR / "cartaz_presente.jpg"
    if (BASE_DIR / "cartaz_presente.jpg").exists()
    else BASE_DIR / "cartaz_present.jpg"
)
IMG_BIOGRAFIA = BASE_DIR / "cartaz_biografia.jpg"
OUT_PRESENTE = BASE_DIR / "cartaz_presente_com_qr.jpg"
OUT_BIOGRAFIA = BASE_DIR / "cartaz_biografia_com_qr.jpg"

QR_PAYLOAD = """Sergio Cappae
sergiocappae.art@gmail.com
WhatsApp: +5531999417635
site: https://scappae.art.br"""


def gerar_qr_limpo(
    payload: str,
    error_correction: int = ERROR_CORRECT_M,
    box_size: int = 12,
    border: int = 4,
) -> Image.Image:
    """Gera um QR Code de alto contraste com margem de segurança (quiet zone)."""
    if qrcode is None:
        raise RuntimeError(
            "O pacote 'qrcode' não está disponível. Rode com: uv run --with qrcode --with pillow ..."
        )

    qr = qrcode.QRCode(
        version=None,
        error_correction=error_correction,
        box_size=box_size,
        border=border,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def colar_qr_quadrado(
    img: Image.Image,
    qr_img: Image.Image,
    target_box: tuple[int, int, int, int],
) -> None:
    """Centraliza um QR quadrado nítido dentro da área alvo sem distorção."""
    x1, y1, x2, y2 = target_box
    max_side = max(1, min(x2 - x1, y2 - y1))
    side = max(4, (max_side // 4) * 4)

    qr_resized = qr_img.resize((side, side), Image.Resampling.NEAREST)
    paste_x = x1 + ((x2 - x1) - side) // 2
    paste_y = y1 + ((y2 - y1) - side) // 2

    draw = ImageDraw.Draw(img)
    draw.rectangle((paste_x, paste_y, paste_x + side, paste_y + side), fill="white")
    img.paste(qr_resized, (paste_x, paste_y))


def processar_imagens() -> None:
    """Insere o QR code gerado nos cartazes disponíveis na raiz."""
    qr_presente = gerar_qr_limpo(
        QR_PAYLOAD,
        error_correction=ERROR_CORRECT_M,
        box_size=12,
        border=4,
    )
    qr_biografia = gerar_qr_limpo(
        QR_PAYLOAD,
        error_correction=ERROR_CORRECT_H,
        box_size=12,
        border=4,
    )

    if IMG_PRESENTE.exists():
        img_p = Image.open(IMG_PRESENTE).convert("RGB")
        w, h = img_p.size
        # Posicionado logo abaixo de AUTENTICIDADE na área limpa sem "CONHEÇA MAIS"
        box_presente = (int(w * 0.630), int(h * 0.228), int(w * 0.785), int(h * 0.345))
        colar_qr_quadrado(img_p, qr_presente, box_presente)
        img_p.save(OUT_PRESENTE, quality=98, subsampling=0)
        print(f"✓ {OUT_PRESENTE.name} gerado a partir de {IMG_PRESENTE.name}!")
    else:
        print(f"Aviso: {IMG_PRESENTE.name} não encontrado.")

    if IMG_BIOGRAFIA.exists():
        img_b = Image.open(IMG_BIOGRAFIA).convert("RGB")
        w, h = img_b.size
        box_biografia = (int(w * 0.040), int(h * 0.475), int(w * 0.138), int(h * 0.635))
        colar_qr_quadrado(img_b, qr_biografia, box_biografia)
        img_b.save(OUT_BIOGRAFIA, quality=95)
        print(f"✓ {OUT_BIOGRAFIA.name} gerado com sucesso!")
    else:
        print(f"Aviso: {IMG_BIOGRAFIA.name} não encontrado.")


if __name__ == "__main__":
    processar_imagens()
