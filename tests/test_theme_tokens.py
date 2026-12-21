from __future__ import annotations

import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import theme

ROOT = Path(__file__).resolve().parents[1]

DERIVED_TOKENS = frozenset(
    {
        "panel_muted",
        "panel_muted_soft",
        "panel_fg_soft",
        "panel_border",
        "panel_border_strong",
        "panel_hover",
        "panel_sidebar_bg",
        "panel_card_bg",
        "panel_card_alt",
        "panel_surface_sunken",
        "panel_surface_raised",
        "panel_accent_hover",
        "panel_warning_bg",
        "panel_error_bg",
        "panel_success_bg",
        "panel_term_blue",
        "panel_term_cyan",
        "panel_term_magenta",
    }
)

OLD_LITERALS = (
    "#171311",
    "#211B18",
    "#29211D",
    "#322720",
    "#44362F",
    "#E6A17F",
    "#F5EDE7",
    "#A99A90",
    "#120F0D",
)


class ThemeTokenTest(unittest.TestCase):
    def test_css_uses_only_declared_tokens(self) -> None:
        css = (ROOT / "app" / "theme.css").read_text(encoding="utf-8")
        used = set(re.findall(r"@(panel_[a-z_]+)", css))
        self.assertTrue(used)
        self.assertLessEqual(used, theme.TOKEN_NAMES)

    def test_derived_tokens_use_gtk_color_expressions(self) -> None:
        values = theme.SystemColors().token_definitions()
        expressions = ("shade(", "mix(", "lighter(", "alpha(")
        for name in DERIVED_TOKENS:
            value = values[name]
            self.assertNotIn("#", value, name)
            self.assertTrue(any(expr in value for expr in expressions), (name, value))

    def test_css_definitions_have_no_hardcoded_rust_palette(self) -> None:
        css = theme.SystemColors().css_definitions()
        for literal in OLD_LITERALS:
            self.assertNotIn(literal, css)

    def test_detect_uses_noctalia_accent(self) -> None:
        with (
            patch.object(theme, "_noctalia_theme_config", return_value={}),
            patch.object(theme, "_noctalia_gtk_colors", return_value={"accent_color": "#123456"}),
            patch.object(theme, "_adw_accent", return_value=""),
        ):
            values = theme.SystemColors.detect().token_definitions()
        self.assertEqual(values["panel_accent"], "#123456")
        self.assertEqual(values["panel_accent_hover"], "lighter(#123456)")

    def test_refresh_only_reapplies_changed_colors(self) -> None:
        first = theme.SystemColors(accent="#123456")
        changed = theme.SystemColors(accent="#654321")
        callback = unittest.mock.Mock()
        with (
            patch.object(theme.ThemeManager, "__init__", return_value=None),
            patch.object(theme.SystemColors, "detect", return_value=first),
        ):
            manager = theme.ThemeManager.__new__(theme.ThemeManager)
            manager._colors = first
            manager._static_css = "static"
            manager._on_change = callback
            manager.apply = unittest.mock.Mock()  # type: ignore[method-assign]
            with patch.object(theme.SystemColors, "detect", return_value=first):
                manager.refresh()
            manager.apply.assert_not_called()
            with patch.object(theme.SystemColors, "detect", return_value=changed):
                manager.refresh()
            manager.apply.assert_called_once_with("static")
            callback.assert_called_once_with(changed)
            self.assertEqual(manager.colors, changed)

    def test_theme_css_text_honors_env_override_and_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            override = Path(tmp) / "theme.css"
            override.write_text("/* override */\n", encoding="utf-8")
            with patch.dict(os.environ, {"PAINEL_THEME_CSS": str(override)}):
                self.assertEqual(theme.theme_css_text(), "/* override */\n")
            missing = Path(tmp) / "missing.css"
            with patch.dict(os.environ, {"PAINEL_THEME_CSS": str(missing)}):
                self.assertTrue(theme.theme_css_text().startswith("/* Painel"))


if __name__ == "__main__":
    unittest.main()
