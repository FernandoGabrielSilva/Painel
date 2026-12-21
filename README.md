# Painel — System Tools

Aplicativo desktop para Linux em **Python + GTK 4 + libadwaita**, com **cores dinâmicas do sistema**, navegação lateral, páginas com transição suave e **terminal PTY real embutido**. Sem navegador e sem terminal externo. Python é a única implementação: não há Rust, Cargo ou binário compilado.

## Cores dinâmicas (prioridade máxima)

O Painel não tem paleta fixa. Ele usa:

1. **Noctalia** — lê `~/.config/gtk-4.0/noctalia.css` (gerado pelo Noctalia a partir do tema ativo, inclusive temas derivados do wallpaper), `~/.config/noctalia/colors.json`, paletas customizadas/community e `~/.config/noctalia/config.toml` para saber se o modo é claro ou escuro.
2. **GTK / Adwaita** — todo o CSS usa cores nomeadas (`@window_bg_color`, `@card_bg_color`, `@accent_color`, `@theme_selected_bg_color`, `@success_color`, …), que já acompanham Noctalia, GNOME, Qt/KDE e o esquema claro/escuro.
3. **Fallback** — se nada disso estiver disponível, usa `Adw.StyleManager.accent-color-rgba` e as cores nomeadas padrão do GTK.

Não há roxo, azul ou qualquer cor de destaque permanente. Mudanças são detectadas **sem reiniciar**: `Adw.StyleManager` notifica alterações de esquema/accent e `Gio.FileMonitor` observa os arquivos do Noctalia (`noctalia.css`, `colors.json`, `config.toml`, `settings.toml`, `state.toml`).

A origem detectada aparece na sidebar (`Tema: Noctalia (GTK)`, `Adwaita`, etc.).

## Interface

- **Sidebar** com identidade `PAINEL / SYSTEM TOOLS`, navegação (Visão geral, Ações, Terminal, Configurações, Sobre), item ativo na cor de destaque e cartão discretamente indicando o tema. Atalhos `Ctrl+1` a `Ctrl+5` trocam de página.
- **Visão geral**: hero, indicadores e acesso rápido às duas ferramentas.
- **Ações**: cards adaptáveis (FlowBox, 1 ou 2 colunas conforme a largura), ícones maiores, badge `ADMIN`, spinner e CTA.
- **Terminal**: fundo integrado ao tema, fonte monoespaçada, prompt destacado, cores ANSI vindas do tema, botões **minimizar / parar / copiar / limpar**, rolagem automática e entrada interativa para senha do sudo.
- **Barra de status** com pill de modo: `ocioso → executando → sucesso/erro`.
- Transições de página (slide 220ms) e hover/foco com 120ms, respeitando movimento reduzido do GTK.

## Rodar

```bash
./run.sh
```

Ou de qualquer diretório:

```bash
python3 /caminho/para/Painel/painel.py
```

Se faltar GTK 4/libadwaita, o app mostra o comando exato para sua distro. Também há `./scripts/install-deps.sh`.

Para desenvolvimento: `./scripts/dev.sh`. Para instalar no usuário: `./scripts/install-local.sh` (cria `~/.local/bin/painel`).

## Ações (apenas as 2 pedidas)

1. **Instalar Wallpaper Engine (KDE + Noctalia)** — `app/scripts/install-wallpaper-engine.sh`. Baixa o portable do `linux-wallpaperengine-kde`, instala em `~/.local/share/linux-wallpaperengine-kde`, verifica os assets da Steam e configura o plugin W Engine do Noctalia. Dependências via `pacman`/`apt`/`dnf`/`zypper`.
2. **Ativar asteriscos na senha do sudo** — `app/scripts/enable-sudo-pwfeedback.sh`. Adiciona `Defaults pwfeedback` em `/etc/sudoers.d/pwfeedback`. O sudo pede a senha dentro do terminal embutido.

## Estrutura

```
painel.py             # launcher Python
run.sh                # atalho para python3 painel.py
scripts/
  dev.sh              # atalho de desenvolvimento
  install-deps.sh
  install-local.sh    # instala launcher em ~/.local/bin
app/
  main.py             # Adw.Application
  window.py           # páginas, sidebar, cards, terminal, ANSI
  theme.py            # detecção de cores do sistema + monitoramento
  theme.css           # estilos usando apenas tokens @panel_*
  runner.py           # PTY + stream de saída + entrada
  actions.py          # registro das ações
  config.py           # configuração persistida
  i18n.py             # strings pt_BR / en_US
  updater.py          # checagem, backup e atualização
  scripts/            # scripts embutidos
tests/                # unittest (stdlib)
docs/                 # design system e padrões visuais
.github/workflows/    # CI e releases Python-only
```

## CI (GitHub)

`.github/workflows/ci.yml`: ShellCheck nos scripts, `python3 -m compileall` e `python3 -m unittest discover -s tests -v` em Arch, Debian e Fedora. `.github/workflows/release.yml`: empacota `painel.py` + `app/` com dependências Python/GTK para .deb, .rpm, Arch e AppImage.
