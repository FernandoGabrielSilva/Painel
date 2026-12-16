# Painel

Aplicativo desktop moderno para Linux, feito com **Python + GTK 4 + libadwaita**.
Janela própria, **tema escuro autoral**, sidebar de navegação e **terminal PTY embutido** — sem abrir navegador e sem depender de terminal externo.

## Design

Referências: **Ptyxis** (terminal GNOME em GTK4/libadwaita), **Loupe/Biblioteca** (apps GTK4 modernos) e GNOME HIG.

- **Tema escuro** próprio do app, com superfícies `#0a0e15 / #121824`, acento violeta `#a99cff` e verde `#6ee7b7`
- **Sidebar** com marca `PAINEL / SYSTEM TOOLS`, navegação entre Visão geral → Ações → Terminal e cartão de status `ONLINE`
- **Hero** em gradiente com título grande, descrição e chips `2 ações` / `terminal integrado`
- **Ações** em cards grandes clicáveis: tile de ícone, título, descrição, pill `ADMIN` e CTA `Executar →`
- **Terminal integrado** com header de três pontos, botões **Parar / Copiar / Limpar**, cores ANSI e linha de entrada `$`
- **Barra de status** com pill de modo: `ocioso` → `executando` → `sucesso` / `erro`
- Toasts de conclusão; foco e navegação por teclado nativos do GTK

O terminal é um **PTY real**: você digita a senha do sudo e responde perguntas dos scripts dentro do app.

## Rodar

```bash
./run.sh
```

Ou de qualquer diretório:

```bash
python3 /caminho/para/Painel/painel.py
```

Se faltar biblioteca, o app mostra o comando para sua distro. Ou rode:

```bash
./scripts/install-deps.sh
```

## Ações (apenas as 2 pedidas)

1. **Instalar Wallpaper Engine (KDE + Noctalia)** — `app/scripts/install-wallpaper-engine.sh`. Baixa o portable do `linux-wallpaperengine-kde`, instala em `~/.local/share/linux-wallpaperengine-kde`, verifica os assets da Steam e configura o plugin W Engine do Noctalia. Dependências via `pacman`/`apt`/`dnf`/`zypper`.
2. **Ativar asteriscos na senha do sudo** — `app/scripts/enable-sudo-pwfeedback.sh`. Adiciona `Defaults pwfeedback` em `/etc/sudoers.d/pwfeedback`. O sudo pede a senha dentro do terminal embutido.

## Estrutura

```
painel.py             # launcher
run.sh                # atalho
scripts/install-deps.sh
app/
  main.py             # Adw.Application
  window.py           # sidebar, hero, cards, terminal, ANSI
  theme.css           # tokens e tema escuro
  runner.py           # PTY + stream de saída + entrada
  actions.py          # registro das ações
  scripts/            # scripts embutidos
docs/                 # design system e padrões visuais
.github/workflows/    # CI
```

## Adicionar ação

1. Script em `app/scripts/` + `chmod +x`.
2. Registro em `app/actions.py` (título, descrição, ícone, script, `needs_root`).

## CI (GitHub)

`.github/workflows/ci.yml`: ShellCheck nos scripts, `compileall` e `ruff` no Python.
