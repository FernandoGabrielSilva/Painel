# Painel

Aplicativo desktop moderno para Linux, feito com **Python + GTK 4 + libadwaita**.  
Janela própria, cartões de ação e **terminal PTY embutido** — sem abrir navegador e sem depender de terminal externo.

## Design

Inspirado em **Ptyxis** (terminal GTK4/libadwaita), **Loupe/Biblioteca** (apps GTK4 modernos) e GNOME HIG:

- Hero com gradiente suave e badge `GTK 4`
- Ações em `Adw.ActionRow` com ícone, descrição, pill `admin`, spinner e botão **Executar**
- Terminal integrado com header de três pontos, botões **Parar / Copiar / Limpar**, cores ANSI e campo de entrada (`$`)
- Barra de status com pill de modo: `ocioso` → `executando` → `sucesso`/`erro`
- Toasts de conclusão; tema claro/escuro segue o sistema

O terminal é um **PTY real**: você pode digitar a senha do sudo e responder perguntas dos scripts dentro do app.

## Tecnologias

- Python 3 + PyGObject
- GTK 4 + libadwaita
- `pty` da biblioteca padrão para o terminal embutido

GTK/libadwaita são bibliotecas nativas do sistema; todo o código e os scripts do app ficam nesta pasta. O instalador delas está incluído.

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
  window.py           # janela, cartões, terminal, ANSI
  theme.css           # tokens visuais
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
