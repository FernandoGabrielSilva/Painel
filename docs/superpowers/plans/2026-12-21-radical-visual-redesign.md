# Radical Visual Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Recompose the five pages, sidebar, top bar and visual language of Painel System Tools so the result is unmistakably a new, premium Linux desktop application while preserving every existing behavior.

**Architecture:** Keep all execution logic (`runner.py`, `updater.py`, `config.py`, embedded scripts) untouched. Introduce `app/components.py` as the single set of shared visual primitives, calibrate `@panel_*` tokens toward the requested charcoal family while retaining Noctalia/GTK input, rewrite `app/theme.css`, and rebuild each page in `app/window.py` from the primitives instead of nested bordered cards. Global execution status moves from a bottom bar into the sidebar footer.

**Tech Stack:** Python 3, GTK 4.24 (CSS target 4.8), libadwaita, `unittest` (stdlib).

**Spec:** `docs/superpowers/specs/2026-12-21-radical-visual-redesign-design.md`

## Global Constraints

- Python + GTK 4 + libadwaita only; no Electron, React, Tauri, web rewrite, or new dependencies.
- CSS uses `@define-color` tokens only: no `var(`, no `@media`, no `!important`.
- Every color in `app/theme.css` comes from a `@panel_*` token declared in `app/theme.py`.
- Palette is dynamic with charcoal calibration: dark surfaces target `#11100F`, `#171513`, `#1C1917`, `#24201D`; text `#F2ECE7`, secondary `#A69B92`, border `#38312C`; accent fallback `#E9A27F`, hover `#F2B18F`. Noctalia/Adwaita accent always wins when present.
- Peach appears only in primary actions, active navigation indicator and small details. No filled peach icon tiles and no light borders around every component.
- Sidebar is 232–248px wide (target 240px) down to 1120px; compact icon rail (~72px) only below 1120px.
- Resolutions to support: 1920×1080, 1600×900, 1366×768, 1280×720, 1024×600.
- Real PTY preserved: stdin/stdout/stderr, interactive sudo input, `_sync_terminal_size()`, stop/copy/clear/minimize.
- Preserve existing actions (Wallpaper Engine, sudo `pwfeedback`), updater, backups, i18n `pt_BR`/`en_US`, admin execution and Noctalia integration.
- Transitions: 120ms hover/focus, 220ms page change; reduced motion zeroes durations.
- Git commits use Conventional Commits in English, no AI co-author trailers.

## Review Focus

- **No dynamic accent available:** the UI must still have a visible peach accent with readable text on it. Pinned in Task 1 (`test_accent_fallback_is_charcoal_peach_in_dark_mode`).
- **1024×600 compact rail:** status feedback must not disappear when sidebar labels are hidden. Pinned in Task 5 (`test_compact_rail_keeps_status_dot`) and Task 9 runtime harness.
- **Action started while on another page:** sidebar footer must show running/success/error and output must still reach the terminal. Pinned in Task 5 (`test_status_footer_widgets_exist`) and Task 9 runtime harness.
- **Language switched while a status is active:** every rebuilt label and footer status must retranslate without recreating widgets. Pinned in Task 3 (`test_all_new_keys_in_both_languages`) and Task 9 runtime harness.
- **Interactive sudo prompt:** entry stays enabled and Enter sends text to the PTY after the terminal rebuild. Pinned in Task 7 (`test_terminal_wiring_preserved`) and Task 9 runtime harness.

---

### Task 1: Calibrated charcoal tokens

**Files:**
- Modify: `app/theme.py`
- Test: `tests/test_theme_tokens.py`

**Interfaces:**
- Consumes: `SystemColors.detect()`, `TOKEN_NAMES`, `DERIVED_TOKENS`, `_css_color()`, `_contrast_text()` as they exist today.
- Produces: unchanged `TOKEN_NAMES` (35 names) and `SystemColors.token_definitions()` returning dark-mode values calibrated to the charcoal anchors; `theme.CHARCOAL_BIAS` dict exposed for tests. `css_definitions()` unchanged in shape.

- [ ] **Step 1: Write failing tests in `tests/test_theme_tokens.py`**

Add `CHARCOAL_TOKENS = frozenset({"panel_bg", "panel_sidebar_bg", "panel_surface", "panel_surface_raised", "panel_card_bg", "panel_card_alt", "panel_view_bg", "panel_surface_sunken"})` and these tests:

```python
def test_dark_tokens_are_calibrated_to_charcoal(self) -> None:
    values = theme.SystemColors(dark=True).token_definitions()
    for name in CHARCOAL_TOKENS:
        self.assertIn("mix(", values[name], name)
        self.assertTrue(any(v in values[name] for v in theme.CHARCOAL_BIAS.values()), name)
    self.assertIn("#e9a27f", values["panel_accent"])

def test_accent_fallback_is_charcoal_peach_in_dark_mode(self) -> None:
    dark = theme.SystemColors(dark=True).token_definitions()
    light = theme.SystemColors(dark=False).token_definitions()
    self.assertEqual(dark["panel_accent"], "#e9a27f")
    self.assertEqual(light["panel_accent"], "@accent_color")
    self.assertEqual(dark["panel_accent_hover"], "lighter(#e9a27f)")

def test_dynamic_accent_still_wins(self) -> None:
    values = theme.SystemColors(accent="#123456", dark=True).token_definitions()
    self.assertEqual(values["panel_accent"], "#123456")

def test_secondary_text_contrast_is_stronger_in_dark_mode(self) -> None:
    dark = theme.SystemColors(dark=True).token_definitions()["panel_muted"]
    light = theme.SystemColors(dark=False).token_definitions()["panel_muted"]
    self.assertNotEqual(dark, light)
```

Modify `test_derived_tokens_use_gtk_color_expressions` so tokens in `CHARCOAL_TOKENS` are allowed to contain the hex anchors (assert they contain `mix(`), while the remaining derived tokens still assert no `#` and at least one of `shade(`/`mix(`/`lighter(`/`alpha(`.

- [ ] **Step 2: Run the tests and verify they fail**

Run: `python3 -m unittest tests.test_theme_tokens -v`
Expected: FAIL on `CHARCOAL_BIAS` / calibration assertions.

- [ ] **Step 3: Implement the calibration**

In `app/theme.py`, add `CHARCOAL_BIAS: dict[str, str]` with keys `bg`, `sidebar`, `surface`, `raised`, `fg`, `muted`, `border`, `accent`, `accent_hover` and the lowercase hex values from the spec. In `token_definitions()`, keep the existing light-mode expressions; when `self.dark` is true, replace the eight surface tokens with `mix(<existing GTK expression>, <anchor>, 0.65)` (sunken uses `0.8`), set the accent fallback to `CHARCOAL_BIAS["accent"]`, and reduce the `panel_muted`/`panel_muted_soft` mix weights from `0.45`/`0.55` to `0.30`/`0.38` and `panel_border` from `0.14` to `0.12`. Do not add or remove entries in `TOKEN_NAMES` or change `css_definitions()`.

- [ ] **Step 4: Run the tests and verify they pass**

Run: `python3 -m unittest tests.test_theme_tokens -v`
Expected: all tests PASS, including the existing `no_hardcoded_rust_palette` test.

- [ ] **Step 5: Commit**

```bash
git add app/theme.py tests/test_theme_tokens.py
git commit -m "feat(theme): calibrate dynamic tokens to charcoal"
```

---

### Task 2: Shared visual primitives

**Files:**
- Create: `app/components.py`
- Test: `tests/test_components.py`

**Interfaces:**
- Consumes: `app.actions.Action`, `Gtk`/`Adw` from `gi`.
- Produces (exact signatures used by all later tasks):
  - `app_mark() -> Gtk.Box`
  - `section_header(title: str, description: str) -> Gtk.Box`
  - `status_strip(items: Sequence[tuple[str, str]]) -> Gtk.Widget`
  - `status_dot(state: str) -> Gtk.Box`
  - `tool_row(action: Action, *, title: str, description: str, permission: str, category: str, status: str, needs_root: bool, on_execute: Callable[[Gtk.Button, Action], None], layout: str = "list") -> tuple[Gtk.Widget, dict[str, Gtk.Widget]]`
  - `setting_row(label: str, description: str, control: Gtk.Widget) -> Gtk.Box`
  - `sidebar_footer() -> tuple[Gtk.Box, dict[str, Gtk.Widget]]`
  - `STATUS_STATES: frozenset[str]` = `{"idle", "ok", "running", "error"}`

  Widget dict keys: `tool_row` → `button`, `spinner`, `title`, `description`, `permission`, `category`, `status`, `meta`; `sidebar_footer` → `dot`, `status`, `mode`, `theme`, `shortcuts`.
  CSS class names: `panel-app-mark`, `panel-app-mark-icon`, `panel-app-mark-name`, `panel-app-mark-sub`; `panel-section`, `panel-section-title`, `panel-section-desc`; `panel-status-strip`, `panel-status-item`, `panel-status-key`, `panel-status-value`; `panel-status-dot`, `panel-status-dot-{state}`; `panel-tool-row`, `panel-tool-row-list`/`panel-tool-row-quick`, `panel-tool-icon`, `panel-tool-title`, `panel-tool-desc`, `panel-tool-meta`, `panel-tool-permission`, `panel-tool-category`, `panel-tool-status`, `panel-tool-action`, `panel-tool-spinner`; `panel-setting-row`, `panel-setting-label`, `panel-setting-detail`, `panel-setting-control`; `panel-sidebar-footer`, `panel-footer-dot`, `panel-footer-status`, `panel-footer-meta`, `panel-footer-mode`, `panel-footer-shortcuts`.

- [ ] **Step 1: Write the failing component tests**

```python
def test_tool_row_returns_all_wiring_widgets(self) -> None:
    action = Action("x", "t", "d", Path("/bin/true"), "emblem-system-symbolic", False)
    row, widgets = components.tool_row(
        action, title="T", description="D", permission="root", category="C",
        status="ready", needs_root=True, on_execute=lambda *_: None,
    )
    self.assertEqual(set(widgets), {"button", "spinner", "title", "description", "permission", "category", "status", "meta"})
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
```

- [ ] **Step 2: Run the tests and verify they fail**

Run: `python3 -m unittest tests.test_components -v`
Expected: FAIL because `app.components` does not exist.

- [ ] **Step 3: Implement `app/components.py`**

Implement the exact signatures above. Use `Gtk.Image.new_from_icon_name(...)` with `set_pixel_size(16)` for linear icons, no filled background and no border on icon containers. `status_strip` renders each `(label, value)` pair as a `Gtk.Box` with `panel-status-item`; separators are CSS `border-left` on non-first items, not `Gtk.Separator` widgets. `status_dot` raises `ValueError` outside `STATUS_STATES`. `tool_row` places a compact `Gtk.Button` with `panel-tool-action` at the end, a `Gtk.Spinner` next to it, and connects `on_execute` directly. `tool_row` connects `lambda button: on_execute(button, action)` so the existing `_on_execute_clicked(button, action)` signature works unchanged. `setting_row` uses `hexpand=True` on the label column and right-aligns `control`. `sidebar_footer` builds a dot + status line + meta line (theme, mode, shortcuts). No `Adw.Clamp`, no card classes, no borders set in code.

- [ ] **Step 4: Run the tests and verify they pass**

Run: `python3 -m unittest tests.test_components -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add app/components.py tests/test_components.py
git commit -m "feat(ui): add shared visual primitives"
```

---

### Task 3: Translation keys for the recomposed UI

**Files:**
- Modify: `app/i18n.py`
- Test: `tests/test_window_helpers.py`

**Interfaces:**
- Consumes: existing `pt_BR` and `en_US` dicts and `t(key, lang, **kwargs)`.
- Produces: new keys `overview_desc`, `status_tools`, `status_terminal`, `status_theme`, `status_system`, `status_value_ready`, `status_value_available`, `status_value_auto`, `category_system`, `permission_admin`, `permission_local`, `footer_ready`, `footer_mode`, `footer_shortcuts`, `about_theme_dynamic`, `updates_auto_backup` in both languages.

- [ ] **Step 1: Write the failing test**

```python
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
```

The dictionary is named `_STRINGS` in `app/i18n.py`; importing it in a test is intentional.

- [ ] **Step 2: Run the test and verify it fails**

Run: `python3 -m unittest tests.test_window_helpers.WindowHelperTest.test_new_redesign_keys_exist_in_both_languages -v`
Expected: FAIL on missing keys.

- [ ] **Step 3: Add the keys**

Add natural translations in both dictionaries. Reuse existing wording where a key already covers the concept; do not remove or rename any existing key.

- [ ] **Step 4: Run the full helper tests and verify they pass**

Run: `python3 -m unittest tests.test_window_helpers -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add app/i18n.py tests/test_window_helpers.py
git commit -m "feat(i18n): add strings for recomposed pages"
```

---

### Task 4: New visual language stylesheet

**Files:**
- Modify: `app/theme.css`
- Test: `tests/test_visual_language.py`

**Interfaces:**
- Consumes: token names from Task 1 and class names from Task 2.
- Produces: a stylesheet defining every class consumed by Tasks 2 and 5–8, plus `panel-content`, `panel-wide`, `panel-compact`, `panel-nav-marker`, `panel-tool-status-ok`, `panel-tool-status-running`, `panel-tool-status-error`, `panel-terminal-header`, `panel-terminal-state`, `panel-terminal-actions`, `panel-terminal-view`, `panel-terminal-input`, `panel-prompt`, `panel-entry`, `panel-send-btn`, `panel-setting-group`, `panel-setting-group-title`, `panel-setting-desc`, `panel-updates-status`, `panel-update-state-ok`, `panel-update-state-available`, `panel-update-state-error`, `panel-about`, `panel-about-mark`, `panel-about-name`, `panel-about-version`, `panel-about-desc`, `panel-about-details`, `panel-about-row`, `panel-about-key`, `panel-about-value`, `panel-focus`, `panel-reduced-motion`, `panel-compact-sidebar`, `panel-nav-active`.

- [ ] **Step 1: Replace the failing class contract test**

Rewrite `REQUIRED_CLASSES` in `tests/test_visual_language.py` with the full set above. Add:

```python
def test_no_nested_card_or_filled_icon_tile_styles(self) -> None:
    css = (ROOT / "app" / "theme.css").read_text(encoding="utf-8")
    for forbidden in (".panel-settings-card", ".panel-action-card", ".panel-card-icon", ".panel-status-card", ".panel-hero"):
        self.assertNotIn(forbidden, css)
    self.assertNotIn("!important", css)

def test_no_clamp_width_hardcoded(self) -> None:
    css = (ROOT / "app" / "theme.css").read_text(encoding="utf-8")
    self.assertNotIn("860px", css)
    self.assertNotIn("max-width: 860", css)
```

Keep the existing `assertNotIn("@media", css)` and `assertNotIn("var(", css)` checks.

- [ ] **Step 2: Run the tests and verify they fail**

Run: `python3 -m unittest tests.test_visual_language -v`
Expected: FAIL on missing new classes and presence of forbidden classes.

- [ ] **Step 3: Rewrite `app/theme.css`**

Replace the file completely. Rules: no `@media`, `var(`, `!important`, no literal hex, no `box-shadow` heavier than an inset 1px line. Sidebar and content backgrounds use distinct tokens. Navigation rows have transparent background, `border: 0`, 8px radius and 120ms background/color transitions; `.panel-nav-active` uses `@panel_hover`, `@panel_accent` text and a 2px left marker. `.panel-status-strip` uses a single surface with `border-top`/`border-bottom` hairlines and `border-left` between items. `.panel-tool-row` uses only bottom hairline dividers; `.panel-tool-icon` has transparent background. Primary buttons use `@panel_accent` with min-height 30px and 12px horizontal padding; flat icon buttons have no background until hover. `.panel-terminal` has one surface, a top hairline header and a bottom input row; no outer card border. Settings and About use plain rows separated by hairlines. `.panel-compact-sidebar` hides text labels but keeps status dots at 8px; include the literal selector `.panel-compact-sidebar .panel-footer-dot` with `min-width: 8px; min-height: 8px` so the Task 5 test can pin it. `.panel-reduced-motion` zeroes transition/animation durations. Typography: 10/11/12/13/14/16/22/28px; spacing 4/6/8/12/16/20/24/32px; radii 6/8/10/12px.

- [ ] **Step 4: Run the tests and verify they pass**

Run: `python3 -m unittest tests.test_visual_language tests.test_theme_tokens -v`
Expected: all PASS; CSS uses only declared `@panel_*` tokens.

- [ ] **Step 5: Commit**

```bash
git add app/theme.css tests/test_visual_language.py
git commit -m "feat(ui): replace visual language stylesheet"
```

---

### Task 5: Window shell, sidebar and unified status footer

**Files:**
- Modify: `app/window.py`
- Test: `tests/test_window_helpers.py`

**Interfaces:**
- Consumes: `app_mark`, `sidebar_footer`, `status_dot` from Task 2; new i18n keys from Task 3; `_set_status()` and `_set_busy_ui()` as they exist today.
- Produces: `_sidebar_footer_widgets() -> dict[str, Gtk.Widget]`, `_build_content_page(child: Gtk.Widget) -> Gtk.Widget`, `_COMPACT_WIDTH = 1120`, `layout_mode()` updated thresholds, removal of `_build_status_bar()` and `_build_side_card()`.

- [ ] **Step 1: Write failing tests in `tests/test_window_helpers.py`**

Replace `test_layout_mode` expectations with:

```python
def test_layout_mode(self) -> None:
    for width in (1920, 1600, 1366, 1280, 1120):
        self.assertEqual(window.layout_mode(width), "wide", width)
    self.assertEqual(window.layout_mode(1024), "compact")
```

Add source assertions:

```python
def test_shell_has_unified_status_and_no_bottom_bar(self) -> None:
    source = Path(window.__file__).read_text(encoding="utf-8")
    self.assertNotIn("def _build_status_bar", source)
    self.assertNotIn("def _build_side_card", source)
    self.assertIn("panel-sidebar-footer", source)
    self.assertIn("_sidebar_footer_widgets", source)
    self.assertNotIn("Adw.Clamp", source)
    self.assertIn("set_min_sidebar_width(232)", source)
    self.assertIn("set_max_sidebar_width(248)", source)
```

```python
def test_compact_rail_keeps_status_dot(self) -> None:
    css = Path(window.__file__).with_name("theme.css").read_text(encoding="utf-8")
    self.assertIn(".panel-compact-sidebar .panel-footer-dot", css)
```

- [ ] **Step 2: Run the tests and verify they fail**

Run: `python3 -m unittest tests.test_window_helpers -v`
Expected: FAIL on layout thresholds and source assertions.

- [ ] **Step 3: Rebuild the shell**

In `app/window.py`: set `_COMPACT_WIDTH = 1120`; in `__init__`, keep default size 1280×800 and `set_size_request(960, 600)`; in `_build_ui`, remove `root.add_bottom_bar(...)`, keep `Adw.ToolbarView` + compact `Adw.HeaderBar`, set `Adw.NavigationSplitView` sidebar min 232/max 248. Rebuild `_build_sidebar()` with `app_mark()`, a small "NAVEGAÇÃO" label, five flat nav buttons, an expanding spacer and `sidebar_footer()`; `_nav_button()` drops the chevron and adds a `panel-nav-marker` box with `Gtk.Widget` visibility bound to the active state. Add `_sidebar_footer_widgets()` returning the widget dict. Replace `_set_active_nav()` so it toggles `panel-nav-active` and marker visibility. Retarget `_set_status()` and `_set_busy_ui()` to the footer widgets using `status_dot(state)`. Delete `_build_status_bar()`, `_build_side_card()` and every reference to `_status_icon`, `_status_label`, `_mode_pill` and `_side_status_label`. Rewrite `_set_status()` to set the footer status label and call `status_dot(state)` on the footer dot; it must no longer call `Gtk.Image.set_from_icon_name()`. Rewrite `_set_busy_ui()` so its terminal-state portion applies `panel-terminal-state` plus the dot state classes instead of `panel-terminal-chip`/`panel-status-running`. Rewrite `_update_theme_labels()` so the system label targets the footer `theme` widget and the removed hero label is gone. Replace `_build_scrolled_page()` with `_build_content_page(child)` that uses a `Gtk.ScrolledWindow` containing a `Gtk.Box` with `panel-content` class and no clamp. In `_on_width_changed()`, use 72px rail widths when compact and add/remove `panel-compact-sidebar` on both sidebar and content. Do not rewrite `_apply_language()` in this task; it is handled in Task 8 after all pages exist.

- [ ] **Step 4: Run the tests and verify they pass**

Run: `python3 -m unittest tests.test_window_helpers -v && python3 -m compileall -q app painel.py`
Expected: all PASS, no compiler errors.

- [ ] **Step 5: Commit**

```bash
git add app/window.py tests/test_window_helpers.py
git commit -m "refactor(ui): unify shell status in sidebar footer"
```

---

### Task 6: Overview and Actions pages

**Files:**
- Modify: `app/window.py`
- Test: `tests/test_page_composition.py` (new)

**Interfaces:**
- Consumes: `section_header`, `status_strip`, `tool_row` from Task 2; i18n keys from Task 3; `_build_content_page()` from Task 5.
- Produces: `_build_overview_page() -> Gtk.Widget`, `_build_actions_page() -> Gtk.Widget`, `_register_action()` unchanged, `_on_execute_clicked()` unchanged.

- [ ] **Step 1: Write failing tests**

```python
def test_overview_and_actions_use_no_clamp_or_nested_cards(self) -> None:
    source = Path(window.__file__).read_text(encoding="utf-8")
    for forbidden in ("def _build_hero", "def _build_stats", "def _build_quick_action", "def _build_action_card", "def _build_page_header"):
        self.assertNotIn(forbidden, source)
    self.assertIn("status_strip(", source)
    self.assertIn("tool_row(", source)

def test_both_actions_are_registered_from_get_actions(self) -> None:
    actions = get_actions()
    self.assertEqual({a.id for a in actions}, {"wallpaper-engine", "sudo-pwfeedback"})
```

- [ ] **Step 2: Run the tests and verify they fail**

Run: `python3 -m unittest tests.test_page_composition -v`
Expected: FAIL on removed builders not yet gone.

- [ ] **Step 3: Rebuild both pages**

In `app/window.py`, delete `_build_hero()`, `_build_stats()`, `_build_quick_action()`, `_build_page_header()` and `_build_action_card()`. Reimplement `_build_overview_page()` as: `section_header("overview", "overview_desc")`, `status_strip` with the four pairs (`status_tools`/count, `status_terminal`/`status_value_available`, `status_theme`/`status_value_auto`, `status_system`/`status_value_ready`), then one `tool_row(..., layout="quick")` per action from `get_actions()`. Reimplement `_build_actions_page()` as `section_header("tools_available", "tools_available_desc")` plus a vertical `Gtk.Box` with one `tool_row(..., layout="list")` per action; dividers come from CSS, not widgets. Keep `_register_action()` signature and call it from both pages with dicts containing at least `button`, `spinner`, `status`, `meta`. Rewrite `_set_action_status()` to apply `panel-tool-status-ok`/`-running`/`-error` on `panel-tool-status` labels instead of the old `panel-status-line-*` classes. Wrap both pages in `_build_content_page()`.

- [ ] **Step 4: Run the tests and verify they pass**

Run: `python3 -m unittest tests.test_page_composition tests.test_window_helpers -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add app/window.py tests/test_page_composition.py
git commit -m "feat(ui): rebuild overview and actions pages"
```

---

### Task 7: Terminal page as the primary surface

**Files:**
- Modify: `app/window.py`
- Test: `tests/test_page_composition.py`

**Interfaces:**
- Consumes: `_build_content_page()` from Task 5; existing `_on_minimize_toggled`, `_on_stop_clicked`, `_on_copy_clicked`, `_on_clear_clicked`, `_on_entry_activate`, `_on_send_clicked`, `_sync_terminal_size` and `_runner` untouched.
- Produces: `_build_terminal_page() -> Gtk.Widget`, `_build_terminal() -> Gtk.Widget`; preserved widget attributes `_log_view`, `_buffer`, `_output_scroll`, `_entry`, `_send_button`, `_minimize_button`, `_stop_button`, `_copy_button`, `_clear_button`, `_terminal_state`, `_terminal_output_label`.

- [ ] **Step 1: Write the failing test**

```python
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
```

The count assertion guarantees exactly one terminal header after the rebuild.

- [ ] **Step 2: Run the test and verify it fails**

Run: `python3 -m unittest tests.test_page_composition -v`
Expected: FAIL until the terminal is rebuilt.

- [ ] **Step 3: Rebuild the terminal**

Keep every handler and runner call byte-for-byte. Remove the outer `panel-terminal` border/card styling from the Python side by using a single `Gtk.Box` with `css_classes=["panel-terminal"]`, `vexpand=True`. Header becomes a thin `Gtk.Box` with `panel-terminal-header`: a small `status_dot("idle")`, `_terminal_output_label`, `_terminal_state`, then four compact `Gtk.Button`/`Gtk.ToggleButton` with classes `flat`, `panel-focus` inside a `panel-terminal-actions` box. `Gtk.TextView` keeps `monospace=True`, `wrap_mode=WORD_CHAR`, `editable=False`, ANSI tags, and `panel-terminal-view` class. Input row uses `panel-terminal-input` with `$` prompt, `_entry` (`panel-entry`) and a compact `_send_button` (`panel-send-btn`). Do not add another `Gtk.ScrolledWindow` or card wrapper beyond `_output_scroll`. Wrap in `_build_content_page()`.

- [ ] **Step 4: Run the tests and verify they pass**

Run: `python3 -m unittest tests.test_page_composition tests.test_window_helpers -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add app/window.py tests/test_page_composition.py
git commit -m "feat(terminal): make output the primary surface"
```

---

### Task 8: Settings and About pages

**Files:**
- Modify: `app/window.py`
- Test: `tests/test_page_composition.py`

**Interfaces:**
- Consumes: `section_header`, `setting_row`, `status_dot` from Task 2; i18n keys from Task 3; `_build_content_page()` from Task 5.
- Produces: `_build_settings_page() -> Gtk.Widget`, `_build_about_page() -> Gtk.Widget`; preserved attributes `_lang_dropdown`, `_version_label`, `_update_status_value`, `_last_check_label`, `_backup_label`, `_check_update_btn`, `_update_now_btn`, `_open_backups_btn`, `_update_spinner`, `_about_theme_value`, `_about_rows`.

- [ ] **Step 1: Write the failing tests**

```python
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
```

- [ ] **Step 2: Run the tests and verify they fail**

Run: `python3 -m unittest tests.test_page_composition -v`
Expected: FAIL on old card classes still present.

- [ ] **Step 3: Rebuild both pages**

Delete the existing `_build_settings_page()` and `_build_about_page()` bodies. Settings: `section_header("settings_title", "settings_desc")`, a group with `panel-setting-group` and one `setting_row("language_label", "language_section_desc", self._lang_dropdown)`; a second group with version row, status row using `status_dot("idle")` plus `_update_status_value` (`panel-update-state-*` classes set by existing code), last-check and backup rows, and a compact button row with `_check_update_btn`, `_update_now_btn`, `_open_backups_btn`, `_update_spinner`. About: `panel-about` container with `app_mark()`-style glyph (`panel-about-mark`), name, version, description, then `panel-about-details` holding four `panel-about-row` rows from `_about_rows` (version/tech/theme/license). Preserve every handler connection. Then rewrite `_apply_language()` end-to-end so it touches only widgets that still exist: window title, header title, about tooltip, nav tooltips/labels, footer status/mode/theme/shortcuts, terminal controls, tool-row widgets (using `panel-tool-status-*` classes), settings labels and About rows. Remove every reference to `_side_status_label`, `_eyebrow`, `_hero_*`, `_stat_*`, `_quick_access_*`, `_lang_section_*`, `_upd_section_*`, `_update_status_prefix`, `availability` and `cta`. Wrap both pages in `_build_content_page()`.

- [ ] **Step 4: Run the tests and verify they pass**

Run: `python3 -m unittest tests.test_page_composition tests.test_window_helpers -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add app/window.py tests/test_page_composition.py
git commit -m "feat(ui): rebuild settings and about pages"
```

---

### Task 9: Documentation and full verification

**Files:**
- Modify: `docs/design-system.md`, `docs/skills-combined.md`
- Test: `tests/test_page_composition.py`, `tests/test_visual_language.py`

**Interfaces:**
- Consumes: all tasks above.
- Produces: updated design-system documentation and a passing full suite plus live runtime evidence.

- [ ] **Step 1: Write the documentation test**

```python
def test_design_system_documents_new_language(self) -> None:
    text = Path("docs/design-system.md").read_text(encoding="utf-8")
    for token in ("CHARCOAL_BIAS", "panel-sidebar-footer", "panel-tool-row", "panel-setting-row",
                  "232", "1120", "120ms", "220ms", "scale"):
        self.assertIn(token, text)
```

- [ ] **Step 2: Run the tests and verify they fail**

Run: `python3 -m unittest tests.test_page_composition -v`
Expected: FAIL on missing documentation tokens.

- [ ] **Step 3: Update documentation**

Rewrite `docs/design-system.md` with the new token layers, charcoal calibration, spacing/typography/radius scales, the seven shared components, navigation/button states, surfaces, dividers and responsive rules. Update `docs/skills-combined.md` so animation tokens match 120ms/180ms/220ms. Do not change any runtime code in this step.

- [ ] **Step 4: Run all static checks**

Run: `python3 -m compileall -q painel.py app && python3 -m unittest discover -s tests -v && bash -n run.sh scripts/*.sh app/scripts/*.sh`
Expected: all PASS; 20+ tests OK.

- [ ] **Step 5: Validate the live window**

Run a GTK harness that presents `PanelWindow`, visits all five pages and `Ctrl+1..5`, asserts no CSS/GTK warnings on stderr, runs a harmless temporary PTY script and sends input through `_entry`, checks stop/copy/clear/minimize, switches language both ways, checks footer status changes, and repeats the layout assertions at 1920×1080, 1600×900, 1366×768, 1280×720 and 1024×600. Expected: all checks pass; no baseline warnings. If the result still resembles the previous version, continue refining before declaring done.

- [ ] **Step 6: Commit**

```bash
git add docs/design-system.md docs/skills-combined.md tests/test_page_composition.py
git commit -m "docs: update design system for radical redesign"
```
