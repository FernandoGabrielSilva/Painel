# Design System — Painel

## Referências visuais

- **Ptyxis** (terminal GNOME em GTK4/libadwaita): chrome de terminal com três pontos, pill que muda de cor em modo administrador, toasts, paleta escura.
- **Loupe / Biblioteca** (apps GTK4 modernos): hero com gradiente suave, cartões Adwaita, hierarquia tipográfica limpa.
- **GNOME HIG / Adwaita**: cores e contraste vêm do tema do sistema (claro/escuro).

## Stack visual

GTK 4 + libadwaita. Nenhuma paleta paralela à do sistema; apenas o terminal é fixo em tema escuro.

## Tokens (`app/theme.css`)

| Token | Valor | Uso |
|---|---|---|
| `--panel-gap` | `20px` | espaçamento entre blocos |
| `--panel-radius` | `14px` | cantos dos cartões |
| `--duration-fast` | `150ms` | hover/foco |
| `--duration-base` | `220ms` | transições de estado |
| `--ease-out` | `cubic-bezier(0.4, 0, 0.2, 1)` | curva única |

Cores semânticas: `@accent_color`, `@success_color`, `@error_color`.

## Componentes

- **HeaderBar**: `Adw.HeaderBar` com `set_title_widget()` e `Gtk.MenuButton` de “Sobre”.
- **Hero**: cartão com `linear-gradient`, tile de ícone em `alpha(@accent_color)`, título 26px/800 e badge `GTK 4`.
- **Ações**: `Adw.PreferencesGroup` + `Adw.ActionRow`; prefixo = tile de ícone; sufixo = pill `admin` (quando aplicável), spinner e botão `suggested-action`.
- **Terminal embutido**: cartão escuro com header (3 dots, título, botões parar/copiar/limpar), `Gtk.TextView` monoespaçado com tags ANSI e linha de entrada (`$` + `Gtk.Entry` + “Enviar”). Backend: PTY real via `pty.openpty()` — sudo e respostas interativas funcionam dentro do app.
- **Status**: `Gtk.Label` com classes `.panel-status-ok` / `.panel-status-error` + pill de modo (`ocioso` / `executando` / `sucesso` / `erro`).
- **Notificação**: `Adw.ToastOverlay` + `Adw.Toast.new()`.

## Estados

- **Loading**: spinner, botões desabilitados, entrada do terminal habilitada, pill “executando”.
- **Sucesso**: status verde, pill “sucesso”, toast.
- **Erro**: status vermelho com código de saída, pill “erro N”, toast; detalhes no terminal.
- **Vazio**: mensagem inicial no terminal.
- **Foco/teclado**: Enter no campo envia para o PTY; Tab navega; foco visível nativo do GTK.

## Movimento

Apenas animações nativas do libadwaita (respeitam `prefers-reduced-motion`). Tokens de duração documentados para futuras micros-interações.
