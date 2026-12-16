#!/usr/bin/env bash
set -Eeuo pipefail

# ==========================================
# WALLPAPER ENGINE KDE + NOCTALIA W ENGINE
# Portable installer (multi-distro)
# ==========================================

REPO="WallpaperEngineLover/linux-wallpaperengine-kde"
ARCHIVE="linux-wallpaperengine-kde-portable-x86_64.tar.gz"

INSTALL_DIR="$HOME/.local/share/linux-wallpaperengine-kde"
PLUGIN="$HOME/.local/state/noctalia/plugins/materialized/community/w-engine/start.luau"
BACKUP="${PLUGIN}.bak"

TMP="$(mktemp -d)"
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT

echo "======================================"
echo " Wallpaper Engine (KDE) installer"
echo "======================================"

# 1. Check required tools
for cmd in curl tar python3; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "ERROR: required command not found: $cmd"
    echo "Install it with your distribution package manager and try again."
    exit 1
  fi
done

# Pick a privilege escalator for system package install.
# Inside the embedded terminal (-t 0) sudo prompts there; otherwise use pkexec.
SUDO=""
if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  if [[ -t 0 ]] && command -v sudo >/dev/null 2>&1; then
    SUDO="sudo"
  elif command -v pkexec >/dev/null 2>&1; then
    SUDO="pkexec"
  elif command -v sudo >/dev/null 2>&1; then
    SUDO="sudo"
  else
    echo "ERROR: need sudo or pkexec to install system dependencies."
    exit 1
  fi
fi

run_root() {
  if [[ -n "$SUDO" ]]; then
    "$SUDO" "$@"
  else
    "$@"
  fi
}

install_deps() {
  echo
  echo "[1/6] Installing dependencies..."

  if command -v pacman >/dev/null 2>&1; then
    run_root pacman -S --needed --noconfirm \
      mesa libglvnd \
      libxrandr libxinerama libxcomposite libxdamage \
      libxcursor libxi libxxf86vm \
      wayland wayland-protocols \
      libpulse alsa-lib \
      nss at-spi2-core libcups \
      pango cairo gtk3 \
      libdrm libxshmfence libxkbcommon

  elif command -v apt-get >/dev/null 2>&1; then
    run_root apt-get update
    run_root apt-get install -y \
      libgl1 libegl1 libgles2 \
      libxrandr2 libxinerama1 libxcomposite1 libxdamage1 \
      libxcursor1 libxi6 libxxf86vm1 \
      libwayland-client0 libwayland-egl1 \
      libpulse0 libasound2 \
      libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 \
      libpango-1.0-0 libcairo2 libgtk-3-0 \
      libdrm2 libxshmfence1 libxkbcommon0

  elif command -v dnf >/dev/null 2>&1; then
    run_root dnf install -y \
      mesa-libGL mesa-libEGL mesa-libGLES \
      libXrandr libXinerama libXcomposite libXdamage \
      libXcursor libXi libXxf86vm \
      wayland wayland-protocols \
      pulseaudio-libs alsa-lib \
      nss at-spi2-core cups-libs \
      pango cairo gtk3 \
      libdrm libxshmfence libxkbcommon

  elif command -v zypper >/dev/null 2>&1; then
    run_root zypper --non-interactive install \
      Mesa-libGL1 Mesa-libEGL1 \
      libXrandr2 libXinerama1 libXcomposite1 libXdamage1 \
      libXcursor1 libXi6 libXxf86vm1 \
      libwayland-client0 libwayland-egl1 \
      libpulse0 alsa-lib \
      mozilla-nss libatk-1_0-0 libatk-bridge-2_0-0 libcups2 \
      libpango-1_0-0 libcairo2 gtk3 \
      libdrm2 libxshmfence1 libxkbcommon0

  else
    echo "ERROR: no supported package manager found (pacman/apt-get/dnf/zypper)."
    echo "Install the Wallpaper Engine dependencies manually, then re-run."
    exit 1
  fi
}

install_deps

# 2. Download latest portable release
echo
echo "[2/6] Downloading Wallpaper Engine (latest portable)..."
URL="https://github.com/$REPO/releases/latest/download/$ARCHIVE"
curl -fL --retry 3 --progress-bar "$URL" -o "$TMP/$ARCHIVE"

# 3. Extract and validate
echo
echo "[3/6] Extracting files..."
mkdir -p "$TMP/extracted"
tar -xzf "$TMP/$ARCHIVE" -C "$TMP/extracted"

ENGINE_SOURCE="$(find "$TMP/extracted" -type f -name linux-wallpaperengine -perm -u+x | head -n 1)"
if [[ -z "$ENGINE_SOURCE" ]]; then
  echo "ERROR: executable not found in the downloaded archive."
  exit 1
fi

SOURCE_DIR="$(dirname "$ENGINE_SOURCE")"

# Validate before installing
"$ENGINE_SOURCE" --help >/dev/null 2>&1 || true

# 4. Install into user directory
echo
echo "[4/6] Installing files..."
mkdir -p "$(dirname "$INSTALL_DIR")"
OLD_DIR="${INSTALL_DIR}.previous"
rm -rf "$OLD_DIR"

if [[ -d "$INSTALL_DIR" ]]; then
  mv "$INSTALL_DIR" "$OLD_DIR"
fi

if ! mv "$SOURCE_DIR" "$INSTALL_DIR"; then
  [[ -d "$OLD_DIR" ]] && mv "$OLD_DIR" "$INSTALL_DIR"
  echo "ERROR: could not install to $INSTALL_DIR."
  exit 1
fi

ENGINE="$INSTALL_DIR/linux-wallpaperengine"
if [[ ! -x "$ENGINE" ]]; then
  echo "ERROR: installed executable not found."
  [[ -d "$OLD_DIR" ]] && mv "$OLD_DIR" "$INSTALL_DIR"
  exit 1
fi

rm -rf "$OLD_DIR"

# 5. Check Steam assets
echo
echo "[5/6] Checking Steam Wallpaper Engine assets..."
ASSETS="$HOME/.local/share/Steam/steamapps/common/wallpaper_engine/assets"
if [[ ! -d "$ASSETS" ]]; then
  ASSETS="$HOME/.steam/steam/steamapps/common/wallpaper_engine/assets"
fi

if [[ ! -d "$ASSETS" ]]; then
  echo "ERROR: Wallpaper Engine assets not found."
  echo "Make sure Wallpaper Engine is installed via Steam on this user."
  echo "Checked:"
  echo "  - $HOME/.local/share/Steam/steamapps/common/wallpaper_engine/assets"
  echo "  - $HOME/.steam/steam/steamapps/common/wallpaper_engine/assets"
  exit 1
fi

# 6. Configure Noctalia W Engine plugin
echo
echo "[6/6] Configuring Noctalia W Engine plugin..."
if [[ ! -f "$PLUGIN" ]]; then
  echo "ERROR: Noctalia W Engine plugin not found:"
  echo "  $PLUGIN"
  echo "Install/enable the W Engine plugin in Noctalia, then re-run."
  exit 1
fi

if [[ ! -f "$BACKUP" ]]; then
  cp "$PLUGIN" "$BACKUP"
  echo "Backup created: $BACKUP"
fi

python3 - "$PLUGIN" "$ENGINE" <<'PY'
import pathlib
import re
import sys

path = pathlib.Path(sys.argv[1])
engine = sys.argv[2]
content = path.read_text(encoding="utf-8")

pattern = r'^[ \t]*local cmd = "setsid .*?linux-wallpaperengine "\s*$'
replacement = f'\tlocal cmd = "setsid {engine} "'

updated, count = re.subn(
    pattern,
    lambda _: replacement,
    content,
    count=1,
    flags=re.MULTILINE,
)

if count != 1:
    print("ERROR: could not find the expected W Engine launch line to update.")
    sys.exit(1)

path.write_text(updated, encoding="utf-8")
print("W Engine command updated.")
PY

echo
echo "======================================"
echo " INSTALLATION COMPLETE"
echo "======================================"
echo
echo "Executable: $ENGINE"
echo "Assets:     $ASSETS"
echo "Plugin:     $PLUGIN"
echo
echo "Open Noctalia and click Apply in W Engine settings."