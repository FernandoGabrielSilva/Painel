from __future__ import annotations

from pathlib import Path

import unittest
from unittest.mock import patch

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk  # noqa: E402

from app import window  # noqa: E402
from app.theme import SystemColors  # noqa: E402


class WindowHelperTest(unittest.TestCase):
    def test_navigation_items(self) -> None:
        self.assertEqual(
            window.NAV_ITEMS,
            (
                ("overview", "view-grid-symbolic"),
                ("actions", "system-run-symbolic"),
                ("terminal", "utilities-terminal-symbolic"),
                ("settings", "emblem-system-symbolic"),
                ("about", "help-about-symbolic"),
            ),
        )

    def test_nav_label_translations(self) -> None:
        expected = {
            "pt_BR": ("Visão geral", "Ações", "Terminal", "Configurações", "Sobre"),
            "en_US": ("Overview", "Actions", "Terminal", "Settings", "About"),
        }
        for lang, labels in expected.items():
            for key, label in zip(dict(window.NAV_ITEMS), labels, strict=True):
                self.assertEqual(window.nav_label(key, lang), label)

    def test_page_shortcuts(self) -> None:
        pages = tuple(dict(window.NAV_ITEMS))
        for number, key in enumerate(pages, start=1):
            keyval = Gdk.keyval_from_name(str(number))
            self.assertEqual(window.page_for_shortcut(keyval), key)
        self.assertIsNone(window.page_for_shortcut(Gdk.keyval_from_name("F1")))

    def test_ansi_palette(self) -> None:
        colors = SystemColors(
            accent="#123456",
            error="#ff0000",
            warning="#ffff00",
            success="#00ff00",
            view_fg="#ffffff",
            fg="#cccccc",
        )
        self.assertEqual(
            window.ansi_palette(colors),
            {
                "ansi-red": "#ff0000",
                "ansi-green": "#00ff00",
                "ansi-yellow": "#ffff00",
                "ansi-blue": "#123456",
                "ansi-magenta": "#123456",
                "ansi-cyan": "#123456",
                "ansi-white": "#ffffff",
                "ansi-dim": "#cccccc",
            },
        )

    def test_animations_enabled(self) -> None:
        class Settings:
            def __init__(self, value: bool) -> None:
                self.value = value

            def get_property(self, name: str) -> bool:
                self.name = name
                return self.value

        for value in (True, False):
            settings = Settings(value)
            with patch.object(window.Gtk.Settings, "get_default", return_value=settings):
                self.assertIs(window.animations_enabled(), value)
            self.assertEqual(settings.name, "gtk-enable-animations")
        with patch.object(window.Gtk.Settings, "get_default", return_value=None):
            self.assertTrue(window.animations_enabled())

    def test_layout_mode(self) -> None:
        for width in (1920, 1600, 1366, 1280, 1120):
            self.assertEqual(window.layout_mode(width), "wide", width)
        self.assertEqual(window.layout_mode(1024), "compact")

    def test_runtime_wiring_preserves_real_pty_and_language(self) -> None:
        source = (window.__file__ and __import__("pathlib").Path(window.__file__).read_text(encoding="utf-8")) or ""
        for token in (
            "_runner.run(action)",
            "_runner.send(text",
            "_runner.stop()",
            "_runner.resize(*size)",
            "Gtk.ShortcutController",
            "Gdk.ContentProvider.new_for_value(text)",
            "panel-reduced-motion",
            "panel-compact-sidebar",
            "_set_active_nav(key)",
            "def _apply_language",
            "def do_close_request",
        ):
            self.assertIn(token, source, token)


    def test_shell_has_unified_status_and_no_bottom_bar(self) -> None:
        source = Path(window.__file__).read_text(encoding="utf-8")
        self.assertNotIn("def _build_status_bar", source)
        self.assertNotIn("def _build_side_card", source)
        self.assertIn("panel-sidebar-footer", source)
        self.assertIn("_sidebar_footer_widgets", source)
        self.assertNotIn("Adw.Clamp", source)
        self.assertIn("set_min_sidebar_width(232)", source)
        self.assertIn("set_max_sidebar_width(248)", source)

    def test_compact_rail_keeps_status_dot(self) -> None:
        css = Path(window.__file__).with_name("theme.css").read_text(encoding="utf-8")
        self.assertIn(".panel-compact-sidebar .panel-footer-dot", css)

    def test_new_redesign_keys_exist_in_both_languages(self) -> None:
        from app.i18n import _STRINGS
        keys = (
            "overview_desc", "status_tools", "status_terminal", "status_theme",
            "status_system", "status_value_ready", "status_value_available",
            "status_value_auto", "category_system", "permission_admin",
            "permission_local", "footer_ready", "footer_mode", "footer_shortcuts",
            "about_theme_dynamic", "updates_auto_backup",
        )
        for language in ("pt_BR", "en_US"):
            for key in keys:
                self.assertIn(key, _STRINGS[language], f"{language}:{key}")
                self.assertTrue(_STRINGS[language][key], f"{language}:{key}")


if __name__ == "__main__":
    unittest.main()
