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
    """Janela principal: ações em cartões + terminal PTY embutido."""

    def __init__(self, application: Adw.Application) -> None:
        super().__init__(application=application, title="Painel")
        self.set_default_size(920, 760)
        self.set_size_request(640, 520)

        self._events: deque[tuple[str, object]] = deque()
        self._runner = ScriptRunner(self._on_script_output, self._on_script_finished)
        self._running = False
        self._rows: dict[str, dict[str, Gtk.Widget]] = {}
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
            "ansi-green": "#4cc38a",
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
        toolbar = Adw.ToolbarView()
        self.set_content(toolbar)

        header = Adw.HeaderBar()
        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        title = Gtk.Label(label="Painel")
        title.add_css_class("title")
        subtitle = Gtk.Label(label="Ferramentas do sistema")
        subtitle.add_css_class("subtitle")
        title_box.append(title)
        title_box.append(subtitle)
        header.set_title_widget(title_box)
        header.pack_end(self._build_about_button())
        toolbar.add_top_bar(header)

        status_bar = Gtk.Box(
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
        self._mode_pill = Gtk.Label(label="ocioso", css_classes=["panel-pill"])
        status_bar.append(self._status_icon)
        status_bar.append(self._status_label)
        status_bar.append(self._mode_pill)
        toolbar.add_bottom_bar(status_bar)

        self._toasts = Adw.ToastOverlay()
        toolbar.set_content(self._toasts)

        scroll = Gtk.ScrolledWindow(vexpand=True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._toasts.set_child(scroll)

        content = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=20,
            margin_start=24,
            margin_end=24,
            margin_top=20,
            margin_bottom=20,
            vexpand=True,
        )
        scroll.set_child(content)

        content.append(self._build_hero())
        content.append(self._build_actions_group())
        content.append(self._build_terminal())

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
        title = Gtk.Label(label="Painel", xalign=0)
        title.add_css_class("panel-about-title")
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

    def _build_hero(self) -> Gtk.Widget:
        hero = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=16,
            css_classes=["panel-hero"],
            margin_start=20,
            margin_end=20,
            margin_top=18,
            margin_bottom=18,
        )

        tile = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            css_classes=["panel-hero-icon-tile"],
            valign=Gtk.Align.CENTER,
        )
        icon = Gtk.Image.new_from_icon_name("applications-system-symbolic")
        icon.set_pixel_size(38)
        icon.add_css_class("panel-hero-icon")
        tile.append(icon)
        hero.append(tile)

        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, valign=Gtk.Align.CENTER)
        title = Gtk.Label(label="Painel de ferramentas", xalign=0)
        title.add_css_class("panel-hero-title")
        desc = Gtk.Label(
            label=(
                "Execute tarefas do sistema com um clique e acompanhe tudo no terminal integrado."
            ),
            xalign=0,
            wrap=True,
            max_width_chars=70,
        )
        desc.add_css_class("dim-label")
        texts.append(title)
        texts.append(desc)
        texts.set_hexpand(True)
        hero.append(texts)

        badge = Gtk.Label(label="GTK 4", css_classes=["panel-badge"], valign=Gtk.Align.START)
        hero.append(badge)
        return hero

    def _build_actions_group(self) -> Gtk.Widget:
        group = Adw.PreferencesGroup()
        group.set_title("Ações")
        group.set_description("Escolha uma ferramenta. A saída aparece no terminal abaixo.")

        for action in get_actions():
            row = Adw.ActionRow()
            row.set_title(action.title)
            row.set_subtitle(action.description)
            row.set_subtitle_lines(2)

            tile = Gtk.Box(css_classes=["panel-icon-tile"], valign=Gtk.Align.CENTER)
            icon = Gtk.Image.new_from_icon_name(action.icon_name)
            icon.set_pixel_size(22)
            icon.add_css_class("panel-action-icon")
            tile.append(icon)
            row.add_prefix(tile)

            suffix = Gtk.Box(
                orientation=Gtk.Orientation.HORIZONTAL,
                spacing=8,
                valign=Gtk.Align.CENTER,
            )
            if action.needs_root:
                admin = Gtk.Label(label="admin", css_classes=["panel-pill"])
                suffix.append(admin)

            spinner = Gtk.Spinner(valign=Gtk.Align.CENTER)
            spinner.set_size_request(18, 18)

            button = Gtk.Button(label="Executar", valign=Gtk.Align.CENTER)
            button.add_css_class("suggested-action")
            button.connect("clicked", self._on_execute_clicked, action)

            suffix.append(spinner)
            suffix.append(button)
            row.add_suffix(suffix)

            group.add(row)
            self._rows[action.id] = {"spinner": spinner, "button": button, "row": row}

        return group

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

        label = Gtk.Label(label="terminal · painel", xalign=0.0)
        label.set_hexpand(True)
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
        prompt = Gtk.Label(label="$")
        prompt.add_css_class("panel-prompt")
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
            assert isinstance(button, Gtk.Button) and isinstance(spinner, Gtk.Spinner)
            button.set_sensitive(not busy)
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
