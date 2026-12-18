# Design System — Painel System Tools

## Base atual

A interface é Rust (`gtk4` + `libadwaita`), construída em `src/window.rs`. Não há componentes Web,
React ou Python. `app/theme.css` é a única folha de estilo da aplicação; `src/theme.rs` injeta as
cores antes dela com `@define-color panel_*`.

## Paleta

 fixa e opaca; nenhuma superfície usa transparência ou mostra o wallpaper.

| Token | Valor |
|---|---|
| `panel_bg` | `#171311` |
| `panel_sidebar_bg` | `#211B18` |
| `panel_card_bg` | `#29211D` |
| `panel_card_alt` | `#322720` |
| `panel_accent` | `#E6A17F` |
| `panel_fg` | `#F5EDE7` |
| `panel_muted` | `#A99A90` |
| `panel_border` | `#44362F` |

Tokens derivados (`panel_hover`, `panel_surface_sunken`, `panel_term_*`, etc.) ficam em
`src/theme.rs`. Cores semânticas: `panel_success`, `panel_warning`, `panel_error`.

O acento segue Noctalia quando `~/.config/gtk-4.0/noctalia.css` define `accent_color`; sem isso,
usa `#E6A17F`. O esquema claro/escuro não é forçado.

## CSS

GTK 4.8 é o alvo mínimo. Por isso o CSS usa `@panel_*` com `@define-color`, não `var()` (custom
properties só existem no GTK 4.16+) e não `@media (prefers-reduced-motion)` (GTK 4.20+). Durações
são literais curtas: 150ms para hover/foco, 220ms para troca de página.

## Layout

- Janela: `AdwApplicationWindow`, 1180×760 por padrão. Sem `focus-out`, `hide-on-blur` ou atalho
  de Print: perder foco não fecha nem oculta a janela.
- Sidebar: rail de **168px** (`GtkScrolledWindow` com `width_request`/`min_content_width` e
  `hexpand = false`). Este último é obrigatório: `GtkScrolledWindow` expande horizontalmente por
  padrão e, sem ele, dividia a janela com o conteúdo.
- Marca com logo ícone, separador, nav ícone + rótulo (`ellipsize`), item ativo com fundo elevado e
  borda de acento, cartão de status fixo na base com dois atalhos em ícone.
- Conteúdo: `GtkStack` com transição slide de 220ms; cabeçalho e status bar permanecem fixos.
- Páginas: Visão geral (hero + stats + acesso rápido), Ações (cartões largos), Terminal (saída
  expansível + entrada fixa), Configurações (idioma/atualizações), Sobre (cartão único).

## Componentes e estados

- Cartões: `.panel-stat`, `.panel-quick`, `.panel-action-card`, `.panel-settings-card` — mesma
  superfície, borda e raio.
- Botões: primário com `.suggested-action`/`.panel-run-btn`; secundário com `.flat`.
- Estados: hover, foco (`border-color` de acento), desabilitado e selecionado tratados da mesma
  forma em nav, cartões e botões. Terminal cobre idle, executando, sucesso e erro via
  `.panel-status-line-*`.
- Menus: `GtkDropdown`/`popover` com fundo opaco de cartão, borda visível e linha selecionada em
  acento.

## Verificação

`cargo build --release` + execução da janela. Capturas por `grim` confirmaram: sidebar 168px com
`#211B18`, conteúdo `#171311`, cards `#29211D`, terminal `#120F0D`, e janela ainda mapeada após
perda de foco.
