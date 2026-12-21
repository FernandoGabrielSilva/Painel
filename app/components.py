from __future__ import annotations

from collections.abc import Callable, Sequence

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gtk

from .actions import Action

STATUS_STATES: frozenset[str] = frozenset({"idle", "ok", "running", "error"})


def _label(text: str, *classes: str, xalign: float = 0.0, wrap: bool = False) -> Gtk.Label:
    label = Gtk.Label(label=text, xalign=xalign, wrap=wrap)
    label.set_wrap_mode(2)  # PANGO_WRAP_WORD_CHAR
    for css_class in classes:
        label.add_css_class(css_class)
    return label


def app_mark() -> Gtk.Box:
    root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    root.add_css_class("panel-app-mark")

    icon = Gtk.Image.new_from_icon_name("applications-system-symbolic")
    icon.set_pixel_size(18)
    icon.add_css_class("panel-app-mark-icon")
    root.append(icon)

    text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
    name = _label("Painel", "panel-app-mark-name")
    sub = _label("System Tools", "panel-app-mark-sub")
    text.append(name)
    text.append(sub)
    root.append(text)
    return root


def section_header(title: str, description: str) -> Gtk.Box:
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    box.add_css_class("panel-section")
    box.append(_label(title, "panel-section-title", wrap=True))
    box.append(_label(description, "panel-section-desc", wrap=True))
    return box


def status_strip(items: Sequence[tuple[str, str]]) -> Gtk.Widget:
    strip = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
    strip.add_css_class("panel-status-strip")
    for index, (key, value) in enumerate(items):
        item = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        item.add_css_class("panel-status-item")
        if index > 0:
            item.add_css_class("panel-status-divided")
        item.set_hexpand(True)
        item.append(_label(key, "panel-status-key", wrap=True))
        item.append(_label(value, "panel-status-value", wrap=True))
        strip.append(item)
    return strip


def status_dot(state: str) -> Gtk.Box:
    if state not in STATUS_STATES:
        raise ValueError(f"unknown status state: {state}")
    dot = Gtk.Box()
    dot.add_css_class("panel-status-dot")
    dot.add_css_class(f"panel-status-dot-{state}")
    dot.set_valign(Gtk.Align.CENTER)
    dot.set_halign(Gtk.Align.CENTER)
    return dot


def tool_row(
    action: Action,
    *,
    title: str,
    description: str,
    permission: str,
    category: str,
    status: str,
    needs_root: bool,
    on_execute: Callable[[Gtk.Button, Action], None],
    layout: str = "list",
) -> tuple[Gtk.Widget, dict[str, Gtk.Widget]]:
    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
    row.add_css_class("panel-tool-row")
    row.add_css_class(f"panel-tool-row-{layout}")

    icon = Gtk.Image.new_from_icon_name(action.icon_name)
    icon.set_pixel_size(18)
    icon.add_css_class("panel-tool-icon")
    icon.set_valign(Gtk.Align.START)
    row.append(icon)

    body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    body.set_hexpand(True)

    title_label = _label(title, "panel-tool-title", wrap=True)
    desc_label = _label(description, "panel-tool-desc", wrap=True)
    body.append(title_label)
    body.append(desc_label)

    meta = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    meta.add_css_class("panel-tool-meta")
    permission_label = _label(permission, "panel-tool-permission")
    category_label = _label(category, "panel-tool-category")
    status_label = _label(status, "panel-tool-status")
    meta.append(permission_label)
    meta.append(category_label)
    meta.append(status_label)
    body.append(meta)
    row.append(body)

    tail = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    tail.set_valign(Gtk.Align.CENTER)

    spinner = Gtk.Spinner()
    spinner.add_css_class("panel-tool-spinner")
    tail.append(spinner)

    button = Gtk.Button(label="Executar")
    button.add_css_class("panel-tool-action")
    button.add_css_class("suggested-action")
    if needs_root:
        button.add_css_class("panel-tool-action-admin")
    button.connect("clicked", lambda btn: on_execute(btn, action))
    tail.append(button)
    row.append(tail)

    widgets: dict[str, Gtk.Widget] = {
        "button": button,
        "spinner": spinner,
        "title": title_label,
        "description": desc_label,
        "permission": permission_label,
        "category": category_label,
        "status": status_label,
        "meta": meta,
    }
    return row, widgets


def setting_row(label: str, description: str, control: Gtk.Widget) -> Gtk.Box:
    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
    row.add_css_class("panel-setting-row")

    text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
    text.set_hexpand(True)
    text.append(_label(label, "panel-setting-label", wrap=True))
    text.append(_label(description, "panel-setting-detail", wrap=True))
    row.append(text)

    control_box = Gtk.Box()
    control_box.add_css_class("panel-setting-control")
    control_box.set_valign(Gtk.Align.CENTER)
    control_box.set_halign(Gtk.Align.END)
    control_box.append(control)
    row.append(control_box)
    return row


def sidebar_footer() -> tuple[Gtk.Box, dict[str, Gtk.Widget]]:
    footer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    footer.add_css_class("panel-sidebar-footer")

    status_line = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    dot = status_dot("ok")
    dot.add_css_class("panel-footer-dot")
    status_label = _label("", "panel-footer-status", wrap=True)
    status_label.set_hexpand(True)
    status_line.append(dot)
    status_line.append(status_label)
    footer.append(status_line)

    meta = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    meta.add_css_class("panel-footer-meta")
    theme_label = _label("", "panel-footer-theme", wrap=True)
    mode_label = _label("", "panel-footer-mode", wrap=True)
    shortcuts_label = _label("", "panel-footer-shortcuts", wrap=True)
    meta.append(theme_label)
    meta.append(mode_label)
    meta.append(shortcuts_label)
    footer.append(meta)

    widgets: dict[str, Gtk.Widget] = {
        "dot": dot,
        "status": status_label,
        "mode": mode_label,
        "theme": theme_label,
        "shortcuts": shortcuts_label,
    }
    return footer, widgets
