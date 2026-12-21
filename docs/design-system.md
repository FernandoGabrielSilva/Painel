# Design System — Painel System Tools

## Base

A aplicação é Python + GTK 4 + libadwaita (`app/`). `app/theme.py` resolve as cores do sistema (Noctalia, GTK/Adwaita) e publica todos os tokens `@panel_*`; `app/theme.css` é a única folha de estilos e consome somente esses tokens.

## Tokens e profundidade

Nenhuma cor de superfície é literal. `SystemColors.token_definitions()` deriva os tokens de `@window_bg_color`, `@card_bg_color`, `@view_bg_color`, `@window_fg_color`, `@accent_color`, `@error_color`, `@warning_color` e `@success_color` usando `shade()`, `mix()`, `lighter()` e `alpha()`.

Camadas visuais:

- Fundo: `panel_bg`.
- Sidebar e barras: `panel_sidebar_bg`.
- Superfície padrão: `panel_surface` / `panel_card_bg`.
- Superfície elevada: `panel_surface_raised`, `panel_card_alt`, `panel_surface_alt`.
- Superfície afundada/terminal: `panel_surface_sunken`, `panel_view_bg`.
- Texto: `panel_fg`, `panel_fg_soft`, `panel_muted`, `panel_muted_soft`.
- Bordas: `panel_border`, `panel_border_strong`.
- Acento/estados: `panel_accent`, `panel_accent_hover`, `panel_on_accent`, `panel_error`, `panel_warning`, `panel_success` e variantes `*_bg`.

## Contrato de classes

| Grupo | Classes |
|---|---|
| Estrutura | `.panel-app-frame`, `.panel-sidebar`, `.panel-sidebar-scroll`, `.panel-statusbar` |
| Identidade | `.panel-brand`, `.panel-brand-sub`, `.panel-brand-mark`, `.panel-logo` |
| Navegação | `.panel-nav`, `.panel-nav-active`, `.panel-nav-icon`, `.panel-nav-label`, `.panel-nav-chevron`, `.panel-side-section` |
| Status | `.panel-status-card`, `.panel-online-dot`, `.panel-online-label`, `.panel-theme-meta`, `.panel-mode-pill`, `.panel-status-ok`, `.panel-status-error`, `.panel-status-running`, `.panel-mode-ok`, `.panel-mode-error` |
| Cabeçalho e conteúdo | `.panel-page-header`, `.panel-section-title`, `.panel-page-title`, `.panel-section-desc`, `.panel-page-desc`, `.panel-hero`, `.panel-eyebrow`, `.panel-hero-title`, `.panel-hero-desc`, `.panel-chip` |
| Dashboard | `.panel-metric-grid`, `.panel-metric`, `.panel-metric-icon`, `.panel-metric-value`, `.panel-metric-label`, `.panel-metric-desc`, `.panel-quick` |
| Ações | `.panel-action-card`, `.panel-card-icon`, `.panel-card-title`, `.panel-card-desc`, `.panel-card-meta`, `.panel-admin-badge`, `.panel-availability`, `.panel-status-line`, `.panel-cta`, `.panel-run-btn` |
| Terminal | `.panel-terminal`, `.panel-terminal-header`, `.panel-terminal-title`, `.panel-terminal-view`, `.panel-terminal-input`, `.panel-terminal-chip`, `.panel-prompt`, `.panel-entry`, `.panel-term-dot-*` |
| Configurações/Sobre | `.panel-settings-card`, `.panel-settings-row`, `.panel-update-state*`, `.panel-about-card`, `.panel-about-logo`, `.panel-about-value` |
| Acessibilidade | `.panel-focus`, `:focus-visible`, `button:disabled`, `.panel-reduced-motion`, `.panel-compact-sidebar` |

Estados de linha: `.panel-status-line-ok`, `.panel-status-line-error`, `.panel-status-line-running`.

## Tipografia e espaçamento

- Título de página: 23px/750; hero: 30px/750; corpo: 13–14px; metadados: 11–12px.
- Escala: 4, 6, 8, 10, 12, 14, 16, 18, 20, 24px.
- Terminal e valores técnicos usam família monoespaçada.
- Sem títulos gigantes, cartões enormes ou espaços vazios excessivos.

## Adaptação

- `Adw.NavigationSplitView`: 200–240px no modo amplo; 68px no modo compacto.
- `layout_mode(width)` aplica `.panel-compact-sidebar` abaixo de 1366px.
- `Gtk.Settings:gtk-enable-animations == False` aplica `.panel-reduced-motion`.
- Todas as páginas usam `Adw.Clamp`; terminal e tabelas aproveitam a largura disponível.

## Verificação

- `python3 -m unittest tests.test_theme_tokens tests.test_visual_language -v`
- `python3 -m compileall -q app painel.py`
- Execução real da janela e inspeção das cinco páginas em várias resoluções.
