"""Build the multilingual site for Sergio Cappae."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Literal
from urllib.parse import quote

from jinja2 import Environment, FileSystemLoader, select_autoescape
from PIL import Image

from tools.load_acervo import (
    DEFAULT_TOML_PATH,
    AcervoItem,
    group_by_section,
    load_acervo,
)

LangCode = Literal["pt", "en", "es"]
Section = Literal[
    "landing", "biografia", "historico", "arte-presente", "obras", "outros"
]

ROOT_DIR = Path(__file__).resolve().parent.parent
SITE_DIR = ROOT_DIR / "site"
PROJECT_ROOT = ROOT_DIR
TEMPLATES_DIR = ROOT_DIR / "templates"

PAGE_DESCRIPTIONS: dict[LangCode, dict[str, str]] = {
    "pt": {
        "index": "Acervo de Sergio Cappae: obras, biografia, exposições e projetos de arte.",
        "obras": "Acervo de Sergio Cappae: obras, biografia, exposições e projetos de arte.",
        "biografia": "Conheça a trajetória de vida e a formação artística de Sergio Cappae.",
        "historico": "Explore a cronologia, exposições e registros históricos de Sergio Cappae.",
        "arte-presente": "Conheça o projeto Arte + Presente de Sergio Cappae.",
        "contato": "Entre em contato sobre o acervo, as obras e as exposições de Sergio Cappae.",
    },
    "en": {
        "index": "Sergio Cappae's archive: artworks, biography, exhibitions, and art projects.",
        "obras": "Explore the artworks in Sergio Cappae's archive.",
        "biografia": "Discover Sergio Cappae's life and artistic background.",
        "historico": "Explore Sergio Cappae's chronology, exhibitions, and historical records.",
        "arte-presente": "Discover Sergio Cappae's Art + Present project.",
        "contato": "Get in touch about Sergio Cappae's archive, artworks, and exhibitions.",
    },
    "es": {
        "index": "Archivo de Sergio Cappae: obras, biografía, exposiciones y proyectos de arte.",
        "obras": "Explore las obras del archivo de Sergio Cappae.",
        "biografia": "Conozca la vida y la formación artística de Sergio Cappae.",
        "historico": "Explore la cronología, exposiciones y registros históricos de Sergio Cappae.",
        "arte-presente": "Conozca el proyecto Arte + Presente de Sergio Cappae.",
        "contato": "Contacte sobre el archivo, las obras y las exposiciones de Sergio Cappae.",
    },
}

UI_STRINGS: dict[LangCode, dict[str, str]] = {
    "pt": {
        "lang_html": "pt-BR",
        "nav_label": "Navegação principal",
        "lang_label": "Idioma",
        "skip_to_content": "Pular para o conteúdo",
        "open_menu": "Abrir menu",
        "close_menu": "Fechar menu",
        "nav_home": "Início",
        "home_eyebrow": "Acervo artístico",
        "home_intro": "Artista plástico, designer e pesquisador que vive e trabalha em Belo Horizonte, Brasil.",
        "home_cta": "Conheça as obras",
        "home_image_alt": "Retrato de Sergio Cappae ao lado de obras de sua autoria.",
        "not_found_title": "Página não encontrada",
        "not_found_lead": "A página que você procura não existe ou foi movida.",
        "not_found_home": "Voltar ao início",
        "nav_bio": "Biografia",
        "nav_history": "Histórico",
        "nav_works": "Obras",
        "nav_art_present": "Arte + Presente",
        "nav_contact": "Contato",
        "contact_lead": "Informações e contato sobre o acervo e exposições.",
        "contact_privacy_notice": "Seus dados de contato e sua mensagem serão encaminhados pelo Google Apps Script para responder à sua solicitação.",
        "close_modal": "Fechar visualização",
        "bio_title": "Biografia",
        "bio_lead": "Percurso de vida e formação artística de Sergio Cappae.",
        "bio_path_heading": "Formação e percurso",
        "bio_content_label": "Conteúdo biográfico",
        "history_title": "Histórico",
        "history_lead": "Cronologia, exposições e registros históricos do acervo.",
        "history_content_label": "Registros históricos",
        "section_eyebrow": "Acervo",
        "works_lead": "Uma seleção de trabalhos de Sergio Cappae.",
        "works_gallery_title": "Galeria de obras",
        "work_alt_prefix": "Obra de Sergio Cappae, página",
        "art_present_lead": "Conheça o projeto Arte + Presente de Sergio Cappae.",
        "art_present_gallery_title": "Galeria Arte + Presente",
        "contact_section_title": "Formulário de contato",
        "zoom_label": "Ampliar imagem",
        "record_details": "Detalhes do registro",
        "file_label": "Arquivo de origem",
        "footer_note": "scappae.art.br — Acervo de Sergio Cappae.",
        "footer_meta": "© 2026 Sergio Cappae. Todos os direitos reservados.",
        "contact_name_label": "Nome",
        "contact_name_placeholder": "Seu nome completo",
        "contact_email_label": "E-mail",
        "contact_email_placeholder": "seu@email.com",
        "contact_whatsapp_label": "WhatsApp",
        "contact_whatsapp_placeholder": "+55 (00) 99999-9999",
        "contact_interest_label": "Interesse",
        "contact_interest_obras": "Obras",
        "contact_interest_art_present": "Arte + Presente",
        "contact_interest_exhibitions": "Exposições",
        "contact_interest_other": "Outro assunto",
        "contact_message_label": "Mensagem",
        "contact_message_placeholder": "Conte-nos sobre seu interesse...",
        "contact_submit": "Enviar mensagem",
        "contact_sending": "Enviando mensagem...",
        "contact_success": "Mensagem enviada. O recebimento não pode ser confirmado por esta página; caso não receba retorno, tente novamente.",
        "contact_error": "Não foi possível enviar no momento. Tente novamente em instantes.",
    },
    "en": {
        "lang_html": "en",
        "nav_label": "Primary navigation",
        "lang_label": "Language",
        "skip_to_content": "Skip to content",
        "open_menu": "Open menu",
        "close_menu": "Close menu",
        "nav_home": "Home",
        "home_eyebrow": "Art collection",
        "home_intro": "Visual artist, designer, and researcher living and working in Belo Horizonte, Brazil.",
        "home_cta": "Explore the artworks",
        "home_image_alt": "Portrait of Sergio Cappae alongside artworks by the artist.",
        "not_found_title": "Page not found",
        "not_found_lead": "The page you are looking for does not exist or has moved.",
        "not_found_home": "Return to home",
        "nav_bio": "Biography",
        "nav_history": "History",
        "nav_works": "Works",
        "nav_art_present": "Art + Present",
        "nav_contact": "Contact",
        "contact_lead": "Inquiries regarding the archive, works, and exhibitions.",
        "contact_privacy_notice": "Your contact details and message will be sent via Google Apps Script so we can respond to your inquiry.",
        "close_modal": "Close viewer",
        "bio_title": "Biography",
        "bio_lead": "Life path and artistic background of Sergio Cappae.",
        "bio_path_heading": "Biography and background",
        "bio_content_label": "Biographical content",
        "history_title": "History",
        "history_lead": "Chronology, exhibitions, and historical archive records.",
        "history_content_label": "Historical records",
        "section_eyebrow": "Archive",
        "works_lead": "A selection of works by Sergio Cappae.",
        "works_gallery_title": "Artwork gallery",
        "work_alt_prefix": "Artwork by Sergio Cappae, page",
        "art_present_lead": "Discover Sergio Cappae's Art + Present project.",
        "art_present_gallery_title": "Art + Present gallery",
        "contact_section_title": "Contact form",
        "zoom_label": "Enlarge image",
        "record_details": "Record details",
        "file_label": "Source file",
        "footer_note": "scappae.art.br — Sergio Cappae Archive.",
        "footer_meta": "© 2026 Sergio Cappae. All rights reserved.",
        "contact_name_label": "Name",
        "contact_name_placeholder": "Your full name",
        "contact_email_label": "Email",
        "contact_email_placeholder": "you@email.com",
        "contact_whatsapp_label": "WhatsApp",
        "contact_whatsapp_placeholder": "+1 (555) 000-0000",
        "contact_interest_label": "Interest",
        "contact_interest_obras": "Works",
        "contact_interest_art_present": "Art + Present",
        "contact_interest_exhibitions": "Exhibitions",
        "contact_interest_other": "Other",
        "contact_message_label": "Message",
        "contact_message_placeholder": "Tell us about your interest...",
        "contact_submit": "Send message",
        "contact_sending": "Sending message...",
        "contact_success": "Your message was submitted. This page cannot confirm delivery; if you don't hear back, please try again.",
        "contact_error": "Could not send right now. Please try again shortly.",
    },
    "es": {
        "lang_html": "es",
        "nav_label": "Navegación principal",
        "lang_label": "Idioma",
        "skip_to_content": "Saltar al contenido",
        "open_menu": "Abrir menú",
        "close_menu": "Cerrar menú",
        "nav_home": "Inicio",
        "home_eyebrow": "Colección artística",
        "home_intro": "Artista visual, diseñador e investigador que vive y trabaja en Belo Horizonte, Brasil.",
        "home_cta": "Conozca las obras",
        "home_image_alt": "Retrato de Sergio Cappae junto a obras de su autoría.",
        "not_found_title": "Página no encontrada",
        "not_found_lead": "La página que buscas no existe o ha sido trasladada.",
        "not_found_home": "Volver al inicio",
        "nav_bio": "Biografía",
        "nav_history": "Historial",
        "nav_works": "Obra",
        "nav_art_present": "Arte + Presente",
        "nav_contact": "Contacto",
        "contact_lead": "Consultas sobre el archivo, obra y exposiciones.",
        "contact_privacy_notice": "Tus datos de contacto y tu mensaje se enviarán mediante Google Apps Script para responder a tu consulta.",
        "close_modal": "Cerrar visor",
        "bio_title": "Biografía",
        "bio_lead": "Trayectoria vital y formación artística de Sergio Cappae.",
        "bio_path_heading": "Formación y trayectoria",
        "bio_content_label": "Contenido biográfico",
        "history_title": "Historial",
        "history_lead": "Cronología, exposiciones y registros históricos del archivo.",
        "history_content_label": "Registros históricos",
        "section_eyebrow": "Archivo",
        "works_lead": "Una selección de obras de Sergio Cappae.",
        "works_gallery_title": "Galería de obras",
        "work_alt_prefix": "Obra de Sergio Cappae, página",
        "art_present_lead": "Conozca el proyecto Arte + Presente de Sergio Cappae.",
        "art_present_gallery_title": "Galería Arte + Presente",
        "contact_section_title": "Formulario de contacto",
        "zoom_label": "Ampliar imagen",
        "record_details": "Detalles del registro",
        "file_label": "Archivo de origen",
        "footer_note": "scappae.art.br — Archivo de Sergio Cappae.",
        "footer_meta": "© 2026 Sergio Cappae. Todos los derechos reservados.",
        "contact_name_label": "Nombre",
        "contact_name_placeholder": "Su nombre completo",
        "contact_email_label": "Correo electrónico",
        "contact_email_placeholder": "usted@correo.com",
        "contact_whatsapp_label": "WhatsApp",
        "contact_whatsapp_placeholder": "+34 600 000 000",
        "contact_interest_label": "Interés",
        "contact_interest_obras": "Obras",
        "contact_interest_art_present": "Arte + Presente",
        "contact_interest_exhibitions": "Exposiciones",
        "contact_interest_other": "Otro asunto",
        "contact_message_label": "Mensaje",
        "contact_message_placeholder": "Cuéntenos sobre su interés...",
        "contact_submit": "Enviar mensaje",
        "contact_sending": "Enviando mensaje...",
        "contact_success": "Tu mensaje se envió, pero esta página no puede confirmar su recepción. Si no recibes respuesta, inténtalo de nuevo.",
        "contact_error": "No se pudo enviar en este momento. Inténtelo de nuevo en unos instantes.",
    },
}


def rel_url_from_site(item: AcervoItem) -> str:
    """Return URL-safe path relative to the site/ directory."""
    try:
        rel_to_site = item.resolved_image_path.relative_to(SITE_DIR)
        parts = [quote(part) for part in rel_to_site.parts]
        return "/".join(parts)
    except ValueError:
        return item.url_path


def _natural_key(path: Path) -> tuple[int | str, ...]:
    parts = re.split(r"(\d+)", path.stem.lower())
    return tuple(int(p) if p.isdigit() else p for p in parts)


TOOLTIP_STEMS = {"pag3.10", "pag3.11", "pag3.12", "pag3.13"}


def load_arte_presente_gallery(
    lang: LangCode = "pt",
    grouped_arte_presente: list[AcervoItem] | None = None,
    acervo_items: list[AcervoItem] | None = None,
) -> list[dict[str, str]]:
    """Load the Arte Presente gallery images and localized tooltip texts."""
    section_dir = PROJECT_ROOT / "site" / "assets" / "img" / "arte-presente"
    if not section_dir.is_dir():
        return []

    items_source = (
        grouped_arte_presente if grouped_arte_presente is not None else acervo_items
    )
    texts_by_stem: dict[str, str] = {}
    for entry in items_source or []:
        stem_key = Path(entry.filename).stem.strip().lower()
        paragraphs = entry.paragraphs(lang)
        if paragraphs:
            texts_by_stem[stem_key] = "\n\n".join(paragraphs)

    items: list[dict[str, str]] = []
    for img in sorted(section_dir.glob("*.webp"), key=_natural_key):
        if img.name.lower() in {"pag 0.webp", "pag 00.webp"}:
            continue
        encoded = quote(img.name)
        rel_url = f"assets/img/arte-presente/{encoded}"
        stem_lower = img.stem.strip().lower()
        tooltip_text = (
            texts_by_stem.get(stem_lower, "") if stem_lower in TOOLTIP_STEMS else ""
        )
        items.append(
            {
                "img_url": rel_url,
                "thumb_url": rel_url,
                "full_url": rel_url,
                "caption": img.stem,
                "tooltip_text": tooltip_text,
            }
        )
    return items


def load_obras_gallery(lang: LangCode = "pt") -> list[dict[str, str | int]]:
    """Load artwork thumbnails and full-size image metadata for the gallery."""
    thumbs_dir = PROJECT_ROOT / "site" / "assets" / "img" / "obras" / "thumbs"
    full_dir = PROJECT_ROOT / "site" / "assets" / "img" / "obras" / "full"
    if not thumbs_dir.is_dir():
        return []

    items = []
    for thumb in sorted(thumbs_dir.glob("*.webp"), key=_natural_key):
        # Ignora arquivos de capa/bio caso existam na pasta
        if thumb.name.lower() in {"pag 0.webp", "pag 00.webp"}:
            continue
        if not (full_dir / thumb.name).is_file():
            continue
        with Image.open(thumb) as image:
            width, height = image.size
        encoded = quote(thumb.name)
        page_number = re.sub(r"^pag\s*", "", thumb.stem, flags=re.IGNORECASE).strip()
        items.append(
            {
                "thumb_url": f"assets/img/obras/thumbs/{encoded}",
                "full_url": f"assets/img/obras/full/{encoded}",
                "caption": thumb.stem,
                "alt": f"{UI_STRINGS[lang]['work_alt_prefix']} {page_number}",
                "width": width,
                "height": height,
            }
        )
    return items


def prefixes_for(lang: LangCode, subpath: str) -> tuple[str, str, str]:
    """Return (root_prefix, asset_prefix, lang_prefix) relative to the HTML file."""
    rel_file = subpath.strip("/") or "index.html"
    sub_depth = rel_file.count("/")
    total_depth = sub_depth + (0 if lang == "pt" else 1)

    asset_prefix = "../" * total_depth if total_depth > 0 else ""
    root_prefix = asset_prefix

    if lang == "pt":
        lang_prefix = "../" * sub_depth if sub_depth > 0 else ""
    else:
        lang_prefix = "../" * sub_depth if sub_depth > 0 else "./"

    return root_prefix, asset_prefix, lang_prefix

def build_lang_switcher(current_lang: LangCode, subpath: str) -> dict[LangCode, str]:
    """Compute relative URLs between PT (/), EN (/en/), and ES (/es/) for the current page."""
    rel_file = subpath if subpath else "index.html"
    urls: dict[LangCode, str] = {}
    for target_lang in ("pt", "en", "es"):
        if target_lang == current_lang:
            urls[target_lang] = (
                "./" if rel_file == "index.html" else rel_file.split("/")[-1]
            )
            continue

        if current_lang == "pt" and rel_file == "index.html":
            urls[target_lang] = f"{target_lang}/index.html"
        elif current_lang == "pt" and rel_file != "index.html":
            urls[target_lang] = f"../{target_lang}/{rel_file}"
        elif current_lang != "pt" and target_lang == "pt" and rel_file == "index.html":
            urls[target_lang] = "../index.html"
        elif current_lang != "pt" and target_lang == "pt" and rel_file != "index.html":
            urls[target_lang] = f"../../{rel_file}"
        else:
            if rel_file == "index.html":
                urls[target_lang] = f"../{target_lang}/index.html"
            else:
                urls[target_lang] = f"../../{target_lang}/{rel_file}"
    return urls


def output_path_for(lang: LangCode, subpath: str) -> Path:
    """Return the destination path for a page in the selected language."""
    base = SITE_DIR if lang == "pt" else SITE_DIR / lang
    if not subpath:
        return base / "index.html"
    return base / subpath


def canonical_url_for(lang: LangCode, subpath: str) -> str:
    """Return the canonical URL of a generated page."""
    page_path = subpath.removesuffix("index.html")
    return f"https://scappae.art.br/{'' if lang == 'pt' else lang + '/'}{page_path}"


def _build_page_context(
    lang: LangCode,
    subpath: str,
    page_id: str,
    ui: dict[str, str],
    grouped: dict[Section, list[AcervoItem]],
) -> dict[str, object]:
    """Build the template context for one generated page."""
    root_prefix, asset_prefix, lang_prefix = prefixes_for(lang, subpath)
    description = (
        ui["not_found_lead"]
        if page_id == "404"
        else PAGE_DESCRIPTIONS[lang]["index" if page_id == "landing" else page_id]
    )
    page_path = subpath.removesuffix("index.html")
    context: dict[str, object] = {
        "lang": lang,
        "lang_html": ui["lang_html"],
        "page_id": page_id,
        "root_prefix": root_prefix,
        "asset_prefix": asset_prefix,
        "lang_prefix": lang_prefix,
        "lang_urls": build_lang_switcher(lang, subpath),
        "hreflang_urls": {
            "pt-BR": f"https://scappae.art.br/{page_path}",
            "en": f"https://scappae.art.br/en/{page_path}",
            "es": f"https://scappae.art.br/es/{page_path}",
        },
        "canonical_url": canonical_url_for(lang, subpath),
        "page_description": description,
        "social_description": (
            "Conheça o acervo artístico de Sergio Cappae."
            if lang == "pt" and page_id == "obras"
            else description
        ),
        "ui": ui,
    }

    if page_id == "404":
        context.update(
            page_title=ui["not_found_title"],
            root_prefix="/",
            asset_prefix="/",
            lang_prefix="/" if lang == "pt" else f"/{lang}/",
            lang_urls={"pt": "/404.html", "en": "/en/404.html", "es": "/es/404.html"},
        )

    elif page_id in ("index", "landing"):
        context["page_title"] = ui["nav_home"]
        landing_items = grouped["landing"]
        if landing_items:
            landing_item = landing_items[0]
            context["landing_item"] = {
                "filename": landing_item.filename,
                "rel_url_from_site": rel_url_from_site(landing_item),
            }
        else:
            fallback_img = SITE_DIR / "assets" / "img" / "biografia" / "pag 00.webp"
            if fallback_img.is_file():
                context["landing_item"] = {
                    "filename": fallback_img.name,
                    "rel_url_from_site": "assets/img/biografia/pag%2000.webp",
                }
            else:
                context["landing_item"] = None

    elif page_id == "obras":
        context["page_title"] = ui["nav_works"]
        context["works_lead"] = ui.get("works_lead", "")
        context["works"] = load_obras_gallery(lang)

    elif page_id == "contato":
        context["page_title"] = ui["nav_contact"]

    elif page_id == "arte-presente":
        context["page_title"] = ui["nav_art_present"]
        context["art_present_lead"] = ui.get("art_present_lead", "")
        context["items"] = load_arte_presente_gallery(
            lang=lang,
            grouped_arte_presente=grouped["arte-presente"],
        )
        context["arte_presente_entries"] = [
            {
                "filename": item.filename,
                "rel_url_from_site": rel_url_from_site(item),
                "paragraphs": item.paragraphs(lang),
            }
            for item in grouped["arte-presente"]
        ]

    else:
        section: Section = "biografia" if page_id == "biografia" else "historico"
        context["page_title"] = (
            ui["bio_title"] if page_id == "biografia" else ui["history_title"]
        )
        context["entries"] = [
            {
                "filename": item.filename,
                "rel_url_from_site": rel_url_from_site(item),
                "paragraphs": item.paragraphs(lang),
            }
            for item in grouped[section]
        ]

    return context


def build_site(
    toml_path: Path = DEFAULT_TOML_PATH,
    require_all_translations: bool = True,
) -> list[Path]:
    """Generate the site and sitemap, returning the HTML page paths."""
    if not TEMPLATES_DIR.is_dir():
        raise FileNotFoundError(f"Pasta de templates não encontrada: {TEMPLATES_DIR}")

    env = Environment(
        loader=FileSystemLoader(TEMPLATES_DIR),
        autoescape=select_autoescape(["html", "xml"]),
    )

    items = load_acervo(
        toml_path=toml_path,
        project_root=PROJECT_ROOT,
        require_all_translations=require_all_translations,
    )
    grouped = group_by_section(items)

    generated_files: list[Path] = []
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    pages: list[tuple[str, str, str]] = [
        ("landing.html", "index", "index.html"),
        ("biografia.html", "biografia", "biografia/index.html"),
        ("historico.html", "historico", "historico/index.html"),
        ("obras.html", "obras", "obras/index.html"),
        ("arte_presente.html", "arte-presente", "arte-presente/index.html"),
        ("contato.html", "contato", "contato/index.html"),
        ("404.html", "404", "404.html"),
    ]

    for lang in ("pt", "en", "es"):
        ui = UI_STRINGS[lang]
        for template_name, page_id, subpath in pages:
            context = _build_page_context(lang, subpath, page_id, ui, grouped)
            rendered = env.get_template(template_name).render(**context)
            out_file = output_path_for(lang, subpath)
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.write_text(rendered, encoding="utf-8")
            generated_files.append(out_file)
            if page_id != "404":
                url = ET.SubElement(sitemap, "url")
                ET.SubElement(url, "loc").text = canonical_url_for(lang, subpath)

    ET.indent(sitemap)
    ET.ElementTree(sitemap).write(
        SITE_DIR / "sitemap.xml", encoding="utf-8", xml_declaration=True
    )
    return generated_files


def main() -> None:
    """Build the complete multilingual site and print generated file paths."""
    generated = build_site(require_all_translations=True)
    print(f"Build concluído com sucesso! Arquivos gerados ({len(generated)}):")
    for path in generated:
        print(f"  - {path.relative_to(PROJECT_ROOT).as_posix()}")


if __name__ == "__main__":
    main()
