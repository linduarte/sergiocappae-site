# Sergio Cappae — Acervo e Portfólio

Site estático do portfólio e acervo artístico de **Sérgio Cappae**, gerado a partir de dados estruturados em TOML e templates Jinja2 para publicação no GitHub Pages.

## Visão geral

O projeto reúne páginas editoriais e galeria de obras em um site estático leve e sem banco de dados:

- **Páginas e navegação:** Início, Biografia, Histórico, Obras, Arte + Presente e Contato, com seletor de idioma e menu responsivo.
- **Galeria e lightbox (`<dialog>`):** Visualização ampliada das obras com navegação por botões (`←` e `→`), teclado (`ArrowLeft`, `ArrowRight` e `Escape`) e devolução de foco ao gatilho de origem ao fechar.
- **Dados do acervo:** Centralizados em `content/acervo.toml` (incluindo obras e dados do histórico).

## Estrutura do projeto

```text
sergiocappae-site/
├── content/
│   └── acervo.toml          # Dados do catálogo de obras e histórico
├── site/
│   ├── assets/
│   │   ├── css/site.css     # Estilos do layout, cabeçalho, galeria e modal
│   │   ├── js/site.js       # Interatividade do lightbox, diálogos e navegação
│   │   └── svg/             # Identidade visual e logotipos SVG
│   └── ...                  # Páginas HTML geradas pelo build
├── tools/
│   └── build.py             # Script de renderização dos templates Jinja2
├── pyproject.toml           # Dependências e configuração do ambiente com uv
└── README.md

### Ambiente e build
O gerenciamento de ambiente e execução usa uv:

```Powershell
# Sincronizar ambiente (se necessário)
uv sync

# Gerar/atualizar os arquivos estáticos em site/
uv run -m tools.build
```

### Controle de versão e publicação
O histórico local é versionado com Jujutsu (jj) e publicado na branch main com deploy automatizado para o GitHub Pages via GitHub Actions.



