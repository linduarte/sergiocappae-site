"""Verify the language switcher on generated pages."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

from tools import build


class LanguageSwitcherParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_switcher = False
        self.in_link = False
        self.nav: dict[str, str | None] = {}
        self.links: list[tuple[dict[str, str | None], str]] = []
        self.separators: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "nav" and attributes.get("class") == "lang-switch":
            self.in_switcher = True
            self.nav = attributes
        elif self.in_switcher and tag == "a":
            self.in_link = True
            self.links.append((attributes, ""))
        elif self.in_switcher and tag == "span":
            self.separators.append(attributes)
        elif self.in_switcher and tag == "img":
            raise AssertionError("The language switcher should not use flag images")

    def handle_data(self, data: str) -> None:
        if self.in_switcher and self.in_link:
            attrs, text = self.links[-1]
            self.links[-1] = (attrs, text + data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self.in_link = False
        elif tag == "nav" and self.in_switcher:
            self.in_switcher = False


def test_language_switcher_on_all_pages(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(build, "SITE_DIR", tmp_path)
    pages = build.build_site()
    languages = {
        "pt": ("Português", "pt-BR", "PT"),
        "en": ("English", "en", "EN"),
        "es": ("Español", "es", "ES"),
    }

    for page in pages:
        relative = page.relative_to(tmp_path).as_posix()
        parts = relative.split("/")
        current = parts.pop(0) if parts[0] in ("en", "es") else "pt"
        subpath = "/".join(parts)
        switcher = LanguageSwitcherParser()
        switcher.feed(page.read_text(encoding="utf-8"))

        assert switcher.nav["aria-label"] == build.UI_STRINGS[current]["lang_label"]
        assert len(switcher.links) == 3
        assert switcher.separators == [{"aria-hidden": "true"}] * 2
        for (target, (name, html_lang, code)), (attrs, text) in zip(
            languages.items(), switcher.links, strict=True
        ):
            assert text == code
            assert attrs["data-lang-choice"] == target
            assert attrs["aria-label"] == name
            assert attrs["lang"] == html_lang
            assert attrs.get("aria-current") == ("page" if target == current else None)
            assert attrs["href"] is not None
            actual_url = urljoin(f"https://example.test/{relative}", attrs["href"])
            prefix = "" if target == "pt" else f"{target}/"
            expected_url = f"https://example.test/{prefix}{subpath}"
            assert actual_url.removesuffix("index.html") == expected_url.removesuffix(
                "index.html"
            )
