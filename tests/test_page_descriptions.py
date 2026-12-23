"""Tests for localized page descriptions stored in the archive TOML."""

import tomllib
from pathlib import Path

from openpyxl import Workbook

from tools.export_xlsx_to_toml import export_xlsx_to_toml
from tools.load_acervo import load_page_descriptions


def test_loads_localized_page_descriptions() -> None:
    descriptions = load_page_descriptions()

    assert descriptions["pt"]["index"] == (
        "Acervo de Sergio Cappae: obras, biografia, exposições e projetos de arte."
    )
    assert descriptions["en"]["contato"] == (
        "Get in touch about Sergio Cappae's archive, artworks, and exhibitions."
    )
    assert descriptions["es"]["arte-presente"] == (
        "Conozca el proyecto Arte + Presente de Sergio Cappae."
    )


def test_xlsx_export_preserves_page_descriptions(tmp_path: Path) -> None:
    toml_path = tmp_path / "acervo.toml"
    toml_path.write_text(
        '[page_descriptions.pt]\nindex = "Descrição mantida"\n',
        encoding="utf-8",
    )
    workbook_path = tmp_path / "archive.xlsx"
    workbook = Workbook()
    workbook.active.append(["image"])
    workbook.save(workbook_path)

    export_xlsx_to_toml(workbook_path, toml_path)
    with toml_path.open("rb") as file:
        exported = tomllib.load(file)

    assert exported["page_descriptions"]["pt"]["index"] == "Descrição mantida"
