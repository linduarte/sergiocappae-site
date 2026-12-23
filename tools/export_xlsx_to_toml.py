"""Exporta dados de uma planilha Excel para arquivo TOML."""

from __future__ import annotations

import argparse
import math
import re
import tomllib
from pathlib import Path
from typing import Any

from openpyxl import load_workbook  # type: ignore[import-untyped]

from tools.load_acervo import LANG_CODES, PAGE_DESCRIPTION_IDS  # type: ignore[import-untyped]


def _clean_cell(value: Any) -> str:
    """Converte valor de célula do Excel para string limpa ou vazio."""
    if value is None:
        return ""
    if isinstance(value, float) and math.isnan(value):
        return ""
    text = str(value).replace("\r\n", "\n").replace("\r", "\n").strip()
    if text.lower() in {"nan", "none", "null"}:
        return ""
    # Colapsa 3 ou mais linhas em branco consecutivas em no máximo 2
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def _toml_escape_basic_string(value: str) -> str:
    """Escapa string simples para TOML."""
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\t", "\\t")
        .replace("\n", "\\n")
    )
    return f'"{escaped}"'


def _toml_multiline_string(value: str) -> str:
    """Formata string multilinha delimitada por três aspas para TOML."""
    # Evita que três aspas duplas dentro do texto fechem o bloco TOML
    safe_value = value.replace('"""', '\\"\\"\\"')
    return f'"""\n{safe_value}\n"""'


def _normalize_headers(raw_headers: list[Any]) -> dict[str, int]:
    """Mapeia nomes normalizados de coluna para o índice (0-based)."""
    mapping: dict[str, int] = {}
    for idx, cell in enumerate(raw_headers):
        if cell is None:
            continue
        key = str(cell).strip().lower()
        key = re.sub(r"[\s\-]+", "_", key)
        if key:
            mapping[key] = idx
    return mapping


def _get_col(row: list[Any], cols: dict[str, int], *candidates: str) -> str:
    """Busca o primeiro nome de coluna disponível entre os candidatos."""
    for name in candidates:
        idx = cols.get(name)
        if idx is not None and idx < len(row):
            val = _clean_cell(row[idx])
            if val:
                return val
    return ""


def export_xlsx_to_toml(
    xlsx_path: Path,
    toml_path: Path,
    sheet_name: str | None = None,
) -> int:
    """Lê a planilha .xlsx e grava o arquivo content/acervo.toml."""
    if not xlsx_path.exists():
        raise FileNotFoundError(f"Planilha não encontrada: {xlsx_path}")

    description_blocks = _load_page_descriptions_blocks(toml_path)
    wb = load_workbook(filename=xlsx_path, data_only=True)
    ws = wb[sheet_name] if sheet_name else wb.active

    rows_iter = ws.iter_rows(values_only=True)
    try:
        header_row = list(next(rows_iter))
    except StopIteration:
        toml_path.parent.mkdir(parents=True, exist_ok=True)
        toml_path.write_text(
            "# Arquivo gerado a partir de planilha vazia\nitems = []\n"
            + ("\n\n" + "\n\n".join(description_blocks) if description_blocks else "")
            + "\n",
            encoding="utf-8",
        )
        return 0

    cols = _normalize_headers(header_row)
    blocks: list[str] = [
        "# Gerado automaticamente a partir de acervo_cappae.xlsx",
        "# Revise os textos em PT, EN e ES e mantenha os parágrafos separados por linha em branco.",
        "",
        *description_blocks,
    ]

    exported_count = 0
    for row_vals in rows_iter:
        row = list(row_vals)
        if not any(_clean_cell(c) for c in row):
            continue

        section = _get_col(row, cols, "section", "secao", "seção", "categoria")
        image = _get_col(row, cols, "image", "imagem", "img", "arquivo", "path")
        slug = _get_col(row, cols, "slug", "id", "codigo", "código")
        titulo_pt = _get_col(row, cols, "titulo_pt", "título_pt", "title_pt", "titulo")
        titulo_en = _get_col(row, cols, "titulo_en", "title_en")
        titulo_es = _get_col(row, cols, "titulo_es", "title_es")
        texto_pt = _get_col(
            row,
            cols,
            "texto_pt",
            "biografia_pt",
            "historico_pt",
            "histórico_pt",
            "descricao_pt",
            "descrição_pt",
            "pt",
        )
        texto_en = _get_col(
            row,
            cols,
            "texto_en",
            "biografia_en",
            "historico_en",
            "histórico_en",
            "descricao_en",
            "descrição_en",
            "en",
        )
        texto_es = _get_col(
            row,
            cols,
            "texto_es",
            "biografia_es",
            "historico_es",
            "histórico_es",
            "descricao_es",
            "descrição_es",
            "es",
        )

        # Ignora linhas totalmente vazias nos campos relevantes
        if not any([section, image, slug, titulo_pt, texto_pt, texto_en, texto_es]):
            continue

        lines: list[str] = ["[[items]]"]
        if section:
            lines.append(f"section = {_toml_escape_basic_string(section)}")
        if slug:
            lines.append(f"slug = {_toml_escape_basic_string(slug)}")
        if image:
            lines.append(f"image = {_toml_escape_basic_string(image)}")

        if titulo_pt:
            lines.append(f"titulo_pt = {_toml_escape_basic_string(titulo_pt)}")
        if titulo_en:
            lines.append(f"titulo_en = {_toml_escape_basic_string(titulo_en)}")
        if titulo_es:
            lines.append(f"titulo_es = {_toml_escape_basic_string(titulo_es)}")

        if texto_pt:
            lines.append(f"texto_pt = {_toml_multiline_string(texto_pt)}")
        if texto_en:
            lines.append(f"texto_en = {_toml_multiline_string(texto_en)}")
        if texto_es:
            lines.append(f"texto_es = {_toml_multiline_string(texto_es)}")

        # Se houver colunas extras não mapeadas acima, preserva como comentário para conferência
        extra_notes: list[str] = []
        for col_name, idx in cols.items():
            if idx < len(row) and col_name not in {
                "section",
                "secao",
                "seção",
                "categoria",
                "image",
                "imagem",
                "img",
                "arquivo",
                "path",
                "slug",
                "id",
                "codigo",
                "código",
                "titulo_pt",
                "título_pt",
                "title_pt",
                "titulo",
                "titulo_en",
                "title_en",
                "titulo_es",
                "title_es",
                "texto_pt",
                "biografia_pt",
                "historico_pt",
                "histórico_pt",
                "descricao_pt",
                "descrição_pt",
                "pt",
                "texto_en",
                "biografia_en",
                "historico_en",
                "histórico_en",
                "descricao_en",
                "descrição_en",
                "en",
                "texto_es",
                "biografia_es",
                "historico_es",
                "histórico_es",
                "descricao_es",
                "descrição_es",
                "es",
            }:
                val = _clean_cell(row[idx])
                if val:
                    single_line = val.replace("\n", " / ")
                    extra_notes.append(f"# extra.{col_name}: {single_line}")

        if extra_notes:
            lines.extend(extra_notes)

        blocks.append("\n".join(lines))
        exported_count += 1

    toml_path.parent.mkdir(parents=True, exist_ok=True)
    toml_path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    return exported_count


def _load_page_descriptions_blocks(toml_path: Path) -> list[str]:
    """Preserve page descriptions when rewriting the spreadsheet-generated TOML."""
    if not toml_path.is_file():
        return []

    with toml_path.open("rb") as fh:
        data = tomllib.load(fh)

    raw_descriptions = data.get("page_descriptions")
    if raw_descriptions is None:
        return []
    if not isinstance(raw_descriptions, dict):
        raise ValueError("'page_descriptions' deve ser uma tabela TOML.")

    blocks: list[str] = []
    for lang in LANG_CODES:
        raw_language = raw_descriptions.get(lang)
        if raw_language is None:
            continue
        if not isinstance(raw_language, dict):
            raise ValueError(f"'page_descriptions.{lang}' deve ser uma tabela TOML.")

        lines = [f"[page_descriptions.{lang}]"]
        for page_id in PAGE_DESCRIPTION_IDS:
            description = raw_language.get(page_id)
            if description is None:
                continue
            if not isinstance(description, str):
                raise ValueError(
                    f"'page_descriptions.{lang}.{page_id}' deve ser texto."
                )
            lines.append(f"{page_id} = {_toml_escape_basic_string(description)}")
        blocks.append("\n".join(lines))
    return blocks


def main() -> None:
    """Processa argumentos da linha de comando e exporta a planilha."""
    parser = argparse.ArgumentParser(
        description="Exporta acervo_cappae.xlsx para content/acervo.toml"
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("acervo_cappae.xlsx"),
        help="Caminho do .xlsx",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("content/acervo.toml"),
        help="Caminho do .toml de saída",
    )
    parser.add_argument(
        "--sheet",
        type=str,
        default=None,
        help="Nome da aba (opcional; padrão é a aba ativa)",
    )
    args = parser.parse_args()

    total = export_xlsx_to_toml(args.input, args.output, args.sheet)
    print(f"Exportados {total} itens para {args.output}")


if __name__ == "__main__":
    main()
