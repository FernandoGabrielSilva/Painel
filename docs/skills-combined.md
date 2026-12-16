# Skills Combinadas de Animação — Painel

Fluxo: `ui-styling` → `ui-ux-pro-max` → `ui-visual-composition`.

Aplicado neste projeto:

- **ui-styling**: cartões `Adw.ActionRow`, botões `suggested-action`, pill `admin`, estados de loading/vazio/erro/sucesso, terminal acessível, contraste pelo tema do sistema.
- **ui-ux-pro-max**: feedback imediato (<100ms) ao clicar (spinner + status + pill), toasts ao concluir, cores ANSI no terminal para dar significado à saída; nada de animação decorativa; libadwaita respeita movimento reduzido.
- **ui-visual-composition**: tokens centralizados em `app/theme.css` (`--duration-fast`, `--duration-base`, `--ease-out`, `--panel-gap`, `--panel-radius`); hierarquia: hero → ações → terminal → status.

Padrões visuais novos devem entrar em `docs/design-system.md` antes de serem espalhados pela interface.
