"""Generate SVG files for the project."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SVG_DIR = PROJECT_ROOT / "site/assets/svg"

SVGS: dict[str, str] = {
    # Logotipo vetorial fiel à lâmina (SERGIO em chumbo + CAPPΛE em terracota, sem barra nos 'A's)
    "logo-sergiocappae.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 72" role="img" aria-label="SERGIO CAPPAE">
  <g fill="#58595B">
    <!-- S -->
    <path d="M35.5 21.5c-2.6-2.5-6.2-3.9-10.3-3.9-5.3 0-8.8 2.4-8.8 6.1 0 3.8 3.4 5.4 10.2 7.1 9.6 2.4 15.5 5.9 15.5 14.4 0 9.4-7.6 15.4-18.8 15.4-7.6 0-14.3-2.6-18.9-7.4l5.8-6.7c3.4 3.5 8.1 5.6 13.3 5.6 5.8 0 9.4-2.6 9.4-6.5 0-3.9-3.1-5.6-10.5-7.4-9.3-2.3-15.2-5.6-15.2-14.1 0-8.9 7.3-15 18-15 6.6 0 12.2 2 16.3 5.7l-6 6.7z"/>
    <!-- E -->
    <path d="M53.5 10.2h32.2v8.2H62.8v11.8h20.2v8.1H62.8v13.1h23.6v8.2H53.5V10.2z"/>
    <!-- R -->
    <path d="M97.2 10.2h19.4c10.5 0 17.1 5.6 17.1 14.8 0 6.9-3.8 11.7-10.1 13.7l11.6 20.9h-10.5l-10.4-19.5h-7.8v19.5h-9.3V10.2zm18.7 22.1c5.4 0 8.5-2.7 8.5-7.2 0-4.6-3.1-7-8.5-7h-9.4v14.2h9.4z"/>
    <!-- G -->
    <path d="M167.8 9.2c7.5 0 13.6 2.5 18.1 7l-6 6.7c-3.3-3.2-7.3-5.1-12.1-5.1-10.2 0-17.2 7.4-17.2 17.1 0 10.1 6.9 17.3 17.5 17.3 4.6 0 8.6-1.3 11.4-3.4V39.2h-12.2v-7.8h21.1v21.5c-4.8 4.8-12 7.8-20.6 7.8-15.6 0-26.8-10.8-26.8-25.8 0-14.9 11.3-25.7 26.8-25.7z"/>
    <!-- I -->
    <path d="M199.8 10.2h9.4v49.4h-9.4V10.2z"/>
    <!-- O -->
    <path d="M245.5 9.2c15.2 0 26.3 10.9 26.3 25.7s-11.1 25.8-26.3 25.8-26.3-11-26.3-25.8 11.1-25.7 26.3-25.7zm0 42.9c9.8 0 16.7-7.3 16.7-17.2 0-9.8-6.9-17.1-16.7-17.1s-16.7 7.3-16.7 17.1c0 9.9 6.9 17.2 16.7 17.2z"/>
  </g>
  <g fill="#E05A2B">
    <!-- C -->
    <path d="M308.2 9.2c7.4 0 13.3 2.5 17.7 7l-6 6.8c-3.2-3.2-6.9-5.1-11.6-5.1-9.9 0-16.9 7.3-16.9 17.1s7 17.1 16.9 17.1c4.8 0 8.6-1.9 11.9-5.3l6 6.6c-4.5 4.7-10.5 7.3-18 7.3-15.2 0-26.4-10.9-26.4-25.7s11.2-25.8 26.4-25.8z"/>
    <!-- Λ (A estilizado sem barra) -->
    <path d="M352.6 10.2h8.8l20.8 49.4h-10.1L357 22.1l-15.1 37.5h-9.9l20.6-49.4z"/>
    <!-- P -->
    <path d="M390.5 10.2h19.2c10.7 0 17.5 5.8 17.5 15.3 0 9.6-6.8 15.5-17.5 15.5h-9.9v18.6h-9.3V10.2zm18.5 22.8c5.6 0 8.9-2.8 8.9-7.5 0-4.6-3.3-7.3-8.9-7.3h-9.2V33h9.2z"/>
    <!-- P -->
    <path d="M436.2 10.2h19.2c10.7 0 17.5 5.8 17.5 15.3 0 9.6-6.8 15.5-17.5 15.5h-9.9v18.6h-9.3V10.2zm18.5 22.8c5.6 0 8.9-2.8 8.9-7.5 0-4.6-3.3-7.3-8.9-7.3h-9.2V33h9.2z"/>
    <!-- Λ (A estilizado sem barra) -->
    <path d="M498.8 10.2h8.8l20.8 49.4h-10.1l-15.1-37.5-15.1 37.5h-9.9l20.6-49.4z"/>
    <!-- E -->
    <path d="M537.4 10.2h32.2v8.2h-22.9v11.8h20.2v8.1h-20.2v13.1h23.6v8.2h-32.9V10.2z"/>
  </g>
</svg>
""",
    # Bandeira EUA (Inglês)
    "flag-us.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 38 22" role="img" aria-label="English">
  <rect width="38" height="22" fill="#ffffff"/>
  <g fill="#B22234">
    <rect y="0" width="38" height="1.69"/>
    <rect y="3.38" width="38" height="1.69"/>
    <rect y="6.77" width="38" height="1.69"/>
    <rect y="10.15" width="38" height="1.69"/>
    <rect y="13.54" width="38" height="1.69"/>
    <rect y="16.92" width="38" height="1.69"/>
    <rect y="20.31" width="38" height="1.69"/>
  </g>
  <rect width="16" height="11.85" fill="#3C3B6E"/>
  <g fill="#ffffff">
    <circle cx="3.2" cy="2.5" r="0.65"/><circle cx="6.4" cy="2.5" r="0.65"/><circle cx="9.6" cy="2.5" r="0.65"/><circle cx="12.8" cy="2.5" r="0.65"/>
    <circle cx="4.8" cy="4.7" r="0.65"/><circle cx="8.0" cy="4.7" r="0.65"/><circle cx="11.2" cy="4.7" r="0.65"/>
    <circle cx="3.2" cy="6.9" r="0.65"/><circle cx="6.4" cy="6.9" r="0.65"/><circle cx="9.6" cy="6.9" r="0.65"/><circle cx="12.8" cy="6.9" r="0.65"/>
    <circle cx="4.8" cy="9.1" r="0.65"/><circle cx="8.0" cy="9.1" r="0.65"/><circle cx="11.2" cy="9.1" r="0.65"/>
  </g>
</svg>
""",
    # Bandeira Espanha (Espanhol)
    "flag-es.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 38 22" role="img" aria-label="Español">
  <rect width="38" height="22" fill="#AA151B"/>
  <rect y="5.5" width="38" height="11" fill="#F1BF00"/>
  <!-- Escudo simplificado -->
  <g transform="translate(9.5, 7.5)">
    <rect x="1.5" y="1" width="4" height="5" rx="1.5" fill="#AA151B" stroke="#7A4B00" stroke-width="0.4"/>
    <rect x="1.5" y="1" width="2" height="2.5" fill="#F1BF00"/>
    <rect x="3.5" y="3.5" width="2" height="2.5" fill="#F1BF00"/>
    <rect x="0.3" y="1.5" width="0.7" height="4.5" fill="#C0C0C0"/>
    <rect x="6.0" y="1.5" width="0.7" height="4.5" fill="#C0C0C0"/>
    <path d="M1.8 0.8h3.4l-0.4-0.7H2.2z" fill="#AA151B"/>
  </g>
</svg>
""",
    # Bandeira Brasil (útil ao alternar de EN/ES de volta para PT)
    "flag-br.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 38 22" role="img" aria-label="Português">
  <rect width="38" height="22" fill="#009B3A"/>
  <polygon points="19,2.2 34.5,11 19,19.8 3.5,11" fill="#FEDF00"/>
  <circle cx="19" cy="11" r="5.2" fill="#002776"/>
  <path d="M14.1 10.2c3.2-1.1 6.8-0.7 9.7 1.1" fill="none" stroke="#ffffff" stroke-width="0.9"/>
</svg>
""",
    # Ícones de interface para o lightbox das obras e recortes de imprensa
    "icon-zoom.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
  <circle cx="11" cy="11" r="7"/>
  <line x1="20" y1="20" x2="16.2" y2="16.2"/>
  <line x1="11" y1="8" x2="11" y2="14"/>
  <line x1="8" y1="11" x2="14" y2="11"/>
</svg>
""",
    "icon-close.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
  <line x1="18" y1="6" x2="6" y2="18"/>
  <line x1="6" y1="6" x2="18" y2="18"/>
</svg>
""",
    "icon-arrow-left.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
  <polyline points="15 18 9 12 15 6"/>
</svg>
""",
    "icon-arrow-right.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
  <polyline points="9 18 15 12 9 6"/>
</svg>
""",
}


def main() -> None:
    """Generate the configured SVG files in the site assets directory."""
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    for filename, content in SVGS.items():
        target = SVG_DIR / filename
        target.write_text(content, encoding="utf-8")
    print(f"Gerados {len(SVGS)} arquivos SVG em: {SVG_DIR}")


if __name__ == "__main__":
    main()
