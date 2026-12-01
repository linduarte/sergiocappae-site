"""Load and validate records from the acervo spreadsheet."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

from openpyxl import load_workbook  # type: ignore[import-untyped]
from pydantic import BaseModel, Field, field_validator, model_validator

PROJECT_ROOT = Path(r"D:\reposground\personal\sergiocappae-site")
DEFAULT_XLSX_PATH = PROJECT_ROOT / "content" / "acervo_cappae.xlsx"


class AcervoItem(BaseModel):
    """Validated record loaded from the acervo spreadsheet."""

    row_number: int = Field(ge=2)
    section: Literal["biografia", "historico", "outros"]
    raw_path: str
    resolved_image_path: Path
    texto_pt: str | None = None
    texto_en: str | None = None
    texto_es: str | None = None

    @field_validator("raw_path")
    @classmethod
    def validate_raw_path(cls, value: str) -> str:
        """Validate and normalize the spreadsheet file path."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Coluna 'Arquivo' não pode estar vazia.")
        return cleaned

    @field_validator("texto_pt", "texto_en", "texto_es", mode="before")
    @classmethod
    def normalize_text(cls, value: object) -> str | None:
        """Normalize spreadsheet text and return None for blank values."""
        if value is None:
            return None
        text = str(value).strip()
        if not text or text.lower() == "nan":
            return None
        # Normaliza quebras de linha Windows/Mac para '\n'
        text = re.sub(r"\r\n?", "\n", text)
        # Colapsa excesso de linhas em branco consecutivas
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text

    @model_validator(mode="after")
    def validate_image_exists(self) -> AcervoItem:
        """Validate that the referenced image exists on disk."""
        if not self.resolved_image_path.is_file():
            raise ValueError(
                f"Linha {self.row_number}: imagem não encontrada no disco -> {self.resolved_image_path}"
            )
        return self

    @property
    def is_complete_i18n(self) -> bool:
        """Return whether Portuguese, English, and Spanish text are present."""
        return bool(self.texto_pt and self.texto_en and self.texto_es)

    @property
    def missing_langs(self) -> list[str]:
        """Return language codes for translations that are missing."""
        missing: list[str] = []
        if not self.texto_pt:
            missing.append("pt")
        if not self.texto_en:
            missing.append("en")
        if not self.texto_es:
            missing.append("es")
        return missing

    def paragraphs(self, lang: Literal["pt", "en", "es"]) -> list[str]:
        """Return the non-empty paragraphs for the requested language."""
        raw = getattr(self, f"texto_{lang}")
        if not raw:
            return []
        return [p.strip() for p in re.split(r"\n\s*\n", raw) if p.strip()]


def resolve_image_path(raw_file_value: str, project_root: Path = PROJECT_ROOT) -> Path:
    """Resolve an image path relative to the project root when needed."""
    candidate = Path(raw_file_value.strip())
    if candidate.is_absolute():
        return candidate
    return (project_root / candidate).resolve()


def infer_section(resolved_path: Path) -> Literal["biografia", "historico", "outros"]:
    """Infer the acervo section from the resolved image path."""
    parts_lower = {part.lower() for part in resolved_path.parts}
    if "biografia" in parts_lower:
        return "biografia"
    if "historico" in parts_lower:
        return "historico"
    return "outros"


def _get_column_index(header_row: tuple[object, ...]) -> dict[str, int]:
    headers = [str(col).strip() if col is not None else "" for col in header_row]
    col_index = {name: idx for idx, name in enumerate(headers)}
    required_cols = ["Arquivo", "texto_pt", "texto_en", "texto_es"]
    missing_cols = [col for col in required_cols if col not in col_index]
    if missing_cols:
        raise ValueError(f"Colunas obrigatórias ausentes na planilha: {missing_cols}")
    return col_index


def _parse_acervo_row(
    row_values: tuple[object, ...],
    excel_row_num: int,
    col_index: dict[str, int],
    project_root: Path,
    require_all_translations: bool,
) -> AcervoItem | None:
    if all(v is None or str(v).strip() == "" for v in row_values):
        return None

    raw_arquivo = row_values[col_index["Arquivo"]]
    if raw_arquivo is None or not str(raw_arquivo).strip():
        raise ValueError(f"Linha {excel_row_num}: coluna 'Arquivo' vazia.")

    raw_path_str = str(raw_arquivo).strip()
    resolved_img = resolve_image_path(raw_path_str, project_root=project_root)
    item = AcervoItem(
        row_number=excel_row_num,
        section=infer_section(resolved_img),
        raw_path=raw_path_str,
        resolved_image_path=resolved_img,
        texto_pt=AcervoItem.normalize_text(row_values[col_index["texto_pt"]]),
        texto_en=AcervoItem.normalize_text(row_values[col_index["texto_en"]]),
        texto_es=AcervoItem.normalize_text(row_values[col_index["texto_es"]]),
    )

    if require_all_translations and not item.is_complete_i18n:
        raise ValueError(
            f"Linha {item.row_number} ({item.resolved_image_path.name}): "
            f"idiomas em falta -> {', '.join(item.missing_langs)}"
        )
    return item


def load_acervo(
    xlsx_path: Path = DEFAULT_XLSX_PATH,
    project_root: Path = PROJECT_ROOT,
    require_all_translations: bool = False,
) -> list[AcervoItem]:
    """Load, validate, and return acervo records from an Excel workbook."""
    if not xlsx_path.is_file():
        raise FileNotFoundError(f"Planilha não encontrada: {xlsx_path}")

    wb = load_workbook(filename=xlsx_path, read_only=True, data_only=True)
    try:
        sheet_name = "Sheet1" if "Sheet1" in wb.sheetnames else wb.sheetnames[0]
        rows_iter = wb[sheet_name].iter_rows(values_only=True)
        header_row = next(rows_iter, None)
        if not header_row:
            raise ValueError("A planilha está vazia.")

        col_index = _get_column_index(header_row)
        return [
            item
            for excel_row_num, row_values in enumerate(rows_iter, start=2)
            if (
                item := _parse_acervo_row(
                    row_values,
                    excel_row_num,
                    col_index,
                    project_root,
                    require_all_translations,
                )
            )
            is not None
        ]
    finally:
        wb.close()


def main() -> None:
    """Load and report the validation status of all acervo records."""
    items = load_acervo(require_all_translations=False)
    complete_count = sum(1 for item in items if item.is_complete_i18n)
    print(
        f"Total de registos validados: {len(items)} | Completos (PT/EN/ES): {complete_count}"
    )

    for item in items:
        status = (
            "OK (PT/EN/ES)"
            if item.is_complete_i18n
            else f"Pendente: {', '.join(item.missing_langs)}"
        )
        print(f"  [{item.section:9s}] {item.resolved_image_path.name:14s} -> {status}")


if __name__ == "__main__":
    main()
