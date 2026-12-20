"""Test the head elements of generated HTML pages."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image

from tools import build


class HeadParser(HTMLParser):
    """Collect head elements from generated HTML pages."""

    def __init__(self) -> None:
        super().__init__()
        self.in_head = False
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "head":
            self.in_head = True
        elif self.in_head:
            self.tags.append((tag, dict(attrs)))

    def handle_endtag(self, tag: str) -> None:
        if tag == "head":
            self.in_head = False


def test_generated_page_heads(tmp_path: Path, monkeypatch) -> None:
    """Verify generated pages include the required head metadata and assets."""
    asset_dir = build.SITE_DIR
    monkeypatch.setattr(build, "SITE_DIR", tmp_path)
    pages = build.build_site()

    assert len(pages) == 18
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

        assert meta["description"]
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
        assert (asset_dir / page.relative_to(tmp_path).parent / links["icon"]).is_file()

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
