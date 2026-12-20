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
        self.label = ""
        self.in_label = False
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
            if attributes.get("class") == "lang-switch__label":
                self.in_label = True
            else:
                self.separators.append(attributes)
        elif self.in_switcher and tag == "img":
            raise AssertionError("The language switcher should not use flag images")

    def handle_data(self, data: str) -> None:
        if self.in_switcher and self.in_label:
            self.label += data
        elif self.in_switcher and self.in_link:
            attrs, text = self.links[-1]
            self.links[-1] = (attrs, text + data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self.in_link = False
        elif tag == "span":
            self.in_label = False
        elif tag == "nav" and self.in_switcher:
            self.in_switcher = False


class NavigationAccessibilityParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.navs: dict[str, dict[str, object]] = {}
        self.current_nav: str | None = None
        self.toggle: dict[str, str | None] = {}
        self.brand: dict[str, str | None] = {}
        self.skip_link_attrs: dict[str, str | None] = {}
        self.skip_link_text = ""
        self.in_skip_link = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        classes = set((attributes.get("class") or "").split())

        if tag == "nav" and "site-nav--desktop" in classes:
            self.current_nav = "desktop"
            self.navs[self.current_nav] = {"attributes": attributes, "links": []}
        elif tag == "nav" and "mobile-drawer" in classes:
            self.current_nav = "mobile"
            self.navs[self.current_nav] = {"attributes": attributes, "links": []}
        elif tag == "button" and "nav-toggle" in classes:
            self.toggle = attributes
        elif tag == "a" and "brand" in classes:
            self.brand = attributes
        elif tag == "a" and "skip-link" in classes:
            self.skip_link_attrs = attributes
            self.in_skip_link = True
        elif tag == "a" and self.current_nav:
            links = self.navs[self.current_nav]["links"]
            links.append(attributes)

    def handle_data(self, data: str) -> None:
        if self.in_skip_link:
            self.skip_link_text += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self.in_skip_link = False
        elif tag == "nav" and self.current_nav:
            self.current_nav = None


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
        assert switcher.label.strip() == build.UI_STRINGS[current]["lang_label"]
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


def test_navigation_accessibility_on_all_pages(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(build, "SITE_DIR", tmp_path)
    pages = build.build_site()

    for page in pages:
        relative = page.relative_to(tmp_path).as_posix()
        parts = relative.split("/")
        lang = parts.pop(0) if parts[0] in ("en", "es") else "pt"
        current_page = parts[0].removesuffix(".html") if len(parts) == 1 else parts[0]
        if current_page == "index":
            current_page = ""

        parser = NavigationAccessibilityParser()
        parser.feed(page.read_text(encoding="utf-8"))
        mobile = parser.navs["mobile"]
        mobile_attrs = mobile["attributes"]

        assert parser.skip_link_attrs["href"] == "#main-content"
        assert parser.skip_link_text.strip() == build.UI_STRINGS[lang]["skip_to_content"]
        assert parser.toggle["aria-controls"] == "mobile-nav"
        assert parser.toggle["aria-expanded"] == "false"
        assert parser.toggle["data-open-label"] == build.UI_STRINGS[lang]["open_menu"]
        assert parser.toggle["data-close-label"] == build.UI_STRINGS[lang]["close_menu"]
        assert mobile_attrs["id"] == "mobile-nav"
        assert "hidden" in mobile_attrs
        assert "popover" not in mobile_attrs

        for nav_name in ("desktop", "mobile"):
            nav = parser.navs[nav_name]
            nav_attrs = nav["attributes"]
            assert nav_attrs["aria-label"] == build.UI_STRINGS[lang]["nav_label"]
            links = nav["links"]
            assert len(links) == 5
            current_links = [
                attrs for attrs in links if attrs.get("aria-current") == "page"
            ]
            if current_page and current_page != "404":
                assert len(current_links) == 1
                assert current_links[0]["href"].endswith(
                    f"{current_page}/index.html"
                )
            else:
                assert current_links == []

        assert parser.brand.get("aria-current") == (
            "page" if not current_page else None
        )
