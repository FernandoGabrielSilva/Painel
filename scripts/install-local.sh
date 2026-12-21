#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

BIN="$HOME/.local/bin/painel"
APP_DIR="$HOME/.local/share/painel"

install -Dm644 painel.py "$APP_DIR/painel.py"
cp -a app/. "$APP_DIR/app/"
find "$APP_DIR/app" -type d -name __pycache__ -prune -exec rm -rf {} +

install -Dm755 app/scripts/install-wallpaper-engine.sh "$APP_DIR/app/scripts/install-wallpaper-engine.sh"
install -Dm755 app/scripts/enable-sudo-pwfeedback.sh "$APP_DIR/app/scripts/enable-sudo-pwfeedback.sh"
install -Dm644 io.github.fernandogabrielsilva.painel.desktop "$HOME/.local/share/applications/io.github.fernandogabrielsilva.painel.desktop"

mkdir -p "$HOME/.local/bin"
cat > "$BIN" <<EOF
#!/usr/bin/env bash
exec python3 "$APP_DIR/painel.py" "\$@"
EOF
chmod +x "$BIN"

echo "Instalado em $BIN"
