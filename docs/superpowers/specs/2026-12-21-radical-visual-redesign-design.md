# Redesign visual radical — Painel System Tools

## Intenção

A reformulação anterior foi reprovada: mudou cores, ícones e bordas, mas manteve a mesma estrutura visual. Este trabalho deve produzir uma mudança perceptível imediata na composição, na hierarquia, no posicionamento dos elementos e na identidade do aplicativo — um software profissional de administração e manutenção do Linux, com referências de Raycast (minimalismo), Linear (hierarquia), Vercel (limpeza) e GNOME (integração nativa), sem copiar nenhum deles.

## Objetivos

- Eliminar os dez problemas listados: excesso de cartões com borda, ícones em quadrados preenchidos, conteúdo estreito/centralizado, espaços vazios, componentes desconectados, caixas dentro de caixas, contraste fraco em texto secundário, botões pesados, sidebar sem identidade, aparência genérica.
- Recompor as cinco páginas (Visão geral, Ações, Terminal, Configurações, Sobre), a sidebar e a barra superior.
- Criar componentes compartilhados que garantam consistência.
- Aproveitar a largura disponível em 1920×1080, 1600×900, 1366×768, 1280×720 e 1024×600.
- Preservar integralmente PTY real (stdin/stdout/stderr, sudo interativo), Wallpaper Engine, `pwfeedback`, updater, backups, i18n pt_BR/en_US e integração Noctalia/GTK.
- Documentar o design system resultante.

## Não-objetivos

- Não migrar para Electron, React, Tauri ou web.
- Não adicionar dependências pesadas.
- Não alterar a lógica dos scripts embutidos, do runner, do updater ou do config.
- Não reproduzir a versão reprovada nem fazer retoque superficial de CSS.
- Não é necessário reproduzir capturas: nenhuma imagem foi anexada ou encontrada no projeto. A validação é feita por inspeção da janela real em execução.

## Anti-objetivos (o que tornaria o trabalho um fracasso mesmo funcionando)

- Continuar envolvendo todas as páginas em `Adw.Clamp` estreito.
- Manter `panel-card-icon` / `panel-brand-mark` / `panel-metric-icon` com fundo preenchido e borda.
- Manter `panel-settings-row` e `panel-about-card` como caixas independentes com borda.
- Aumentar o número de superfícies em vez de reduzi-lo.

## Restrições

- Python 3 + GTK 4 + libadwaita (`gi`), sem novos pacotes.
- CSS compatível com GTK 4.8: `@define-color`, sem `var()`, sem `@media`, sem `!important`.
- Todas as cores vêm dos tokens `@panel_*`; a folha de estilos não usa hex literais.
- Tokens derivados do sistema Noctalia/Adwaita/GTK, com calibração charcoal no modo escuro (decisão do usuário).
- Contraste adequado para texto secundário.
- Movimento reduzido respeitado via `Gtk.Settings:gtk-enable-animations`.

## Abordagens consideradas

1. **Reescrita da camada de visual com componentes compartilhados (escolhida).** Criar `app/components.py` com primitivas (cabeçalho de seção, tira de status, linha de ferramenta, linha de configuração, marca do app), reescrever os construtores das cinco páginas em `app/window.py`, substituir `app/theme.css` e calibrar os tokens em `app/theme.py`. Preserva toda a lógica de execução; ataca as causas estruturais dos sintomas. Custo: mudança grande e concentrada em arquivos de UI, com testes de regressão para garantir que PTY e navegação continuem idênticos.
2. **Retoque apenas de CSS.** Rejeitado pelo próprio pedido e tecnicamente insuficiente: o clamp estreito e o aninhamento de caixas são criados em Python (`_build_scrolled_page`, `_build_hero`, `_build_action_card`), não no CSS.
3. **Interface desenhada à mão (canvas/custom widgets).** Rejeitada: quebra a integração nativa com GTK/libadwaita, aumenta dependências e torna acessibilidade e escala mais caras.

## Decisões de how já tomadas

### Paleta e tema

- Manter `SystemColors` e a detecção de Noctalia/GTK/Adwaita intactas.
- No modo escuro, calibrar tokens de superfície para a família informada: fundo `#11100F`, sidebar `#171513`, superfície `#1C1917`, elevada `#24201D`, texto `#F2ECE7`, secundário `#A69B92`, borda `#38312C`. A calibração é uma mistura com a cor do sistema, não uma substituição: mudanças do Noctalia continuam visíveis.
- Acento vem de Noctalia/Adwaita. Quando não há acento dinâmico, usar `#E9A27F` (hover `#F2B18F`). Pêssego aparece só em ação primária, indicador ativo e detalhes pequenos.
- No modo claro, manter as cores do sistema sem calibração charcoal.
- Texto secundário usa peso de mistura menor no modo escuro para garantir contraste; bordas são mais fracas e menos frequentes.

### Componentes compartilhados (`app/components.py`)

Construtores pequenos e tipados, todos retornando `Gtk.Widget` com classes CSS próprias:

- `app_mark()` — marca textual/linear discreta, sem quadrado colorido.
- `section_header(title, description)` — título + descrição de seção.
- `status_strip(items)` — indicadores compactos em uma linha/grade com divisores sutis; sem cartão por item.
- `tool_row(action, ...)` — ícone linear, nome, descrição, permissão, estado e ação de execução; usado na Visão geral e em Ações.
- `setting_row(label, description, control)` — linha de configuração com rótulo à esquerda e controle alinhado à direita.
- `status_dot(state)` — indicador pequeno de estado (pronto/executando/erro).
- `sidebar_footer()` — bloco único de rodapé com estado global, modo e atalhos; substitui o cartão de status e a barra inferior.

Nada de `Adw.Clamp` dentro desses componentes. Botões primários são compactos (altura ~30px), não grandes.

### Estrutura

- **`app/window.py`**: remover `_build_scrolled_page()` com clamp de 860px; páginas passam a usar contêiner de largura adaptável com margens controladas por classes aplicadas em `_on_width_changed()` (`.panel-wide`, `.panel-compact`). Nenhuma página usa `Adw.Clamp` estreito.
- **Sidebar**: 232–248px no modo amplo (alvo 240px); rail de ícones de ~72px somente abaixo de 1120px, para que 1366×768 e 1280×720 mantenham a sidebar completa com identidade. Marca no topo; "NAVEGAÇÃO" como rótulo discreto; itens sem borda e sem chevron; estado ativo com superfície sutil, texto/ícone em acento e marcador vertical pequeno; status do sistema na parte inferior sem caixa.
- **Status global unificado**: a barra inferior atual (`panel-statusbar`, `_status_label`, `_mode_pill`, dica `Ctrl+1–5`) é removida. `_set_status()` e `_set_busy_ui()` passam a escrever no rodapé da sidebar: um bloco único com ponto de estado, texto pronto/executando/sucesso/erro, modo e dica de atalhos em segunda linha discreta. A sidebar deixa de ter um "cartão de status" separado do rodapé. No rail compacto, texto some e o ponto de estado permanece; o detalhe continua disponível na página Terminal.
- **Barra superior**: `Adw.HeaderBar` compacta com nome da seção, botão de informações/Sobre e ações da janela; sem altura extra e sem pill de estado global.
- **Visão geral**: cabeçalho com título e descrição; tira de status com Ferramentas=2, Terminal=disponível, Tema=automático, Sistema=pronto; lista de ferramentas em linhas largas com ícone linear, nome, descrição, permissão e botão Executar.
- **Ações**: lista vertical de ferramentas com separadores de 1px entre itens; colunas de ícone, nome+descrição, categoria, permissões, estado e ação; preparada para mais ferramentas via laço sobre `get_actions()`. Manter as duas ações existentes.
- **Terminal**: uma única superfície cobrindo quase toda a área; faixa de cabeçalho fina com estado e botões小 (parar/copiar/limpar/minimizar); `Gtk.TextView` monoespaçado com cores ANSI dos tokens; campo de entrada integrado na base com prompt `$` e botão Enviar compacto; scroll funcional. PTY e `_sync_terminal_size()` inalterados.
- **Configurações**: grupos compactos separados por títulos e divisores, sem cartões aninhados. Idioma em uma linha com seletor à direita. Atualizações com versão, status com indicador visual, última verificação, botões Verificar/Atualizar e Acesso aos backups.
- **Sobre**: marca, nome, versão e descrição em composição centralizada sem caixas; lista de detalhes (tecnologia, tema, licença) com rótulo à esquerda e valor à direita, separada por linhas finas.

### CSS e design system

- Reescrever `app/theme.css` com uma escala explícita: espaçamentos 4/6/8/12/16/20/24/32px; tipografia 10/11/12/13/14/16/22/28px; raios 6/8/10/12px; superfícies `panel_bg`, `panel_sidebar_bg`, `panel_surface`, `panel_surface_raised`, `panel_view_bg`; divisores `panel_border` com baixa opacidade.
- Estados de navegação: normal, hover, ativo, foco, desabilitado. Estados de botão: primário, secundário, flat, desabilitado.
- Transições 120ms em hover/foco e 220ms em troca de página, com `.panel-reduced-motion` zerando durações.
- Atualizar `docs/design-system.md` com tokens, escalas, componentes, superfícies, divisores e estados. Atualizar `docs/skills-combined.md` se os tokens de animação mudarem.

### i18n e testes

- Adicionar chaves novas (tira de status, categoria, permissões, rótulos de estado) em `pt_BR` e `en_US` em `app/i18n.py`; manter as chaves existentes usadas por runtime e testes.
- Atualizar `tests/test_visual_language.py` para o novo contrato de classes (remover classes mortas do reprovado, exigir as novas, incluindo o rodapé unificado e a ausência de barra inferior).
- Adicionar `tests/test_components.py` cobrindo as primitivas compartilhadas.
- Manter e estender `tests/test_window_helpers.py`: navegação, atalhos, `ansi_palette`, `layout_mode`, wiring do PTY, clipboard GTK 4, ausência de clamp estreito.
- Ajustar `tests/test_theme_tokens.py` para permitir e fixar a calibração charcoal (hex permitidos apenas nos tokens de superfície; acento dinâmico continua prevalecendo).

## Verificação

1. `python3 -m compileall -q painel.py app`
2. `python3 -m unittest discover -s tests -v`
3. `bash -n run.sh scripts/*.sh app/scripts/*.sh`
4. Validar YAML dos workflows.
5. Executar a janela real e verificar: cinco páginas, navegação e `Ctrl+1..5`, rótulos de tema, ausência de warnings no stderr, PTY com entrada interativa, stop/copy/clear/minimize, troca de idioma, toast, backups, e layout nas cinco resoluções.
6. Se a interface ainda parecer a versão anterior com pequenas alterações, o resultado é reprovado e o trabalho continua.

## Deixado para o implementador

- Ajustes finos de pixels, pesos de mistura dos tokens e redação das novas strings.
- A escolha exata de ícones Adwaita disponíveis no ambiente para cada ferramenta.
