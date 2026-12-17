"""
Consulta planilhas de contatos/leads no Google Drive e gera relatório em Markdown.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
from pathlib import Path

from google.auth.transport.requests import Request  # type: ignore[import-not-found,import-untyped]
from google.oauth2.credentials import Credentials  # type: ignore[import-not-found,import-untyped]
from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore[import-not-found,import-untyped]
from googleapiclient.discovery import build  # type: ignore[import-not-found,import-untyped]

SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/spreadsheets.readonly",
]

DEFAULT_SECRETS_DIR = Path.home() / ".secrets" / "sergiocappae"
DEFAULT_CLIENT_SECRET = DEFAULT_SECRETS_DIR / "client_secret.json"
DEFAULT_TOKEN = DEFAULT_SECRETS_DIR / "token.json"
DEFAULT_OUT_DIR = Path("reports")
MIME_SPREADSHEET = "application/vnd.google-apps.spreadsheet"


def autenticar_servicos(client_secret: Path, token_path: Path):
    """Autentica via OAuth local e retorna os serviços Drive v3 e Sheets v4."""
    if not client_secret.exists():
        raise FileNotFoundError(
            f"Arquivo de credenciais OAuth não encontrado em: {client_secret}\n"
            "Mova o JSON baixado do Google Cloud Console para esse caminho ou use --credentials."
        )

    creds: Credentials | None = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES)
            creds = flow.run_local_server(port=0)

        assert creds is not None
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json(), encoding="utf-8")

    assert creds is not None
    drive_service = build("drive", "v3", credentials=creds)
    sheets_service = build("sheets", "v4", credentials=creds)
    return drive_service, sheets_service


def listar_arquivos_drive(
    drive_service,
    folder_id: str | None = None,
    name_contains: str | None = None,
) -> list[dict]:
    """Lista arquivos no Google Drive com filtros opcionais."""
    filtros = ["trashed = false"]
    if folder_id:
        filtros.append(f"'{folder_id}' in parents")
    if name_contains:
        termo = name_contains.replace("'", "\\'")
        filtros.append(f"name contains '{termo}'")

    query = " and ".join(filtros)
    arquivos: list[dict] = []
    page_token: str | None = None

    while True:
        resp = (
            drive_service.files()
            .list(
                q=query,
                pageSize=100,
                fields="nextPageToken, files(id, name, mimeType, modifiedTime, webViewLink)",
                orderBy="modifiedTime desc",
                pageToken=page_token,
            )
            .execute()
        )
        arquivos.extend(resp.get("files", []))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    return arquivos


def ler_abas_planilha(sheets_service, spreadsheet_id: str) -> list[dict]:
    """Lê os títulos das abas e os valores de cada aba de uma planilha Google Sheets."""
    meta = (
        sheets_service.spreadsheets()
        .get(spreadsheetId=spreadsheet_id, fields="sheets.properties.title")
        .execute()
    )
    titulos = [
        s["properties"]["title"]
        for s in meta.get("sheets", [])
        if s.get("properties", {}).get("title")
    ]

    abas: list[dict] = []
    for titulo in titulos:
        aba_escaped = titulo.replace("'", "''")
        range_name = f"'{aba_escaped}'!A:Z"
        resp = (
            sheets_service.spreadsheets()
            .values()
            .get(spreadsheetId=spreadsheet_id, range=range_name)
            .execute()
        )
        abas.append({"titulo": titulo, "linhas": resp.get("values", [])})

    return abas


def _escapar_md(valor: str) -> str:
    return valor.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def _normalizar_rotulo(valor: str) -> str:
    return " ".join(valor.strip().split())


def resumir_leads(
    arquivos: list[dict],
    planilhas_dados: dict[str, list[dict]],
) -> dict:
    """Consolida total de leads, interesse e idioma a partir das linhas das planilhas."""
    total_leads = 0
    interesse_counts: Counter[str] = Counter()
    interesse_display: dict[str, Counter[str]] = {}
    idioma_counts: Counter[str] = Counter()

    for item in arquivos:
        file_id = item.get("id", "")
        if item.get("mimeType") != MIME_SPREADSHEET or file_id not in planilhas_dados:
            continue

        for aba in planilhas_dados[file_id]:
            valores = aba["linhas"]
            if len(valores) <= 1:
                continue

            cabecalho = [_normalizar_rotulo(col).lower() for col in valores[0]]
            idx_interesse = (
                cabecalho.index("interesse") if "interesse" in cabecalho else None
            )
            idx_idioma = cabecalho.index("idioma") if "idioma" in cabecalho else None

            for linha in valores[1:]:
                if not any(_normalizar_rotulo(str(c)) for c in linha):
                    continue

                total_leads += 1

                bruto_interesse = (
                    _normalizar_rotulo(str(linha[idx_interesse]))
                    if idx_interesse is not None and idx_interesse < len(linha)
                    else ""
                )
                if bruto_interesse:
                    chave_interesse = bruto_interesse.lower()
                    interesse_counts[chave_interesse] += 1
                    interesse_display.setdefault(chave_interesse, Counter())[
                        bruto_interesse
                    ] += 1
                else:
                    interesse_counts["__vazio__"] += 1

                bruto_idioma = (
                    _normalizar_rotulo(str(linha[idx_idioma])).lower()
                    if idx_idioma is not None and idx_idioma < len(linha)
                    else ""
                )
                idioma_counts[bruto_idioma if bruto_idioma else "__vazio__"] += 1

    por_interesse: list[tuple[str, int]] = []
    for chave, qtd in interesse_counts.most_common():
        rotulo = (
            "(Não informado)"
            if chave == "__vazio__"
            else interesse_display[chave].most_common(1)[0][0]
        )
        por_interesse.append((rotulo, qtd))

    por_idioma: list[tuple[str, int]] = [
        ("(Não informado)" if chave == "__vazio__" else chave, qtd)
        for chave, qtd in idioma_counts.most_common()
    ]

    return {
        "total_leads": total_leads,
        "por_interesse": por_interesse,
        "por_idioma": por_idioma,
    }


def gerar_markdown(
    arquivos: list[dict],
    planilhas_dados: dict[str, list[dict]],
    out_path: Path,
) -> None:
    """Gera o relatório consolidado em Markdown."""
    gerado_em = datetime.now().strftime("%Y-%m-%d %H:%M")
    resumo = resumir_leads(arquivos, planilhas_dados)

    linhas_md = [
        "# Relatório de Registros — Sergio Cappae",
        "",
        f"- **Gerado em:** {gerado_em}",
        f"- **Total de arquivos encontrados:** {len(arquivos)}",
        f"- **Total de contatos/leads:** {resumo['total_leads']}",
        "",
        "## Resumo Executivo",
        "",
        "### Por Interesse",
        "",
        "| Interesse | Quantidade |",
        "| --- | --- |",
    ]

    if resumo["por_interesse"]:
        for rotulo, qtd in resumo["por_interesse"]:
            linhas_md.append(f"| {_escapar_md(rotulo)} | {qtd} |")
    else:
        linhas_md.append("| _Sem registros_ | 0 |")

    linhas_md.extend(
        [
            "",
            "### Por Idioma",
            "",
            "| Idioma | Quantidade |",
            "| --- | --- |",
        ]
    )

    if resumo["por_idioma"]:
        for rotulo, qtd in resumo["por_idioma"]:
            linhas_md.append(f"| {_escapar_md(rotulo)} | {qtd} |")
    else:
        linhas_md.append("| _Sem registros_ | 0 |")

    linhas_md.extend(
        [
            "",
            "## Arquivos no Google Drive",
            "",
            "| Nome | Modificado em | Tipo | Link |",
            "| --- | --- | --- | --- |",
        ]
    )

    for item in arquivos:
        nome = _escapar_md(item.get("name", "-"))
        modificado = item.get("modifiedTime", "-")[:16].replace("T", " ")
        mime = _escapar_md(item.get("mimeType", "-"))
        link = item.get("webViewLink", "")
        link_md = f"[Abrir]({link})" if link else "-"
        linhas_md.append(f"| {nome} | {modificado} | `{mime}` | {link_md} |")

    for item in arquivos:
        file_id = item.get("id", "")
        if item.get("mimeType") != MIME_SPREADSHEET or file_id not in planilhas_dados:
            continue

        linhas_md.extend(["", f"## Conteúdo: {_escapar_md(item.get('name', file_id))}"])
        for aba in planilhas_dados[file_id]:
            linhas_md.extend(["", f"### Aba: {_escapar_md(aba['titulo'])}"])
            valores = aba["linhas"]
            if not valores:
                linhas_md.append("_Sem registros nesta aba._")
                continue

            cabecalho = [
                _escapar_md(c) or f"Col {i + 1}" for i, c in enumerate(valores[0])
            ]
            num_cols = len(cabecalho)
            linhas_md.append("| " + " | ".join(cabecalho) + " |")
            linhas_md.append("| " + " | ".join(["---"] * num_cols) + " |")

            for linha in valores[1:]:
                celulas = [
                    _escapar_md(linha[i]) if i < len(linha) else ""
                    for i in range(num_cols)
                ]
                linhas_md.append("| " + " | ".join(celulas) + " |")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(linhas_md) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    """Interpreta os argumentos da linha de comando do script."""
    parser = argparse.ArgumentParser(
        description="Consulta registros no Google Drive e gera relatório em Markdown."
    )
    parser.add_argument("--credentials", type=Path, default=DEFAULT_CLIENT_SECRET)
    parser.add_argument("--token", type=Path, default=DEFAULT_TOKEN)
    parser.add_argument(
        "--folder-id", type=str, default=None, help="ID da pasta no Google Drive."
    )
    parser.add_argument(
        "--query", type=str, default=None, help="Filtro por trecho do nome do arquivo."
    )
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    return parser.parse_args()


def main() -> None:
    """Executa a coleta de arquivos do Drive e gera o relatório Markdown."""
    args = parse_args()
    drive_service, sheets_service = autenticar_servicos(args.credentials, args.token)
    arquivos = listar_arquivos_drive(drive_service, args.folder_id, args.query)

    planilhas_dados: dict[str, list[dict]] = {}
    for item in arquivos:
        if item.get("mimeType") == MIME_SPREADSHEET and item.get("id"):
            planilhas_dados[item["id"]] = ler_abas_planilha(sheets_service, item["id"])

    md_path = args.out_dir / "leads_report.md"
    gerar_markdown(arquivos, planilhas_dados, md_path)

    print(f"✓ {len(arquivos)} arquivo(s) encontrado(s).")
    print(f"✓ Markdown salvo em: {md_path}")


if __name__ == "__main__":
    main()
