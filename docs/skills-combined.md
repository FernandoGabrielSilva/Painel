# Skills Combinadas de Design — Painel

Fluxo aplicado: `ui-styling` → `ui-ux-pro-max` → `ui-visual-composition`.

## Tokens de movimento

| Uso | Duração | Easing |
|---|---|---|
| Hover/foco | 120ms | `ease-out` |
| Feedback de estado | 180ms | `ease-out` |
| Troca de página | 220ms | `ease-in-out` |
| Movimento reduzido | 0ms | — |

As durações vivem em constantes Python e em transições literais no CSS (GTK 4.8 não suporta custom properties nem `@media`).

## Aplicação no projeto

- **ui-styling**: componentes GTK nativos (`Adw.NavigationSplitView`, `Gtk.Stack`, `Gtk.DropDown`, `Adw.Toast`) e primitivas próprias (`app/components.py`) para linhas de ferramenta, configurações e status; estados de loading/sucesso/erro consistentes.
- **ui-ux-pro-max**: transições curtas entre páginas, feedback imediato nas ações, spinner, toasts e saída ANSI com significado. Nenhuma animação decorativa; foco visível sempre presente.
- **ui-visual-composition**: hierarquia sidebar → página → cartões; tokens `@panel_*` centralizados em `app/theme.py`; escala única de superfícies, bordas, texto e espaçamento em `app/theme.css`.

## Regras para mudanças visuais

1. Cor nova: adicionar token em `app/theme.py` e usá-lo no CSS; nunca escrever hex em `app/theme.css`.
2. Forma/espaçamento: alterar `app/theme.css` com classes documentadas em `docs/design-system.md`.
3. Estado novo: implementar em Python e estilizar com as classes `.panel-*` existentes ou documentar a nova.
4. Movimento: respeitar `Gtk.Settings:gtk-enable-animations`; nunca exceder 220ms.
5. Verificar com `python3 -m unittest discover -s tests -v` e execução real da janela.
