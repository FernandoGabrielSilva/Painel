# Design System — Painel System Tools

## Princípio central

**Nenhuma cor de destaque é fixa.** Toda cor de interface vem do tema ativo do sistema: Noctalia → GTK → Adwaita → fallback. O app nunca força esquema claro/escuro (`Adw.StyleManager` segue o sistema).

## Pipeline de cores (`app/theme.py`)

1. `SystemColors.detect()` (prioridade):
   - `~/.config/gtk-4.0/noctalia.css` (gerado pelo Noctalia, inclusive paletas derivadas do wallpaper) — fonte primária.
   - `~/.config/noctalia/colors.json` / `~/.cache/noctalia/colors.json`.
   - paletas `custom` / `community` indicadas em `~/.config/noctalia/config.toml` e `~/.local/state/noctalia/settings.toml`.
   - `Adw.StyleManager.accent-color-rgba` (Adwaita/GTK) como fallback.
2. `ThemeManager` publica tokens via `@define-color panel_*`:
   - `panel_accent`, `panel_on_accent`, `panel_error`, `panel_warning`, `panel_success` — resolvidos do Noctalia/Adwaita.
   - `panel_bg`, `panel_surface`, `panel_surface_alt`, `panel_fg`, `panel_view_bg`, `panel_view_fg`, `panel_selected`, `panel_selected_fg` — aliases das cores nomeadas do GTK (acompanham Noctalia/GNOME/KDE e claro/escuro).
   - `fg`/`view_fg` também vão para o Python para as tags ANSI do terminal.
3. Atualização ao vivo (sem reiniciar): sinais `notify::dark`, `notify::accent-color-rgba`, `notify::color-scheme` do `Adw.StyleManager` + `Gio.FileMonitor` nos diretórios do Noctalia/GTK, filtrado por arquivos relevantes e com debounce de 200ms (cobre reescrita atômica).

## Tokens (`app/theme.css`)

| Token | Valor |
|---|---|
| `--panel-gap` | `20px` |
| `--panel-radius` | `16px` |
| `--panel-radius-sm` | `10px` |
| `--duration-fast` | `150ms` |
| `--duration-base` | `220ms` |
| `--ease-out` | `cubic-bezier(0.2, 0.8, 0.2, 1)` |

Cores: apenas `@panel_*` / `alpha(@panel_*, …)`.

## Layout e componentes

- **Sidebar** (`Adw.NavigationSplitView`, 200–250px): marca `PAINEL / SYSTEM TOOLS`, navegação com ícone + rótulo + chevron discreto, item ativo em `@panel_accent`, hover suave, cartão de status com origem/modo do tema.
- **Páginas** (`Gtk.Stack`): Visão geral, Ações, Terminal; transição slide 220ms.
- **Visão geral**: hero compacto (eyebrow, título forte, descrição, chips, meta de tema) + indicadores discretos + acesso rápido às 2 ferramentas. Linguagem de “ferramenta de sistema”, não dashboard genérico.
- **Cards de ação** (`Gtk.FlowBox`, 1–2 colunas): ícone em tile accent, título, meta, descrição, badge `ADMIN` (warning), status por ação (pronta/executando/sucesso/erro), spinner e CTA. Hover/borda accent, estado disabled durante execução.
- **Terminal**: superfície `@panel_view_bg`/`@panel_view_fg`, header com dots e controles (minimizar/parar/copiar/limpar), fonte monoespaçada, prompt `$` em accent, entrada com foco accent, rolagem automática, ANSI mapeado para cores do tema (erro/aviso/sucesso/accent). Entrada real via PTY (sudo/senhas preservados).
- **Status bar**: ícone + mensagem + pill de modo (`ocioso`, `executando`, `sucesso`, `erro N`) com cores semânticas do tema.

## Estados

- **Loading**: ação ativa com spinner/CTA “Executando…”, demais desabilitadas, pill/status em execução, terminal aberto.
- **Sucesso/erro**: status por card + status bar + toast; saída preservada no terminal.
- **Vazio**: mensagem inicial no terminal.
- **Tema**: troca de accent/modo reflete em até ~200ms sem reiniciar.

## Acessibilidade e movimento

`:focus-visible` em accent; contraste herdado do tema (inclui `on_accent`); navegação por teclado; `@media (prefers-reduced-motion: reduce)` desativa transições.
