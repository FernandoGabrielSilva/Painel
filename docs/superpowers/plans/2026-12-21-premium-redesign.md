# Premium Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a cohesive premium GTK 4/libadwaita redesign of Painel while keeping its real PTY, actions, Noctalia theme integration, updates, backups, and Python-only runtime.

**Architecture:** Keep `app/` as the single implementation. Expand the dynamic token layer in `app/theme.py`, replace `app/theme.css` with a layered visual language, restructure the five pages and shared widgets in `app/window.py`, then remove Rust from all run/build/CI/doc paths. Small pure helpers are extracted to module level so the visual behavior can be pinned with stdlib tests.

**Tech Stack:** Python 3.11+, PyGObject, GTK 4, libadwaita, stdlib `unittest`, bash, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-21-premium-redesign-design.md`

## Global Constraints

- Do not replace GTK with web/Qt/Electron/Tauri or add heavy dependencies.
- Do not remove actions, PTY interaction, Noctalia integration, updater, backups, or i18n.
- Do not use fixed hex palette literals in `app/theme.py`; derive tokens from GTK/Noctalia colors.
- CSS target is GTK 4.8: use `@define-color`, not `var()` and not `@media`.
- Respect reduced motion through `Gtk.Settings:gtk-enable-animations`; no decorative animation.
- Keep Python messages, identifiers and code style consistent with the existing project.
- Commit subjects in English, Conventional Commits, no AI co-author trailers.

## Review Focus

1. Missing `@panel_*` token after CSS rewrite makes surfaces invisible — Task 1 parses CSS against `TOKEN_NAMES`.
2. Noctalia/Adwaita theme changes must still apply without restart — Task 1 tests detection and `ThemeManager.refresh`.
3. Terminal must remain a real PTY with stdin/stdout/stderr — Task 3 pins runner usage and interactive entry wiring in source.
4. Language changes must relabel all rebuilt widgets — Task 3 checks `_apply_language` wiring for the new labels.
5. Rust entrypoints/CI must not remain after Python-only decision — Task 5 tests run/dev/install and absence of Cargo files.

---

### Task 1: Dynamic token system

**Files:**
- Modify: `app/theme.py`
- Test: `tests/test_theme_tokens.py`

**Interfaces:**
- Consumes: `SystemColors` fields and `ThemeManager` from `app/theme.py`.
- Produces: `TOKEN_NAMES: frozenset[str]`, `SystemColors.token_definitions() -> dict[str, str]`, `SystemColors.css_definitions() -> str`, `theme_css_text() -> str`.

- [ ] **Step 1: Write the failing test**

`tests/test_theme_tokens.py` must:
- parse `app/theme.css` with `re.findall(r"@(panel_[a-z_]+)", css)` and assert every used token is in `TOKEN_NAMES`;
- assert derived tokens contain at least one GTK color expression among `shade(`, `mix(`, `lighter(`, `alpha(` and no derived token contains `#`;
- assert `SystemColors().css_definitions()` contains no old Rust hex literals;
- patch `_noctalia_theme_config`, `_noctalia_gtk_colors`, `_adw_accent` and assert `SystemColors.detect().token_definitions()["panel_accent"] == "#123456"` and `panel_accent_hover == "lighter(#123456)"`;
- patch `ThemeManager.__init__`, `SystemColors.detect`, `apply` and a callback to assert `refresh()` skips equal colors and applies changed colors;
- assert `theme_css_text()` honors an existing `PAINEL_THEME_CSS` and falls back to bundled CSS.

- [ ] **Step 2: Run tests and confirm failure**

Run: `python3 -m unittest tests.test_theme_tokens -v`
Expected: FAIL on missing `TOKEN_NAMES`/`token_definitions`/`theme_css_text`.

- [ ] **Step 3: Implement the token map**

In `app/theme.py`, add the complete token map from the spec. Use `_css_color(value, fallback)` for semantic values and GTK expressions for derived values. Keep Noctalia detection and file monitors unchanged. Add `theme_css_text()` using `PAINEL_THEME_CSS` when the file exists.

- [ ] **Step 4: Run tests**

Run: `python3 -m unittest tests.test_theme_tokens -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add app/theme.py tests/test_theme_tokens.py
git commit -m "feat(theme): expand dynamic surface tokens"
```

---

### Task 2: Visual language stylesheet

**Files:**
- Modify: `app/theme.css`
- Modify: `docs/design-system.md`
- Modify: `docs/skills-combined.md`

**Interfaces:**
- Consumes: all tokens from Task 1.
- Produces: stable `.panel-*` classes used by Task 3.

- [ ] **Step 1: Establish the visual contract**

Write the expected class contract in `docs/design-system.md`: base surfaces, sidebar, nav, cards, metrics, badges, terminal, settings rows, about table, status pill, focus-visible, disabled and `.panel-reduced-motion`. Record timing tokens in `docs/skills-combined.md`.

- [ ] **Step 2: Rewrite CSS**

Replace `app/theme.css` with the premium visual language. Every referenced `@panel_*` must exist. Use 120ms hover/focus, 180ms state feedback and 220ms page transitions as literal GTK-compatible transition durations. Do not add `@media` or `var()`.

- [ ] **Step 3: Verify token and syntax invariants**

Run: `python3 -m unittest tests.test_theme_tokens -v && python3 -m compileall -q app`
Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add app/theme.css docs/design-system.md docs/skills-combined.md
git commit -m "feat(ui): define premium GTK visual language"
```

---

### Task 3: Window redesign and shared helpers

**Files:**
- Modify: `app/window.py`
- Modify: `app/i18n.py`
- Test: `tests/test_window_helpers.py`

**Interfaces:**
- Consumes: `theme_css_text()`, `SystemColors`, actions, runner, updater and i18n.
- Produces: `NAV_ITEMS`, `nav_label(key, lang)`, `page_for_shortcut(keyval) -> str | None`, `ansi_palette(colors) -> dict[str, str]`, `animations_enabled() -> bool`, `layout_mode(width) -> str`.

- [ ] **Step 1: Write failing helper tests**

`tests/test_window_helpers.py` must assert:
- `NAV_ITEMS` equals the five page keys in order with stable symbolic icons;
- `nav_label` returns existing `overview`, `actions`, `terminal`, `settings`, `about` translations for `pt_BR` and `en_US`;
- `page_for_shortcut(Gdk.keyval_from_name(str(n)))` maps 1–5 to the five pages and an unrelated keyval returns `None`;
- `ansi_palette(SystemColors(accent="#123456", error="#ff0000", warning="#ffff00", success="#00ff00", view_fg="#ffffff", fg="#cccccc"))` maps all eight ANSI tag names;
- `animations_enabled()` respects `False`, `True` and missing `Gtk.Settings`;
- `layout_mode(1280) == "compact"` and `layout_mode(1024) == "compact"`; `layout_mode(1920) == "wide"`.

- [ ] **Step 2: Run tests and confirm failure**

Run: `python3 -m unittest tests.test_window_helpers -v`
Expected: FAIL on missing helpers.

- [ ] **Step 3: Add helpers and shortcuts**

In `app/window.py`, add module-level constants/helpers with exact signatures. Add `Ctrl+1..5` via `Gtk.ShortcutController`, keep `do_close_request`, and set stack duration to 0 when animations are disabled. Add CSS class `panel-reduced-motion` when disabled. Add `layout_mode()` usage on window configure/size allocate to toggle `panel-compact-sidebar` below 1366px.

- [ ] **Step 4: Rebuild shared shell**

Rebuild sidebar (brand, nav, separator, status), header title and status bar using the CSS classes from Task 2. Keep `_show_page` stack/nav semantics and add `self._header_title` update so the active page is explicit. Keep `Adw.NavigationSplitView` with min 200/max 240 in wide mode and 68/68 in compact mode.

- [ ] **Step 5: Rebuild each page**

- Overview: welcome area, status/theme chips, compact metric grid, quick actions with explicit run buttons.
- Actions: FlowBox cards with icon, title, description, permission meta, availability/status, ADMIN badge and run button; preserve whole-card click.
- Terminal: compact chrome, minimize/stop/copy/clear buttons, monospaced ANSI-colored output, prompt/input and running indicator; preserve `_runner.run/send/stop/resize` calls unchanged.
- Settings: language section with immediate apply; updates section with version, status chip, last check, check/update/backups buttons and clear busy states.
- About: app identity, version, description, technology, active theme and license in aligned rows.

- [ ] **Step 6: Update i18n and language reapply**

Add only new keys needed by rebuilt widgets to `pt_BR` and `en_US`; keep all existing keys. Extend `_apply_language()` to relabel every new label/button/tooltip, including sidebar tooltip labels and page title. Keep updates status text from result callbacks authoritative.

- [ ] **Step 7: Run tests**

Run: `python3 -m unittest tests.test_window_helpers -v && python3 -m compileall -q app`
Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add app/window.py app/i18n.py tests/test_window_helpers.py
git commit -m "feat(ui): redesign all panel pages"
```

---

### Task 4: Python-only entrypoints and packaging

**Files:**
- Delete: `Cargo.toml`, `Cargo.lock`, `src/`
- Modify: `.gitignore`, `run.sh`, `scripts/dev.sh`, `scripts/install-local.sh`, `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `README.md`
- Test: `tests/test_entrypoints.py`

**Interfaces:**
- Consumes: `painel.py` and `app/` package at repo root.
- Produces: all documented run/install commands launch `python3 painel.py`.

- [ ] **Step 1: Write failing entrypoint tests**

`tests/test_entrypoints.py` must:
- use stub `python3`/`cargo` on `PATH` to assert `bash run.sh --flag` and `bash scripts/dev.sh --flag` print `python3: ` and `painel.py --flag`, never `cargo`;
- assert `Cargo.toml`, `Cargo.lock`, `src/` do not exist;
- assert `scripts/install-local.sh` contains `painel.py`, `app/`, `$HOME/.local/bin/painel`, no `cargo` and no `target/release`;
- assert CI has no `cargo check`, no `Ensure modern Rust`, and has `compileall`/`unittest`.

- [ ] **Step 2: Run tests and confirm failure**

Run: `python3 -m unittest tests.test_entrypoints -v`
Expected: FAIL on current Rust entrypoints.

- [ ] **Step 3: Remove Rust and rewrite entrypoints**

Use `git rm` for Cargo files and `src/`. Rewrite scripts and CI to Python-only. Update release packaging to ship `painel.py` plus `app/` and depend on `python3`, `python3-gi`, GTK 4 and libadwaita introspection per distro. Update README structure and instructions.

- [ ] **Step 4: Run tests**

Run: `python3 -m unittest tests.test_entrypoints -v && bash -n run.sh scripts/*.sh app/scripts/*.sh`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "refactor: make Python the only implementation"
```

---

### Task 5: Full verification and visual/runtime fixes

**Files:**
- Modify only where verification finds defects.

**Interfaces:**
- Consumes: the complete application.

- [ ] **Step 1: Static checks**

Run: `python3 -m compileall -q painel.py app && python3 -m unittest discover -s tests -v && bash -n run.sh scripts/*.sh app/scripts/*.sh`
Expected: all checks pass.

- [ ] **Step 2: Launch and inspect**

Run: `./run.sh` in the existing Wayland/X11 environment. Verify all five pages open, navigation and `Ctrl+1..5` work, theme labels show the real source, no CSS token warnings appear in stderr, and the window stays open after focus loss.

- [ ] **Step 3: Exercise behavior**

Trigger an action, verify PTY output and interactive input field, stop/copy/clear controls, language change, update check/backups access and toast feedback. Do not run destructive scripts against the real system unless the user explicitly asks; validate runner interoperability with a temporary harmless script if needed.

- [ ] **Step 4: Check resolutions**

Resize to 1920×1080, 1600×900, 1366×768, 1280×720 and 1024×600. Confirm no clipped content, no overlapping controls, compact sidebar below 1366px and usable terminal at 1024×600.

- [ ] **Step 5: Fix and reverify**

Apply minimal fixes for any defect found, then rerun Step 1 and the affected runtime checks. Commit each focused fix with a Conventional Commit message.
