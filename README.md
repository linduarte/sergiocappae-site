# Sergio Cappae — Portfólio Oficial (`scappae.art.br`)

Site institucional e portfólio trilíngue (**Português**, **Inglês** e **Espanhol**) do artista visual **Sergio Cappae**, desenvolvido como aplicação estática de alta performance e hospedado no GitHub Pages com domínio personalizado.

- **Endereço oficial:** [https://scappae.art.br](https://scappae.art.br)
- **Endereço alternativo (`www`):** [https://www.scappae.art.br](https://www.scappae.art.br)
- **Versão em produção:** `v2026.12.15`

## Principais Funcionalidades

- **Navegação Trilíngue Persistente (`PT`, `EN`, `ES`):**
  - Estrutura de rotas dedicada (`/`, `/en/`, `/es/`) gerada a partir de templates com prefixo de idioma (`lang_prefix`), garantindo que o idioma escolhido seja mantido continuamente durante toda a navegação pelo menu desktop, menu mobile e links internos.
- **Cartão de Contato Digital (vCard 3.0):**
  - QR Code integrado em formato raster (`WebP`) e vetorial (`SVG`) para importação direta dos contatos do artista em dispositivos móveis.
- **Deploy Automatizado:**
  - Publicação contínua via **GitHub Actions** a partir da branch `main` para o ambiente `github-pages`.
- **Metadados de compartilhamento:** descrições por página e idioma em `content/acervo.toml`, URLs canônicas e imagem Open Graph compartilhada em `site/assets/img/og/obras.jpg`.
- **Página 404:** o GitHub Pages serve a página em português para endereços inexistentes; o seletor de idioma oferece versões em inglês e espanhol.
- **Indexação:** `site/robots.txt` permite rastreamento e aponta para `site/sitemap.xml`, gerado no build com as URLs canônicas das páginas em todos os idiomas.

## Estrutura do Projeto

```text
sergiocappae-site/
├── content/                  # Conteúdos, acervo.toml e arquivos i18n
├── raw_assets/               # Originais por seção (obras, biografia, contato, etc.)
├── raw_assets_obras/         # Páginas/imagens brutas do acervo de obras
├── raw_assets_obras_backup/  # Cópia de segurança dos originais de obras
├── site/                     # Saída estática gerada e servida no GitHub Pages
├── templates/                # Templates HTML (base.html, landing.html, etc.)
├── tools/                    # Scripts Python de build, otimização, banners e relatórios
│   ├── audit_borders.py
│   ├── build.py
│   ├── export_xlsx_to_toml.py
│   ├── generate_svgs.py
│   ├── inserir_qr_banner.py
│   ├── leads_report.py
│   ├── load_acervo.py
│   └── optimize_images.py
├── qr_sergio_cappae.svg
├── pyproject.toml
├── uv.lock
└── README.md
```

Ambiente e Build
O gerenciamento de ambiente e execução usa uv:

```powershell
# Sincronizar ambiente (se necessário)
uv sync

# Gerar/atualizar os arquivos estáticos em site/
uv run -m tools.build

# Gerar relatório de leads a partir das planilhas no Google Drive
uv run tools/leads_report.py --query "sergio"
```

### Infraestrutura, DNS e Hospedagem

- **Hospedagem e SSL/TLS:** GitHub Pages com certificado automático Let's Encrypt e redirecionamento HTTPS obrigatório (*Enforce HTTPS*).
- **Autoridade DNS:** Registro.br (`e.sec.dns.br` / `f.sec.dns.br`) configurado em Modo Avançado:

| Tipo | Nome | Destino / Valor | TTL |
| :--- | :--- | :--- | ---: |
| A | `scappae.art.br` | `185.199.108.153` | 3600 |
| A | `scappae.art.br` | `185.199.109.153` | 3600 |
| A | `scappae.art.br` | `185.199.110.153` | 3600 |
| A | `scappae.art.br` | `185.199.111.153` | 3600 |
| CNAME | `www.scappae.art.br` | `linduarte.github.io` | 3600 |

Desenvolvimento e Publicação
O fluxo de versionamento utiliza Jujutsu (jj) em modo colocalizado com Git, com commits assinados e publicação via bookmark main.