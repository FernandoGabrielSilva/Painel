# Design — Redesign premium do Painel System Tools

Data: 2026-12-21

## Intenção

Transformar a interface atual do Painel em um aplicativo desktop Linux com acabamento premium, sem trocar GTK 4/libadwaita por tecnologias web e sem remover funcionalidades. O resultado deve ser comparável a um utilitário profissional: hierarquia clara, superfícies com profundidade, tipografia consistente, terminal real e feedback visual discreto.

O usuário confirmou duas decisões:

1. **Tema dinâmico com charcoal**: manter a integração Noctalia/GTK e derivar a paleta escura/grafite das cores do sistema, sem hexadecimal fixo para superfícies.
2. **Python full**: a implementação Python passa a ser a única implementação mantida; Rust/Cargo devem sair do caminho de execução, CI e pacotes.

## Objetivos

- Redesenhar sidebar, Visão geral, Ações, Terminal, Configurações e Sobre com uma linguagem visual única.
- Criar profundidade com várias superfícies derivadas do tema: fundo, sidebar, superfície, superfície elevada e terminal.
- Manter acento pêssego/laranja quando ele vier de Noctalia/Adwaita; nunca inventar cor fixa de marca.
- Preservar as duas ações, o PTY interativo (stdin/stdout/stderr), i18n imediato, atualizador, backups e detecção de tema sem reinício.
- Adicionar microinterações curtas: transição de página, hover, loading, sucesso/erro e reduced motion.
- Adaptar a interface às resoluções 1920×1080, 1600×900, 1366×768, 1280×720 e 1024×600.
- Fazer de `app/` a única fonte da aplicação, com `run.sh`, dev, instalação local, CI e release apontando para Python.

## Não-objetivos

- Reescrever `runner.py`, `updater.py` ou os scripts shell sem necessidade.
- Criar novas ações ou dados fictícios de estado do sistema.
- Introduzir dependências de UI ou bibliotecas pesadas.
- Copiar literalmente Linear, Vercel, Raycast ou GNOME; usar apenas os princípios.

## Restrições

- Python 3.11+, PyGObject, GTK 4 e libadwaita.
- `Adw.ToolbarView`, `Adw.HeaderBar`, `Adw.NavigationSplitView`, `Gtk.Stack`, `Adw.Clamp`, `Adw.ToastOverlay` e `Gtk.FlowBox` permanecem como base.
- Tokens CSS usam `@define-color`; nenhum `var()` (GTK 4.16+) e nenhum `@media` (GTK 4.20+).
- Movimento reduzido é tratado por `Gtk.Settings:gtk-enable-animations`, com classe `.panel-reduced-motion`.
- Nenhuma cor literal de paleta em `app/theme.py`; derivações usam `shade()`, `mix()`, `lighter()` e `alpha()` sobre cores nomeadas do GTK.
- Mensagens de commit em inglês, Conventional Commits, sem coautor de IA.

## Abordagens consideradas

1. **Refinar a implementação Python existente (escolhida)** — substituir o CSS, completar tokens dinâmicos, reestruturar as páginas em `window.py`, remover Rust e atualizar entrypoints/CI/docs. Preserva o PTY e a integração Noctalia com risco controlado.
2. **Manter Rust e(portar o visual)** — duplicaria tema e componentes; rejeitada pelo pedido de Python full.
3. **Trocar por toolkit web** — rejeitada: perde integração nativa, PTY e identidade GTK.

## Linguagem visual

### Tokens e profundidade

`app/theme.py` continua resolvendo `accent`, `on_accent`, `error`, `warning` e `success` de Noctalia/Adwaita. `css_definitions()` passa a expor todos os tokens usados pelo CSS:

- Base: `panel_bg`, `panel_fg`, `panel_view_bg`, `panel_view_fg`.
- Superfícies: `panel_sidebar_bg`, `panel_surface`, `panel_surface_alt`, `panel_card_bg`, `panel_card_alt`, `panel_surface_sunken`, `panel_surface_raised`, `panel_hover`.
- Texto: `panel_fg_soft`, `panel_muted`, `panel_muted_soft`.
- Estrutura: `panel_border`, `panel_border_strong`.
- Acento e estados: `panel_accent`, `panel_accent_hover`, `panel_on_accent`, `panel_error`, `panel_warning`, `panel_success`, `panel_warning_bg`, `panel_error_bg`, `panel_success_bg`.
- Terminal: `panel_term_fg`, `panel_term_red`, `panel_term_yellow`, `panel_term_green`, `panel_term_blue`, `panel_term_cyan`, `panel_term_magenta`.

Tons intermediários sãoExpressões GTK sobre `@window_bg_color`, `@card_bg_color`, `@window_fg_color`, `@accent_color`, `@error_color`, `@warning_color` e `@success_color`. Assim o app acompanha tema claro/escuro e Noctalia sem perder contraste.

### Tipografia e espaçamento

- Títulos de página: 22–24px, peso 700/750, sem exagero.
- Hero: 30–32px, peso 750, line-height controlado.
- Corpo: 13–14px; metadados: 11–12px, sempre legíveis.
- Números/estados: monoespaçada quando técnicos, com peso 700.
- Escala de espaçamento: 4, 8, 12, 16, 20, 24, 28, 32px.

### Componentes

- **Sidebar**: 216–228px, marca compacta, seção NAVEGAÇÃO, botões com ícone/rótulo/indicador ativo, separador e status discreto na base. Em janelas pequenas, o rail colapsa para ícones via classe aplicada pelo tamanho da janela.
- **Visão geral**: saudação com eyebrow, chips de estado, métricas em grid compacto e ações rápidas com CTA explícito. Nenhum card gigante.
- **Ações**: cartões com ícone, título, descrição, badge ADMIN, disponibilidade, status e botão de execução; o cartão inteiro continua clicável para não remover comportamento.
- **Terminal**: cabeçalho compacto com título e botões minimizar/parar/copiar/limpar; área de saída com fonte mono e cores ANSI; campo de entrada com prompt; indicador de execução e scroll automático preservados.
- **Configurações**: seções Idioma e Atualizações, com estados up-to-date, disponível, verificando, erro e indisponível sem botão desabilitado com aparência de erro.
- **Sobre**: identidade, versão, descrição, tecnologia, tema ativo e licença em tabela alinhada.

### Microinterações

- Durações: 120ms (hover/foco), 180ms (feedback de estado), 220ms (troca de página).
- Easing: `ease-out` para entrada, `ease-in-out` para troca de página.
- `Gtk.Settings:gtk-enable-animations == False` desativa transições e adiciona `.panel-reduced-motion`.
- Nenhuma animação decorativa, nenhuma transparência de superfície.

## Partes da implementação

1. Completar os tokens em `app/theme.py` e reescrever `app/theme.css` com a nova linguagem visual.
2. Refatorar `app/window.py` com helpers testáveis (`NAV_ITEMS`, `nav_label`, `page_for_shortcut`, `ansi_palette`, `animations_enabled`, `layout_mode`) e reconstruir as cinco páginas.
3. Atualizar `app/i18n.py` apenas com chaves novas necessárias; preservar todas as existentes.
4. Remover Rust/Cargo e atualizar `run.sh`, `scripts/dev.sh`, `scripts/install-local.sh`, `.github/workflows`, `.gitignore`, `README.md`, docs e release.
5. Adicionar testes stdlib para tokens, caminhos, layout, atalhos, reduced motion e entrypoints.
6. Validar com compileall, unittest, shellcheck/bash -n e execução real da janela, incluindo navegação, ações, terminal PTY e resoluções.

## Verificação

- `python3 -m compileall -q painel.py app`
- `python3 -m unittest discover -s tests -v`
- `bash -n run.sh scripts/*.sh app/scripts/*.sh`
- Execução real: `./run.sh`; verificar páginas, execução de ação, entrada interativa, troca de idioma, atualização, temas e redimensionamento.
