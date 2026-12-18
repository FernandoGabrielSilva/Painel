# Skills Combinadas de Design — Painel

Fluxo usado: `ui-styling` → `ui-ux-pro-max` → `ui-visual-composition`. `unslop`, `editing-skill`,
`hallmark`, `impeccable`, `ponytail` e `modern-web-guidance` revisam o resultado.

## Aplicação no projeto

- **ui-styling**: componentes GTK reutilizados (`GtkStack`, `GtkScrolledWindow`, `GtkDropdown`),
  cartões com uma só classe visual, estados de hover/foco/seleção/desabilitado, terminal e status
  com cores semânticas. Sem `window.alert/confirm/prompt` e sem biblioteca de UI paralela.
- **ui-ux-pro-max**: transição de 220ms entre páginas, feedback imediato nas ações, hover de 150ms,
  toasts e saída ANSI com significado. Nenhuma animação decorativa. Movimento reduzido não é
  declarado em CSS porque o alvo mínimo é GTK 4.8 (media queries exigem 4.20).
- **ui-visual-composition**: cores centralizadas como `@panel_*` em `src/theme.rs`; escala fixa de
  superfícies, bordas e texto em `app/theme.css`; hierarquia sidebar → hero → ações → terminal;
  rail compacto de 168px com `hexpand = false` para não dividir a janela com o conteúdo.

## Regras para mudanças visuais

1. Mude `src/theme.rs` para cor nova; mude `app/theme.css` para forma/espaçamento.
2. Não use `var()` nem `@media` em CSS: o projeto suporta GTK 4.8.
3. Todo componente novo reusa `.panel-*` existente ou recebe uma classe única documentada em
   `docs/design-system.md`.
4. Verifique com `cargo build --release` e captura da janela; confirme páginas, menus e foco.
