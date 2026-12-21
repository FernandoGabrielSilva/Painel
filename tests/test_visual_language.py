from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_CLASSES = frozenset(
    {
        "panel-app-frame",
        "panel-sidebar",
        "panel-brand",
        "panel-brand-mark",
        "panel-nav",
        "panel-nav-active",
        "panel-nav-icon",
        "panel-nav-chevron",
        "panel-side-section",
        "panel-status-card",
        "panel-page-header",
        "panel-hero",
        "panel-eyebrow",
        "panel-chip",
        "panel-metric-grid",
        "panel-metric",
        "panel-metric-value",
        "panel-quick",
        "panel-action-card",
        "panel-card-icon",
        "panel-card-title",
        "panel-card-desc",
        "panel-card-meta",
        "panel-admin-badge",
        "panel-availability",
        "panel-status-line",
        "panel-run-btn",
        "panel-terminal",
        "panel-terminal-header",
        "panel-terminal-view",
        "panel-terminal-input",
        "panel-settings-card",
        "panel-settings-row",
        "panel-update-state",
        "panel-about-card",
        "panel-statusbar",
        "panel-mode-pill",
        "panel-compact-sidebar",
        "panel-reduced-motion",
        "panel-focus",
    }
)


class VisualLanguageTest(unittest.TestCase):
    def test_stylesheet_defines_the_visual_contract(self) -> None:
        css = (ROOT / "app" / "theme.css").read_text(encoding="utf-8")
        for name in REQUIRED_CLASSES:
            self.assertIn(f".{name}", css, name)
        self.assertNotIn("@media", css)
        self.assertNotIn("var(", css)


if __name__ == "__main__":
    unittest.main()
