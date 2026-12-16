from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent / "scripts"


@dataclass(frozen=True)
class Action:
    """Uma ação exibida como cartão/botão no painel."""

    id: str
    title: str
    description: str
    script: Path
    icon_name: str
    needs_root: bool = False


ACTIONS: list[Action] = [
    Action(
        id="wallpaper-engine",
        title="Instalar Wallpaper Engine (KDE + Noctalia)",
        description=(
            "Baixa o portable do linux-wallpaperengine-kde, instala em "
            "~/.local/share, confere os assets da Steam e configura o plugin "
            "W Engine do Noctalia."
        ),
        script=SCRIPTS_DIR / "install-wallpaper-engine.sh",
        icon_name="applications-graphics-symbolic",
        needs_root=False,
    ),
    Action(
        id="sudo-pwfeedback",
        title="Ativar asteriscos na senha do sudo",
        description=(
            "Adiciona 'Defaults pwfeedback' em /etc/sudoers.d/pwfeedback para "
            "mostrar * ao digitar a senha do sudo."
        ),
        script=SCRIPTS_DIR / "enable-sudo-pwfeedback.sh",
        icon_name="dialog-password-symbolic",
        needs_root=True,
    ),
]


def get_actions() -> list[Action]:
    return list(ACTIONS)