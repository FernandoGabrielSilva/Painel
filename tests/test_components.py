from __future__ import annotations

import os
import unittest
from pathlib import Path

# GTK needs a display; skip gracefully when unavailable.
_HAVE_DISPLAY = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))

try:
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gtk

    Adw.init()
    _GTK_OK = True
except Exception:  # pragma: no cover - environment dependent
    _GTK_OK = False

from app.actions import Action

if _GTK_OK:
    from app import components


@unittest.skipUnless(_HAVE_DISPLAY and _GTK_OK, "GTK display not available")
class ComponentsTest(unittest.TestCase):
    def test_tool_row_returns_all_wiring_widgets(self) -> None:
        action = Action("x", "t", "d", Path("/bin/true"), "emblem-system-symbolic", False)
        row, widgets = components.tool_row(
            action,
            title="T",
            description="D",
            permission="root",
            category="C",
            status="ready",
            needs_root=True,
            on_execute=lambda *_: None,
        )
        self.assertEqual(
            set(widgets),
            {"button", "spinner", "title", "description", "permission", "category", "status", "meta"},
        )
        self.assertIn("panel-tool-row", row.get_css_classes())
        self.assertIn("panel-tool-row-list", row.get_css_classes())

    def test_status_dot_rejects_unknown_states(self) -> None:
        for state in components.STATUS_STATES:
            self.assertIn(f"panel-status-dot-{state}", components.status_dot(state).get_css_classes())
        with self.assertRaises(ValueError):
            components.status_dot("unknown")

    def test_sidebar_footer_exposes_live_widgets(self) -> None:
        footer, widgets = components.sidebar_footer()
        self.assertEqual(set(widgets), {"dot", "status", "mode", "theme", "shortcuts"})
        self.assertIn("panel-sidebar-footer", footer.get_css_classes())

    def test_primitives_do_not_use_clamp_or_bordered_card_classes(self) -> None:
        source = Path(components.__file__).read_text(encoding="utf-8")
        self.assertNotIn("Adw.Clamp", source)
        for forbidden in ("panel-settings-card", "panel-action-card", "panel-card-icon"):
            self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main()
