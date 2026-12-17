#!/usr/bin/env bash
set -Eeuo pipefail

# ================================================
# WALLPAPER ENGINE KDE - CACHYOS / HYPRLAND
# Instalação completa + integração Noctalia W Engine
# ================================================

REPO="WallpaperEngineLover/linux-wallpaperengine-kde"
ARCHIVE="linux-wallpaperengine-kde-portable-x86_64.tar.gz"
RELEASE_URL="https://github.com/${REPO}/releases/latest/download/${ARCHIVE}"

INSTALL_DIR="$HOME/.local/share/linux-wallpaperengine-kde"
PLUGIN="$HOME/.local/state/noctalia/plugins/materialized/community/w-engine/start.luau"
WRAPPER="/usr/local/bin/linux-wallpaperengine"

TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
TMP="$(mktemp -d)"
STAGE="${INSTALL_DIR}.new"

cleanup() {
    rm -rf "$TMP" "$STAGE"
}
trap cleanup EXIT

fail() {
    echo
    echo "ERRO: $*"
    exit 1
}

echo "============================================"
echo " WALLPAPER ENGINE KDE - INSTALADOR COMPLETO"
echo "============================================"

# 1. Verificações
echo
echo "[1/7] Verificando sistema..."

[[ "$(uname -m)" == "x86_64" ]] || fail "Este instalador requer x86_64."
[[ -f "$PLUGIN" ]] || fail "Plugin W Engine não encontrado: $PLUGIN"

for cmd in curl tar python3 pacman sudo; do
    command -v "$cmd" >/dev/null 2>&1 || fail "Comando ausente: $cmd"
done

ENGINE_LINE="$(grep -cE '^[[:space:]]*local cmd = "setsid .*linux-wallpaperengine "' "$PLUGIN" || true)"
[[ "$ENGINE_LINE" == "1" ]] || fail "Não encontrei exatamente a linha de inicialização esperada no plugin."

# 2. Dependências oficiais para Arch
echo
echo "[2/7] Instalando dependências..."

sudo pacman -S --needed \
    glew freeglut sdl2 lz4 glm glfw \
    fftw freetype2 harfbuzz dbus \
    libxrandr libxinerama libxcomposite libxdamage \
    libxcursor libxi libxxf86vm \
    wayland wayland-protocols mesa gmp \
    nss at-spi2-core libcups libxkbcommon \
    pango cairo alsa-lib libdrm libxshmfence

# 3. Download
echo
echo "[3/7] Baixando versão portable oficial..."

curl -fL --retry 3 \
    "$RELEASE_URL" \
    -o "$TMP/$ARCHIVE" || fail "Não foi possível baixar o arquivo."

[[ -s "$TMP/$ARCHIVE" ]] || fail "Arquivo baixado está vazio."

# 4. Extração
echo
echo "[4/7] Extraindo todos os arquivos..."

tar -xzf "$TMP/$ARCHIVE" -C "$TMP" ||
    fail "Falha ao extrair o arquivo."

SOURCE_DIR="$TMP/linux-wallpaperengine-kde-portable-x86_64"

[[ -x "$SOURCE_DIR/linux-wallpaperengine" ]] ||
    fail "Executável não encontrado na versão portable."

# Copiar a pasta COMPLETA, incluindo lib, V8, CEF,
# helpers, locales, recursos e arquivos auxiliares.
mkdir -p "$(dirname "$INSTALL_DIR")"
rm -rf "$STAGE"
mkdir -p "$STAGE"
cp -a "$SOURCE_DIR/." "$STAGE/"

# Teste de inicialização
(
    cd "$STAGE"
    ./linux-wallpaperengine --help >/dev/null 2>&1
) || fail "O novo renderizador não conseguiu iniciar."

# 5. Instalação com backup
echo
echo "[5/7] Instalando renderizador..."

OLD_INSTALL=""

if [[ -d "$INSTALL_DIR" ]]; then
    OLD_INSTALL="${INSTALL_DIR}.backup.${TIMESTAMP}"
    mv "$INSTALL_DIR" "$OLD_INSTALL"
fi

if ! mv "$STAGE" "$INSTALL_DIR"; then
    if [[ -n "$OLD_INSTALL" && -d "$OLD_INSTALL" ]]; then
        mv "$OLD_INSTALL" "$INSTALL_DIR"
    fi
    fail "Falha ao instalar. Instalação anterior preservada."
fi

ENGINE="$INSTALL_DIR/linux-wallpaperengine"

# 6. Comando genérico permanente
echo
echo "[6/7] Configurando comando do sistema..."

WRAPPER_TMP="$TMP/linux-wallpaperengine"

{
    echo '#!/bin/sh'
    echo '# WALLPAPERENGINE-KDE-MANAGED'
    printf 'exec "%s" "$@"\n' "$ENGINE"
} > "$WRAPPER_TMP"

if [[ -e "$WRAPPER" ]] &&
   ! grep -q "WALLPAPERENGINE-KDE-MANAGED" "$WRAPPER" 2>/dev/null; then
    sudo cp -a "$WRAPPER" "${WRAPPER}.backup.${TIMESTAMP}"
fi

sudo install -D -m 755 "$WRAPPER_TMP" "$WRAPPER"

# 7. Integração com Noctalia
echo
echo "[7/7] Integrando ao Noctalia W Engine..."

python3 - "$PLUGIN" "$ENGINE" <<'PY'
from pathlib import Path
from datetime import datetime
import re
import sys

plugin = Path(sys.argv[1])
engine = sys.argv[2]

content = plugin.read_text(encoding="utf-8")

expected = f'local cmd = "setsid {engine} "'

if expected in content:
    print("Plugin já está configurado para o novo renderizador.")
    sys.exit(0)

pattern = r'^([ \t]*local cmd = "setsid ).*linux-wallpaperengine "\s*$'

updated, count = re.subn(
    pattern,
    lambda match: match.group(1) + engine + ' "',
    content,
    count=1,
    flags=re.MULTILINE,
)

if count != 1:
    print("ERRO: não foi possível localizar o comando de inicialização.")
    sys.exit(1)

backup = plugin.with_name(
    plugin.name + ".backup." +
    datetime.now().strftime("%Y%m%d-%H%M%S")
)

backup.write_text(content, encoding="utf-8")
plugin.write_text(updated, encoding="utf-8")

print("Plugin atualizado com sucesso.")
print("Backup:", backup)
PY

# Verificações finais
echo
echo "============================================"
echo " INSTALAÇÃO CONCLUÍDA!"
echo "============================================"

echo
echo "Renderizador:"
echo "$ENGINE"

echo
echo "Comando genérico:"
echo "$WRAPPER"

echo
echo "Plugin:"
echo "$PLUGIN"

echo
echo "Versão instalada:"
"$WRAPPER" --help 2>&1 | head -n 3 || true

echo
echo "Wallpapers da Steam não foram modificados."
echo "O renderizador antigo não foi desinstalado."
echo
echo "Abra o Noctalia e clique em Apply no W Engine."
echo "============================================"
