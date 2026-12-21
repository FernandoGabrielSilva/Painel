#!/usr/bin/env bash
set -Eeuo pipefail

# ==========================================================
# LINUX WALLPAPER ENGINE KDE - CACHYOS / ARCH / HYPRLAND
# Instala o pacote portátil oficial do fork KDE.
# Mantém a instalação MPRIS anterior separada.
# Integra o executável com o Noctalia W Engine.
# ==========================================================

REPO_URL="https://github.com/WallpaperEngineLover/linux-wallpaperengine-kde"
RELEASE_URL="https://github.com/WallpaperEngineLover/linux-wallpaperengine-kde/releases/latest/download/linux-wallpaperengine-kde-portable-x86_64.tar.gz"

INSTALL_DIR="$HOME/.local/share/linux-wallpaperengine-kde"
BIN_DIR="$HOME/.local/bin"
WRAPPER="$BIN_DIR/linux-wallpaperengine"
PLUGIN="$HOME/.local/state/noctalia/plugins/materialized/community/w-engine/start.luau"

TMP="$(mktemp -d)"
STAMP="$(date +%Y%m%d-%H%M%S)"
cleanup() { rm -rf -- "$TMP"; }
trap cleanup EXIT

say() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31mERRO: %s\033[0m\n' "$*" >&2; exit 1; }

[[ "$EUID" -ne 0 ]] || fail "Execute como usuário normal, sem sudo."
[[ "$(uname -m)" == x86_64 ]] || fail "Este pacote requer x86_64."

for cmd in curl tar python3 pacman sudo; do
    command -v "$cmd" >/dev/null 2>&1 || fail "Comando ausente: $cmd"
done

[[ -f "$PLUGIN" ]] || fail "Plugin Noctalia W Engine não encontrado: $PLUGIN"

say "1/6 - Instalando bibliotecas de sistema necessárias"
sudo pacman -S --needed \
    glew freeglut sdl2 lz4 glm glfw libpulse fftw \
    freetype2 harfbuzz dbus libxrandr libxinerama \
    libxcomposite libxdamage libxcursor libxi libxxf86vm \
    wayland wayland-protocols mesa gmp nss at-spi2-core \
    libcups libxkbcommon pango cairo alsa-lib libdrm \
    libxshmfence

say "2/6 - Baixando a versão portátil mais recente do KDE fork"
ARCHIVE="$TMP/linux-wallpaperengine-kde-portable-x86_64.tar.gz"
curl -fL --retry 3 --retry-delay 2 "$RELEASE_URL" -o "$ARCHIVE"
[[ -s "$ARCHIVE" ]] || fail "O download do pacote portátil falhou."

say "3/6 - Validando e extraindo o pacote"
tar -tzf "$ARCHIVE" >/dev/null || fail "O arquivo baixado não é um tar.gz válido."
mkdir -p "$TMP/extract"
tar -xzf "$ARCHIVE" -C "$TMP/extract"

ENGINE_SOURCE="$(find "$TMP/extract" -type f -name linux-wallpaperengine -perm -u+x -print -quit)"
[[ -n "$ENGINE_SOURCE" ]] || fail "Não encontrei o executável linux-wallpaperengine dentro do pacote."

SOURCE_DIR="$(dirname "$ENGINE_SOURCE")"
STAGE="${INSTALL_DIR}.new"
rm -rf -- "$STAGE"
mkdir -p "$STAGE"
cp -a "$SOURCE_DIR/." "$STAGE/"

[[ -x "$STAGE/linux-wallpaperengine" ]] || fail "O executável não foi instalado corretamente."
"$STAGE/linux-wallpaperengine" --help >/dev/null 2>&1 \
    || fail "O executável foi extraído, mas não conseguiu iniciar. Verifique as bibliotecas do sistema."

say "4/6 - Ativando a instalação KDE sem apagar a versão MPRIS"
mkdir -p "$HOME/.local/share" "$BIN_DIR"
if [[ -d "$INSTALL_DIR" ]]; then
    mv "$INSTALL_DIR" "${INSTALL_DIR}.backup.${STAMP}"
    echo "Instalação KDE anterior guardada em: ${INSTALL_DIR}.backup.${STAMP}"
fi
mv "$STAGE" "$INSTALL_DIR"

# Preserva o wrapper atualmente instalado, que pode ser o da versão MPRIS.
if [[ -e "$WRAPPER" ]]; then
    cp -a "$WRAPPER" "${WRAPPER}.backup.${STAMP}"
    echo "Wrapper anterior guardado em: ${WRAPPER}.backup.${STAMP}"
fi

say "5/6 - Criando wrapper compatível com o Noctalia"
cat > "$TMP/linux-wallpaperengine-wrapper" <<EOF
#!/usr/bin/env bash
set -Eeuo pipefail
ENGINE="$INSTALL_DIR/linux-wallpaperengine"

if [[ ! -x "\$ENGINE" ]]; then
    echo "Erro: executável KDE não encontrado: \$ENGINE" >&2
    exit 127
fi

# O fork KDE aceita --bg e também o ID/caminho posicional.
# Mantemos os argumentos do Noctalia sem reordená-los.
exec "\$ENGINE" "\$@"
EOF
install -m755 "$TMP/linux-wallpaperengine-wrapper" "$WRAPPER"

say "6/6 - Integrando o executável ao Noctalia W Engine"
python3 - "$PLUGIN" "$WRAPPER" "$STAMP" <<'PYPLUGIN'
from pathlib import Path
from datetime import datetime
import re, sys

plugin = Path(sys.argv[1])
wrapper = sys.argv[2]
stamp = sys.argv[3]
source = plugin.read_text(encoding="utf-8")

# Atualiza somente a linha que inicia o linux-wallpaperengine.
pattern = r'^([ \t]*local cmd = "setsid ).*linux-wallpaperengine "\s*$'
replacement = lambda m: m.group(1) + wrapper + ' "'
updated, count = re.subn(pattern, replacement, source, count=1, flags=re.M)

if count != 1:
    raise SystemExit(
        "Não encontrei exatamente a linha esperada no plugin. "
        "O plugin original foi preservado e não foi alterado."
    )

backup = plugin.with_name(plugin.name + ".backup." + stamp)
backup.write_text(source, encoding="utf-8")
plugin.write_text(updated, encoding="utf-8")
print("Backup do plugin:", backup)
PYPLUGIN

printf '\nInstalação concluída.\n'
printf 'Projeto: %s\n' "$REPO_URL"
printf 'Versão instalada: %s\n' "$INSTALL_DIR"
printf 'Executável: %s\n' "$WRAPPER"
printf '\nA versão MPRIS anterior foi mantida separada em:\n'
printf '%s\n' "$HOME/.local/share/linux-wallpaperengine-mpris"
printf '\nReinicie o Noctalia para carregar o motor KDE.\n'
printf 'Para conferir a versão: %s --help\n' "$WRAPPER"
