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


if __name__ == "__main__":
    unittest.main()
