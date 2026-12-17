#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
cargo build --release
install -Dm755 target/release/painel "$HOME/.local/bin/painel"
install -Dm644 app/theme.css "$HOME/.local/share/painel/app/theme.css"
install -Dm755 app/scripts/install-wallpaper-engine.sh "$HOME/.local/share/painel/scripts/install-wallpaper-engine.sh"
install -Dm755 app/scripts/enable-sudo-pwfeedback.sh "$HOME/.local/share/painel/scripts/enable-sudo-pwfeedback.sh"
install -Dm644 io.github.fernandogabrielsilva.painel.desktop "$HOME/.local/share/applications/io.github.fernandogabrielsilva.painel.desktop"
echo "Instalado em ~/.local/bin/painel"
