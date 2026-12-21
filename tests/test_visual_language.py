from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_CLASSES = frozenset(
    {
        # shell / layout
        "panel-app-frame",
        "panel-sidebar",
        "panel-nav",
        "panel-nav-marker",
        "panel-nav-active",
        "panel-content",
        "panel-wide",
        "panel-compact",
        "panel-compact-sidebar",
        "panel-focus",
        "panel-reduced-motion",
        # shared primitives
        "panel-app-mark",
        "panel-app-mark-icon",
        "panel-app-mark-name",
        "panel-app-mark-sub",
        "panel-section",
        "panel-section-title",
        "panel-section-desc",
        "panel-status-strip",
        "panel-status-item",
        "panel-status-key",
        "panel-status-value",
        "panel-status-dot",
        "panel-status-dot-idle",
        "panel-status-dot-ok",
        "panel-status-dot-running",
        "panel-status-dot-error",
        "panel-tool-row",
        "panel-tool-row-list",
        "panel-tool-row-quick",
        "panel-tool-icon",
        "panel-tool-title",
        "panel-tool-desc",
        "panel-tool-meta",
        "panel-tool-permission",
        "panel-tool-category",
        "panel-tool-status",
        "panel-tool-status-ok",
        "panel-tool-status-running",
        "panel-tool-status-error",
        "panel-tool-action",
        "panel-tool-spinner",
        "panel-setting-row",
        "panel-setting-label",
        "panel-setting-detail",
        "panel-setting-control",
        "panel-sidebar-footer",
        "panel-footer-dot",
        "panel-footer-status",
        "panel-footer-meta",
        "panel-footer-mode",
        "panel-footer-shortcuts",
        # terminal
        "panel-terminal",
        "panel-terminal-header",
        "panel-terminal-state",
        "panel-terminal-actions",
        "panel-terminal-view",
        "panel-terminal-input",
        "panel-prompt",
        "panel-entry",
        "panel-send-btn",
        # settings
        "panel-setting-group",
        "panel-setting-group-title",
        "panel-setting-desc",
        "panel-updates-status",
        "panel-update-state-ok",
        "panel-update-state-available",
        "panel-update-state-error",
        # about
        "panel-about",
        "panel-about-mark",
        "panel-about-name",
        "panel-about-version",
        "panel-about-desc",
        "panel-about-details",
        "panel-about-row",
        "panel-about-key",
        "panel-about-value",
    }
)


class VisualLanguageTest(unittest.TestCase):
    def test_stylesheet_defines_the_visual_contract(self) -> None:
        css = (ROOT / "app" / "theme.css").read_text(encoding="utf-8")
        for name in REQUIRED_CLASSES:
            self.assertIn(f".{name}", css, name)
        self.assertNotIn("@media", css)
        self.assertNotIn("var(", css)

    def test_no_nested_card_or_filled_icon_tile_styles(self) -> None:
        css = (ROOT / "app" / "theme.css").read_text(encoding="utf-8")
        for forbidden in (".panel-settings-card", ".panel-action-card", ".panel-card-icon", ".panel-status-card", ".panel-hero"):
            self.assertNotIn(forbidden, css)
        self.assertNotIn("!important", css)

    def test_no_clamp_width_hardcoded(self) -> None:
        css = (ROOT / "app" / "theme.css").read_text(encoding="utf-8")
        self.assertNotIn("860px", css)
        self.assertNotIn("max-width: 860", css)


if __name__ == "__main__":
    unittest.main()
