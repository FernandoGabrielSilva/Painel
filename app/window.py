from __future__ import annotations

import re
import threading
from collections import deque
from datetime import datetime
from pathlib import Path

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gdk, GLib, Gtk, Pango

from . import __version__
from .actions import Action, get_actions
from .config import load_config, save_config
from .i18n import DEFAULT_LANGUAGE, LANGUAGES, get_language, t
from .runner import ScriptRunner
from .theme import SystemColors, ThemeManager, theme_css_text
from .updater import (
    check_for_updates,
    current_version,
    open_backups_folder,
    perform_update,
)

_CSS = theme_css_text()
_ANSI_SGR = re.compile(r"\x1b\[([0-9;]*)m")
NAV_ITEMS: tuple[tuple[str, str], ...] = (
    ("overview", "view-grid-symbolic"),
    ("actions", "system-run-symbolic"),
    ("terminal", "utilities-terminal-symbolic"),
    ("settings", "emblem-system-symbolic"),
    ("about", "help-about-symbolic"),
)
_PAGES = tuple(key for key, _ in NAV_ITEMS)
_TRANSITION_MS = 220
_COMPACT_WIDTH = 1366

_ANSI_COLORS = {
    "30": "ansi-dim",
    "31": "ansi-red",
    "32": "ansi-green",
    "33": "ansi-yellow",
    "34": "ansi-blue",
    "35": "ansi-magenta",
    "36": "ansi-cyan",
    "37": "ansi-white",
    "90": "ansi-dim",
    "91": "ansi-red",
    "92": "ansi-green",
    "93": "ansi-yellow",
    "94": "ansi-blue",
    "95": "ansi-magenta",
    "96": "ansi-cyan",
    "97": "ansi-white",
}
_COLOR_TAGS = frozenset(_ANSI_COLORS.values())
_INTENSITY_TAGS = frozenset({"ansi-bold", "ansi-dim"})


def nav_label(key: str, lang: str) -> str:
    return t(key, lang)


def page_for_shortcut(keyval: int) -> str | None:
    name = Gdk.keyval_name(keyval) or ""
    if not name.isdigit():
        return None
    number = int(name)
    if 1 <= number <= len(_PAGES):
        return _PAGES[number - 1]
    return None


def ansi_palette(colors: SystemColors) -> dict[str, str]:
    return {
        "ansi-red": colors.error,
        "ansi-green": colors.success,
        "ansi-yellow": colors.warning,
        "ansi-blue": colors.accent,
        "ansi-magenta": colors.accent,
        "ansi-cyan": colors.accent,
        "ansi-white": colors.view_fg,
        "ansi-dim": colors.fg,
    }


def animations_enabled() -> bool:
    settings = Gtk.Settings.get_default()
    if settings is None:
        return True
    return bool(settings.get_property("gtk-enable-animations"))


def layout_mode(width: int) -> str:
    return "compact" if width < _COMPACT_WIDTH else "wide"


class PanelWindow(Adw.ApplicationWindow):
    """Painel com páginas, cores dinâmicas e terminal PTY embutido."""

    def __init__(self, application: Adw.Application) -> None:
        self._config = load_config()
        self._lang = get_language(str(self._config.get("language", DEFAULT_LANGUAGE)))
        super().__init__(application=application, title=self._t("app_title"))
        self.set_default_size(1280, 800)
        self.set_size_request(960, 600)
        if not animations_enabled():
            self.add_css_class("panel-reduced-motion")

        self._events: deque[tuple[str, object]] = deque()
        self._runner = ScriptRunner(self._on_script_output, self._on_script_finished)
        self._running = False
        self._active_action_id: str | None = None
        self._rows: dict[str, list[dict[str, Gtk.Widget]]] = {}
        self._nav: dict[str, Gtk.Button] = {}
        self._tags: dict[str, Gtk.TextTag] = {}
        self._active_tags: set[str] = set()
        self._ansi_pending = ""
        self._last_terminal_size: tuple[int, int] = (28, 110)
        self._current_page = "overview"
        self._update_busy = False
        self._last_update_check = ""
        self._layout_mode = "wide"

        self._theme = ThemeManager(self._on_theme_changed)
        self._build_ui()
        self._create_ansi_tags()
        self._theme.set_static_css(_CSS)
        self._update_theme_labels(self._theme.colors)
        self._install_shortcuts()
        self.connect("notify::default-width", self._on_width_changed)
        GLib.timeout_add(80, self._drain_events)

    def _t(self, key: str, **kwargs: object) -> str:
        return t(key, self._lang, **kwargs)

    def _action_title(self, action: Action) -> str:
        return self._t(f"action_{action.id}_title") if action.id in {"wallpaper-engine", "sudo-pwfeedback"} else action.title

    def _action_desc(self, action: Action) -> str:
        return self._t(f"action_{action.id}_desc") if action.id in {"wallpaper-engine", "sudo-pwfeedback"} else action.description

    # ---- tema dinâmico ---------------------------------------------------

    def _create_ansi_tags(self) -> None:
        for name in (*_COLOR_TAGS, "ansi-bold"):
            self._tags[name] = self._buffer.create_tag(name)
        self._tags["ansi-bold"].set_property("weight", Pango.Weight.BOLD)
        self._apply_tag_colors(self._theme.colors)

    def _apply_tag_colors(self, colors: SystemColors) -> None:
        for name, color in ansi_palette(colors).items():
            tag = self._tags.get(name)
            if tag is None:
                continue
            tag.set_property("foreground-set", bool(color))
            if color:
                tag.set_property("foreground", color)

    def _on_theme_changed(self, colors: SystemColors) -> None:
        if hasattr(self, "_buffer") and self._tags:
            self._apply_tag_colors(colors)
        self._update_theme_labels(colors)

    def _update_theme_labels(self, colors: SystemColors) -> None:
        mode = self._t("theme_dark") if colors.dark else self._t("theme_light")
        source = colors.source or "GTK"
        if hasattr(self, "_theme_label"):
            self._theme_label.set_label(self._t("theme_label", source=source, mode=mode))
        if hasattr(self, "_hero_theme_label"):
            self._hero_theme_label.set_label(self._t("theme_follows", source=source, mode=mode.lower()))
        if hasattr(self, "_about_theme_value"):
            self._about_theme_value.set_label(f"{source} · {mode}")

    # ---- montagem --------------------------------------------------------

    def _build_ui(self) -> None:
        root = Adw.ToolbarView()
        root.add_css_class("panel-app-frame")
        self.set_content(root)

        header = Adw.HeaderBar()
        self._header_title = Gtk.Label(label=nav_label("overview", self._lang), css_classes=["title"])
        header.set_title_widget(self._header_title)
        header.pack_end(self._build_about_button())
        root.add_top_bar(header)

        self._stack = Gtk.Stack()
        self._stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        self._stack.set_transition_duration(0 if not animations_enabled() else _TRANSITION_MS)
        self._stack.add_named(self._build_overview_page(), "overview")
        self._stack.add_named(self._build_actions_page(), "actions")
        self._stack.add_named(self._build_terminal_page(), "terminal")
        self._stack.add_named(self._build_settings_page(), "settings")
        self._stack.add_named(self._build_about_page(), "about")

        split = Adw.NavigationSplitView()
        split.set_min_sidebar_width(200)
        split.set_max_sidebar_width(240)
        split.set_content(self._build_page(self._t("app_title"), self._stack))
        split.set_sidebar(self._build_sidebar())
        self._split = split

        self._toasts = Adw.ToastOverlay()
        self._toasts.set_child(split)
        root.set_content(self._toasts)
        root.add_bottom_bar(self._build_status_bar())

    def _build_page(self, title: str, child: Gtk.Widget) -> Adw.NavigationPage:
        page = Adw.NavigationPage(title=title)
        page.set_child(child)
        return page

    def _build_scrolled_page(self, child: Gtk.Widget, maximum_size: int = 860) -> Gtk.Widget:
        clamp = Adw.Clamp(maximum_size=maximum_size, tightening_threshold=maximum_size - 80)
        clamp.set_child(child)
        scroll = Gtk.ScrolledWindow(vexpand=True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_child(clamp)
        return scroll

    def _build_about_button(self) -> Gtk.Widget:
        self._about_button = Gtk.Button(
            icon_name="help-about-symbolic",
            tooltip_text=self._t("about"),
            css_classes=["flat", "panel-focus"],
        )
        self._about_button.connect("clicked", lambda *_: self._show_page("about"))
        return self._about_button

    def _build_sidebar(self) -> Adw.NavigationPage:
        page = Adw.NavigationPage(title=self._t("app_title"))
        scroll = Gtk.ScrolledWindow(css_classes=["panel-sidebar-scroll"])
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=10,
            css_classes=["panel-sidebar"],
        )
        scroll.set_child(box)
        page.set_child(scroll)

        brand = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, margin_start=14, margin_end=14, margin_top=18, margin_bottom=6)
        logo = Gtk.Box(css_classes=["panel-brand-mark"], valign=Gtk.Align.CENTER)
        icon = Gtk.Image.new_from_icon_name("applications-system-symbolic")
        icon.set_pixel_size(20)
        logo.append(icon)
        brand.append(logo)
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, spacing=1)
        texts.append(Gtk.Label(label="PAINEL", xalign=0, css_classes=["panel-brand"]))
        texts.append(Gtk.Label(label="SYSTEM TOOLS", xalign=0, css_classes=["panel-brand-sub"]))
        brand.append(texts)
        box.append(brand)
        box.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL, margin_start=14, margin_end=14))

        nav_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=4,
            margin_start=10,
            margin_end=10,
            margin_top=8,
        )
        self._nav_title = Gtk.Label(
            label=self._t("nav"),
            xalign=0,
            margin_start=10,
            margin_bottom=2,
            css_classes=["panel-side-section"],
        )
        nav_box.append(self._nav_title)
        for key, icon_name in NAV_ITEMS:
            button = self._nav_button(key, icon_name)
            button.connect("clicked", self._on_nav_clicked, key)
            nav_box.append(button)
            self._nav[key] = button
        box.append(nav_box)
        self._set_active_nav("overview")
        box.append(Gtk.Box(vexpand=True))
        box.append(self._build_side_card())
        return page

    def _nav_button(self, key: str, icon_name: str) -> Gtk.Button:
        label = nav_label(key, self._lang)
        button = Gtk.Button(css_classes=["panel-nav", "panel-focus"], tooltip_text=label)
        child = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12, margin_start=12, margin_end=10, margin_top=8, margin_bottom=8)
        icon = Gtk.Image.new_from_icon_name(icon_name)
        icon.set_pixel_size(18)
        icon.add_css_class("panel-nav-icon")
        child.append(icon)
        child.append(Gtk.Label(label=label, xalign=0, hexpand=True, css_classes=["panel-nav-label"]))
        chevron = Gtk.Label(label="›", valign=Gtk.Align.CENTER, css_classes=["panel-nav-chevron"])
        child.append(chevron)
        button.set_child(child)
        return button

    def _build_side_card(self) -> Gtk.Widget:
        card = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=8,
            css_classes=["panel-status-card"],
            margin_start=10,
            margin_end=10,
            margin_bottom=12,
        )
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=9)
        dot = Gtk.Box(css_classes=["panel-online-dot"], valign=Gtk.Align.START)
        row.append(dot)
        labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self._side_status_label = Gtk.Label(label=self._t("system_ready"), xalign=0, css_classes=["panel-online-label"])
        self._theme_label = Gtk.Label(label=self._t("theme_detecting"), xalign=0, wrap=True, css_classes=["panel-theme-meta"])
        labels.append(self._side_status_label)
        labels.append(self._theme_label)
        row.append(labels)
        card.append(row)
        return card

    def _build_status_bar(self) -> Gtk.Widget:
        bar = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=10,
            margin_start=16,
            margin_end=16,
            margin_top=6,
            margin_bottom=6,
            css_classes=["panel-statusbar"],
        )
        self._status_icon = Gtk.Image.new_from_icon_name("emblem-ok-symbolic")
        self._status_icon.set_pixel_size(14)
        self._status_label = Gtk.Label(label=self._t("status_ready"), xalign=0, hexpand=True)
        self._mode_pill = Gtk.Label(label=self._t("mode_idle"), css_classes=["panel-mode-pill"])
        self._shortcuts_label = Gtk.Label(label="Ctrl+1–5", css_classes=["panel-meta"])
        bar.append(self._status_icon)
        bar.append(self._status_label)
        bar.append(self._shortcuts_label)
        bar.append(self._mode_pill)
        return bar

    # ---- página: visão geral ---------------------------------------------

    def _build_overview_page(self) -> Gtk.Widget:
        content = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=20,
            margin_start=24,
            margin_end=24,
            margin_top=20,
            margin_bottom=24,
        )
        content.append(self._build_hero())
        content.append(self._build_stats())
        header = self._build_page_header("quick_access", "quick_access_desc")
        content.append(header)
        quick_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        for action in get_actions():
            quick_box.append(self._build_quick_action(action))
        content.append(quick_box)
        return self._build_scrolled_page(content)

    def _build_page_header(self, title_key: str, desc_key: str) -> Gtk.Widget:
        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3, css_classes=["panel-page-header"])
        title = Gtk.Label(label=self._t(title_key), xalign=0, css_classes=["panel-section-title"])
        desc = Gtk.Label(label=self._t(desc_key), xalign=0, wrap=True, css_classes=["panel-section-desc"])
        header.append(title)
        header.append(desc)
        setattr(self, f"_{title_key}_title", title)
        setattr(self, f"_{title_key}_desc", desc)
        return header

    def _build_stats(self) -> Gtk.Widget:
        flow = Gtk.FlowBox()
        flow.set_selection_mode(Gtk.SelectionMode.NONE)
        flow.set_min_children_per_line(1)
        flow.set_max_children_per_line(3)
        flow.set_column_spacing(10)
        flow.set_row_spacing(10)
        flow.set_homogeneous(True)
        flow.add_css_class("panel-metric-grid")

        items = (
            ("applications-utilities-symbolic", str(len(get_actions())), "stat_tools", "stat_tools_desc", "tools"),
            ("utilities-terminal-symbolic", "PTY", "stat_terminal", "stat_terminal_desc", "term"),
            ("preferences-color-symbolic", "Auto", "stat_theme", "stat_theme_desc", "theme"),
        )
        for icon_name, value, title_key, desc_key, key in items:
            card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12, css_classes=["panel-metric"])
            tile = Gtk.Box(css_classes=["panel-metric-icon"], valign=Gtk.Align.CENTER)
            icon = Gtk.Image.new_from_icon_name(icon_name)
            icon.set_pixel_size(16)
            icon.set_margin_start(8)
            icon.set_margin_end(8)
            icon.set_margin_top(8)
            icon.set_margin_bottom(8)
            tile.append(icon)
            card.append(tile)
            text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER)
            top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            value_label = Gtk.Label(label=value, xalign=0, css_classes=["panel-metric-value"])
            title_label = Gtk.Label(label=self._t(title_key), xalign=0, valign=Gtk.Align.END, css_classes=["panel-metric-label"])
            top.append(value_label)
            top.append(title_label)
            desc_label = Gtk.Label(label=self._t(desc_key), xalign=0, wrap=True, css_classes=["panel-metric-desc"])
            text.append(top)
            text.append(desc_label)
            card.append(text)
            flow.append(card)
            setattr(self, f"_stat_{key}_title", title_label)
            setattr(self, f"_stat_{key}_desc", desc_label)
        return flow

    def _build_hero(self) -> Gtk.Widget:
        hero = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16, css_classes=["panel-hero"])
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, hexpand=True, valign=Gtk.Align.CENTER, margin_start=8, margin_top=12, margin_bottom=12)
        self._eyebrow = Gtk.Label(label=self._t("eyebrow"), xalign=0, css_classes=["panel-eyebrow"])
        self._hero_title = Gtk.Label(label=self._t("hero_title"), xalign=0, wrap=True, css_classes=["panel-hero-title"])
        self._hero_desc = Gtk.Label(label=self._t("hero_desc"), xalign=0, wrap=True, max_width_chars=58, css_classes=["panel-hero-desc"])
        texts.append(self._eyebrow)
        texts.append(self._hero_title)
        texts.append(self._hero_desc)
        meta_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, margin_top=4)
        self._hero_chip_tools = Gtk.Label(label=self._t("hero_chip_tools", count=len(get_actions())), css_classes=["panel-chip"])
        self._hero_theme_label = Gtk.Label(label=self._t("theme_active"), xalign=0, wrap=True, css_classes=["panel-meta"])
        meta_row.append(self._hero_chip_tools)
        meta_row.append(self._hero_theme_label)
        texts.append(meta_row)
        hero.append(texts)
        art_wrap = Gtk.Box(css_classes=["panel-hero-icon-wrap"], valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER, margin_end=8, margin_top=12, margin_bottom=12)
        art = Gtk.Image.new_from_icon_name("preferences-system-symbolic")
        art.set_pixel_size(36)
        art.set_margin_start(18)
        art.set_margin_end(18)
        art.set_margin_top(18)
        art.set_margin_bottom(18)
        art.add_css_class("panel-hero-art")
        art_wrap.append(art)
        hero.append(art_wrap)
        return hero

    def _build_quick_action(self, action: Action) -> Gtk.Widget:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, css_classes=["panel-quick"])
        inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12, margin_start=12, margin_end=12, margin_top=8, margin_bottom=8)
        tile = Gtk.Box(css_classes=["panel-card-icon"], valign=Gtk.Align.CENTER)
        icon = Gtk.Image.new_from_icon_name(action.icon_name)
        icon.set_pixel_size(18)
        icon.set_margin_start(8)
        icon.set_margin_end(8)
        icon.set_margin_top(8)
        icon.set_margin_bottom(8)
        tile.append(icon)
        inner.append(tile)
        titles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True, valign=Gtk.Align.CENTER)
        title_label = Gtk.Label(label=self._action_title(action), xalign=0, wrap=True, css_classes=["panel-card-title"])
        meta_label = Gtk.Label(
            label=self._t("needs_admin") if action.needs_root else self._t("local_action_terminal"),
            xalign=0,
            wrap=True,
            css_classes=["panel-card-meta"],
        )
        titles.append(title_label)
        titles.append(meta_label)
        inner.append(titles)
        suffix = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, valign=Gtk.Align.CENTER)
        if action.needs_root:
            suffix.append(Gtk.Label(label=self._t("admin_badge"), css_classes=["panel-admin-badge"], valign=Gtk.Align.CENTER))
        spinner = Gtk.Spinner()
        spinner.set_size_request(16, 16)
        button = Gtk.Button(label=self._t("run"), valign=Gtk.Align.CENTER, css_classes=["panel-run-btn", "panel-focus"])
        button.connect("clicked", self._on_execute_clicked, action)
        suffix.append(spinner)
        suffix.append(button)
        inner.append(suffix)
        row.append(inner)
        self._register_action(action, {"button": button, "spinner": spinner, "status": None, "meta": meta_label, "kind": "quick", "title": title_label})
        return row

    # ---- página: ações ----------------------------------------------------

    def _build_actions_page(self) -> Gtk.Widget:
        content = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=18,
            margin_start=24,
            margin_end=24,
            margin_top=20,
            margin_bottom=24,
        )
        content.append(self._build_page_header("tools_available", "tools_available_desc"))
        flow = Gtk.FlowBox()
        flow.set_selection_mode(Gtk.SelectionMode.NONE)
        flow.set_min_children_per_line(1)
        flow.set_max_children_per_line(2)
        flow.set_column_spacing(12)
        flow.set_row_spacing(12)
        flow.set_homogeneous(True)
        for action in get_actions():
            card, widgets = self._build_action_card(action)
            flow.append(card)
            self._register_action(action, widgets)
        content.append(flow)
        return self._build_scrolled_page(content)

    def _build_action_card(self, action: Action) -> tuple[Gtk.Widget, dict[str, Gtk.Widget]]:
        card = Gtk.Button(css_classes=["panel-action-card", "panel-focus"], hexpand=True)
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_start=16, margin_end=16, margin_top=14, margin_bottom=14)
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        tile = Gtk.Box(css_classes=["panel-card-icon"], valign=Gtk.Align.START)
        icon = Gtk.Image.new_from_icon_name(action.icon_name)
        icon.set_pixel_size(20)
        icon.set_margin_start(9)
        icon.set_margin_end(9)
        icon.set_margin_top(9)
        icon.set_margin_bottom(9)
        tile.append(icon)
        top.append(tile)
        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3, hexpand=True, valign=Gtk.Align.CENTER)
        title_label = Gtk.Label(label=self._action_title(action), xalign=0, wrap=True, css_classes=["panel-card-title"])
        meta_label = Gtk.Label(label=self._t("needs_admin") if action.needs_root else self._t("local_action"), xalign=0, wrap=True, css_classes=["panel-card-meta"])
        title_box.append(title_label)
        title_box.append(meta_label)
        top.append(title_box)
        if action.needs_root:
            top.append(Gtk.Label(label=self._t("admin_badge"), css_classes=["panel-admin-badge"], valign=Gtk.Align.START))
        inner.append(top)
        desc_label = Gtk.Label(label=self._action_desc(action), xalign=0, wrap=True, max_width_chars=48, css_classes=["panel-card-desc"])
        inner.append(desc_label)
        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_top=2)
        status = Gtk.Label(label=self._t("ready_to_run"), xalign=0, hexpand=True, css_classes=["panel-status-line"])
        availability = Gtk.Label(label=self._t("available"), xalign=0, css_classes=["panel-availability"])
        spinner = Gtk.Spinner()
        spinner.set_size_request(16, 16)
        cta = Gtk.Label(label=self._t("run"), css_classes=["panel-cta"])
        footer.append(status)
        footer.append(availability)
        footer.append(spinner)
        footer.append(cta)
        footer.append(Gtk.Image.new_from_icon_name("go-next-symbolic"))
        inner.append(footer)
        card.set_child(inner)
        card.connect("clicked", self._on_execute_clicked, action)
        return card, {
            "button": card,
            "spinner": spinner,
            "cta": cta,
            "status": status,
            "meta": meta_label,
            "availability": availability,
            "kind": "card",
            "title": title_label,
            "desc": desc_label,
        }

    def _register_action(self, action: Action, widgets: dict[str, Gtk.Widget]) -> None:
        self._rows.setdefault(action.id, []).append(widgets)

    # ---- página: terminal -------------------------------------------------

    def _build_terminal_page(self) -> Gtk.Widget:
        wrapper = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=14,
            margin_start=24,
            margin_end=24,
            margin_top=20,
            margin_bottom=20,
            vexpand=True,
        )
        wrapper.append(self._build_page_header("terminal_title", "terminal_desc"))
        wrapper.append(self._build_terminal())
        return wrapper

    def _build_terminal(self) -> Gtk.Widget:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["panel-terminal"], vexpand=True)
        chrome = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, css_classes=["panel-terminal-header"])
        chrome_inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_start=12, margin_end=8, margin_top=6, margin_bottom=6, hexpand=True)
        dots = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5, valign=Gtk.Align.CENTER)
        for cls in ("panel-term-dot-red", "panel-term-dot-yellow", "panel-term-dot-green"):
            dot = Gtk.Box(css_classes=["panel-term-dot", cls], valign=Gtk.Align.CENTER)
            dot.set_size_request(9, 9)
            dots.append(dot)
        chrome_inner.append(dots)
        self._terminal_output_label = Gtk.Label(label=self._t("terminal_output"), xalign=0, hexpand=True, css_classes=["panel-terminal-title"])
        chrome_inner.append(self._terminal_output_label)
        self._terminal_state = Gtk.Label(label=self._t("mode_idle"), css_classes=["panel-terminal-chip"])
        chrome_inner.append(self._terminal_state)
        self._minimize_button = Gtk.ToggleButton(icon_name="window-minimize-symbolic", tooltip_text=self._t("minimize_output"), css_classes=["flat", "panel-focus"], valign=Gtk.Align.CENTER)
        self._minimize_button.connect("toggled", self._on_minimize_toggled)
        self._stop_button = Gtk.Button(icon_name="process-stop-symbolic", tooltip_text=self._t("stop_execution"), css_classes=["flat", "panel-focus"], valign=Gtk.Align.CENTER)
        self._stop_button.set_sensitive(False)
        self._stop_button.connect("clicked", self._on_stop_clicked)
        self._copy_button = Gtk.Button(icon_name="edit-copy-symbolic", tooltip_text=self._t("copy_output"), css_classes=["flat", "panel-focus"], valign=Gtk.Align.CENTER)
        self._copy_button.connect("clicked", self._on_copy_clicked)
        self._clear_button = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=self._t("clear_output"), css_classes=["flat", "panel-focus"], valign=Gtk.Align.CENTER)
        self._clear_button.connect("clicked", self._on_clear_clicked)
        for button in (self._minimize_button, self._stop_button, self._copy_button, self._clear_button):
            chrome_inner.append(button)
        chrome.append(chrome_inner)
        card.append(chrome)

        self._log_view = Gtk.TextView(
            editable=False,
            cursor_visible=False,
            wrap_mode=Gtk.WrapMode.WORD_CHAR,
            left_margin=14,
            right_margin=14,
            top_margin=10,
            bottom_margin=10,
            vexpand=True,
            monospace=True,
            css_classes=["panel-terminal-view"],
        )
        self._buffer = self._log_view.get_buffer()
        self._buffer.set_text(self._t("terminal_ready"))
        self._output_scroll = Gtk.ScrolledWindow(vexpand=True)
        self._output_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self._output_scroll.set_min_content_height(240)
        self._output_scroll.set_child(self._log_view)
        card.append(self._output_scroll)

        input_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, css_classes=["panel-terminal-input"])
        input_inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_start=12, margin_end=12, margin_top=6, margin_bottom=6, hexpand=True)
        input_inner.append(Gtk.Label(label="$", css_classes=["panel-prompt"]))
        self._entry = Gtk.Entry(hexpand=True, placeholder_text=self._t("terminal_placeholder_idle"), css_classes=["panel-entry", "panel-focus"])
        self._entry.set_sensitive(False)
        self._entry.connect("activate", self._on_entry_activate)
        self._send_button = Gtk.Button(label=self._t("send"), css_classes=["suggested-action", "panel-focus"])
        self._send_button.set_sensitive(False)
        self._send_button.connect("clicked", self._on_send_clicked)
        input_inner.append(self._entry)
        input_inner.append(self._send_button)
        input_row.append(input_inner)
        card.append(input_row)
        return card

    # ---- página: configurações -------------------------------------------

    def _build_settings_page(self) -> Gtk.Widget:
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16, margin_start=24, margin_end=24, margin_top=20, margin_bottom=24)
        content.append(self._build_page_header("settings_title", "settings_desc"))

        lang_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, css_classes=["panel-settings-card"])
        lang_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_start=16, margin_end=16, margin_top=14, margin_bottom=14)
        self._lang_section_title = Gtk.Label(label=self._t("language_section"), xalign=0, css_classes=["panel-card-title"])
        self._lang_section_desc = Gtk.Label(label=self._t("language_section_desc"), xalign=0, wrap=True, css_classes=["panel-section-desc"])
        lang_inner.append(self._lang_section_title)
        lang_inner.append(self._lang_section_desc)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12, css_classes=["panel-settings-row"])
        self._lang_label = Gtk.Label(label=self._t("language_label"), xalign=0, hexpand=True, css_classes=["panel-card-meta"])
        self._lang_model = Gtk.StringList.new([lang.name for lang in LANGUAGES])
        self._lang_dropdown = Gtk.DropDown(model=self._lang_model, css_classes=["panel-focus"])
        self._lang_dropdown.set_size_request(240, -1)
        codes = [lang.code for lang in LANGUAGES]
        try:
            self._lang_dropdown.set_selected(codes.index(self._lang))
        except ValueError:
            self._lang_dropdown.set_selected(0)
        self._lang_dropdown.connect("notify::selected", self._on_language_changed)
        row.append(self._lang_label)
        row.append(self._lang_dropdown)
        lang_inner.append(row)
        lang_card.append(lang_inner)
        content.append(lang_card)

        upd_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, css_classes=["panel-settings-card"])
        upd_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_start=16, margin_end=16, margin_top=14, margin_bottom=14)
        self._upd_section_title = Gtk.Label(label=self._t("updates_section"), xalign=0, css_classes=["panel-card-title"])
        self._upd_section_desc = Gtk.Label(label=self._t("updates_section_desc"), xalign=0, wrap=True, css_classes=["panel-section-desc"])
        upd_inner.append(self._upd_section_title)
        upd_inner.append(self._upd_section_desc)

        version_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, css_classes=["panel-settings-row"])
        self._version_label = Gtk.Label(label=self._t("version_label", version=current_version()), xalign=0, hexpand=True, css_classes=["panel-card-meta"])
        version_row.append(self._version_label)
        upd_inner.append(version_row)

        status_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, css_classes=["panel-settings-row"])
        self._update_status_prefix = Gtk.Label(label=self._t("update_status_label") + ":", xalign=0, css_classes=["panel-card-meta"])
        self._update_status_value = Gtk.Label(label=self._t("update_not_checked"), xalign=0, hexpand=True, wrap=True, css_classes=["panel-update-state"])
        status_row.append(self._update_status_prefix)
        status_row.append(self._update_status_value)
        upd_inner.append(status_row)
        self._last_check_label = Gtk.Label(label=self._t("last_checked", value=self._t("never")), xalign=0, css_classes=["panel-card-meta"])
        self._backup_label = Gtk.Label(label="", xalign=0, wrap=True, css_classes=["panel-card-meta"])
        self._backup_label.set_visible(False)
        upd_inner.append(self._last_check_label)
        upd_inner.append(self._backup_label)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_top=4)
        self._check_update_btn = Gtk.Button(label=self._t("check_updates"), css_classes=["panel-run-btn", "panel-focus"])
        self._check_update_btn.connect("clicked", self._on_check_updates)
        self._update_now_btn = Gtk.Button(label=self._t("update_now"), css_classes=["suggested-action", "panel-focus"])
        self._update_now_btn.set_sensitive(False)
        self._update_now_btn.connect("clicked", self._on_update_now)
        self._open_backups_btn = Gtk.Button(label=self._t("open_backups"), css_classes=["flat", "panel-focus"])
        self._open_backups_btn.connect("clicked", self._on_open_backups)
        self._update_spinner = Gtk.Spinner()
        self._update_spinner.set_size_request(16, 16)
        for widget in (self._check_update_btn, self._update_now_btn, self._open_backups_btn, self._update_spinner):
            actions.append(widget)
        upd_inner.append(actions)
        upd_card.append(upd_inner)
        content.append(upd_card)
        return self._build_scrolled_page(content)

    # ---- página: sobre ---------------------------------------------------

    def _build_about_page(self) -> Gtk.Widget:
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16, margin_start=24, margin_end=24, margin_top=20, margin_bottom=24)
        content.append(self._build_page_header("about_page_title", "about_page_desc"))
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16, css_classes=["panel-about-card"])
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        logo = Gtk.Box(css_classes=["panel-about-logo"], valign=Gtk.Align.START)
        logo_icon = Gtk.Image.new_from_icon_name("applications-system-symbolic")
        logo_icon.set_pixel_size(30)
        logo.append(logo_icon)
        top.append(logo)
        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3, valign=Gtk.Align.CENTER)
        self._about_name = Gtk.Label(label=self._t("app_title"), xalign=0, css_classes=["panel-card-title"])
        self._about_version = Gtk.Label(label=self._t("version_label", version=__version__), xalign=0, css_classes=["panel-card-meta"])
        title_box.append(self._about_name)
        title_box.append(self._about_version)
        top.append(title_box)
        card.append(top)
        self._about_description = Gtk.Label(label=self._t("about_description"), xalign=0, wrap=True, css_classes=["panel-section-desc"])
        card.append(self._about_description)
        card.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
        details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._about_rows: dict[str, tuple[Gtk.Label, Gtk.Label, str]] = {}
        for key, label_key, value in (
            ("version", "about_version", __version__),
            ("tech", "about_tech", self._t("about_tech_value")),
            ("theme", "about_theme", self._t("about_theme_value")),
            ("license", "about_license", self._t("about_license_value")),
        ):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12, css_classes=["panel-settings-row"])
            name = Gtk.Label(label=self._t(label_key), xalign=0, hexpand=True, css_classes=["panel-card-meta"])
            val = Gtk.Label(label=value, xalign=1, wrap=True, css_classes=["panel-about-value"])
            row.append(name)
            row.append(val)
            details.append(row)
            self._about_rows[key] = (name, val, label_key)
            if key == "theme":
                self._about_theme_value = val
        card.append(details)
        content.append(card)
        return self._build_scrolled_page(content)

    # ---- navegação -------------------------------------------------------

    def _set_active_nav(self, key: str) -> None:
        for name, button in self._nav.items():
            button.set_css_classes(["panel-nav", "panel-focus"] + (["panel-nav-active"] if name == key else []))

    def _show_page(self, key: str) -> None:
        if key == self._current_page:
            return
        if key not in _PAGES:
            return
        old_index = _PAGES.index(self._current_page)
        new_index = _PAGES.index(key)
        self._stack.set_transition_type(
            Gtk.StackTransitionType.SLIDE_LEFT if new_index > old_index else Gtk.StackTransitionType.SLIDE_RIGHT
        )
        self._stack.set_transition_duration(0 if not animations_enabled() else _TRANSITION_MS)
        self._stack.set_visible_child_name(key)
        self._current_page = key
        self._header_title.set_label(nav_label(key, self._lang))
        self._set_active_nav(key)

    def _on_nav_clicked(self, _button: Gtk.Button, key: str) -> None:
        self._show_page(key)

    def _install_shortcuts(self) -> None:
        controller = Gtk.ShortcutController()
        for number, key in enumerate(_PAGES, start=1):
            keyval = Gdk.keyval_from_name(str(number))
            trigger = Gtk.KeyvalTrigger.new(keyval, Gdk.ModifierType.CONTROL_MASK)
            action = Gtk.CallbackAction.new(lambda _widget, _args, page=key: self._show_page(page))
            controller.add_shortcut(Gtk.Shortcut.new(trigger, action))
        self.add_controller(controller)

    def _on_width_changed(self, _widget: Gtk.Widget, _param: object) -> None:
        mode = layout_mode(self.get_width())
        if mode == self._layout_mode:
            return
        self._layout_mode = mode
        compact = mode == "compact"
        if compact:
            self._split.set_min_sidebar_width(68)
            self._split.set_max_sidebar_width(68)
        else:
            self._split.set_min_sidebar_width(200)
            self._split.set_max_sidebar_width(240)
        for child in self._sidebar_widgets():
            child.set_css_classes([*(c for c in child.get_css_classes() if c != "panel-compact-sidebar"), *(["panel-compact-sidebar"] if compact else [])])

    def _sidebar_widgets(self) -> list[Gtk.Widget]:
        content = self._split.get_sidebar()
        if content is None:
            return []
        child = content.get_child()
        return [child] if child is not None else []

    # ---- interação -------------------------------------------------------

    def _on_execute_clicked(self, _button: Gtk.Button, action: Action) -> None:
        if self._running:
            self._toast(self._t("already_running"))
            return
        if not action.script.is_file():
            self._toast(self._t("script_not_found", path=action.script))
            self._set_action_status(action.id, self._t("script_not_found_status"), "error")
            return
        self._running = True
        self._active_action_id = action.id
        self._clear_log()
        self._active_tags.clear()
        self._ansi_pending = ""
        self._set_busy_ui(True, action.id)
        self._set_action_status(action.id, self._t("running_in_terminal"), "running")
        self._append_output(f"$ bash {action.script.name}\n")
        self._set_status(self._t("running"), "panel-status-running", "running", self._t("mode_running"))
        self._show_page("terminal")
        self._runner.run(action)

    def _on_minimize_toggled(self, button: Gtk.ToggleButton) -> None:
        minimized = button.get_active()
        self._output_scroll.set_visible(not minimized)
        button.set_icon_name("window-restore-symbolic" if minimized else "window-minimize-symbolic")
        button.set_tooltip_text(self._t("restore_output") if minimized else self._t("minimize_output"))

    def _on_stop_clicked(self, _button: Gtk.Button) -> None:
        if self._running:
            self._append_output("\n^C\n")
            self._runner.stop()

    def _on_copy_clicked(self, _button: Gtk.Button) -> None:
        start, end = self._buffer.get_bounds()
        text = self._buffer.get_text(start, end, True)
        display = Gdk.Display.get_default()
        if display is not None:
            clipboard = display.get_clipboard()
            clipboard.set_content(Gdk.ContentProvider.new_for_value(text))
            self._toast(self._t("output_copied"))
        else:
            self._toast(self._t("clipboard_unavailable"))

    def _on_clear_clicked(self, _button: Gtk.Button) -> None:
        self._clear_log()

    def _on_entry_activate(self, _entry: Gtk.Entry) -> None:
        self._send_input()

    def _on_send_clicked(self, _button: Gtk.Button) -> None:
        self._send_input()

    def _send_input(self) -> None:
        text = self._entry.get_text()
        if not text:
            return
        if not self._runner.is_running:
            self._toast(self._t("no_running_script"))
            return
        self._runner.send(text + "\n")
        self._entry.set_text("")

    def _sync_terminal_size(self) -> None:
        if not self._running:
            return
        width = self._log_view.get_allocated_width()
        height = self._log_view.get_allocated_height()
        if width <= 0 or height <= 0:
            return
        size = (max(6, height // 18), max(20, width // 8))
        if size != self._last_terminal_size:
            self._last_terminal_size = size
            self._runner.resize(*size)

    # ---- callbacks do runner ---------------------------------------------

    def _on_script_output(self, text: str) -> None:
        self._events.append(("out", text))

    def _on_script_finished(self, code: int) -> None:
        self._events.append(("end", code))

    def _drain_events(self) -> bool:
        try:
            while True:
                kind, payload = self._events.popleft()
                if kind == "out":
                    self._append_output(str(payload))
                elif kind == "end":
                    self._finish(int(payload))
        except IndexError:
            pass
        self._sync_terminal_size()
        return True

    def _finish(self, code: int) -> None:
        action_id = self._active_action_id
        self._running = False
        self._active_action_id = None
        self._set_busy_ui(False)
        if code == 0:
            if action_id:
                self._set_action_status(action_id, self._t("done_success"), "ok")
            self._set_status(self._t("finished_ok"), "panel-status-ok", "success", self._t("mode_success"))
            self._toast(self._t("toast_ok"))
        else:
            if action_id:
                self._set_action_status(action_id, self._t("failed_code", code=code), "error")
            self._set_status(self._t("finished_fail", code=code), "panel-status-error", "error", self._t("mode_error", code=code))
            self._toast(self._t("toast_fail", code=code))

    # ---- helpers ---------------------------------------------------------

    def _set_busy_ui(self, busy: bool, active_id: str | None = None) -> None:
        for action_id, widgets in self._rows.items():
            for item in widgets:
                button = item["button"]
                spinner = item["spinner"]
                assert isinstance(button, Gtk.Button) and isinstance(spinner, Gtk.Spinner)
                is_active = busy and action_id == active_id
                button.set_sensitive(not busy)
                if is_active:
                    spinner.start()
                else:
                    spinner.stop()
                cta = item.get("cta")
                if isinstance(cta, Gtk.Label):
                    cta.set_label(self._t("running") if is_active else self._t("run"))
                if isinstance(button, Gtk.Button) and item.get("kind") == "quick":
                    button.set_label(self._t("running") if is_active else self._t("run"))
                status = item.get("status")
                if isinstance(status, Gtk.Label) and is_active:
                    status.set_label(self._t("running_in_terminal"))
        self._stop_button.set_sensitive(busy)
        self._entry.set_sensitive(busy)
        self._send_button.set_sensitive(busy)
        self._terminal_state.set_label(self._t("mode_running") if busy else self._t("mode_idle"))
        self._terminal_state.set_css_classes(["panel-terminal-chip"] + (["panel-status-running"] if busy else []))
        self._entry.set_placeholder_text(
            self._t("terminal_placeholder_running") if busy else self._t("terminal_placeholder_idle")
        )
        if busy:
            self._entry.grab_focus()
        else:
            self._entry.set_text("")

    def _append_output(self, text: str) -> None:
        text = self._ansi_pending + text.replace("\r", "")
        self._ansi_pending = ""
        pos = 0
        for match in _ANSI_SGR.finditer(text):
            if match.start() > pos:
                self._insert_text(text[pos : match.start()])
            self._apply_sgr(match.group(1))
            pos = match.end()
        rest = text[pos:]
        partial = rest.rfind("\x1b")
        if partial != -1 and "m" not in rest[partial:]:
            self._ansi_pending = rest[partial:]
            rest = rest[:partial]
        if rest:
            self._insert_text(rest)

    def _apply_sgr(self, codes: str) -> None:
        if not codes:
            self._active_tags.clear()
            return
        for raw in codes.split(";"):
            try:
                code = int(raw)
            except ValueError:
                continue
            if code == 0:
                self._active_tags.clear()
            elif code == 1:
                self._active_tags.add("ansi-bold")
            elif code == 2:
                self._active_tags.discard("ansi-bold")
                self._active_tags.add("ansi-dim")
            elif code == 22:
                self._active_tags.difference_update(_INTENSITY_TAGS)
            elif code == 39:
                self._active_tags.difference_update(_COLOR_TAGS)
            elif str(code) in _ANSI_COLORS:
                self._active_tags.difference_update(_COLOR_TAGS)
                self._active_tags.add(_ANSI_COLORS[str(code)])

    def _insert_text(self, text: str) -> None:
        clean = "".join(ch for ch in text if ch in "\n\t" or ch >= " ")
        if not clean:
            return
        self._buffer.insert_with_tags_by_name(self._buffer.get_end_iter(), clean, *sorted(self._active_tags))
        self._scroll_terminal_to_end()

    def _scroll_terminal_to_end(self) -> None:
        self._log_view.scroll_to_iter(self._buffer.get_end_iter(), 0.0, False, 0.0, 0.0)

    def _clear_log(self) -> None:
        self._buffer.set_text("")
        self._ansi_pending = ""
        self._scroll_terminal_to_end()

    def _set_status(self, text: str, css_class: str, mode: str, mode_label: str | None = None) -> None:
        self._status_label.set_label(text)
        self._mode_pill.set_label(mode_label or mode)
        for cls in ("panel-status-ok", "panel-status-error", "panel-status-running"):
            self._status_label.remove_css_class(cls)
            self._status_icon.remove_css_class(cls)
        for cls in ("panel-mode-ok", "panel-mode-error"):
            self._mode_pill.remove_css_class(cls)
        if css_class:
            self._status_label.add_css_class(css_class)
            self._status_icon.add_css_class(css_class)
        if mode == "success":
            self._mode_pill.add_css_class("panel-mode-ok")
            self._status_icon.set_from_icon_name("emblem-ok-symbolic")
        elif mode == "error":
            self._mode_pill.add_css_class("panel-mode-error")
            self._status_icon.set_from_icon_name("dialog-error-symbolic")
        elif mode == "running":
            self._status_icon.set_from_icon_name("system-run-symbolic")
        else:
            self._status_icon.set_from_icon_name("emblem-ok-symbolic")

    def _set_action_status(self, action_id: str, text: str, state: str) -> None:
        for item in self._rows.get(action_id, []):
            status = item.get("status")
            if not isinstance(status, Gtk.Label):
                continue
            status.set_label(text)
            for cls in ("panel-status-line-running", "panel-status-line-ok", "panel-status-line-error"):
                status.remove_css_class(cls)
            mapping = {
                "running": "panel-status-line-running",
                "ok": "panel-status-line-ok",
                "error": "panel-status-line-error",
            }
            css = mapping.get(state)
            if css:
                status.add_css_class(css)

    def _toast(self, message: str) -> None:
        self._toasts.add_toast(Adw.Toast.new(message))

    # ---- atualizações ----------------------------------------------------

    def _on_language_changed(self, dropdown: Gtk.DropDown, _param: object) -> None:
        idx = dropdown.get_selected()
        if idx < 0 or idx >= len(LANGUAGES):
            return
        code = LANGUAGES[idx].code
        if code == self._lang:
            return
        self._lang = code
        self._config["language"] = code
        try:
            save_config(self._config)
        except OSError:
            pass
        self._apply_language()

    def _on_check_updates(self, _button: Gtk.Button) -> None:
        if self._update_busy:
            return
        self._set_update_busy(True, self._t("checking_updates"))

        def work() -> None:
            result = check_for_updates()
            GLib.idle_add(self._on_check_updates_done, result)

        threading.Thread(target=work, daemon=True).start()

    def _on_check_updates_done(self, result: object) -> bool:
        from .updater import UpdateCheckResult

        assert isinstance(result, UpdateCheckResult)
        self._set_update_busy(False)
        self._last_update_check = datetime.now().strftime("%H:%M:%S")
        self._last_check_label.set_label(self._t("last_checked", value=self._last_update_check))
        args = result.message_args or {}
        if result.error:
            args = {**args, "error": result.error}
        if result.message_key:
            msg = self._t(result.message_key, local=result.local, remote=result.remote, version=result.local or result.remote, **args)
        else:
            msg = result.error or self._t("update_not_checked")
        self._update_status_value.set_label(msg)
        self._update_status_value.set_css_classes(["panel-update-state"])
        if result.has_update:
            self._update_status_value.add_css_class("panel-update-state-available")
            self._update_now_btn.set_sensitive(bool(result.supported))
        else:
            is_ok = (not result.error) and (result.supported or result.message_key in {"update_no_git", "update_up_to_date"})
            self._update_status_value.add_css_class("panel-update-state-ok" if is_ok else "panel-update-state-error")
            self._update_now_btn.set_sensitive(False)
        self._version_label.set_label(self._t("version_label", version=current_version()))
        return False

    def _on_update_now(self, _button: Gtk.Button) -> None:
        if self._update_busy:
            return
        self._set_update_busy(True, self._t("updating"))

        def work() -> None:
            result = perform_update()
            GLib.idle_add(self._on_update_done, result)

        threading.Thread(target=work, daemon=True).start()

    def _on_update_done(self, result: object) -> bool:
        from .updater import UpdateResult

        assert isinstance(result, UpdateResult)
        self._set_update_busy(False)
        args = result.message_args or {}
        if result.error:
            args = {**args, "error": result.error}
        self._update_status_value.set_label(self._t(result.message_key, **args))
        self._update_status_value.set_css_classes(["panel-update-state"])
        if result.ok:
            self._update_status_value.add_css_class("panel-update-state-ok")
            self._update_now_btn.set_sensitive(False)
            if result.backup_path:
                self._backup_label.set_label(self._t("backup_created", path=result.backup_path) + " " + self._t("restart_needed"))
                self._backup_label.set_visible(True)
            self._toast(self._t("update_done"))
        else:
            self._update_status_value.add_css_class("panel-update-state-error")
            if result.backup_path:
                self._backup_label.set_label(self._t("restore_backup", path=result.backup_path))
                self._backup_label.set_visible(True)
            self._toast(self._t("update_failed", error=result.error or ""))
        self._version_label.set_label(self._t("version_label", version=current_version()))
        self._last_update_check = datetime.now().strftime("%H:%M:%S")
        self._last_check_label.set_label(self._t("last_checked", value=self._last_update_check))
        return False

    def _on_open_backups(self, _button: Gtk.Button) -> None:
        if not open_backups_folder():
            self._toast(self._t("backups_dir_missing"))

    def _set_update_busy(self, busy: bool, status: str | None = None) -> None:
        self._update_busy = busy
        self._check_update_btn.set_sensitive(not busy)
        if busy:
            self._update_now_btn.set_sensitive(False)
            self._update_spinner.start()
        else:
            self._update_spinner.stop()
        if status:
            self._update_status_value.set_css_classes(["panel-update-state", "panel-status-line-running"])
            self._update_status_value.set_label(status)

    # ---- idioma ----------------------------------------------------------

    def _apply_language(self) -> None:
        self.set_title(self._t("app_title"))
        self._header_title.set_label(nav_label(self._current_page, self._lang))
        self._about_button.set_tooltip_text(self._t("about"))
        self._nav_title.set_label(self._t("nav"))
        for key, button in self._nav.items():
            button.set_tooltip_text(nav_label(key, self._lang))
            child = button.get_child()
            if isinstance(child, Gtk.Box):
                label = child.get_first_child()
                if label is not None:
                    label = label.get_next_sibling()
                if isinstance(label, Gtk.Label):
                    label.set_label(nav_label(key, self._lang))
        self._side_status_label.set_label(self._t("system_ready"))
        if not self._running:
            self._set_status(self._t("status_ready"), "", "idle", self._t("mode_idle"))
        self._update_theme_labels(self._theme.colors)

        for key in ("quick_access", "tools_available", "terminal_title", "settings_title", "about_page_title"):
            title = getattr(self, f"_{key}_title", None)
            desc = getattr(self, f"_{key}_desc", None)
            if isinstance(title, Gtk.Label):
                title.set_label(self._t(key))
            if isinstance(desc, Gtk.Label):
                desc.set_label(self._t(f"{key.replace('_title', '')}_desc") if key != "quick_access" else self._t("quick_access_desc"))

        self._eyebrow.set_label(self._t("eyebrow"))
        self._hero_title.set_label(self._t("hero_title"))
        self._hero_desc.set_label(self._t("hero_desc"))
        self._hero_chip_tools.set_label(self._t("hero_chip_tools", count=len(get_actions())))
        stat_labels = {
            "tools": ("stat_tools", "stat_tools_desc"),
            "term": ("stat_terminal", "stat_terminal_desc"),
            "theme": ("stat_theme", "stat_theme_desc"),
        }
        for key, (title_key, desc_key) in stat_labels.items():
            getattr(self, f"_stat_{key}_title").set_label(self._t(title_key))
            getattr(self, f"_stat_{key}_desc").set_label(self._t(desc_key))

        self._terminal_output_label.set_label(self._t("terminal_output"))
        self._minimize_button.set_tooltip_text(self._t("restore_output") if self._minimize_button.get_active() else self._t("minimize_output"))
        self._stop_button.set_tooltip_text(self._t("stop_execution"))
        self._copy_button.set_tooltip_text(self._t("copy_output"))
        self._clear_button.set_tooltip_text(self._t("clear_output"))
        self._send_button.set_label(self._t("send"))
        self._entry.set_placeholder_text(self._t("terminal_placeholder_running") if self._running else self._t("terminal_placeholder_idle"))

        for action in get_actions():
            for item in self._rows.get(action.id, []):
                meta = item.get("meta")
                if isinstance(meta, Gtk.Label):
                    if item.get("kind") == "quick":
                        meta.set_label(self._t("needs_admin") if action.needs_root else self._t("local_action_terminal"))
                    else:
                        meta.set_label(self._t("needs_admin") if action.needs_root else self._t("local_action"))
                for key, getter in (("title", self._action_title), ("desc", self._action_desc)):
                    widget = item.get(key)
                    if isinstance(widget, Gtk.Label):
                        widget.set_label(getter(action))
                status = item.get("status")
                if isinstance(status, Gtk.Label) and not self._running:
                    has_state = any(
                        status.has_css_class(c)
                        for c in ("panel-status-line-running", "panel-status-line-ok", "panel-status-line-error")
                    )
                    if not has_state:
                        status.set_label(self._t("ready_to_run"))
                availability = item.get("availability")
                if isinstance(availability, Gtk.Label):
                    availability.set_label(self._t("available"))
                cta = item.get("cta")
                if isinstance(cta, Gtk.Label) and not (self._running and self._active_action_id == action.id):
                    cta.set_label(self._t("run"))
                button = item.get("button")
                if isinstance(button, Gtk.Button) and item.get("kind") == "quick" and not (self._running and self._active_action_id == action.id):
                    button.set_label(self._t("run"))

        self._lang_section_title.set_label(self._t("language_section"))
        self._lang_section_desc.set_label(self._t("language_section_desc"))
        self._lang_label.set_label(self._t("language_label"))
        self._upd_section_title.set_label(self._t("updates_section"))
        self._upd_section_desc.set_label(self._t("updates_section_desc"))
        self._update_status_prefix.set_label(self._t("update_status_label") + ":")
        self._check_update_btn.set_label(self._t("check_updates"))
        self._update_now_btn.set_label(self._t("update_now"))
        self._open_backups_btn.set_label(self._t("open_backups"))
        self._version_label.set_label(self._t("version_label", version=current_version()))
        self._last_check_label.set_label(self._t("last_checked", value=self._last_update_check or self._t("never")))

        self._about_name.set_label(self._t("app_title"))
        self._about_description.set_label(self._t("about_description"))
        self._about_version.set_label(self._t("version_label", version=__version__))
        for key, (name, val, label_key) in self._about_rows.items():
            name.set_label(self._t(label_key))
            if key == "version":
                val.set_label(__version__)
            elif key == "tech":
                val.set_label(self._t("about_tech_value"))
            elif key == "license":
                val.set_label(self._t("about_license_value"))
        self._update_theme_labels(self._theme.colors)

    def do_close_request(self, *args):  # type: ignore[override]
        self._theme.close()
        self._runner.close()
        return False
