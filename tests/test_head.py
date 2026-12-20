"""Test the head elements of generated HTML pages."""
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from shutil import copyfile
from urllib.parse import unquote, urljoin, urlparse

from PIL import Image

from tools import build


class HeadParser(HTMLParser):
    """Collect head elements from generated HTML pages."""

    def __init__(self) -> None:
        super().__init__()
        self.in_head = False
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self.scripts: list[tuple[dict[str, str | None], bool]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script":
            self.scripts.append((dict(attrs), self.in_head))
        if tag == "head":
            self.in_head = True
        elif self.in_head:
            self.tags.append((tag, dict(attrs)))

    def handle_endtag(self, tag: str) -> None:
        if tag == "head":
            self.in_head = False


class LandingParser(HTMLParser):
    """Collect the key visible content and image alt text from a homepage."""

    def __init__(self) -> None:
        super().__init__()
        self.main_id: str | None = None
        self.headings: list[str] = []
        self.paragraphs: list[str] = []
        self.links: list[tuple[str, str | None]] = []
        self.images: list[tuple[str | None, str | None]] = []
        self.hero_image: dict[str, str | None] = {}
        self.dialog_ids: list[str | None] = []
        self._active_tag: str | None = None
        self._active_parts: list[str] = []
        self._active_href: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "main":
            self.main_id = attributes.get("id")
        elif tag == "img":
            self.images.append((attributes.get("class"), attributes.get("alt")))
            if attributes.get("class") == "landing-hero__img":
                self.hero_image = attributes
        elif tag == "dialog":
            self.dialog_ids.append(attributes.get("id"))
        elif tag in {"h1", "p", "a"}:
            self._active_tag = tag
            self._active_parts = []
            self._active_href = attributes.get("href")

    def handle_data(self, data: str) -> None:
        if self._active_tag:
            self._active_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag != self._active_tag:
            return
        text = " ".join("".join(self._active_parts).split())
        if tag == "h1":
            self.headings.append(text)
        elif tag == "p":
            self.paragraphs.append(text)
        else:
            self.links.append((text, self._active_href))
        self._active_tag = None
        self._active_href = None


class WorksGalleryParser(HTMLParser):
    """Collect artwork image and lightbox metadata from the works gallery."""

    def __init__(self) -> None:
        super().__init__()
        self.in_gallery = False
        self.images: list[dict[str, str | None]] = []
        self.triggers: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        classes = set((attributes.get("class") or "").split())
        if tag == "section" and "works-gallery" in classes:
            self.in_gallery = True
        elif self.in_gallery and tag == "img" and "works-card__img" in classes:
            self.images.append(attributes)
        elif self.in_gallery and tag == "button" and "works-card__trigger" in classes:
            self.triggers.append(attributes)

    def handle_endtag(self, tag: str) -> None:
        if tag == "section" and self.in_gallery:
            self.in_gallery = False


class ContactFormParser(HTMLParser):
    """Collect contact-form controls, labels, and status text."""

    def __init__(self) -> None:
        super().__init__()
        self.in_form = False
        self.controls: dict[str, dict[str, str | None]] = {}
        self.labels: set[str] = set()
        self.error_attrs: dict[str, str | None] = {}
        self.privacy_parts: list[str] = []
        self.in_privacy = False
        self.has_privacy_notice = False
        self.active_label: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "form" and attributes.get("id") == "contact-form":
            self.in_form = True
        elif self.in_form and tag in {"input", "select", "textarea"}:
            control_id = attributes.get("id")
            if control_id:
                self.controls[control_id] = attributes
        elif self.in_form and tag == "label":
            self.active_label = attributes.get("for")
        elif self.in_form and tag == "p":
            if attributes.get("id") == "contact-error":
                self.error_attrs = attributes
            self.in_privacy = "contact-privacy" in (
                attributes.get("class") or ""
            ).split()
            self.has_privacy_notice |= self.in_privacy

    def handle_data(self, data: str) -> None:
        if self.in_privacy:
            self.privacy_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "label" and self.active_label:
            self.labels.add(self.active_label)
            self.active_label = None
        elif tag == "p":
            self.in_privacy = False
        elif tag == "form" and self.in_form:
            self.in_form = False


def test_sitemap_lists_indexable_canonical_pages(tmp_path: Path, monkeypatch) -> None:
    """Verify the sitemap follows the generated pages and excludes 404s."""
    monkeypatch.setattr(build, "SITE_DIR", tmp_path)
    pages = build.build_site()
    canonical_urls = set()
    for page in pages:
        head = HeadParser()
        head.feed(page.read_text(encoding="utf-8"))
        if any(
            tag == "meta" and attrs.get("name") == "robots" and attrs.get("content") == "noindex"
            for tag, attrs in head.tags
        ):
            continue
        canonical_urls.update(
            attrs["href"]
            for tag, attrs in head.tags
            if tag == "link" and attrs.get("rel") == "canonical"
        )

    sitemap = ET.parse(tmp_path / "sitemap.xml").getroot()
    namespace = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    assert sitemap.tag == f"{namespace}urlset"
    locations = [url.findtext(f"{namespace}loc") for url in sitemap.findall(f"{namespace}url")]
    assert len(locations) == len(set(locations))
    assert set(locations) == canonical_urls
    assert len(locations) == 18


def test_robots_txt_advertises_sitemap() -> None:
    assert (build.SITE_DIR / "robots.txt").read_text(encoding="utf-8") == (
        "User-agent: *\nAllow: /\n\nSitemap: https://scappae.art.br/sitemap.xml\n"
    )


def test_generated_page_heads(tmp_path: Path, monkeypatch) -> None:
    """Verify generated pages include the required head metadata and assets."""
    asset_dir = build.SITE_DIR
    monkeypatch.setattr(build, "SITE_DIR", tmp_path)
    pages = build.build_site()

    assert len(pages) == 21
    for page in pages:
        head = HeadParser()
        head.feed(page.read_text(encoding="utf-8"))
        meta = {
            attrs.get("name") or attrs.get("property"): attrs.get("content")
            for tag, attrs in head.tags
            if tag == "meta"
        }
        links = {
            attrs.get("rel"): attrs.get("href")
            for tag, attrs in head.tags
            if tag == "link"
        }
        relative = page.relative_to(tmp_path).as_posix().removesuffix("index.html")
        page_file = page.relative_to(tmp_path).as_posix()
        if page_file.startswith(("en/", "es/")):
            page_file = page_file[3:]
        page_path = page_file.removesuffix("index.html")
        canonical = f"https://scappae.art.br/{relative}"

        site_scripts = [
            (attrs, in_head)
            for attrs, in_head in head.scripts
            if urlparse(urljoin(canonical, attrs.get("src") or ""))._replace(
                query="", fragment=""
            ).geturl() == "https://scappae.art.br/assets/js/site.js"
        ]
        assert len(site_scripts) == 1
        assert site_scripts[0][1]
        assert "defer" in site_scripts[0][0]

        assert meta["description"]
        if page.name == "404.html":
            assert meta["robots"] == "noindex"
        assert links["canonical"] == canonical == meta["og:url"]
        alternates = {
            attrs.get("hreflang"): attrs.get("href")
            for tag, attrs in head.tags
            if tag == "link" and attrs.get("rel") == "alternate"
        }
        assert alternates == {
            "pt-BR": f"https://scappae.art.br/{page_path}",
            "en": f"https://scappae.art.br/en/{page_path}",
            "es": f"https://scappae.art.br/es/{page_path}",
        }
        assert meta["theme-color"] == "#ffffff"
        assert meta["og:type"] == "website"
        assert meta["og:title"]
        assert meta["og:description"]
        assert meta["og:image"] == "https://scappae.art.br/assets/img/og/obras.jpg"
        assert (asset_dir / urlparse(meta["og:image"]).path.lstrip("/")).is_file()
        assert links["icon"] is not None
        icon_path = urlparse(urljoin(canonical, links["icon"])).path.lstrip("/")
        assert (asset_dir / icon_path).is_file()

    obras = HeadParser()
    obras.feed((tmp_path / "obras" / "index.html").read_text(encoding="utf-8"))
    assert (
        "meta",
        {
            "name": "description",
            "content": (
                "Acervo de Sergio Cappae: obras, biografia, exposições e projetos de arte."
            ),
        },
    ) in obras.tags
    assert (
        "meta",
        {
            "property": "og:description",
            "content": ("Conheça o acervo artístico de Sergio Cappae."),
        },
    ) in obras.tags

    for lang, description in (
        ("en", "Explore the artworks in Sergio Cappae's archive."),
        ("es", "Explore las obras del archivo de Sergio Cappae."),
    ):
        localized = HeadParser()
        localized.feed(
            (tmp_path / lang / "obras" / "index.html").read_text(encoding="utf-8")
        )
        assert (
            "meta",
            {"name": "description", "content": description},
        ) in localized.tags

    with Image.open(asset_dir / "assets" / "img" / "og" / "obras.jpg") as image:
        assert image.format == "JPEG"
        assert image.size == (1200, 630)


def test_not_found_pages_work_at_nested_missing_urls(tmp_path: Path, monkeypatch) -> None:
    """Keep 404 navigation and assets valid regardless of the requested URL."""
    asset_dir = build.SITE_DIR
    monkeypatch.setattr(build, "SITE_DIR", tmp_path)
    build.build_site()

    class LocalResources(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.urls: list[str] = []

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            for name, value in attrs:
                if name in {"href", "src"} and value and not value.startswith(("#", "https://")):
                    self.urls.append(value)

    for lang in ("pt", "en", "es"):
        page = tmp_path / ("" if lang == "pt" else lang) / "404.html"
        rendered = page.read_text(encoding="utf-8")
        landing = LandingParser()
        landing.feed(rendered)
        assert landing.headings == [build.UI_STRINGS[lang]["not_found_title"]]
        assert build.UI_STRINGS[lang]["not_found_lead"] in landing.paragraphs
        prefix = "/" if lang == "pt" else f"/{lang}/"
        assert (build.UI_STRINGS[lang]["not_found_home"], f"{prefix}index.html") in landing.links

        resources = LocalResources()
        resources.feed(rendered)
        assert "/assets/css/site.css" in resources.urls
        assert "/assets/js/site.js" in resources.urls
        assert {"/404.html", "/en/404.html", "/es/404.html"} <= set(resources.urls)
        for url in resources.urls:
            assert url.startswith("/") and not url.startswith("//")
            assert urljoin("https://scappae.art.br/missing/deep/page", url) == (
                f"https://scappae.art.br{url}"
            )
            target = url.lstrip("/")
            assert (tmp_path / target).is_file() or (asset_dir / target).is_file()


def test_homepage_has_visible_identity_and_descriptive_image(
    tmp_path: Path, monkeypatch
) -> None:
    """Verify each localized homepage identifies the artist and artwork."""
    source_image = build.SITE_DIR / "assets" / "img" / "biografia" / "pag 00.webp"
    monkeypatch.setattr(build, "SITE_DIR", tmp_path)
    fallback_image = tmp_path / "assets" / "img" / "biografia" / "pag 00.webp"
    fallback_image.parent.mkdir(parents=True)
    copyfile(source_image, fallback_image)
    build.build_site()

    homepages = {
        "pt": (
            "Artista plástico, designer e pesquisador que vive e trabalha em Belo Horizonte, Brasil.",
            "Conheça as obras",
            "Retrato de Sergio Cappae ao lado de obras de sua autoria.",
            "obras/index.html",
        ),
        "en": (
            "Visual artist, designer, and researcher living and working in Belo Horizonte, Brazil.",
            "Explore the artworks",
            "Portrait of Sergio Cappae alongside artworks by the artist.",
            "./obras/index.html",
        ),
        "es": (
            "Artista visual, diseñador e investigador que vive y trabaja en Belo Horizonte, Brasil.",
            "Conozca las obras",
            "Retrato de Sergio Cappae junto a obras de su autoría.",
            "./obras/index.html",
        ),
    }

    for lang, (intro, cta, image_alt, works_url) in homepages.items():
        homepage = tmp_path / ("" if lang == "pt" else lang) / "index.html"
        parser = LandingParser()
        rendered = homepage.read_text(encoding="utf-8")
        parser.feed(rendered)

        assert parser.main_id == "main-content"
        assert parser.headings == ["Sergio Cappae"]
        assert intro in parser.paragraphs
        assert (cta, works_url) in parser.links
        assert ("landing-hero__img", image_alt) in parser.images
        assert parser.hero_image["decoding"] == "async"
        assert parser.hero_image["fetchpriority"] == "high"
        assert rendered.index('class="landing-hero__figure"') < rendered.index(
            'class="landing-hero__content"'
        )
        assert not parser.dialog_ids

        works_page = tmp_path / ("" if lang == "pt" else lang) / "obras" / "index.html"
        works = LandingParser()
        works.feed(works_page.read_text(encoding="utf-8"))
        assert works.dialog_ids == ["contact-dialog", "lightbox-dialog"]


def test_internal_pages_use_consistent_semantic_structure(
    tmp_path: Path, monkeypatch
) -> None:
    """Verify internal pages share a semantic shell and heading hierarchy."""
    monkeypatch.setattr(build, "SITE_DIR", tmp_path)
    pages = build.build_site()

    for page in pages:
        relative = page.relative_to(tmp_path).as_posix()
        parts = relative.split("/")
        if parts[0] in {"en", "es"}:
            parts = parts[1:]
        if parts == ["index.html"]:
            continue

        rendered = page.read_text(encoding="utf-8")
        assert '<main id="main-content" class="site-main page-shell">' in rendered
        assert '<header class="section-header">' in rendered
        assert 'class="eyebrow"' in rendered
        assert 'class="section-intro"' in rendered
        assert rendered.count("<h1") == 1

        section = parts[0]
        if section == "obras":
            assert 'aria-labelledby="gallery-title"' in rendered
            assert 'id="gallery-title" class="sr-only"' in rendered
        elif section == "arte-presente":
            assert 'aria-labelledby="art-present-gallery-title"' in rendered
        elif section == "contato":
            assert 'aria-labelledby="contact-section-title"' in rendered
        elif section == "biografia":
            assert "<h3" not in rendered
            assert rendered.count("<h2") >= 3


def test_works_gallery_preserves_full_artwork_and_image_metadata(
    tmp_path: Path, monkeypatch
) -> None:
    """Verify localized gallery thumbnails are uncropped and lightbox-backed."""
    monkeypatch.setattr(build, "SITE_DIR", tmp_path)
    build.build_site()

    alt_prefixes = {
        "pt": "Obra de Sergio Cappae, página ",
        "en": "Artwork by Sergio Cappae, page ",
        "es": "Obra de Sergio Cappae, página ",
    }

    for lang in ("pt", "en", "es"):
        page = tmp_path / ("" if lang == "pt" else lang) / "obras" / "index.html"
        parser = WorksGalleryParser()
        parser.feed(page.read_text(encoding="utf-8"))

        assert parser.images
        assert len(parser.images) == len(parser.triggers)
        for index, (image, trigger) in enumerate(
            zip(parser.images, parser.triggers, strict=True)
        ):
            assert image["alt"].startswith(alt_prefixes[lang])
            assert image["width"] and int(image["width"]) > 0
            assert image["height"] and int(image["height"]) > 0
            assert image["decoding"] == "async"
            assert image["loading"] == ("eager" if index == 0 else "lazy")

            filename = unquote(image["src"].rsplit("/", 1)[-1])
            thumb_path = (
                build.PROJECT_ROOT / "site" / "assets" / "img" / "obras" / "thumbs" / filename
            )
            full_path = (
                build.PROJECT_ROOT / "site" / "assets" / "img" / "obras" / "full" / filename
            )
            assert thumb_path.is_file()
            assert full_path.is_file()
            assert unquote(trigger["data-img-src"]).endswith(
                f"assets/img/obras/full/{filename}"
            )

            with Image.open(thumb_path) as thumbnail:
                assert (int(image["width"]), int(image["height"])) == thumbnail.size


def test_contact_form_has_accessible_fields_and_submission_feedback(
    tmp_path: Path, monkeypatch
) -> None:
    """Verify localized contact forms expose usable fields and clear status feedback."""
    monkeypatch.setattr(build, "SITE_DIR", tmp_path)
    build.build_site()

    for lang in ("pt", "en", "es"):
        page = tmp_path / ("" if lang == "pt" else lang) / "contato" / "index.html"
        rendered = page.read_text(encoding="utf-8")
        parser = ContactFormParser()
        parser.feed(rendered)

        assert parser.labels >= {
            "contact-name",
            "contact-email",
            "contact-whatsapp",
            "contact-interest",
            "contact-message",
        }
        assert parser.controls["contact-name"]["autocomplete"] == "name"
        assert parser.controls["contact-email"]["autocomplete"] == "email"
        assert parser.controls["contact-email"]["inputmode"] == "email"
        assert parser.controls["contact-whatsapp"]["autocomplete"] == "tel"
        assert parser.controls["contact-whatsapp"]["inputmode"] == "tel"
        assert parser.controls["contact-message"]["rows"] == "7"
        assert parser.controls["contact-message"]["minlength"] == "10"
        assert parser.controls["contact-website"]["autocomplete"] == "off"
        assert parser.controls["contact-website"]["tabindex"] == "-1"
        assert parser.error_attrs["role"] == "alert"
        assert parser.has_privacy_notice
        assert build.UI_STRINGS[lang]["contact_privacy_notice"] in " ".join(
            parser.privacy_parts
        )
        assert 'role="status"' in rendered
        assert 'aria-live="polite"' in rendered
        assert "form.setAttribute('aria-describedby', 'contact-error')" in rendered
        assert "submitBtn.setAttribute('aria-busy', 'true')" in rendered
