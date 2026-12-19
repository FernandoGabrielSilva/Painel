# Design — Painel apenas em Python, com interface moderna

Data: 2026-12-19

## Intenção

Fazer do Python a única implementação do Painel. Hoje o repositório convive com duas versões: `app/` (Python, descrita no `README.md`) e `src/` + `Cargo.toml` (Rust, adotada nos commits a partir de `b101726`). O usuário escolheu explicitamente manter o Python e descartar o Rust, com um visual mais moderno.

O motivo prático para não apenas trocar o `run.sh`: o `app/theme.css` compartilhado foi atualizado no redesign "dark copper", mas `app/theme.py` define apenas 13 dos 24 tokens `@panel_*` que ele referencia. Os tokens restantes (`panel_border`, `panel_sidebar_bg`, `panel_card_bg`, `panel_card_alt`, `panel_hover`, `panel_fg_soft`, `panel_muted_soft`, `panel_surface_sunken`, `panel_surface_raised`, `panel_accent_hover`, `panel_term_*`, `panel_warning_bg`, ...) existem só em `src/theme.rs`. Rodar o Python hoje produz uma interface com cores indefinidas. A migração precisa completar a implementação Python, não só mudar o entrypoint.

Decisão do usuário sobre cores: **100% dinâmico**. Nenhuma paleta literal (nem o dark copper do Rust) será copiada para o Python. Todos os tokens `@panel_*` devem ser derivados em tempo execução das cores nomeadas do GTK 4 e das cores resolvidas do Noctalia/Adwaita. A paridade buscada é de layout, componentes e estados, não de hexadecimal.

## Objetivos

1. `app/` como única fonte da aplicação; nenhum comando de dev, instalação, CI ou release dependa de `cargo`.
2. Paridade de layout/componentes com o visual atual: todos os tokens usados pelo CSS definidos no Python e derivados do tema do sistema, sem cor de marca fixa.
3. Aprimorar a interface com padrões modernos do GTK 4/libadwaita já disponíveis: navegação adaptativa, feedback de carregamento/sucesso/erro, atalhos de teclado, respeito a movimento reduzido e foco visível.
4. Preservar as duas ações, o terminal PTY, i18n, atualizador e a integração com Noctalia.
5. Documentação, CI e pacotes coerentes com a implementação Python.

## Não-objetivos

- Criar novas ações ou mudar o comportamento dos scripts shell (a edição anterior em `app/scripts/install-wallpaper-engine.sh` já foi revertida).
- Introduzir outra biblioteca de interface (web, Qt, etc.).
- Reescrever `i18n.py`, `updater.py` ou `runner.py` sem necessidade.

## Anti-objetivos

- Interface Python com tokens de cor faltando.
- Duas implementações competindo, com docs e CI desatualizados.
- Pacotes que não iniciam por falta de `python3-gi`/typelibs do GTK 4 e libadwaita.

## Restrições

- Alvo mínimo GTK 4.8: CSS usa `@define-color`/`@panel_*`, sem `var()` e sem `@media (prefers-reduced-motion)` (que exigiria GTK 4.20).
- Python 3.11+ (`tomllib`).
- Distros do CI: Arch/CachyOS, Debian testing, Fedora.
- A janela deve continuar seguindo Noctalia/Adwaita sem cor fixa permanente, inclusive após troca de tema sem reinício.

## Abordagens consideradas

1. **Python único com GTK 4/libadwaita (escolhida)** — remover `src/` e Cargo, completar `theme.py`, modernizar a UI dentro do toolkit já usado. Mantém o design system, o terminal PTY e a integração com Noctalia; entrega de imediato o que o usuário pediu.
2. **Manter as duas implementações** — Python como padrão no `run.sh`, Rust legado. Rejeitada: duplicação permanente de tema, docs e CI, exatamente a confusão que o pedido quer eliminar.
3. **Trocar a biblioteca de UI** (PySide6/QML ou web) — rejeitada: descarta o design system existente, a integração com Noctalia e o trabalho já feito, sem ganho claro para um painel desktop nativo.

## Partes da implementação

### Tema e tokens (`app/theme.py`, `app/theme.css`)

- Completar `SystemColors.css_definitions()` com os 24 tokens que o CSS usa. Cada token deriva de uma cor nomeada do GTK (`@window_bg_color`, `@card_bg_color`, `@view_bg_color`, `@window_fg_color`, `@accent_color`, `@accent_fg_color`, `@success_color`, `@warning_color`, `@error_color`, `@theme_selected_bg_color`, ...) ou de uma cor resolvida do Noctalia. Tons intermediários (bordas, texto secundário, superfícies elevadas/afundadas, fundo de aviso, cores do terminal) são calculados com expressões de cor do GTK (`shade()`, `mix()`, `lighter()`, `alpha()`) aplicadas a essas cores nomeadas — nunca escritos como hex literals.
- Preservar a detecção atual de `noctalia.css`, `colors.json`, paletas custom/community, `config.toml`/`settings.toml` e os `Gio.FileMonitor`s, incluindo a troca de tema sem reinício e o esquema claro/escuro.
- `app/theme.css` continua sendo a única folha de estilos; nenhum token novo sem definição correspondente.
- Adicionar teste (stdlib `unittest`) que compara os tokens referenciados no CSS com os definidos pelo Python e verifica que as definições não trazem paleta literal. É a regressão exata encontrada nesta análise.

### Interface (`app/window.py`, `app/theme.css`)

- Manter `Adw.ToolbarView`, `Adw.HeaderBar`, `Adw.ToastOverlay`, `Adw.NavigationSplitView`, `Gtk.Stack` e as cinco páginas (visão geral, ações, terminal, configurações, sobre).
- **Direção visual escolhida pelo usuário: "foco central"**, inspirada no Dialect (GNOME Circle). O rail passa a ser compacto, só com ícones (~64px, min=max no `NavigationSplitView`), com rótulos como tooltip e no título da página; o cartão de tema sai da base do rail e vai para a Visão geral. Decisão do implementador: se o `HeaderBar` do sidebar não couber em 64px, trocar o sidebar por um `Gtk.Box` fixo à esquerda e manter `Adw.ToolbarView` só no conteúdo — o resultado visual é o mesmo.
- O conteúdo de cada página fica centralizado dentro de um `Adw.Clamp` (largura máxima ~720px), com título grande, respiro vertical e um botão primário dominante na Visão geral. Menos informação por tela: detalhes secundários ficam em linhas discretas, não em grades de cards. Terminal e tabelas são exceções e ocupam a largura disponível.
- Modernizações funcionais: atalhos Ctrl+1..5 para trocar de página; feedback de sucesso/erro via `Adw.Toast` ao terminar uma ação; estados de "executando/sucesso/erro" no pill e nas linhas de status com as mesmas classes `.panel-*`; foco visível consistente; movimento reduzido respeitado via `Gtk.Settings:gtk-enable-animations` (duração 0 na troca de página e classe CSS que desliga transições).
- Reutilizar apenas componentes `.panel-*` existentes; qualquer classe nova entra em `docs/design-system.md`.
- Seguir, na implementação, a sequência de skills globais `ui-styling` → `ui-ux-pro-max` → `ui-visual-composition`.

### Saída do Rust e entrypoints

- Remover `Cargo.toml`, `Cargo.lock`, `src/` e referências a `target/` no `.gitignore`.
- `run.sh` e `scripts/dev.sh`: executar `python3 "$ROOT/painel.py"` (ou `python3 -m app` com `PYTHONPATH` do repo). `run.sh` já foi ajustado nesta sessão, com teste de regressão em `tests/test_run_sh.py`.
- `scripts/install-local.sh`: instalar `painel.py` e o pacote `app/` em `~/.local/share/painel`, criar `~/.local/bin/painel` como launcher e manter os scripts e o `.desktop`.
- `io.github.fernandogabrielsilva.painel.desktop`: `Exec=painel` inalterado.

### CI e release

- CI: substituir "Ensure modern Rust" e "Cargo check" por setup de Python, `compileall`, teste de tokens e `ruff` (instalado via pip quando ausente). Manter ShellCheck.
- Release: `linux-binary` passa a gerar `usr/bin/painel` (launcher) e `usr/share/painel/{painel.py,app/...}`; dependências dos pacotes passam a incluir `python3`, `python3-gi` e os typelibs do GTK 4/libadwaita (nomes por distro: `gir1.2-gtk-4.0`/`gir1.2-adw-1` no deb, `python-gobject`/`gtk4`/`libadwaita` no Arch, equivalentes no Fedora).
- AppImage: manter como launcher fino que aponta `PYTHONPATH`/`PAINEL_THEME_CSS` para dentro do AppDir e usa o Python do sistema; o host precisa ter GTK 4/libadwaita + introspecção instalados. Isso será registrado no README. Alternativa descartada: dropar o AppImage.
- Decisão do implementador: o Python passa a honrar `PAINEL_THEME_CSS` em `theme.py` e `PAINEL_SCRIPTS_DIR` em `actions.py`, pois o `AppRun` atual já exporta ambas e o custo é pequeno. Assim o pacote continua encontrando CSS e scripts mesmo sem copiar a árvore inteira de `app/`.

### Documentação

- Reescrever `docs/design-system.md` para descrever o mapeamento dinâmico dos tokens em `app/theme.py` (sem tabela de hex), rail compacto de ícones com conteúdo centralizado em `Adw.Clamp` e verificação sem Cargo.
- Atualizar `docs/skills-combined.md` para substituir `src/theme.rs` por `app/theme.py` e `cargo build` por checagens Python.
- Ajustar o trecho de ações do `README.md`, que hoje descreve o instalador KDE antigo em vez do script MPRIS atual.

## Verificação

- `python3 -m compileall -q painel.py app`
- `python3 -m unittest discover -s tests -v` (inclui o teste de tokens)
- `bash -n` em todos os scripts shell e `shellcheck` no CI
- Execução real da janela em ambiente GTK 4, conferindo: todas as cinco páginas, rail compacto de ícones, conteúdo centralizado, cores do tema, toasts, atalhos, menu/terminal e janela mapeada após perda de foco.
