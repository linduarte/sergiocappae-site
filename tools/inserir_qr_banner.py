"""
Insere QR Code em banners de cartazes a partir de uma imagem de referência.
"""
from pathlib import Path

from PIL import Image, ImageDraw

BASE_DIR = Path(".")
REF_IMG = BASE_DIR / "ref_qr.jpg"
IMG_PRESENTE = BASE_DIR / "cartaz_presente.jpeg"
IMG_BIOGRAFIA = BASE_DIR / "cartaz_biografia.jpeg"
OUT_PRESENTE = BASE_DIR / "cartaz_presente_com_qr.jpg"
OUT_BIOGRAFIA = BASE_DIR / "cartaz_biografia_com_qr.jpg"


def extrair_qr_referencia(ref_path: Path) -> Image.Image:
    """Extrai e purifica o QR Code da imagem de referência."""
    img = Image.open(ref_path).convert("RGB")
    w, h = img.size

    # Box do QR na referência (pág 3.10)
    # x1 ~ 32.5%, y1 ~ 36.5%, x2 ~ 67.5%, y2 ~ 62.5%
    x1, y1 = int(w * 0.325), int(h * 0.365)
    x2, y2 = int(w * 0.675), int(h * 0.625)

    qr_crop = img.crop((x1, y1, x2, y2))

    # Aumenta o contraste para garantir pureza dos módulos pretos e brancos
    qr_crop = qr_crop.point(lambda p: 0 if p < 140 else 255)

    # Adiciona quiet zone (margem branca de segurança de 12px)
    pad = 12
    side = qr_crop.width
    qr_padded = Image.new("RGB", (side + 2 * pad, side + 2 * pad), "white")
    qr_padded.paste(qr_crop, (pad, pad))
    return qr_padded


def processar_imagens():
    """Processa os banners, extrai o QR da imagem de referência e o insere nos cartazes."""
    if not REF_IMG.exists():
        print(f"Erro: {REF_IMG.name} não encontrado na raiz!")
        return

    print("Extraindo QR Code da referência...")
    qr_img = extrair_qr_referencia(REF_IMG)

    # --- 1. Cartaz Presente ---
    if IMG_PRESENTE.exists():
        img_p = Image.open(IMG_PRESENTE).convert("RGB")
        w, h = img_p.size

        # Área um pouco maior à direita, abaixo de AUTENTICIDADE
        target_box = (int(w * 0.615), int(h * 0.215), int(w * 0.785), int(h * 0.315))
        target_w = target_box[2] - target_box[0]
        target_h = target_box[3] - target_box[1]
        size = min(target_w, target_h)

        # NEAREST mantém os módulos do QR nítidos, sem borrão cinza
        qr_resized = qr_img.resize((size, size), Image.Resampling.NEAREST)
        qr_resized = qr_resized.point(lambda p: 0 if p < 128 else 255)

        draw = ImageDraw.Draw(img_p)
        draw.rectangle(target_box, fill=(18, 18, 18))

        paste_x = target_box[0] + (target_w - size) // 2
        paste_y = target_box[1] + (target_h - size) // 2
        img_p.paste(qr_resized, (paste_x, paste_y))

        img_p.save(OUT_PRESENTE, quality=98, subsampling=0)
        print(f"✓ {OUT_PRESENTE.name} gerado com sucesso!")

    # --- 2. Cartaz Biografia ---
    if IMG_BIOGRAFIA.exists():
        img_b = Image.open(IMG_BIOGRAFIA).convert("RGB")
        w, h = img_b.size

        # Coordenadas exatas do QR na biografia:
        # x: ~4.0% a ~13.8%, y: ~47.5% a ~63.5%
        target_box = (int(w * 0.040), int(h * 0.475), int(w * 0.138), int(h * 0.635))
        target_w = target_box[2] - target_box[0]
        target_h = target_box[3] - target_box[1]
        size = min(target_w, target_h)

        qr_resized = qr_img.resize((size, size), Image.Resampling.LANCZOS)

        # Limpa área
        draw = ImageDraw.Draw(img_b)
        draw.rectangle(target_box, fill="white")

        img_b.paste(
            qr_resized,
            (
                target_box[0] + (target_w - size) // 2,
                target_box[1] + (target_h - size) // 2,
            ),
        )
        img_b.save(OUT_BIOGRAFIA, quality=95)
        print(f"✓ {OUT_BIOGRAFIA.name} gerado com sucesso!")
    else:
        print(f"Aviso: {IMG_BIOGRAFIA.name} não encontrado.")


if __name__ == "__main__":
    processar_imagens()
