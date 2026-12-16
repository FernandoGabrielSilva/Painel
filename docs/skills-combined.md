# Skills Combinadas de Animação — Painel

Fluxo: `ui-styling` → `ui-ux-pro-max` → `ui-visual-composition`.

Aplicado neste projeto:

- **ui-styling**: `Adw.NavigationSplitView`, `Gtk.Stack` com três páginas, cards `panel-action-card` em `Gtk.FlowBox` responsivo, badges `ADMIN`, estados loading/vazio/erro/sucesso, terminal acessível e contraste vindo do tema do sistema.
- **ui-ux-pro-max**: feedback imediato ao executar (spinner, status, pill e abertura automática do terminal), transição slide de 220ms entre páginas, hover de 150ms, toasts e saída ANSI com significado semântico; sem animações decorativas.
- **ui-visual-composition**: tokens em `app/theme.css` (`--duration-fast`, `--duration-base`, `--ease-out`, `--panel-gap`, `--panel-radius`) e paleta inteiramente dinâmica via `@panel_*` definidos por `app/theme.py` a partir de Noctalia/GTK/Adwaita; hierarquia: sidebar → hero → ações → terminal → status.

Padrões visuais novos devem entrar em `docs/design-system.md` antes de serem espalhados pela interface.
