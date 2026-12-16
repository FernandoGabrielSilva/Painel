#!/usr/bin/env python3
"""Launcher do Painel (GTK 4 + libadwaita).

Pode ser executado de qualquer diretório:
    python3 /caminho/para/Painel/painel.py
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _dependency_help(exc: Exception) -> None:
    print("ERRO: GTK 4 / libadwaita não disponíveis para Python.")
    print()
    print("Instale no seu sistema (são bibliotecas nativas, não entram na pasta):")
    print("  Arch / CachyOS : sudo pacman -S gtk4 libadwaita python-gobject")
    print("  Debian/Ubuntu  : sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1")
    print("  Fedora         : sudo dnf install python3-gobject gtk4 libadwaita")
    print("  openSUSE       : sudo zypper install python3-gobject gtk4 libadwaita")
    print()
    print(f"Detalhe: {exc}")


def main() -> int:
    try:
        import gi

        gi.require_version("Gtk", "4.0")
        gi.require_version("Adw", "1")
        from gi.repository import Adw, Gtk  # noqa: F401
    except Exception as exc:  # noqa: BLE001
        _dependency_help(exc)
        return 1

    from app.main import main as app_main

    return app_main()


if __name__ == "__main__":
    raise SystemExit(main())
