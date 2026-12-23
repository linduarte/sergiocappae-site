"""Load and validate records from the acervo TOML file."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import Any, Literal
from urllib.parse import quote

from pydantic import BaseModel, Field, field_validator, model_validator

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = PROJECT_ROOT / "site"
DEFAULT_TOML_PATH = PROJECT_ROOT / "content" / "acervo.toml"

WINDOWS_REPO_PREFIXES = (
    "d:/reposground/personal/sergiocappae-site/",
    "d:\\reposground\\personal\\sergiocappae-site\\",
)

SectionName = Literal[
    "landing", "biografia", "historico", "arte-presente", "obras", "outros"
]
LangCode = Literal["pt", "en", "es"]
LANG_CODES: tuple[LangCode, ...] = ("pt", "en", "es")
PAGE_DESCRIPTION_IDS = (
    "index",
    "obras",
    "biografia",
    "historico",
    "arte-presente",
    "contato",
)


def _normalize_raw_path(raw_file_value: str) -> str:
    """Normalize Windows drive prefixes, slashes, and leading site/ segments."""
    cleaned = raw_file_value.strip().replace("\\", "/")
    lowered = cleaned.lower()
    for prefix in WINDOWS_REPO_PREFIXES:
        norm_prefix = prefix.replace("\\", "/").lower()
        if lowered.startswith(norm_prefix):
            cleaned = cleaned[len(norm_prefix) :]
            break

    cleaned = cleaned.lstrip("/")
    if cleaned.lower().startswith("site/"):
        cleaned = cleaned[len("site/") :]

    return cleaned.lstrip("/")


def resolve_image_path(
    raw_file_value: str,
    project_root: Path = PROJECT_ROOT,
) -> Path:
    """Resolve an image path relative to <project_root>/site across OSes."""
    normalized = _normalize_raw_path(raw_file_value)
    candidate = Path(normalized)
    if candidate.is_absolute():
        return candidate.resolve()

    site_root = (project_root / "site").resolve()
    return (site_root / candidate).resolve()


class AcervoItem(BaseModel):
    """Represent a validated acervo record and its image asset."""

    row_number: int = Field(ge=1)
    section: SectionName
    raw_path: str
    resolved_image_path: Path
    texto_pt: str | None = None
    texto_en: str | None = None
    texto_es: str | None = None

    @field_validator("raw_path")
    @classmethod
    def validate_raw_path(cls, value: str) -> str:
        """Validate and trim the raw file path."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Campo 'image' (ou 'arquivo') não pode estar vazio.")
        return cleaned

    @field_validator("texto_pt", "texto_en", "texto_es", mode="before")
    @classmethod
    def normalize_text(cls, value: object) -> str | None:
        """Normalize text by trimming and cleaning line breaks."""
        if value is None:
            return None
        text = str(value).strip()
        if not text or text.lower() == "nan":
            return None
        text = re.sub(r"\r\n?", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text

    @model_validator(mode="after")
    def validate_image_exists(self) -> AcervoItem:
        """Validate that the resolved image path exists on disk."""
        if not self.resolved_image_path.is_file():
            raise ValueError(
                f"Item #{self.row_number}: imagem não encontrada no disco -> {self.resolved_image_path}"
            )
        return self

    @property
    def filename(self) -> str:
        """Return the resolved image filename."""
        return self.resolved_image_path.name

    @property
    def rel_path(self) -> str:
        """Return the image path relative to site/ (or project root fallback)."""
        for base in (SITE_DIR.resolve(), PROJECT_ROOT.resolve()):
            try:
                return self.resolved_image_path.relative_to(base).as_posix()
            except ValueError:
                continue
        return self.resolved_image_path.as_posix()

    @property
    def url_path(self) -> str:
        """Return the site-relative image path without a leading slash."""
        parts = [quote(part) for part in Path(self.rel_path).parts]
        return "/".join(parts).lstrip("/")

    @property
    def is_complete_i18n(self) -> bool:
        """Return whether translations are available in all supported languages."""
        return bool(self.texto_pt and self.texto_en and self.texto_es)

    @property
    def missing_langs(self) -> list[str]:
        """Return the language codes that do not have translated text."""
        missing: list[str] = []
        if not self.texto_pt:
            missing.append("pt")
        if not self.texto_en:
            missing.append("en")
        if not self.texto_es:
            missing.append("es")
        return missing

    def paragraphs(self, lang: LangCode) -> list[str]:
        """Return the text for the requested language as paragraphs."""
        raw = getattr(self, f"texto_{lang}")
        if not raw:
            return []
        return [p.strip() for p in re.split(r"\n\s*\n", raw) if p.strip()]


def infer_section(resolved_path: Path) -> SectionName:
    """Infer the archive section from the resolved image path."""
    normalized_name = re.sub(r"\s+", " ", resolved_path.name.strip().lower())
    if normalized_name == "pag 00.webp":
        return "landing"

    parts_lower = {part.lower() for part in resolved_path.parts}
    for candidate_section in ("biografia", "historico", "arte-presente", "obras"):
        if candidate_section in parts_lower:
            return candidate_section  # type: ignore[return-value]
    return "outros"


def _extract_raw_path(entry: dict[str, Any], item_index: int) -> str:
    """Extract image path from a TOML [[items]] table."""
    for key in ("image", "arquivo", "raw_path"):
        val = entry.get(key)
        if val is not None and str(val).strip():
            return str(val).strip()
    raise ValueError(f"Item #{item_index}: campo 'image' (ou 'arquivo') vazio ou ausente.")


def load_acervo(
    toml_path: Path = DEFAULT_TOML_PATH,
    project_root: Path = PROJECT_ROOT,
    require_all_translations: bool = False,
) -> list[AcervoItem]:
    """Load, validate, and return records from the acervo TOML file."""
    if not toml_path.is_file():
        raise FileNotFoundError(f"Ficheiro TOML não encontrado: {toml_path}")

    with toml_path.open("rb") as fh:
        data = tomllib.load(fh)

    raw_items = data.get("items")
    if not isinstance(raw_items, list):
        raise ValueError("O ficheiro TOML deve conter uma lista de tabelas [[items]].")

    items: list[AcervoItem] = []
    for idx, entry in enumerate(raw_items, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"Item #{idx} em acervo.toml deve ser uma tabela.")

        raw_path_str = _extract_raw_path(entry, idx)
        resolved_img = resolve_image_path(raw_path_str, project_root=project_root)

        declared_section = str(entry.get("section") or "").strip().lower()
        section: SectionName = (
            declared_section  # type: ignore[assignment]
            if declared_section in {
                "landing",
                "biografia",
                "historico",
                "arte-presente",
                "obras",
                "outros",
            }
            else infer_section(resolved_img)
        )

        item = AcervoItem(
            row_number=idx,
            section=section,
            raw_path=raw_path_str,
            resolved_image_path=resolved_img,
            texto_pt=entry.get("texto_pt"),
            texto_en=entry.get("texto_en"),
            texto_es=entry.get("texto_es"),
        )

        is_landing_image_only = (
            item.section == "landing" and not item.is_complete_i18n
        )
        if (
            require_all_translations
            and not is_landing_image_only
            and not item.is_complete_i18n
        ):
            raise ValueError(
                f"Item #{item.row_number} ({item.filename}): "
                f"idiomas em falta -> {', '.join(item.missing_langs)}"
            )

        items.append(item)

    return items


def load_page_descriptions(
    toml_path: Path = DEFAULT_TOML_PATH,
) -> dict[LangCode, dict[str, str]]:
    """Load and validate page descriptions from the acervo TOML file."""
    if not toml_path.is_file():
        raise FileNotFoundError(f"Ficheiro TOML não encontrado: {toml_path}")

    with toml_path.open("rb") as fh:
        data = tomllib.load(fh)

    raw_descriptions = data.get("page_descriptions")
    if not isinstance(raw_descriptions, dict):
        raise ValueError("O ficheiro TOML deve conter [page_descriptions.<idioma>].")

    descriptions: dict[LangCode, dict[str, str]] = {}
    for lang in LANG_CODES:
        raw_language = raw_descriptions.get(lang)
        if not isinstance(raw_language, dict):
            raise ValueError(
                f"O ficheiro TOML deve conter [page_descriptions.{lang}]."
            )

        language_descriptions: dict[str, str] = {}
        for page_id in PAGE_DESCRIPTION_IDS:
            description = raw_language.get(page_id)
            if not isinstance(description, str) or not description.strip():
                raise ValueError(
                    f"Descrição ausente ou inválida: "
                    f"[page_descriptions.{lang}].{page_id}."
                )
            language_descriptions[page_id] = description.strip()
        descriptions[lang] = language_descriptions

    return descriptions


def group_by_section(items: list[AcervoItem]) -> dict[SectionName, list[AcervoItem]]:
    """Group acervo items by their section."""
    grouped: dict[SectionName, list[AcervoItem]] = {
        "landing": [],
        "biografia": [],
        "historico": [],
        "arte-presente": [],
        "obras": [],
        "outros": [],
    }
    for item in items:
        grouped[item.section].append(item)
    return grouped


def main() -> None:
    """Load and print the validation summary for all acervo records."""
    items = load_acervo(require_all_translations=False)
    grouped = group_by_section(items)
    complete_count = sum(1 for item in items if item.is_complete_i18n)

    print(
        f"Total de registos validados: {len(items)} | Completos (PT/EN/ES): {complete_count}"
    )
    for section, section_items in grouped.items():
        if not section_items:
            continue
        print(f"\n[{section}] ({len(section_items)})")
        for item in section_items:
            if item.section == "landing" and not item.is_complete_i18n:
                status = "OK (imagem landing page / sem texto)"
            elif item.is_complete_i18n:
                status = "OK (PT/EN/ES)"
            else:
                status = f"Pendente: {', '.join(item.missing_langs)}"
            print(f"  - {item.filename:14s} -> {status} | url: {item.url_path}")


if __name__ == "__main__":
    main()