# Python-only Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `app/` the only implementation of Painel, with fully dynamic GTK/libadwaita colors and a focused, icon-rail/centered-content layout, and update entrypoints, packaging, CI and docs accordingly.

**Architecture:** Keep the existing Python GTK 4 application; complete the `@panel_*` token layer with GTK color expressions instead of literals, shrink the navigation rail to icons and clamp page content to 720px, add keyboard shortcuts and reduced-motion handling, then remove the Rust tree and point all build/run paths at `python3 painel.py`.

**Tech Stack:** Python 3.11+, PyGObject, GTK 4.8+, libadwaita, stdlib `unittest`, bash, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-19-python-only-design.md`

## Global Constraints

- GTK 4.8 is the minimum target: use `@define-color`/`@panel_*`; no `var()` (GTK 4.16+) and no `@media` (GTK 4.20+).
- Python 3.11+ (`tomllib`).
- CI containers: `archlinux:latest`, `debian:testing`, `fedora:latest`.
- Colors are 100% dynamic: no literal palette hex colors in Python; derived tones use GTK color expressions (`shade()`, `mix()`, `lighter()`, `alpha()`) over named GTK/Noctalia colors.
- No new application dependencies. No edits to `app/scripts/install-wallpaper-engine.sh`.
- Commits: Conventional Commits, subject/body in English, no AI/OpenCode co-author trailers.

## Review Focus

1. Missing token in CSS after a future edit — the token test in Task 1 pins every current `@panel_*` reference against `token_definitions()`.
2. Noctalia/Adwaita theme switch without restart — Task 1 tests that `detect()` picks up an overridden accent and that `ThemeManager.refresh()` re-applies tokens only on change.
3. Invalid `PAINEL_THEME_CSS`/`PAINEL_SCRIPTS_DIR` from the AppImage — Task 2 tests fallback to bundled defaults.
4. Changing language in Configurações must relabel the rail tooltips and header title — Task 3 tests `nav_label()` and `_apply_language()` source wiring.
5. Losing window focus must not close or hide the window — Task 3 pins the absence of a `focus-out` handler and the presence of `do_close_request`.

---

### Task 1: Dynamic `@panel_*` tokens

**Files:**
- Modify: `app/theme.py`
- Modify: `docs/superpowers/specs/2026-12-19-python-only-design.md`
- Test: `tests/test_theme_tokens.py`

**Interfaces:**
- Consumes: existing `SystemColors` fields (`accent`, `on_accent`, `error`, `warning`, `success`, `fg`, `view_fg`, `dark`, `source`) and `ThemeManager.refresh()` in `app/theme.py`.
- Produces: `SystemColors.token_definitions(self) -> dict[str, str]` (token name → CSS color expression) and `css_definitions(self) -> str` built from it; `TOKEN_NAMES: frozenset[str]` listing all public tokens.

- [ ] **Step 1: Write the failing token test**

`tests/test_theme_tokens.py`: parse `app/theme.css` with `re.findall(r"@(panel_[a-z_]+)", css)`; assert `used <= TOKEN_NAMES`; assert every derived token in `panel_border`, `panel_sidebar_bg`, `panel_card_alt`, `panel_hover`, `panel_fg_soft`, `panel_muted_soft`, `panel_surface_sunken`, `panel_surface_raised`, `panel_term_fg`, `panel_term_red`, `panel_term_yellow`, `panel_term_green`, `panel_warning_bg` has no `#` and contains at least one of `shade(`, `mix(`, `lighter(`, `alpha(` and a named GTK color starting with `@`; assert none of the Rust hex literals (`#171311`, `#211B18`, `#29211D`, `#322720`, `#44362F`, `#E6A17F`, `#F5EDE7`, `#A99A90`, `#120F0D`) appears in `SystemColors().css_definitions()`.

- [ ] **Step 2: Run it and confirm it fails**

Run: `python3 -m unittest discover -s tests -v`
Expected: FAIL on `ImportError` for `TOKEN_NAMES`/`token_definitions`.

- [ ] **Step 3: Implement the token map in `app/theme.py`**

Signatures: `TOKEN_NAMES: frozenset[str]`, `SystemColors.token_definitions(self) -> dict[str, str]`, `SystemColors.css_definitions(self) -> str` (joins `@define-color <name> <value>;` in insertion order). Pin these values, using `_css_color(value, fallback)` (existing `_COLOR` regex; returns `value` when valid, else `fallback`):

| Token | Value |
|---|---|
| `panel_bg`, `panel_fg`, `panel_view_bg`, `panel_view_fg`, `panel_surface`, `panel_surface_alt`, `panel_selected`, `panel_selected_fg`, `panel_term_fg` | `@window_bg_color`, `@window_fg_color`, `@view_bg_color`, `@view_fg_color`, `@card_bg_color`, `@popover_bg_color`, `@theme_selected_bg_color`, `@theme_selected_fg_color`, `@view_fg_color` (respectively) |
| `panel_muted`, `panel_muted_soft`, `panel_fg_soft`, `panel_border`, `panel_hover` | `mix(...)` between `@window_fg_color` and `@window_bg_color` with weights `0.45`, `0.55`, `0.20`, `0.14`, `0.08` (first argument is the color that dominates at weight 0) |
| `panel_sidebar_bg`, `panel_card_alt`, `panel_surface_sunken`, `panel_surface_raised` | `shade(@window_bg_color, 0.94)`, `shade(@card_bg_color, 1.06)`, `shade(@window_bg_color, 0.90)`, `shade(@card_bg_color, 1.10)` |
| `panel_accent`, `panel_on_accent`, `panel_error`, `panel_warning`, `panel_success` | `_css_color(self.accent, "@accent_color")`, `_css_color(self.on_accent, "@accent_fg_color")`, `_css_color(self.error, "@error_color")`, `_css_color(self.warning, "@warning_color")`, `_css_color(self.success, "@success_color")` |
| `panel_accent_hover`, `panel_warning_bg` | `lighter(<panel_accent value>)`, `alpha(@warning_color, 0.16)` |
| `panel_term_red`, `panel_term_yellow`, `panel_term_green` | `@error_color`, `@warning_color`, `@success_color` |

Keep `_contrast_text` only as the Noctalia accent fallback. Do not add any hex literal to this file.

- [ ] **Step 4: Add the theme-switch test**

In `tests/test_theme_tokens.py`, patch `theme._noctalia_theme_config` to `{}`, `theme._noctalia_gtk_colors` to `{"accent_color": "#123456"}`, and `theme._adw_accent` to `""`; call `SystemColors.detect()`; assert `token_definitions()["panel_accent"] == "#123456"` and `["panel_accent_hover"] == "lighter(#123456)"`. Also assert `ThemeManager.refresh()` returns early when a mocked `SystemColors.detect()` equals the current `colors` (no re-apply) and calls `apply` + the callback when it differs; patch `ThemeManager.__init__` to avoid creating monitors.

- [ ] **Step 5: Run tests and commit**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS.
Commit: `git add app/theme.py tests/test_theme_tokens.py && git commit -m "feat(theme): derive all panel colors dynamically"`

### Task 2: Honor packaged CSS and script paths

**Files:**
- Modify: `app/theme.py`, `app/actions.py`, `app/window.py`
- Test: `tests/test_paths.py`

**Interfaces:**
- Consumes: `Path` from `app/theme.py`, `app/actions.py`.
- Produces: `theme_css_text() -> str` in `app/theme.py`; `_scripts_dir() -> Path` in `app/actions.py`.

- [ ] **Step 1: Write failing path tests**

`tests/test_paths.py`: (a) with `PAINEL_THEME_CSS` pointing to a temp file containing `/* override */`, assert `theme_css_text() == "/* override */\\n"`; (b) pointing to a missing file, assert the result starts with `/* Painel`; (c) with `PAINEL_SCRIPTS_DIR` pointing to a temp dir, `importlib.reload(app.actions)` and assert both `get_actions()` scripts have that dir as parent; (d) pointing to a missing dir, assert parent is `app/scripts`. Restore the module with a second reload in `tearDown`.

- [ ] **Step 2: Run and confirm failure**

Run: `python3 -m unittest tests.test_paths -v`
Expected: FAIL on `ImportError` for `theme_css_text`.

- [ ] **Step 3: Implement the overrides**

In `app/theme.py`, add `theme_css_text() -> str`: if `PAINEL_THEME_CSS` names an existing file, return its text; otherwise read `Path(__file__).with_name("theme.css")`. In `app/actions.py`, add `_scripts_dir() -> Path` with the same existing-file/dir check, set `SCRIPTS_DIR = _scripts_dir()` at module scope, keep `ACTIONS` unchanged. In `app/window.py`, replace `_CSS = (Path(__file__).with_name("theme.css")).read_text(...)` with `_CSS = theme_css_text()` and import the helper from `.theme`.

- [ ] **Step 4: Run tests and commit**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS.
Commit: `git add app/theme.py app/actions.py app/window.py tests/test_paths.py && git commit -m "feat(packaging): honor env overrides for CSS and scripts"`

### Task 3: Focused layout — icon rail and centered content

**Files:**
- Modify: `app/window.py`, `app/theme.css`, `app/i18n.py`
- Test: `tests/test_layout.py`

**Interfaces:**
- Consumes: `_PAGES` in `app/window.py`, `t()` in `app/i18n.py`, `SystemColors` from Task 1.
- Produces: module-level `NAV_ITEMS: tuple[tuple[str, str], ...]` (page key, icon name), `nav_label(key: str, lang: str) -> str`, `page_for_shortcut(keyval: int) -> str | None`, `ansi_palette(colors: SystemColors) -> dict[str, str]`; constants `_RAIL_WIDTH = 64`, `_CONTENT_MAX_WIDTH = 720`.

- [ ] **Step 1: Write failing layout tests**

`tests/test_layout.py`: assert `NAV_ITEMS` equals the five keys in `_PAGES` with their icon names; `nav_label("actions", "pt_BR")` and `nav_label("actions", "en_US")` return the existing i18n values; `page_for_shortcut` maps `Gdk.keyval_from_name("1".."5")` to the five page keys and returns `None` for an unrelated keyval; `ansi_palette(SystemColors(...))` maps the eight existing ANSI tag names from the current `_apply_tag_colors` palette; read `app/window.py` source and assert it contains `set_min_sidebar_width(_RAIL_WIDTH)`, `set_max_sidebar_width(_RAIL_WIDTH)`, `Adw.Clamp(maximum_size=_CONTENT_MAX_WIDTH`, no `"focus-out"`, and `do_close_request`.

- [ ] **Step 2: Run and confirm failure**

Run: `python3 -m unittest tests.test_layout -v`
Expected: FAIL on `ImportError` for `NAV_ITEMS`.

- [ ] **Step 3: Refactor the helpers**

In `app/window.py`, add the constants and four module-level helpers above. `nav_label` calls `t(key, lang)`; `page_for_shortcut` uses a dict keyed by `Gdk.keyval_from_name("1")`..`"5"`; `ansi_palette` returns the same mapping currently built inside `_apply_tag_colors`; `_apply_tag_colors` calls `ansi_palette(colors)`. Add `shortcuts_hint` to `_STRINGS["pt_BR"]` and `_STRINGS["en_US"]` in `app/i18n.py` (Portuguese: "Ctrl+1..5 para alternar páginas", English: "Ctrl+1..5 to switch pages"); other languages fall back via `t()`.

- [ ] **Step 4: Reshape the window**

In `_build_ui`: `split.set_min_sidebar_width(_RAIL_WIDTH)`, `set_max_sidebar_width(_RAIL_WIDTH)`, remove `set_sidebar_width_fraction`. In `_build_sidebar`: keep only the logo icon and one icon button per `NAV_ITEMS`; drop `panel-brand`, `panel-side-label`, the expander and `_build_side_card()`; keep `self._set_active_nav("overview")`. In `_nav_button`: icon-only child, `set_tooltip_text(nav_label(key, lang))` (pass `key` as a new argument), remove the text label and chevron, add CSS class `panel-nav-icon-only`. In `_build_scrolled_page`: `Adw.Clamp(maximum_size=_CONTENT_MAX_WIDTH, tightening_threshold=_CONTENT_MAX_WIDTH - 60)`. In `_build_overview_page`: append a new `_build_theme_card()` (adapted from the removed `_build_side_card`, keeping `_theme_label` and `_side_status_label`) at the top, before the hero. In `_show_page`: set `_header_title` to `nav_label(key, self._lang)` and keep the existing stack/nav logic. In `_build_status_bar`: append a short `shortcuts_hint` label. In `_apply_language`: refresh nav tooltips, header title and the hint label. Do not add a focus-out handler; keep `do_close_request`.

- [ ] **Step 5: Update CSS for the rail**

In `app/theme.css`, replace the 168px comment with a compact-rail comment; add `.panel-nav-icon-only { min-width: 44px; min-height: 44px; padding: 0; }`, `.panel-nav-icon-only .panel-nav-label { display: none; }`, and `.panel-theme-card` with the same surface/border/radius as `.panel-side-card` (keep `.panel-side-card` rules for compatibility). Add `:focus-visible` outline using `@panel_accent`; do not add `@media`.

- [ ] **Step 6: Run tests and commit**

Run: `python3 -m unittest discover -s tests -v && python3 -m compileall -q app`
Expected: PASS.
Commit: `git add app/window.py app/theme.css app/i18n.py tests/test_layout.py && git commit -m "feat(ui): compact icon rail with centered pages"`

### Task 4: Shortcuts and reduced motion

**Files:**
- Modify: `app/window.py`, `app/theme.css`
- Test: `tests/test_motion.py`

**Interfaces:**
- Consumes: `page_for_shortcut()` and `_PAGES` from Task 3; `Gtk.Settings` from PyGObject.
- Produces: `animations_enabled() -> bool` in `app/window.py`.

- [ ] **Step 1: Write failing tests**

`tests/test_motion.py`: patch `window.Gtk.Settings.get_default` with an object whose `get_property(name)` returns `False`, assert `animations_enabled() is False`; with `True`, assert `True`; with `None`, assert `True`. Read `app/theme.css` and assert `.panel-reduced-motion` is present and `@media` is absent.

- [ ] **Step 2: Run and confirm failure**

Run: `python3 -m unittest tests.test_motion -v`
Expected: FAIL on `ImportError` for `animations_enabled`.

- [ ] **Step 3: Implement**

`animations_enabled()` reads `Gtk.Settings.get_default()` and returns `True` when settings are missing, otherwise `bool(settings.get_property("gtk-enable-animations"))`. In `PanelWindow.__init__`, after theme setup: if not enabled, `self.add_css_class("panel-reduced-motion")`. In `_build_ui`, set stack transition duration to `0 if not animations_enabled() else _TRANSITION_MS`; in `_show_page`, set the duration again before switching (so it survives later setting changes). In `_build_ui`, create `Gtk.ShortcutController()`, add one `Gtk.Shortcut` per `NAV_ITEMS` using `Gtk.KeyvalTrigger.new(keyval, Gdk.ModifierType.CONTROL_MASK)` and `Gtk.CallbackAction.new(callback)` where the callback calls `_show_page(page_for_shortcut(keyval))`, then `self.add_controller(controller)`. In `app/theme.css`, add `.panel-reduced-motion, .panel-reduced-motion *:hover { transition-duration: 0ms; }`.

- [ ] **Step 4: Run tests and commit**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS.
Commit: `git add app/window.py app/theme.css tests/test_motion.py && git commit -m "feat(ui): page shortcuts and reduced-motion support"`

### Task 5: Remove Rust and make Python the only entrypoint

**Files:**
- Delete: `Cargo.toml`, `Cargo.lock`, `src/`
- Modify: `.gitignore`, `run.sh` (already changed in this session), `scripts/dev.sh`, `scripts/install-local.sh`
- Test: `tests/test_entrypoints.py`

**Interfaces:**
- Consumes: `painel.py` at repo root and `app/` package.
- Produces: `scripts/dev.sh` and `scripts/install-local.sh` launch/install `python3 painel.py`.

- [ ] **Step 1: Write failing entrypoint tests**

`tests/test_entrypoints.py`: with stub `python3` and `cargo` on `PATH` (same technique as `tests/test_run_sh.py`), assert `bash run.sh --flag` and `bash scripts/dev.sh --flag` each print `python3: ` plus `painel.py --flag` and never print `cargo`. Assert `Cargo.toml`, `Cargo.lock` and `src/` no longer exist. Assert `scripts/install-local.sh` contains `painel.py`, `app/` and `$HOME/.local/bin/painel` and does not contain `cargo`.

- [ ] **Step 2: Run and confirm failure**

Run: `python3 -m unittest tests.test_entrypoints -v`
Expected: FAIL on dev.sh invoking cargo and on existing Cargo files.

- [ ] **Step 3: Remove Rust and rewrite the scripts**

Delete the Cargo files and `src/` with `git rm`. In `.gitignore`, remove the `# Rust` block and `target/`. `scripts/dev.sh`: `cd "$(dirname "$0")/.."` then `exec python3 painel.py "$@"`. `scripts/install-local.sh`: no build step; install `painel.py`, `app/*.py`, `app/theme.css`, both `app/scripts/*.sh` and the `.desktop` into `$HOME/.local/share/painel/` (using `install -D`), then write a launcher with `exec python3 "$HOME/.local/share/painel/painel.py" "$@"` to `$HOME/.local/bin/painel` and `chmod +x` it. Keep the existing echo.

- [ ] **Step 4: Run tests and commit**

Run: `python3 -m unittest discover -s tests -v && bash -n run.sh scripts/dev.sh scripts/install-local.sh`
Expected: PASS.
Commit: `git add -A && git commit -m "refactor: drop Rust implementation and use Python entrypoints"`

### Task 6: CI and release packages

**Files:**
- Modify: `.github/workflows/ci.yml`, `.github/workflows/release.yml`
- Test: `tests/test_workflows.py`

**Interfaces:**
- Consumes: Python launcher from Task 5; env overrides from Task 2.
- Produces: workflows that build packages from `painel.py` + `app/`.

- [ ] **Step 1: Write failing workflow tests**

`tests/test_workflows.py`: read both workflow files; assert neither contains `cargo` (case-insensitive); assert `ci.yml` contains `compileall`, `unittest discover`, `ruff check --select E9,F63,F7,F82` and `shellcheck`; assert `release.yml` contains `usr/bin/painel`, `usr/share/painel/app`, `PYTHONPATH`, `PAINEL_THEME_CSS`, `python3-gi` (deb), `python-gobject` (Arch) and `python3-gobject` (Fedora).

- [ ] **Step 2: Run and confirm failure**

Run: `python3 -m unittest tests.test_workflows -v`
Expected: FAIL on `cargo` still present.

- [ ] **Step 3: Rewrite CI**

In the base-package step, install `python3 python3-gi gir1.2-gtk-4.0 gir1.2-adw-1` on Debian, `python python-gobject gtk4 libadwaita` on Arch, `python3 python3-gobject gtk4 libadwaita` on Fedora; keep git/bash/shellcheck packages. Remove the "Ensure modern Rust" and "Cargo check" steps. Add "Python checks": `python3 -m compileall -q painel.py app`, `python3 -m unittest discover -s tests -v`, and `python3 -m ruff check --select E9,F63,F7,F82 painel.py app tests` guarded by an install-if-missing step. Keep ShellCheck on `app/scripts/*.sh scripts/*.sh run.sh`.

- [ ] **Step 4: Rewrite release**

In `linux-binary`, drop Rust packages and `cargo build`; install a launcher `usr/bin/painel` (`exec python3 /usr/share/painel/painel.py "$@"`), `painel.py` and every `app/*.py` into `usr/share/painel/app/`, plus CSS and scripts. In `deb`, change `Depends` to `libgtk-4-1, libadwaita-1-0, python3, python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1`. In `arch`, add `depend = python`, `depend = python-gobject`, keeping gtk4/libadwaita. In `rpm`, add `python3 python3-gobject` to `Requires`. In `appimage`, keep the thin launcher but export `PYTHONPATH="${HERE}/usr/share/painel"` and `PAINEL_THEME_CSS`/`PAINEL_SCRIPTS_DIR` as today; note in a YAML comment that the host must provide GTK 4/libadwaita + introspection.

- [ ] **Step 5: Run tests and commit**

Run: `python3 -m unittest discover -s tests -v`
Expected: PASS.
Commit: `git add .github/workflows/ci.yml .github/workflows/release.yml tests/test_workflows.py && git commit -m "ci: build and test the Python-only package"`

### Task 7: Documentation and final verification

**Files:**
- Modify: `docs/design-system.md`, `docs/skills-combined.md`, `README.md`
- Test: `tests/test_docs.py`

**Interfaces:**
- Consumes: implemented layout, tokens and workflows.
- Produces: docs that describe the Python implementation only.

- [ ] **Step 1: Write failing docs test**

`tests/test_docs.py`: for `docs/design-system.md`, `docs/skills-combined.md` and `README.md`, assert the text has no `cargo`, no `src/theme.rs`, no `168px` and no claim that the UI is Rust. Assert `docs/design-system.md` mentions `app/theme.py`, `Adw.Clamp`, `app/theme.css`; assert `docs/skills-combined.md` mentions the three skills in order and `ui-visual-composition` pointing at `app/theme.py`.

- [ ] **Step 2: Run and confirm failure**

Run: `python3 -m unittest tests.test_docs -v`
Expected: FAIL on current Rust wording.

- [ ] **Step 3: Rewrite the docs**

`docs/design-system.md`: Python GTK4/libadwaita in `app/`; token table replaced by the derivation rule (named GTK colors + `shade/mix/lighter/alpha`, semantic overrides from Noctalia/Adwaita); rail 64px icon-only, content clamped to 720px, five pages, `.panel-*` classes, Ctrl+1..5, reduced motion, no focus-out handler; verification via `python3 -m unittest`, `compileall` and a real window run. `docs/skills-combined.md`: replace `src/theme.rs` with `app/theme.py`, `cargo build` with Python checks, and record the icon-rail/clamp pattern. `README.md`: keep the Python intro, update the sidebar description to the icon rail, correct the "Ações" section to the two current MPRIS/sudo scripts, and describe AppImage as a thin launcher requiring native GTK 4/libadwaita + GI on the host.

- [ ] **Step 4: Final verification**

Run: `python3 -m compileall -q painel.py app`, `python3 -m unittest discover -s tests -v`, `bash -n run.sh scripts/*.sh app/scripts/*.sh`, and a real window probe (`timeout 6s ./run.sh`, window must stay mapped; check with `pgrep`/screenshot). Also run `git grep -n -i cargo -- . ':(exclude)docs/superpowers/specs/*'` expecting no matches.

- [ ] **Step 5: Commit**

Commit: `git add docs README.md && git commit -m "docs: describe the Python-only panel"`
