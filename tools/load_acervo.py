"""Load and validate records from the acervo spreadsheet."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal
from urllib.parse import quote

from openpyxl import load_workbook  # type: ignore[import-untyped]
from pydantic import BaseModel, Field, field_validator, model_validator

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = PROJECT_ROOT / "site"
DEFAULT_XLSX_PATH = PROJECT_ROOT / "content" / "acervo_cappae.xlsx"

WINDOWS_REPO_PREFIXES = (
    "d:/reposground/personal/sergiocappae-site/",
    "d:\\reposground\\personal\\sergiocappae-site\\",
)

SectionName = Literal[
    "landing", "biografia", "historico", "arte-presente", "obras", "outros"
]
LangCode = Literal["pt", "en", "es"]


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
    """Represent a validated acervo spreadsheet record and its image asset."""

    row_number: int = Field(ge=2)
    section: SectionName
    raw_path: str
    resolved_image_path: Path
    texto_pt: str | None = None
    texto_en: str | None = None
    texto_es: str | None = None

    @field_validator("raw_path")
    @classmethod
    def validate_raw_path(cls, value: str) -> str:
        """Validate and trim the raw spreadsheet file path."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Coluna 'Arquivo' não pode estar vazia.")
        return cleaned

    @field_validator("texto_pt", "texto_en", "texto_es", mode="before")
    @classmethod
    def normalize_text(cls, value: object) -> str | None:
        """Normalize spreadsheet text by trimming and cleaning line breaks."""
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
                f"Linha {self.row_number}: imagem não encontrada no disco -> {self.resolved_image_path}"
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


def load_acervo(
    xlsx_path: Path = DEFAULT_XLSX_PATH,
    project_root: Path = PROJECT_ROOT,
    require_all_translations: bool = False,
) -> list[AcervoItem]:
    """Load, validate, and return records from the acervo spreadsheet."""
    if not xlsx_path.is_file():
        raise FileNotFoundError(f"Planilha não encontrada: {xlsx_path}")

    wb = load_workbook(filename=xlsx_path, read_only=True, data_only=True)
    try:
        sheet_name = "Sheet1" if "Sheet1" in wb.sheetnames else wb.sheetnames[0]
        ws = wb[sheet_name]

        rows_iter = ws.iter_rows(values_only=True)
        header_row = next(rows_iter, None)
        if not header_row:
            raise ValueError("A planilha está vazia.")

        headers = [str(col).strip() if col is not None else "" for col in header_row]
        col_index = {name: idx for idx, name in enumerate(headers)}

        required_cols = ["Arquivo", "texto_pt", "texto_en", "texto_es"]
        missing_cols = [col for col in required_cols if col not in col_index]
        if missing_cols:
            raise ValueError(f"Colunas obrigatórias ausentes na planilha: {missing_cols}")

        items: list[AcervoItem] = []
        for excel_row_num, row_values in enumerate(rows_iter, start=2):
            if row_values is None or all(
                v is None or str(v).strip() == "" for v in row_values
            ):
                continue

            raw_arquivo = row_values[col_index["Arquivo"]]
            if raw_arquivo is None or not str(raw_arquivo).strip():
                raise ValueError(f"Linha {excel_row_num}: coluna 'Arquivo' vazia.")

            raw_path_str = str(raw_arquivo).strip()
            resolved_img = resolve_image_path(raw_path_str, project_root=project_root)
            section = infer_section(resolved_img)

            item = AcervoItem(
                row_number=excel_row_num,
                section=section,
                raw_path=raw_path_str,
                resolved_image_path=resolved_img,
                texto_pt=row_values[col_index["texto_pt"]],
                texto_en=row_values[col_index["texto_en"]],
                texto_es=row_values[col_index["texto_es"]],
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
                    f"Linha {item.row_number} ({item.filename}): "
                    f"idiomas em falta -> {', '.join(item.missing_langs)}"
                )

            items.append(item)
    finally:
        wb.close()

    return items


def group_by_section(items: list[AcervoItem]) -> dict[SectionName, list[AcervoItem]]:
    """Group acervo items by their inferred section."""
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
