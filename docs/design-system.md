# Design System — Painel System Tools

## Base

A aplicação é Python + GTK 4 + libadwaita (`app/`). `app/theme.py` resolve as cores do sistema (Noctalia, GTK/Adwaita) e publica todos os tokens `@panel_*`; `app/theme.css` é a única folha de estilos e consome somente esses tokens.

## Tokens e calibração charcoal

Nenhuma cor de superfície é literal na folha de estilos. `SystemColors.token_definitions()` deriva os tokens de `@window_bg_color`, `@card_bg_color`, `@view_bg_color`, `@window_fg_color`, `@accent_color`, `@error_color`, `@warning_color` e `@success_color` usando `shade()`, `mix()`, `lighter()` e `alpha()`.

No modo escuro, `CHARCOAL_BIAS` calibra as superfícies para a família pedida sem substituir o tema do sistema:
- `panel_bg` → base `#11100f`
- `panel_sidebar_bg` → `#171513`
- `panel_surface` / `panel_card_bg` → `#1c1917`
- `panel_surface_raised` / `panel_card_alt` → `#24201d`
- `panel_view_bg` / `panel_surface_sunken` → família escura com maior peso
- texto/borda de apoio: `#f2ece7`, `#a69b92`, `#38312c`

Acento: vem do Noctalia/Adwaita. Sem acento dinâmico, o fallback escuro é `#e9a27f` (hover `#f2b18f`); no claro segue `@accent_color`. O pêssego é usado apenas em ação primária, indicador ativo e detalhes pequenos.

Camadas visuais:
- Fundo: `panel_bg`.
- Sidebar: `panel_sidebar_bg`.
- Superfície principal: `panel_surface`, `panel_card_bg`.
- Superfície elevada/sutil: `panel_surface_raised`, `panel_card_alt`, `panel_surface_alt`.
- Área técnica/afundada: `panel_surface_sunken`, `panel_view_bg`.
- Texto: `panel_fg`, `panel_fg_soft`, `panel_muted`, `panel_muted_soft`.
- Divisores/bordas: `panel_border`, `panel_border_strong`.
- Estados: `panel_accent`, `panel_accent_hover`, `panel_on_accent`, `panel_success`, `panel_warning`, `panel_error` e variantes `*_bg`.

## Escalas (scale)

- Espaçamento: 4, 6, 8, 12, 16, 20, 24, 32px.
- Tipografia: 10, 11, 12, 13, 14, 16, 22, 28px.
- Raios: 6, 8, 10, 12px.
- Transições: 120ms (hover/foco), 220ms (troca de página). Redução de movimento zera durações.

## Componentes compartilhados

Definidos em `app/components.py`:

- `app_mark()` — marca textual/linear discreta (`panel-app-mark*`), sem quadrado colorido.
- `section_header(title, description)` — cabeçalho de seção (`panel-section*`).
- `status_strip(items)` — tira compacta de status (`panel-status-strip`, `panel-status-item`, `panel-status-key/value`), com divisores sutis.
- `status_dot(state)` — ponto de estado (`panel-status-dot` + `idle|ok|running|error`).
- `tool_row(action, ...)` — linha de ferramenta (`panel-tool-row*`) com ícone linear, nome, descrição, permissão, categoria, estado e ação.
- `setting_row(label, description, control)` — linha de configuração (`panel-setting-row*`) com controle alinhado à direita.
- `sidebar_footer()` — rodapé único (`panel-sidebar-footer`) com estado global, modo, tema e atalhos.

## Layout e navegação

- Sidebar: 232–248px no modo amplo (alvo 240px). Rail compacto de ~72px somente abaixo de 1120px.
- `layout_mode(width)` retorna `wide` até 1120px e `compact` abaixo disso; aplica `.panel-compact-sidebar` e `.panel-compact` no conteúdo.
- Navegação (`panel-nav`): sem borda, fundo transparente, raio 8px, hover sutil; ativo usa `.panel-nav-active`, superfície discreta, acento e marcador vertical (`panel-nav-marker`).
- Barra superior: `Adw.HeaderBar` compacta, sem pill de status global.
- Status global unificado: vive no rodapé da sidebar (`panel-sidebar-footer`), não em barra inferior.

## Páginas

- Visão geral: cabeçalho + tira de status + linhas de ferramentas (`panel-tool-row-quick`).
- Ações: lista vertical (`panel-tool-row-list`) com divisores de 1px, sem grade de cartões.
- Terminal: uma superfície principal (`panel-terminal`) com cabeçalho fino (`panel-terminal-header`), saída `panel-terminal-view` e entrada integrada (`panel-terminal-input`).
- Configurações: grupos (`panel-setting-group`) e linhas (`panel-setting-row`) separadas por divisores; sem cartões aninhados.
- Sobre: composição centralizada (`panel-about`) com detalhes em linhas (`panel-about-row`).

## Botões e estados

- Primário (`.panel-tool-action`, `suggested-action`): acento sólido, texto `panel_on_accent`, altura mínima 30px, padding horizontal 12px, raio 8px.
- Flat: sem fundo até hover; hover usa superfície sutil.
- Foco: `:focus-visible` com contorno de acento suave (`panel-focus`).
- Estados de ferramenta: `panel-tool-status-ok/running/error`.
- Estados de atualização: `panel-update-state-ok/available/error`.

## Superfícies e divisores

- Poucas superfícies: fundo, sidebar, conteúdo, uma superfície de terminal e grupos/linhas.
- Divisores por `border-bottom`/`border-top` de 1px com `alpha(@panel_border, ...)`.
- Sem cartões aninhados, sem quadrados preenchidos atrás de ícones, sem clamp estreito.

## Verificação

- `python3 -m unittest discover -s tests -v`
- `python3 -m compileall -q painel.py app`
- Execução real da janela e inspeção das cinco páginas em 1920×1080, 1600×900, 1366×768, 1280×720 e 1024×600.
