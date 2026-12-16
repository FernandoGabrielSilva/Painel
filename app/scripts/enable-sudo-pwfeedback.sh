#!/usr/bin/env bash
set -Eeuo pipefail

# Enables asterisks feedback when typing sudo password.
# Works on any Linux distribution (uses /etc/sudoers.d).

FILE="/etc/sudoers.d/pwfeedback"
LINE="Defaults        pwfeedback"

echo "==> Configuring sudo password asterisks (pwfeedback)"

# Re-run as root if needed.
# Inside the embedded terminal (-t 0) sudo prompts there; otherwise use pkexec.
if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  if [[ -t 0 ]] && command -v sudo >/dev/null 2>&1; then
    echo "Requesting administrator privileges (sudo)..."
    exec sudo bash "$0" "$@"
  elif command -v pkexec >/dev/null 2>&1; then
    echo "Requesting administrator privileges (pkexec)..."
    exec pkexec bash "$0" "$@"
  elif command -v sudo >/dev/null 2>&1; then
    echo "Requesting administrator privileges (sudo)..."
    exec sudo bash "$0" "$@"
  else
    echo "ERROR: root privileges are required but neither pkexec nor sudo was found."
    exit 1
  fi
fi

if [[ ! -d /etc/sudoers.d ]]; then
  echo "ERROR: /etc/sudoers.d was not found on this system."
  exit 1
fi

echo "Checking file: $FILE"

if [[ ! -f "$FILE" ]]; then
  echo "Creating $FILE..."
  touch "$FILE"
fi

# Ensure correct permissions required by sudoers.d.
chmod 440 "$FILE"
chown root:root "$FILE" 2>/dev/null || true

if grep -qxF "$LINE" "$FILE"; then
  echo "The line '$LINE' already exists. Nothing to do."
else
  echo "Adding '$LINE' to $FILE..."
  printf '%s\n' "$LINE" >> "$FILE"
fi

# Validate sudoers configuration when visudo is available.
if command -v visudo >/dev/null 2>&1; then
  echo "Validating sudoers configuration..."
  visudo -cf "$FILE"
fi

echo "✅ Sudo password asterisks configured successfully."