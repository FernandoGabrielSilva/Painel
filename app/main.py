from __future__ import annotations

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gio  # noqa: E402

from .window import PanelWindow  # noqa: E402

APP_ID = "com.github.FernandoGabrielSilva.Painel"


class PanelApplication(Adw.Application):
    def __init__(self) -> None:
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_activate(self) -> None:  # noqa: N802
        win = self.get_active_window()
        if win is None:
            win = PanelWindow(self)
        win.present()


def main() -> int:
    return PanelApplication().run([])
