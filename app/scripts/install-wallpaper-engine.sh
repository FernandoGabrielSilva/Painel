#!/usr/bin/env bash
set -Eeuo pipefail

# ==========================================================
# LINUX WALLPAPER ENGINE MPRIS - CACHYOS / ARCH / HYPRLAND
# Download + dependências + patch MPRIS + build + instalação
# Integração Noctalia W Engine
# ==========================================================

REPO="https://github.com/AzPepoze/linux-wallpaperengine.git"
WORK="$HOME/Aplicativos/linux-wallpaperengine-mpris"
INSTALL_DIR="$HOME/.local/share/linux-wallpaperengine-mpris"
CONFIG_DIR="$HOME/.config/linux-wallpaperengine-mpris"
CONFIG_FILE="$CONFIG_DIR/config.json"
BIN_DIR="$HOME/.local/bin"
WRAPPER="$BIN_DIR/linux-wallpaperengine"
PLUGIN="$HOME/.local/state/noctalia/plugins/materialized/community/w-engine/start.luau"

TMP="$(mktemp -d)"
STAGE="${INSTALL_DIR}.new"
BACKUP="${INSTALL_DIR}.backup.$(date +%Y%m%d-%H%M%S)"

cleanup() {
    rm -rf -- "$TMP" "$STAGE"
}
trap cleanup EXIT

say() {
    printf '\n\033[1;36m==> %s\033[0m\n' "$*"
}

fail() {
    printf '\n\033[1;31mERRO: %s\033[0m\n' "$*" >&2
    exit 1
}

[[ "$EUID" -ne 0 ]] || fail "Execute como usuário normal, sem sudo."
[[ "$(uname -m)" == "x86_64" ]] || fail "Este instalador requer x86_64."

for cmd in git curl python3 pacman sudo; do
    command -v "$cmd" >/dev/null 2>&1 || fail "Comando ausente: $cmd"
done

[[ -f "$PLUGIN" ]] || fail "Plugin Noctalia W Engine não encontrado: $PLUGIN"

say "1/8 - Instalando dependências"

sudo pacman -S --needed \
    base-devel gcc pkgconf git curl cmake ninja python \
    xmake vulkan-icd-loader shader-slang \
    libx11 libxcursor libxi libxrandr libxinerama \
    libxcomposite libxdamage libxshmfence libxxf86vm \
    ffmpeg libva libdrm \
    wayland wayland-protocols libxkbcommon \
    systemd qt6-webengine \
    libpulse alsa-lib nss at-spi2-core libcups \
    pango cairo

for cmd in xmake pkg-config wayland-scanner; do
    command -v "$cmd" >/dev/null 2>&1 || fail "Comando ausente após instalação de dependências: $cmd"
done

say "2/8 - Baixando o código-fonte"

mkdir -p "$(dirname "$WORK")"

if [[ -d "$WORK/.git" ]]; then
    git -C "$WORK" fetch --all --tags
    git -C "$WORK" pull --ff-only
else
    if [[ -e "$WORK" ]]; then
        mv "$WORK" "${WORK}.backup.$(date +%Y%m%d-%H%M%S)"
    fi
    git clone --recurse-submodules "$REPO" "$WORK"
fi

cd "$WORK"

git submodule update --init --recursive

[[ -f xmake.lua ]] || fail "O repositório baixado não contém xmake.lua."
[[ -s src/shared/media/mpris_source.cpp ]] || fail "Código MPRIS não encontrado."

say "3/8 - Verificando dependências MPRIS"

pkg-config --exists libsystemd || fail "libsystemd não encontrado."
pkg-config --exists libcurl || fail "libcurl não encontrado."

printf 'libsystemd: %s\n' "$(pkg-config --modversion libsystemd)"
printf 'libcurl: %s\n' "$(pkg-config --modversion libcurl)"

say "4/8 - Aplicando melhorias MPRIS"

# O instalador não sobrescreve silenciosamente uma implementação diferente.
# Ele verifica se as melhorias já estão presentes no código baixado.
if ! grep -q 'loadRemoteThumbnail' src/shared/media/mpris_source.cpp; then
    fail "O repositório baixado não contém o suporte HTTP/HTTPS de capas. Não vou aplicar modificações incompatíveis automaticamente. É necessário usar a revisão do código-fonte correspondente às alterações MPRIS."
fi

if ! grep -q 'pkgconfig::libcurl' xmake.lua; then
    fail "O xmake.lua não declara libcurl para MPRIS. A revisão baixada não corresponde à versão preparada."
fi

if ! grep -q 'SubTitle' src/shared/media/mpris_metadata.h; then
    fail "O mapeamento de metadados MPRIS não corresponde à versão preparada."
fi

say "5/8 - Configurando compilação"

LAYER_XML="third_party/wlr-protocols/unstable/wlr-layer-shell-unstable-v1.xml"

[[ -s "$LAYER_XML" ]] || fail "Protocolo wlr-layer-shell ausente."

xmake f -m release \
    --mpris=y \
    --layer_shell=y \
    --xkbcommon=y \
    --web=y \
    -y

say "6/8 - Compilando"

xmake build linux-wallpaperengine \
    linux-wallpaperengine-webrender \
    mpris wayland x11

RELEASE="$WORK/bin/release"

REQUIRED=(
    "$RELEASE/linux-wallpaperengine"
    "$RELEASE/linux-wallpaperengine-webrender"
    "$RELEASE/libmpris.so"
    "$RELEASE/libwayland.so"
    "$RELEASE/libx11.so"
)

for file in "${REQUIRED[@]}"; do
    [[ -s "$file" ]] || fail "Artefato compilado ausente: $file"
done

"$RELEASE/linux-wallpaperengine" --help >/dev/null 2>&1 ||
    fail "O executável não passou na verificação."

say "7/8 - Instalando"

mkdir -p "$STAGE" "$CONFIG_DIR" "$BIN_DIR"

install -m755 "$RELEASE/linux-wallpaperengine" "$STAGE/"
install -m755 "$RELEASE/linux-wallpaperengine-webrender" "$STAGE/"
install -m755 "$RELEASE/libmpris.so" "$STAGE/"
install -m755 "$RELEASE/libwayland.so" "$STAGE/"
install -m755 "$RELEASE/libx11.so" "$STAGE/"

[[ ! -f LICENSE ]] || install -m644 LICENSE "$STAGE/"

if [[ -d "$INSTALL_DIR" ]]; then
    mv "$INSTALL_DIR" "$BACKUP"
fi

if ! mv "$STAGE" "$INSTALL_DIR"; then
    if [[ -d "$BACKUP" ]]; then
        mv "$BACKUP" "$INSTALL_DIR"
    fi
    fail "Não foi possível ativar a instalação. A versão anterior foi restaurada."
fi

if [[ ! -s "$CONFIG_FILE" ]]; then
    if [[ -f config.example.json ]]; then
        cp config.example.json "$CONFIG_FILE"
    else
        printf '{}\n' > "$CONFIG_FILE"
    fi
fi

# Localiza a instalação do Wallpaper Engine na Steam.
ENGINE_PATH=""

for candidate in \
    "$HOME/.local/share/Steam/steamapps/common/wallpaper_engine" \
    "$HOME/.steam/steam/steamapps/common/wallpaper_engine" \
    "$HOME/.steam/root/steamapps/common/wallpaper_engine" \
    "$HOME/Steam/steamapps/common/wallpaper_engine"; do

    if [[ -d "$candidate/assets" ]]; then
        ENGINE_PATH="$candidate"
        break
    fi
done

if [[ -z "$ENGINE_PATH" ]]; then
    for vdf in \
        "$HOME/.local/share/Steam/steamapps/libraryfolders.vdf" \
        "$HOME/.steam/steam/steamapps/libraryfolders.vdf"; do

        [[ -f "$vdf" ]] || continue

        while IFS= read -r library; do
            candidate="$library/steamapps/common/wallpaper_engine"
            if [[ -d "$candidate/assets" ]]; then
                ENGINE_PATH="$candidate"
                break
            fi
        done < <(
            python3 - "$vdf" <<'PY'
import re, sys
data = open(sys.argv[1], encoding="utf-8", errors="ignore").read()
for path in re.findall(r'"path"\s*"([^"]+)"', data):
    print(path.replace("\\\\", "\\"))
PY
        )

        [[ -n "$ENGINE_PATH" ]] && break
    done
fi

if [[ -z "$ENGINE_PATH" ]]; then
    printf '\nNão encontrei automaticamente a pasta do Wallpaper Engine.\n'
    if [[ -t 0 ]]; then
        read -r -e -p "Informe a pasta que contém assets/ (Enter para configurar depois): " ENGINE_PATH
    fi
fi

if [[ -n "$ENGINE_PATH" ]]; then
    ENGINE_PATH="$(realpath -m "$ENGINE_PATH")"
    [[ -d "$ENGINE_PATH/assets" ]] ||
        fail "A pasta informada não contém assets/: $ENGINE_PATH"
fi

ENGINE_PATH="$ENGINE_PATH" CONFIG_FILE="$CONFIG_FILE" python3 <<'PY'
import json, os
path = os.environ["CONFIG_FILE"]

try:
    with open(path, encoding="utf-8") as f:
        config = json.load(f)
except (OSError, json.JSONDecodeError):
    config = {}

config["engine_path"] = os.environ.get("ENGINE_PATH", "")
config.setdefault("default_wallpaper", "")
config.setdefault("log_level", "info")

tmp = path + ".tmp"
with open(tmp, "w", encoding="utf-8") as f:
    json.dump(config, f, ensure_ascii=False, indent=4)
    f.write("\n")

os.replace(tmp, path)
PY

# Wrapper no caminho que o plugin consegue encontrar.
WRAPPER_TMP="$TMP/linux-wallpaperengine"

cat > "$WRAPPER_TMP" <<EOF
#!/usr/bin/env bash
exec "$INSTALL_DIR/linux-wallpaperengine" --config "$CONFIG_FILE" "\$@"
EOF

install -m755 "$WRAPPER_TMP" "$WRAPPER"

say "8/8 - Configurando Noctalia W Engine"

python3 - "$PLUGIN" "$WRAPPER" <<'PY'
from pathlib import Path
from datetime import datetime
import re, sys

plugin = Path(sys.argv[1])
wrapper = sys.argv[2]
content = plugin.read_text(encoding="utf-8")

pattern = r'^([ \t]*local cmd = "setsid ).*linux-wallpaperengine "\s*$'
updated, count = re.subn(
    pattern,
    lambda m: m.group(1) + wrapper + ' "',
    content,
    count=1,
    flags=re.M,
)

if count != 1:
    raise SystemExit(
        "Não encontrei exatamente uma linha de inicialização reconhecida no plugin. "
        "O arquivo original foi preservado."
    )

if updated != content:
    backup = plugin.with_name(
        plugin.name + ".backup." + datetime.now().strftime("%Y%m%d-%H%M%S")
    )
    backup.write_text(content, encoding="utf-8")
    plugin.write_text(updated, encoding="utf-8")
    print("Backup do plugin:", backup)
else:
    print("Plugin já está configurado.")
PY

printf '\n'
printf '============================================\n'
printf ' INSTALAÇÃO FINALIZADA\n'
printf '============================================\n'
printf 'Engine:       %s\n' "$INSTALL_DIR"
printf 'Comando:      %s\n' "$WRAPPER"
printf 'Configuração: %s\n' "$CONFIG_FILE"
printf 'Plugin:       %s\n' "$PLUGIN"
printf '\nReinicie o Noctalia para carregar a integração.\n'
