from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

APP_NAME = "painel"


def _config_dir() -> Path:
    base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / APP_NAME


def _state_dir() -> Path:
    base = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    return base / APP_NAME


def config_path() -> Path:
    return _config_dir() / "config.json"


def backups_dir() -> Path:
    return _state_dir() / "backups"


DEFAULT_CONFIG: dict[str, Any] = {
    "language": "pt_BR",
}


def load_config() -> dict[str, Any]:
    path = config_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    merged = {**DEFAULT_CONFIG, **data}
    if not isinstance(merged.get("language"), str) or not merged["language"]:
        merged["language"] = DEFAULT_CONFIG["language"]
    return merged


def save_config(config: dict[str, Any]) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
