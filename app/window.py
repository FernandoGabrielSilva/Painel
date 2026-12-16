from __future__ import annotations

import re
from collections import deque
from pathlib import Path

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gdk, GLib, Gtk, Pango  # noqa: E402

from .actions import Action, get_actions
from .runner import ScriptRunner

_CSS = (Path(__file__).with_name("theme.css")).read_text(encoding="utf-8")
_ANSI_SGR = re.compile(r"\x1b\[([0-9;]*)m")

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


class PanelWindow(Adw.ApplicationWindow):
    """Janela principal: sidebar, hero, cards de ação e terminal PTY."""

    def __init__(self, application: Adw.Application) -> None:
        super().__init__(application=application, title="Painel")
        self.set_default_size(1020, 780)
        self.set_size_request(700, 560)

        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)

        self._events: deque[tuple[str, object]] = deque()
        self._runner = ScriptRunner(self._on_script_output, self._on_script_finished)
        self._running = False
        self._rows: dict[str, dict[str, Gtk.Widget]] = {}
        self._nav: dict[str, Gtk.Button] = {}
        self._active_tags: set[str] = set()
        self._ansi_pending = ""
        self._last_terminal_size: tuple[int, int] = (28, 110)

        self._load_theme()
        self._build_ui()
        self._create_ansi_tags()
        GLib.timeout_add(80, self._drain_events)

    # ---- tema ------------------------------------------------------------

    def _load_theme(self) -> None:
        display = Gdk.Display.get_default()
        if display is None:
            return
        provider = Gtk.CssProvider()
        provider.load_from_data(_CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_display(
            display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def _create_ansi_tags(self) -> None:
        colors = {
            "ansi-red": "#ff6b6b",
            "ansi-green": "#6ee7b7",
            "ansi-yellow": "#e5c07b",
            "ansi-blue": "#61afef",
            "ansi-magenta": "#c678dd",
            "ansi-cyan": "#56b6c2",
            "ansi-white": "#e9eef7",
            "ansi-dim": "#7d8798",
        }
        for name, color in colors.items():
            self._buffer.create_tag(name, foreground=color)
        bold = self._buffer.create_tag("ansi-bold")
        bold.set_property("weight", Pango.Weight.BOLD)

    # ---- montagem --------------------------------------------------------

    def _build_ui(self) -> None:
        root = Adw.ToolbarView()
        self.set_content(root)

        header = Adw.HeaderBar()
        title = Gtk.Label(label="Painel", css_classes=["title"])
        header.set_title_widget(title)
        header.pack_end(self._build_about_button())
        root.add_top_bar(header)

        split = Adw.NavigationSplitView()
        split.set_min_sidebar_width(210)
        split.set_max_sidebar_width(260)
        split.set_sidebar_width_fraction(0.24)
        # O conteúdo é criado primeiro: a sidebar referencia as seções para navegar.
        split.set_content(self._build_content_page())
        split.set_sidebar(self._build_sidebar())

        self._toasts = Adw.ToastOverlay()
        self._toasts.set_child(split)
        root.set_content(self._toasts)
        root.add_bottom_bar(self._build_status_bar())

    def _build_about_button(self) -> Gtk.Widget:
        button = Gtk.MenuButton(icon_name="open-menu-symbolic", tooltip_text="Sobre")
        popover = Gtk.Popover()
        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=6,
            margin_start=16,
            margin_end=16,
            margin_top=14,
            margin_bottom=14,
        )
        title = Gtk.Label(label="Painel", xalign=0, css_classes=["panel-about-title"])
        info = Gtk.Label(
            label="GTK 4 + libadwaita\nScripts embutidos no aplicativo",
            xalign=0,
            wrap=True,
        )
        info.add_css_class("dim-label")
        box.append(title)
        box.append(info)
        popover.set_child(box)
        button.set_popover(popover)
        return button

    def _build_sidebar(self) -> Adw.NavigationPage:
        page = Adw.NavigationPage(title="Painel")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        page.set_child(box)

        brand = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=12,
            margin_start=16,
            margin_end=16,
            margin_top=20,
            margin_bottom=18,
        )
        logo = Gtk.Box(css_classes=["panel-logo"], valign=Gtk.Align.CENTER)
        icon = Gtk.Image.new_from_icon_name("applications-system-symbolic")
        icon.set_pixel_size(24)
        logo.append(icon)
        brand.append(logo)

        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        texts.append(Gtk.Label(label="PAINEL", xalign=0, css_classes=["panel-brand"]))
        texts.append(
            Gtk.Label(label="SYSTEM TOOLS", xalign=0, css_classes=["panel-brand-sub"])
        )
        brand.append(texts)
        box.append(brand)
        box.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))

        nav_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=4,
            margin_start=12,
            margin_end=12,
            margin_top=18,
        )
        nav_box.append(
            Gtk.Label(
                label="NAVEGAÇÃO",
                xalign=0,
                margin_start=10,
                margin_bottom=6,
                css_classes=["panel-side-label"],
            )
        )
        for key, label, icon_name, target in (
            ("overview", "Visão geral", "view-grid-symbolic", self._hero),
            ("actions", "Ações", "utilities-symbolic", self._actions_section),
            ("terminal", "Terminal", "utilities-terminal-symbolic", self._terminal_section),
        ):
            button = self._nav_button(label, icon_name)
            button.connect("clicked", self._on_nav_clicked, key, target)
            nav_box.append(button)
            self._nav[key] = button
        box.append(nav_box)
        self._set_active_nav("overview")

        box.append(Gtk.Box(vexpand=True))

        card = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=8,
            css_classes=["panel-side-card"],
            margin_start=12,
            margin_end=12,
            margin_top=12,
            margin_bottom=12,
        )
        online_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        online_row.append(Gtk.Label(label="ONLINE", css_classes=["panel-online"]))
        online_row.append(
            Gtk.Label(label="Sistema pronto", xalign=0, css_classes=["dim-label"])
        )
        card.append(online_row)
        card.append(
            Gtk.Label(
                label="v1.0  ·  Python + GTK 4",
                xalign=0,
                css_classes=["panel-brand-sub"],
            )
        )
        box.append(card)
        return page

    def _nav_button(self, label: str, icon_name: str) -> Gtk.Button:
        button = Gtk.Button(css_classes=["panel-nav"])
        child = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=12,
            margin_start=10,
            margin_end=10,
            margin_top=9,
            margin_bottom=9,
        )
        icon = Gtk.Image.new_from_icon_name(icon_name)
        icon.set_pixel_size(18)
        child.append(icon)
        child.append(Gtk.Label(label=label, xalign=0, hexpand=True))
        button.set_child(child)
        return button

    def _build_content_page(self) -> Adw.NavigationPage:
        page = Adw.NavigationPage(title="Ferramentas")
        scroll = Gtk.ScrolledWindow(vexpand=True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._content_scroll = scroll
        page.set_child(scroll)

        content = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=22,
            margin_start=26,
            margin_end=26,
            margin_top=24,
            margin_bottom=24,
        )
        self._content_box = content
        scroll.set_child(content)

        self._hero = self._build_hero()
        self._actions_section = self._build_actions_section()
        self._terminal_section = self._build_terminal_section()
        content.append(self._hero)
        content.append(self._actions_section)
        content.append(self._terminal_section)
        return page

    def _build_hero(self) -> Gtk.Widget:
        hero = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=18,
            css_classes=["panel-hero"],
        )
        texts = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=10,
            margin_start=24,
            margin_end=10,
            margin_top=22,
            margin_bottom=22,
            hexpand=True,
            valign=Gtk.Align.CENTER,
        )
        texts.append(Gtk.Label(label="FERRAMENTAS DO SISTEMA", xalign=0, css_classes=["panel-eyebrow"]))
        texts.append(
            Gtk.Label(
                label="Tudo pronto em um só lugar.",
                xalign=0,
                wrap=True,
                css_classes=["panel-hero-title"],
            )
        )
        texts.append(
            Gtk.Label(
                label=(
                    "Automatize tarefas do seu sistema com um clique e acompanhe "
                    "cada etapa no terminal integrado."
                ),
                xalign=0,
                wrap=True,
                max_width_chars=62,
                css_classes=["panel-hero-desc"],
            )
        )
        chips = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_top=4)
        chips.append(Gtk.Label(label="2 ações", css_classes=["panel-chip"]))
        chips.append(Gtk.Label(label="terminal integrado", css_classes=["panel-chip-alt"]))
        texts.append(chips)
        hero.append(texts)

        art = Gtk.Image.new_from_icon_name("utilities-terminal-symbolic")
        art.set_pixel_size(96)
        art.set_valign(Gtk.Align.CENTER)
        art.set_margin_end(26)
        art.add_css_class("panel-hero-art")
        hero.append(art)
        return hero

    def _build_actions_section(self) -> Gtk.Widget:
        section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        header.append(Gtk.Label(label="Ações", xalign=0, css_classes=["panel-section-title"]))
        header.append(
            Gtk.Label(
                label="Escolha uma ferramenta. A saída aparece no terminal abaixo.",
                xalign=0,
                css_classes=["panel-section-desc"],
            )
        )
        section.append(header)

        for action in get_actions():
            card, widgets = self._build_action_card(action)
            section.append(card)
            self._rows[action.id] = widgets
        return section

    def _build_action_card(self, action: Action) -> tuple[Gtk.Widget, dict[str, Gtk.Widget]]:
        card = Gtk.Button(css_classes=["panel-action-card"])
        inner = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=16,
            margin_start=16,
            margin_end=16,
            margin_top=15,
            margin_bottom=15,
        )

        tile = Gtk.Box(css_classes=["panel-card-icon"], valign=Gtk.Align.CENTER)
        icon = Gtk.Image.new_from_icon_name(action.icon_name)
        icon.set_pixel_size(24)
        tile.append(icon)
        inner.append(tile)

        texts = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=4,
            hexpand=True,
            valign=Gtk.Align.CENTER,
        )
        texts.append(Gtk.Label(label=action.title, xalign=0, css_classes=["panel-card-title"]))
        texts.append(
            Gtk.Label(
                label=action.description,
                xalign=0,
                wrap=True,
                max_width_chars=68,
                css_classes=["panel-card-desc"],
            )
        )
        inner.append(texts)

        suffix = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=8,
            valign=Gtk.Align.CENTER,
            halign=Gtk.Align.END,
        )
        if action.needs_root:
            suffix.append(Gtk.Label(label="ADMIN", css_classes=["panel-pill"]))

        cta_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        spinner = Gtk.Spinner(valign=Gtk.Align.CENTER)
        spinner.set_size_request(16, 16)
        cta = Gtk.Label(label="Executar  →", css_classes=["panel-cta"])
        cta_box.append(spinner)
        cta_box.append(cta)
        suffix.append(cta_box)
        inner.append(suffix)

        card.set_child(inner)
        card.connect("clicked", self._on_execute_clicked, action)
        return card, {"button": card, "spinner": spinner, "cta": cta}

    def _build_terminal_section(self) -> Gtk.Widget:
        section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        header.append(Gtk.Label(label="Terminal", xalign=0, css_classes=["panel-section-title"]))
        header.append(
            Gtk.Label(
                label="Saída ao vivo e entrada interativa (senha do sudo, respostas).",
                xalign=0,
                css_classes=["panel-section-desc"],
            )
        )
        section.append(header)
        section.append(self._build_terminal())
        return section

    def _build_terminal(self) -> Gtk.Widget:
        card = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            css_classes=["panel-terminal"],
            vexpand=True,
        )

        chrome = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=8,
            css_classes=["panel-terminal-header"],
            margin_start=12,
            margin_end=12,
            margin_top=8,
            margin_bottom=8,
        )
        for name in ("term-dot-red", "term-dot-yellow", "term-dot-green"):
            dot = Gtk.Box(css_classes=[name])
            dot.set_size_request(10, 10)
            chrome.append(dot)

        label = Gtk.Label(label="TERMINAL · PAINEL", xalign=0.0, hexpand=True)
        label.add_css_class("panel-terminal-title")
        chrome.append(label)

        copy = Gtk.Button(
            icon_name="edit-copy-symbolic", tooltip_text="Copiar saída", valign=Gtk.Align.CENTER
        )
        copy.add_css_class("flat")
        copy.connect("clicked", self._on_copy_clicked)
        clear = Gtk.Button(
            icon_name="edit-clear-symbolic", tooltip_text="Limpar saída", valign=Gtk.Align.CENTER
        )
        clear.add_css_class("flat")
        clear.connect("clicked", self._on_clear_clicked)
        self._stop_button = Gtk.Button(
            icon_name="process-stop-symbolic", tooltip_text="Parar", valign=Gtk.Align.CENTER
        )
        self._stop_button.add_css_class("flat")
        self._stop_button.set_sensitive(False)
        self._stop_button.connect("clicked", self._on_stop_clicked)
        chrome.append(self._stop_button)
        chrome.append(copy)
        chrome.append(clear)
        card.append(chrome)

        self._log_view = Gtk.TextView(
            editable=False,
            cursor_visible=False,
            wrap_mode=Gtk.WrapMode.WORD_CHAR,
            left_margin=14,
            right_margin=14,
            top_margin=12,
            bottom_margin=12,
            vexpand=True,
        )
        self._log_view.add_css_class("panel-terminal-view")
        self._buffer = self._log_view.get_buffer()
        self._buffer.set_text("Pronto. Escolha uma ação acima para começar.\n")

        output_scroll = Gtk.ScrolledWindow(vexpand=True)
        output_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        output_scroll.set_min_content_height(170)
        output_scroll.set_child(self._log_view)
        card.append(output_scroll)

        input_row = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=8,
            css_classes=["panel-terminal-input"],
            margin_start=12,
            margin_end=12,
            margin_top=8,
            margin_bottom=8,
        )
        prompt = Gtk.Label(label="$", css_classes=["panel-prompt"])
        self._entry = Gtk.Entry(
            hexpand=True,
            placeholder_text="Execute uma ação para digitar aqui (ex.: senha do sudo)",
        )
        self._entry.set_sensitive(False)
        self._entry.connect("activate", self._on_entry_activate)
        self._send_button = Gtk.Button(label="Enviar")
        self._send_button.set_sensitive(False)
        self._send_button.connect("clicked", self._on_send_clicked)
        input_row.append(prompt)
        input_row.append(self._entry)
        input_row.append(self._send_button)
        card.append(input_row)
        return card

    def _build_status_bar(self) -> Gtk.Widget:
        bar = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=10,
            margin_start=20,
            margin_end=20,
            margin_top=8,
            margin_bottom=8,
        )
        self._status_icon = Gtk.Image.new_from_icon_name("emblem-ok-symbolic")
        self._status_icon.set_pixel_size(16)
        self._status_label = Gtk.Label(label="Pronto.", xalign=0, hexpand=True)
        self._status_label.add_css_class("dim-label")
        self._mode_pill = Gtk.Label(label="ocioso", css_classes=["panel-mode"])
        bar.append(self._status_icon)
        bar.append(self._status_label)
        bar.append(self._mode_pill)
        return bar

    # ---- navegação -------------------------------------------------------

    def _set_active_nav(self, key: str) -> None:
        for name, button in self._nav.items():
            if name == key:
                button.add_css_class("panel-nav-active")
            else:
                button.remove_css_class("panel-nav-active")

    def _on_nav_clicked(
        self, _button: Gtk.Button, key: str, target: Gtk.Widget
    ) -> None:
        self._set_active_nav(key)
        _x, y = target.translate_coordinates(self._content_box, 0, 0)
        adjustment = self._content_scroll.get_vadjustment()
        if adjustment is not None:
            adjustment.set_value(max(0.0, y - 12))

    # ---- interação -------------------------------------------------------

    def _on_execute_clicked(self, _button: Gtk.Button, action: Action) -> None:
        if self._running:
            self._toast("Já existe uma ação em execução.")
            return
        if not action.script.is_file():
            self._toast(f"Script não encontrado: {action.script}")
            return

        self._running = True
        self._clear_log()
        self._active_tags.clear()
        self._ansi_pending = ""
        self._set_busy_ui(True)
        self._append_output(f"$ bash {action.script.name}\n")
        self._set_status(f"Executando: {action.title}", "", "executando")
        self._runner.run(action)

    def _on_stop_clicked(self, _button: Gtk.Button) -> None:
        if self._running:
            self._append_output("\n^C\n")
            self._runner.stop()

    def _on_copy_clicked(self, _button: Gtk.Button) -> None:
        start, end = self._buffer.get_bounds()
        text = self._buffer.get_text(start, end, True)
        display = Gdk.Display.get_default()
        if display is not None:
            display.get_clipboard().set_text(text)
            self._toast("Saída copiada.")
        else:
            self._toast("Área de transferência indisponível.")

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
            self._toast("Nenhum script em execução.")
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
        self._running = False
        self._set_busy_ui(False)
        if code == 0:
            self._set_status("Concluído com sucesso.", "panel-status-ok", "sucesso")
            self._toast("Ação concluída com sucesso.")
        else:
            self._set_status(f"Falhou (código {code}).", "panel-status-error", f"erro {code}")
            self._toast(f"Ação finalizada com código {code}.")

    # ---- helpers ---------------------------------------------------------

    def _set_busy_ui(self, busy: bool) -> None:
        for widgets in self._rows.values():
            button = widgets["button"]
            spinner = widgets["spinner"]
            cta = widgets["cta"]
            assert isinstance(button, Gtk.Button)
            assert isinstance(spinner, Gtk.Spinner) and isinstance(cta, Gtk.Label)
            button.set_sensitive(not busy)
            cta.set_label("Executando…" if busy else "Executar  →")
            if busy:
                spinner.start()
            else:
                spinner.stop()

        self._stop_button.set_sensitive(busy)
        self._entry.set_sensitive(busy)
        self._send_button.set_sensitive(busy)
        self._entry.set_placeholder_text(
            "Digite aqui e pressione Enter (senha do sudo, respostas...)"
            if busy
            else "Execute uma ação para digitar aqui (ex.: senha do sudo)"
        )
        if not busy:
            self._entry.set_text("")

    def _append_output(self, text: str) -> None:
        # Guarda escapes parciais entre chunks para não quebrar cores ANSI.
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
        end = self._buffer.get_end_iter()
        self._buffer.insert_with_tags_by_name(end, clean, *sorted(self._active_tags))
        end = self._buffer.get_end_iter()
        self._log_view.scroll_to_iter(end, 0.0, False, 0.0, 0.0)

    def _clear_log(self) -> None:
        self._buffer.set_text("")
        self._ansi_pending = ""

    def _set_status(self, text: str, css_class: str, mode: str) -> None:
        self._status_label.set_label(text)
        self._mode_pill.set_label(mode)
        for cls in ("panel-status-ok", "panel-status-error"):
            self._status_label.remove_css_class(cls)
        if css_class:
            self._status_label.add_css_class(css_class)

    def _toast(self, message: str) -> None:
        self._toasts.add_toast(Adw.Toast.new(message))
