from __future__ import annotations

import json
import os
import re
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import gi

gi.require_version("Adw", "1")
gi.require_version("Gdk", "4.0")
gi.require_version("Gio", "2.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk

_CSS_DEFINE = re.compile(r"@define-color\s+([\w-]+)\s+([^;]+);")
_CSS_ROOT_VAR = re.compile(r"([\w-]+)\s*:\s*([^;]+);")
_COLOR = re.compile(
    r"^(?:#[0-9a-fA-F]{3,8}|@[\w-]+|rgba?\([^)]*\)|hsla?\([^)]*\)|"
    r"oklab\([^)]*\)|currentColor|transparent)$"
)


def _config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))


def _state_home() -> Path:
    return Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))


def _cache_home() -> Path:
    return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))


def _to_hex(red: float, green: float, blue: float) -> str:
    return f"#{round(max(0.0, min(1.0, red)) * 255):02x}{round(max(0.0, min(1.0, green)) * 255):02x}{round(max(0.0, min(1.0, blue)) * 255):02x}"


def _contrast_text(color: str) -> str:
    """Retorna preto ou branco conforme a luminância da cor de destaque."""
    match = re.fullmatch(r"#([0-9a-fA-F]{6})", color or "")
    if not match:
        return "#ffffff"
    value = int(match.group(1), 16)
    r, g, b = (value >> 16) & 0xFF, (value >> 8) & 0xFF, value & 0xFF
    luminance = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
    return "#111111" if luminance > 0.62 else "#ffffff"


def _adw_accent() -> str:
    manager = Adw.StyleManager.get_default()
    rgba = manager.find_property("accent-color-rgba")
    if not rgba:
        return ""
    color = manager.get_property("accent-color-rgba")
    if not isinstance(color, Gdk.RGBA):
        return ""
    return _to_hex(color.red, color.green, color.blue)


def _system_dark() -> bool:
    manager = Adw.StyleManager.get_default()
    return bool(manager.get_property("dark"))


def _read_toml(path: Path) -> dict:
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def _noctalia_theme_config() -> dict:
    config: dict = {}
    for path in (
        _config_home() / "noctalia" / "config.toml",
        _state_home() / "noctalia" / "settings.toml",
    ):
        section = _read_toml(path).get("theme")
        if isinstance(section, dict):
            config.update(section)
    return config


def _noctalia_mode(config: dict) -> str:
    mode = str(config.get("mode", "")).lower()
    if mode in {"dark", "light"}:
        return mode
    return "dark" if _system_dark() else "light"


def _noctalia_gtk_colors() -> dict[str, str]:
    path = _config_home() / "gtk-4.0" / "noctalia.css"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}

    colors = {
        name.replace("-", "_"): value.strip() for name, value in _CSS_DEFINE.findall(text)
    }
    for _ in range(4):
        for name, value in list(colors.items()):
            alias = re.fullmatch(r"@([\w-]+)", value.replace("-", "_"))
            if alias and alias.group(1) in colors:
                colors[name] = colors[alias.group(1)]

    # Noctalia também escreve variáveis canônicas em :root.
    root = text.split(":root", 1)[1] if ":root" in text else ""
    for name, value in _CSS_ROOT_VAR.findall(root):
        key = name.lstrip("-").replace("-", "_")
        if key not in colors and value.strip().startswith("#"):
            colors[key] = value.strip()
    return colors


def _pick(data: dict, mode: str, *keys: str) -> str:
    section = data.get(mode)
    if isinstance(section, dict):
        data = section
    for key in keys:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _noctalia_json_colors(config: dict, mode: str) -> dict[str, str]:
    candidates: list[tuple[Path, dict | None]] = [
        (_config_home() / "noctalia" / "colors.json", None),
        (_cache_home() / "noctalia" / "colors.json", None),
    ]
    source = str(config.get("source", ""))
    name = str(config.get("custom_palette") or config.get("community_palette") or "")
    if source == "custom" and name:
        candidates.append((_config_home() / "noctalia" / "palettes" / f"{name}.json", None))
    if source == "community" and name:
        catalog = (
            _state_home()
            / "noctalia"
            / "community-palettes"
            / ".catalog"
            / "palettes.json"
        )
        try:
            entries = json.loads(catalog.read_text(encoding="utf-8"))
            entry = next(
                (
                    item
                    for item in entries
                    if isinstance(item, dict) and item.get("name") == name
                ),
                None,
            )
            if entry is not None:
                candidates.append((catalog, entry))
        except (OSError, ValueError, TypeError):
            pass

    for path, payload in candidates:
        if payload is None:
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
        if not isinstance(payload, dict):
            continue
        data = payload
        accent = _pick(data, mode, "mPrimary", "primary", "accent", "color")
        if not accent:
            continue
        return {
            "accent": accent,
            "on_accent": _pick(data, mode, "mOnPrimary", "on_primary"),
            "error": _pick(data, mode, "mError", "error"),
            "warning": _pick(data, mode, "mWarning", "warning"),
            "success": _pick(data, mode, "mSuccess", "success"),
        }
    return {}


TOKEN_NAMES: frozenset[str] = frozenset(
    {
        "panel_accent",
        "panel_accent_hover",
        "panel_bg",
        "panel_border",
        "panel_border_strong",
        "panel_card_alt",
        "panel_card_bg",
        "panel_error",
        "panel_error_bg",
        "panel_fg",
        "panel_fg_soft",
        "panel_hover",
        "panel_muted",
        "panel_muted_soft",
        "panel_on_accent",
        "panel_selected",
        "panel_selected_fg",
        "panel_sidebar_bg",
        "panel_success",
        "panel_success_bg",
        "panel_surface",
        "panel_surface_alt",
        "panel_surface_raised",
        "panel_surface_sunken",
        "panel_term_blue",
        "panel_term_cyan",
        "panel_term_fg",
        "panel_term_green",
        "panel_term_magenta",
        "panel_term_red",
        "panel_term_yellow",
        "panel_view_bg",
        "panel_view_fg",
        "panel_warning",
        "panel_warning_bg",
    }
)

DERIVED_TOKENS: frozenset[str] = frozenset(
    {
        "panel_border",
        "panel_border_strong",
        "panel_card_alt",
        "panel_error_bg",
        "panel_fg_soft",
        "panel_hover",
        "panel_muted",
        "panel_muted_soft",
        "panel_sidebar_bg",
        "panel_success_bg",
        "panel_surface_raised",
        "panel_surface_sunken",
        "panel_term_blue",
        "panel_term_cyan",
        "panel_term_magenta",
        "panel_warning_bg",
    }
)

CHARCOAL_BIAS: dict[str, str] = {
    "bg": "#11100f",
    "sidebar": "#171513",
    "surface": "#1c1917",
    "raised": "#24201d",
    "fg": "#f2ece7",
    "muted": "#a69b92",
    "border": "#38312c",
    "accent": "#e9a27f",
    "accent_hover": "#f2b18f",
}


def _css_color(value: str, fallback: str) -> str:
    return value if _COLOR.fullmatch(value) else fallback


@dataclass(frozen=True)
class SystemColors:
    """Cores resolvidas do sistema. Valores vazios caem para cores nomeadas do GTK."""

    accent: str = ""
    on_accent: str = ""
    error: str = ""
    warning: str = ""
    success: str = ""
    fg: str = ""
    view_fg: str = ""
    source: str = "GTK/Adwaita"
    dark: bool = True

    @classmethod
    def detect(cls) -> SystemColors:
        config = _noctalia_theme_config()
        mode = _noctalia_mode(config)
        dark = mode == "dark"
        gtk = _noctalia_gtk_colors()
        noctalia = _noctalia_json_colors(config, mode)

        accent = (
            gtk.get("accent_color", "")
            or gtk.get("accent", "")
            or noctalia.get("accent", "")
            or _adw_accent()
        )
        on_accent = (
            gtk.get("accent_fg_color", "")
            or gtk.get("on_accent", "")
            or noctalia.get("on_accent", "")
            or _contrast_text(accent)
        )
        error = (
            gtk.get("error_color", "")
            or gtk.get("destructive_bg_color", "")
            or gtk.get("error", "")
            or noctalia.get("error", "")
        )
        warning = (
            gtk.get("warning_color", "")
            or gtk.get("warning_bg_color", "")
            or noctalia.get("warning", "")
        )
        success = (
            gtk.get("success_color", "")
            or gtk.get("success_bg_color", "")
            or noctalia.get("success", "")
        )
        fg = (
            gtk.get("window_fg_color", "")
            or gtk.get("theme_fg_color", "")
            or noctalia.get("fg", "")
        )
        view_fg = (
            gtk.get("view_fg_color", "")
            or gtk.get("text_color", "")
            or fg
        )

        if gtk:
            source = "Noctalia (GTK)"
        elif noctalia:
            source = "Noctalia"
        elif Adw.StyleManager.get_default().find_property("accent-color-rgba"):
            source = "Adwaita"
        else:
            source = "GTK"

        return cls(
            accent=accent,
            on_accent=on_accent,
            error=error,
            warning=warning,
            success=success,
            fg=fg,
            view_fg=view_fg,
            source=source,
            dark=dark,
        )

    def token_definitions(self) -> dict[str, str]:
        """Todos os tokens @panel_* derivados do tema GTK/Noctalia."""
        accent_fallback = CHARCOAL_BIAS["accent"] if self.dark else "@accent_color"
        accent = _css_color(self.accent, accent_fallback)
        on_accent = _css_color(self.on_accent, "@accent_fg_color")
        if self.dark and not self.accent:
            on_accent = _css_color(self.on_accent, _contrast_text(accent_fallback))
        error = _css_color(self.error, "@error_color")
        warning = _css_color(self.warning, "@warning_color")
        success = _css_color(self.success, "@success_color")
        tokens = {
            "panel_accent": accent,
            "panel_accent_hover": f"lighter({accent})",
            "panel_on_accent": on_accent,
            "panel_error": error,
            "panel_warning": warning,
            "panel_success": success,
            "panel_bg": "@window_bg_color",
            "panel_surface": "@card_bg_color",
            "panel_surface_alt": "@popover_bg_color",
            "panel_fg": "@window_fg_color",
            "panel_view_bg": "@view_bg_color",
            "panel_view_fg": "@view_fg_color",
            "panel_selected": "@theme_selected_bg_color",
            "panel_selected_fg": "@theme_selected_fg_color",
            "panel_muted": "mix(@window_fg_color, @window_bg_color, 0.45)",
            "panel_muted_soft": "mix(@window_fg_color, @window_bg_color, 0.55)",
            "panel_fg_soft": "mix(@window_fg_color, @window_bg_color, 0.20)",
            "panel_border": "mix(@window_fg_color, @window_bg_color, 0.14)",
            "panel_border_strong": "mix(@window_fg_color, @window_bg_color, 0.24)",
            "panel_hover": "mix(@accent_color, @window_bg_color, 0.08)",
            "panel_sidebar_bg": "shade(@window_bg_color, 0.97)",
            "panel_card_bg": "shade(@card_bg_color, 1.02)",
            "panel_card_alt": "shade(@card_bg_color, 1.08)",
            "panel_surface_sunken": "shade(@window_bg_color, 0.90)",
            "panel_surface_raised": "shade(@card_bg_color, 1.12)",
            "panel_warning_bg": "alpha(@warning_color, 0.16)",
            "panel_error_bg": "alpha(@error_color, 0.16)",
            "panel_success_bg": "alpha(@success_color, 0.16)",
            "panel_term_fg": "@view_fg_color",
            "panel_term_red": "@error_color",
            "panel_term_yellow": "@warning_color",
            "panel_term_green": "@success_color",
            "panel_term_blue": "mix(@accent_color, @view_bg_color, 0.30)",
            "panel_term_cyan": "mix(@accent_color, @view_fg_color, 0.35)",
            "panel_term_magenta": "mix(@accent_color, @view_fg_color, 0.55)",
        }
        if self.dark:
            tokens.update(
                {
                    "panel_bg": f"mix(@window_bg_color, {CHARCOAL_BIAS['bg']}, 0.65)",
                    "panel_sidebar_bg": f"mix(shade(@window_bg_color, 0.97), {CHARCOAL_BIAS['sidebar']}, 0.65)",
                    "panel_surface": f"mix(@card_bg_color, {CHARCOAL_BIAS['surface']}, 0.65)",
                    "panel_surface_raised": f"mix(shade(@card_bg_color, 1.12), {CHARCOAL_BIAS['raised']}, 0.65)",
                    "panel_card_bg": f"mix(shade(@card_bg_color, 1.02), {CHARCOAL_BIAS['surface']}, 0.65)",
                    "panel_card_alt": f"mix(shade(@card_bg_color, 1.08), {CHARCOAL_BIAS['raised']}, 0.65)",
                    "panel_view_bg": f"mix(@view_bg_color, {CHARCOAL_BIAS['bg']}, 0.65)",
                    "panel_surface_sunken": f"mix(shade(@window_bg_color, 0.90), {CHARCOAL_BIAS['bg']}, 0.8)",
                    "panel_muted": "mix(@window_fg_color, @window_bg_color, 0.30)",
                    "panel_muted_soft": "mix(@window_fg_color, @window_bg_color, 0.38)",
                    "panel_border": "mix(@window_fg_color, @window_bg_color, 0.12)",
                }
            )
        return tokens

    def css_definitions(self) -> str:
        """Tokens próprios. Sem cor fixa: ausência cai para variáveis do tema GTK."""
        tokens = self.token_definitions()
        if set(tokens) != TOKEN_NAMES:
            raise RuntimeError("panel token definitions are incomplete")
        return "\n".join(f"@define-color {name} {value};" for name, value in tokens.items())


def theme_css_text() -> str:
    """CSS da aplicação, com override opcional de pacotes(AppImage)."""
    override = os.environ.get("PAINEL_THEME_CSS", "")
    if override:
        path = Path(override)
        if path.is_file():
            try:
                return path.read_text(encoding="utf-8")
            except OSError:
                pass
    return (Path(__file__).with_name("theme.css")).read_text(encoding="utf-8")


class ThemeManager:
    """Aplica cores do sistema e observa mudanças sem exigir reinício."""

    # Diretórios inteiros: Noctalia pode recriar arquivos via rename atômico.
    _WATCHED = (
        ("config", "gtk-4.0", frozenset({"gtk.css", "noctalia.css"})),
        ("config", "noctalia", frozenset({"colors.json", "config.toml"})),
        ("state", "noctalia", frozenset({"settings.toml", "state.toml"})),
    )

    def __init__(self, on_change: Callable[[SystemColors], None]) -> None:
        self._on_change = on_change
        self._colors = SystemColors.detect()
        self._static_css = ""
        self._provider: Gtk.CssProvider | None = None
        self._monitors: list[Gio.FileMonitor] = []
        self._pending: int | None = None

        self._watch_style_manager()
        self._watch_files()
        self.apply()

    @property
    def colors(self) -> SystemColors:
        return self._colors

    def apply(self, static_css: str = "") -> None:
        display = Gdk.Display.get_default()
        if display is None:
            return
        css = f"{self._colors.css_definitions()}\n{static_css}".encode()
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        if self._provider is not None:
            Gtk.StyleContext.remove_provider_for_display(display, self._provider)
        Gtk.StyleContext.add_provider_for_display(
            display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        self._provider = provider

    def set_static_css(self, css: str) -> None:
        self._static_css = css
        self.apply(css)

    def refresh(self) -> None:
        detected = SystemColors.detect()
        if detected == self._colors:
            return
        self._colors = detected
        self.apply(self._static_css)
        self._on_change(detected)

    def close(self) -> None:
        for monitor in self._monitors:
            monitor.cancel()
        self._monitors.clear()

    def _watch_style_manager(self) -> None:
        manager = Adw.StyleManager.get_default()
        for signal in ("notify::dark", "notify::accent-color-rgba", "notify::color-scheme"):
            manager.connect(signal, lambda *_args: self._schedule())

    def _watch_files(self) -> None:
        roots = {
            "config": _config_home(),
            "state": _state_home(),
        }
        for root, *parts in self._WATCHED:
            names = parts[-1]
            directory = roots[root].joinpath(*parts[:-1])
            if not directory.is_dir():
                continue
            try:
                monitor = Gio.File.new_for_path(str(directory)).monitor(
                    Gio.FileMonitorFlags.NONE, None
                )
            except GLib.Error:
                continue
            monitor.connect(
                "changed", lambda _monitor, file, _other, _event, names=names: (
                    self._schedule() if file.get_basename() in names else None
                )
            )
            self._monitors.append(monitor)

    def _schedule(self) -> None:
        if self._pending is not None:
            return
        self._pending = GLib.timeout_add(200, self._delayed)

    def _delayed(self) -> bool:
        self._pending = None
        self.refresh()
        return False
