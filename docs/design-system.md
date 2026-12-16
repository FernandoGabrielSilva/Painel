# Design System — Painel

## Referências visuais

- **Ptyxis** (terminal GTK4/libadwaita): chrome de terminal com três pontos, botões de ação, paleta escura.
- **Loupe / Biblioteca** (apps GTK4 modernos): hero com gradiente suave, cartões, hierarquia tipográfica limpa.
- **GNOME HIG / Adwaita**: componentes nativos, foco visível, navegação por teclado.

O app **força o tema escuro** via `Adw.StyleManager.set_color_scheme(FORCE_DARK)` para manter a identidade visual consistente.

## Paleta (`app/theme.css`)

| Função | Cor |
|---|---|
| Fundo da janela | `#0a0e15` |
| Superfície de cards | `#121824` |
| Borda | `#232c3c` |
| Acento / ícones | `#a99cff` (violeta) |
| Sucesso / online | `#6ee7b7` (verde) |
| Erro | `#ff7a7a` |
| Terminal | `#080b11` / header `#111722` |

## Tokens

| Token | Valor | Uso |
|---|---|---|
| `--panel-gap` | `22px` | espaçamento entre blocos |
| `--panel-radius` | `16px` | cantos dos cards |
| `--duration-fast` | `150ms` | hover/foco |
| `--duration-base` | `220ms` | transições de estado |
| `--ease-out` | `cubic-bezier(0.4, 0, 0.2, 1)` | curva única |

## Componentes

- **HeaderBar**: `Adw.HeaderBar` com título e `Gtk.MenuButton` “Sobre”.
- **Sidebar**: `Adw.NavigationSplitView` (210–260px) com `Adw.NavigationPage`; marca, botões de navegação (`panel-nav` / `panel-nav-active`) e cartão `ONLINE`.
- **Hero**: `Gtk.Box` com `background-image: linear-gradient(...)`, eyebrow, título 29px/800, descrição e chips.
- **Ações**: `Gtk.Button.panel-action-card` com tile de ícone, título, descrição, pill `ADMIN` e CTA `Executar →`. Hover/active/disabled têm tratamento próprio.
- **Terminal**: card escuro com header de três pontos, botões flat (parar/copiar/limpar), `Gtk.TextView` monoespaçado com tags ANSI e linha `$` + `Gtk.Entry` + “Enviar”. Backend: PTY real (`pty.openpty()`).
- **Status**: `Gtk.Label` com `.panel-status-ok` / `.panel-status-error` + pill `.panel-mode`.

## Estados

- **Loading**: spinner no card, cards desabilitados, entrada do terminal habilitada, pill `executando`.
- **Sucesso**: status verde, pill `sucesso`, toast.
- **Erro**: status vermelho com código, pill `erro N`, toast; detalhes no terminal.
- **Vazio**: mensagem inicial no terminal.
- **Navegação**: clique na sidebar rola o `Gtk.ScrolledWindow` até a seção e marca o item ativo.
- **Foco/teclado**: Enter envia para o PTY; Tab navega; foco visível nativo do GTK.

## Movimento

Transições curtas de cor de fundo/borda nos cards (`--duration-fast`, `--ease-out`) e animações nativas do libadwaita, que respeitam `prefers-reduced-motion`. Sem animações decorativas.
