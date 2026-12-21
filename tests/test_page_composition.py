from __future__ import annotations

import unittest
from pathlib import Path

from app.actions import get_actions
from app import window


class PageCompositionTest(unittest.TestCase):
    def test_overview_and_actions_use_no_clamp_or_nested_cards(self) -> None:
        source = Path(window.__file__).read_text(encoding="utf-8")
        for forbidden in ("def _build_hero", "def _build_stats", "def _build_quick_action", "def _build_action_card", "def _build_page_header"):
            self.assertNotIn(forbidden, source)
        self.assertIn("status_strip(", source)
        self.assertIn("tool_row(", source)

    def test_both_actions_are_registered_from_get_actions(self) -> None:
        actions = get_actions()
        self.assertEqual({a.id for a in actions}, {"wallpaper-engine", "sudo-pwfeedback"})

    def test_terminal_wiring_preserved(self) -> None:
        source = Path(window.__file__).read_text(encoding="utf-8")
        for token in (
            "_runner.run(action)", "_runner.send(text", "_runner.stop()", "_runner.resize(*size)",
            "Gdk.ContentProvider.new_for_value(text)", "_sync_terminal_size",
            "_on_minimize_toggled", "_on_stop_clicked", "_on_copy_clicked", "_on_clear_clicked",
            "_on_entry_activate", "_on_send_clicked", "panel-terminal-input",
        ):
            self.assertIn(token, source, token)
        self.assertEqual(source.count('css_classes=["panel-terminal-header"]'), 1)
        self.assertNotIn("panel-terminal-chip", source)
        self.assertIn("panel-terminal-actions", source)

    def test_settings_and_about_have_no_card_containers(self) -> None:
        source = Path(window.__file__).read_text(encoding="utf-8")
        for forbidden in ("panel-settings-card", "panel-about-card", "panel-settings-row"):
            self.assertNotIn(forbidden, source)
        self.assertIn("setting_row(", source)
        self.assertIn("panel-setting-group", source)

    def test_settings_and_about_preserve_runtime_widgets(self) -> None:
        source = Path(window.__file__).read_text(encoding="utf-8")
        for token in ("_lang_dropdown", "_version_label", "_update_status_value", "_check_update_btn",
                      "_update_now_btn", "_open_backups_btn", "_update_spinner", "_about_theme_value"):
            self.assertIn(token, source, token)

    def test_design_system_documents_new_language(self) -> None:
        text = Path("docs/design-system.md").read_text(encoding="utf-8")
        for token in ("CHARCOAL_BIAS", "panel-sidebar-footer", "panel-tool-row", "panel-setting-row",
                      "232", "1120", "120ms", "220ms", "scale"):
            self.assertIn(token, text)


if __name__ == "__main__":
    unittest.main()
