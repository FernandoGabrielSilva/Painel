# Skills Combinadas de Animação — Painel

Fluxo: `ui-styling` → `ui-ux-pro-max` → `ui-visual-composition`.

Aplicado neste projeto:

- **ui-styling**: sidebar `Adw.NavigationSplitView`, cards `Gtk.Button.panel-action-card` com estados hover/active/disabled, pill `ADMIN`, loading/vazio/erro/sucesso, terminal acessível e contraste validado no tema escuro.
- **ui-ux-pro-max**: feedback imediato ao clicar (spinner + CTA “Executando…”, status e pill), rolagem suave da sidebar até a seção, toasts ao concluir, cores ANSI no terminal para dar significado à saída; nada de animação decorativa.
- **ui-visual-composition**: tokens centralizados em `app/theme.css` (`--duration-fast`, `--duration-base`, `--ease-out`, `--panel-gap`, `--panel-radius`) e paleta única (violeta `#a99cff`, verde `#6ee7b7`, superfícies escuras); hierarquia: sidebar → hero → ações → terminal → status.

Padrões visuais novos devem entrar em `docs/design-system.md` antes de serem espalhados pela interface.
