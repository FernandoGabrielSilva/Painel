#!/usr/bin/env bash
set -Eeuo pipefail

# Instala as bibliotecas nativas usadas pelo Painel (GTK 4 + libadwaita + PyGObject).
# O código e os scripts do aplicativo ficam dentro da pasta; GTK é uma biblioteca
# do sistema e precisa ser instalada pelo gerenciador de pacotes da distro.

echo "==> Instalando dependências do Painel (GTK 4 + libadwaita + PyGObject)"

SUDO=""
if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  if command -v sudo >/dev/null 2>&1; then
    SUDO="sudo"
  elif command -v pkexec >/dev/null 2>&1; then
    SUDO="pkexec"
  else
    echo "ERRO: execute como root ou instale sudo/pkexec."
    exit 1
  fi
fi

run_root() { if [[ -n "$SUDO" ]]; then "$SUDO" "$@"; else "$@"; fi; }

if command -v pacman >/dev/null 2>&1; then
  run_root pacman -S --needed --noconfirm gtk4 libadwaita python-gobject
elif command -v apt-get >/dev/null 2>&1; then
  run_root apt-get update
  run_root apt-get install -y python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
elif command -v dnf >/dev/null 2>&1; then
  run_root dnf install -y python3-gobject gtk4 libadwaita
elif command -v zypper >/dev/null 2>&1; then
  run_root zypper --non-interactive install python3-gobject gtk4 libadwaita
else
  echo "ERRO: gerenciador de pacotes não suportado (pacman/apt/dnf/zypper)."
  echo "Instale manualmente: GTK 4, libadwaita e PyGObject (gi)."
  exit 1
fi

echo "✔ Pronto. Rode: ./run.sh"
