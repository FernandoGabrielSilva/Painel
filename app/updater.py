from __future__ import annotations

import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import __version__
from .config import backups_dir


@dataclass
class UpdateCheckResult:
    supported: bool
    has_update: bool
    local: str = ""
    remote: str = ""
    message_key: str = ""
    message_args: dict | None = None
    error: str = ""


@dataclass
class UpdateResult:
    ok: bool
    message_key: str
    message_args: dict | None = None
    backup_path: str = ""
    error: str = ""


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _run_git(args: list[str], cwd: Path, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        return subprocess.CompletedProcess(["git", *args], 127, "", str(exc))
    except (OSError, subprocess.SubprocessError) as exc:
        return subprocess.CompletedProcess(["git", *args], 1, "", str(exc))


def is_git_repo(root: Path | None = None) -> bool:
    root = root or project_root()
    return (root / ".git").exists()


def current_version(root: Path | None = None) -> str:
    """Return the installed app version (not a commit hash)."""
    return __version__


def _remote_name(root: Path) -> str:
    proc = _run_git(["remote"], root)
    remotes = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    if "origin" in remotes:
        return "origin"
    return remotes[0] if remotes else ""


def _current_branch(root: Path) -> str:
    proc = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], root)
    branch = proc.stdout.strip()
    if proc.returncode == 0 and branch and branch != "HEAD":
        return branch
    return ""


def _dirty(root: Path) -> bool:
    proc = _run_git(["status", "--porcelain", "--untracked-files=no"], root)
    return proc.returncode == 0 and bool(proc.stdout.strip())


def _backup_stamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def cleanup_old_backups(keep: Path | None = None) -> None:
    dest = backups_dir()
    if not dest.exists():
        return
    for item in dest.iterdir():
        if keep is not None and item == keep:
            continue
        if item.is_file() or item.is_symlink():
            try:
                item.unlink()
            except OSError:
                pass
        elif item.is_dir():
            shutil.rmtree(item, ignore_errors=True)


def create_backup(root: Path | None = None) -> Path:
    root = root or project_root()
    dest_dir = backups_dir()
    dest_dir.mkdir(parents=True, exist_ok=True)
    backup_path = dest_dir / f"painel-backup-{_backup_stamp()}.tar.gz"

    def _filter(tarinfo: tarfile.TarInfo) -> tarfile.TarInfo | None:
        name = tarinfo.name.replace("\\", "/")
        parts = name.split("/")
        if "__pycache__" in parts:
            return None
        if name.endswith(".pyc"):
            return None
        return tarinfo

    with tarfile.open(backup_path, "w:gz") as tar:
        tar.add(root, arcname=backup_path.stem.replace(".tar", ""), filter=_filter)
    return backup_path


def _is_appimage() -> bool:
    return bool(os.environ.get("APPIMAGE"))


def _appimage_path() -> Path | None:
    value = os.environ.get("APPIMAGE", "").strip()
    if not value:
        return None
    p = Path(value)
    return p if p.exists() else None


def _run_root(argv: list[str]) -> subprocess.CompletedProcess[str]:
    commands = []
    if shutil.which("pkexec"):
        commands.append(["pkexec", *argv])
    if shutil.which("sudo"):
        commands.append(["sudo", *argv])
    commands.append(argv)
    last: subprocess.CompletedProcess[str] | None = None
    for cmd in commands:
        try:
            last = subprocess.run(cmd, text=True, capture_output=True, check=False)
        except OSError as exc:
            last = subprocess.CompletedProcess(cmd, 1, "", str(exc))
        if last.returncode == 0:
            return last
    return last or subprocess.CompletedProcess(argv, 1, "", "nenhum método de elevação disponível")


def _replace_dir_contents(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    if _can_write_path(dst):
        for item in src.iterdir():
            target = dst / item.name
            if item.is_dir():
                if target.exists() and not target.is_dir():
                    target.unlink()
                if target.is_dir():
                    shutil.rmtree(target)
                shutil.copytree(item, target)
            else:
                shutil.copy2(item, target)
        return

    # Fallback com privilégios para instalações system-wide.
    script = f"""
set -eu
src={str(src)!r}
dst={str(dst)!r}
mkdir -p "$dst"
cp -a "$src"/. "$dst"/
"""
    proc = _run_root(["bash", "-c", script])
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "falha ao copiar arquivos").strip()
        raise RuntimeError(err)


def restore_backup(backup_path: Path, root: Path | None = None) -> None:
    root = root or project_root()
    # Extract to temp then copy over (best-effort restore), preserving .git.
    with tempfile.TemporaryDirectory(prefix="painel-restore-") as tmp:
        with tarfile.open(backup_path, "r:gz") as tar:
            tar.extractall(tmp, filter="data")
        entries = list(Path(tmp).iterdir())
        if not entries:
            raise RuntimeError("backup vazio")
        src = entries[0]
        # copy without .git
        stage = Path(tmp) / "_stage"
        stage.mkdir()
        for item in src.iterdir():
            if item.name == ".git":
                continue
            target = stage / item.name
            if item.is_dir():
                shutil.copytree(item, target)
            else:
                shutil.copy2(item, target)
        _replace_dir_contents(stage, root)


GITHUB_REPO = "FernandoGabrielSilva/Painel"
RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"


def _version_tuple(value: str) -> tuple[int, ...]:
    parts = []
    for piece in value.strip().lstrip("v").split("."):
        digits = ""
        for ch in piece:
            if ch.isdigit():
                digits += ch
            else:
                break
        if digits:
            parts.append(int(digits))
    return tuple(parts) if parts else (0,)


def _fetch_latest_release() -> dict:
    req = urllib.request.Request(
        RELEASES_API,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "Painel-Updater",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if not isinstance(data, dict):
        raise RuntimeError("resposta inválida da API de releases")
    return data


def _latest_release_version() -> str:
    data = _fetch_latest_release()
    tag = data.get("tag_name") or data.get("name") or ""
    if not isinstance(tag, str):
        return ""
    return tag.strip()


def _download_file(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "Painel-Updater"})
    with urllib.request.urlopen(req, timeout=120) as resp, dest.open("wb") as fh:
        shutil.copyfileobj(resp, fh)


def _find_release_asset(release: dict, name: str) -> str:
    assets = release.get("assets")
    if not isinstance(assets, list):
        return ""
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        if asset.get("name") == name:
            url = asset.get("browser_download_url")
            if isinstance(url, str) and url:
                return url
    return ""


def _can_write_path(path: Path) -> bool:
    target = path if path.exists() else path.parent
    return os.access(target, os.W_OK)


def check_for_updates(root: Path | None = None) -> UpdateCheckResult:
    root = root or project_root()
    local_version = current_version(root)
    if not is_git_repo(root):
        try:
            latest = _latest_release_version()
        except (OSError, ValueError, urllib.error.URLError, TimeoutError) as exc:
            return UpdateCheckResult(
                False,
                False,
                local=local_version,
                message_key="update_check_failed",
                error=str(exc),
            )
        if not latest:
            return UpdateCheckResult(
                False,
                False,
                local=local_version,
                message_key="update_check_failed",
                error="release não encontrada",
            )
        if _version_tuple(latest) > _version_tuple(local_version):
            return UpdateCheckResult(
                True,
                True,
                local=local_version,
                remote=latest.lstrip("v"),
                message_key="update_available_release",
            )
        return UpdateCheckResult(
            True,
            False,
            local=local_version,
            remote=latest.lstrip("v"),
            message_key="update_up_to_date",
        )

    remote = _remote_name(root)
    if not remote:
        return UpdateCheckResult(False, False, local=local_version, message_key="update_no_remote")

    branch = _current_branch(root)
    fetch_args = ["fetch", "--quiet", "--tags", remote]
    if branch:
        fetch_args.append(branch)
    proc = _run_git(fetch_args, root, timeout=60)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "erro desconhecido").strip()
        return UpdateCheckResult(
            True, False, local=local_version, message_key="update_check_failed", error=err
        )

    local_ref = _run_git(["rev-parse", "HEAD"], root)
    upstream_ref = _run_git(["rev-parse", "@{u}"], root)

    if upstream_ref.returncode != 0 and branch:
        # No upstream configured; try origin/<branch>
        upstream_ref = _run_git(["rev-parse", f"{remote}/{branch}"], root)
    if upstream_ref.returncode != 0 or local_ref.returncode != 0:
        err = (upstream_ref.stderr or upstream_ref.stdout or "upstream não configurado").strip()
        return UpdateCheckResult(
            True, False, local=local_version, message_key="update_check_failed", error=err
        )

    local_full = local_ref.stdout.strip()
    remote_full = upstream_ref.stdout.strip()
    has_update = local_full != remote_full
    # Only report update when remote is ahead (or diverged) - use merge-base check.
    if has_update:
        base = _run_git(["merge-base", local_full, remote_full], root)
        if base.returncode == 0 and base.stdout.strip() == remote_full:
            # local is ahead of remote
            has_update = False
    if has_update:
        return UpdateCheckResult(True, True, local=local_version, remote="", message_key="update_available")
    return UpdateCheckResult(
        True, False, local=local_version, remote=local_version, message_key="update_up_to_date"
    )


def _install_source_release(root: Path, release: dict, version: str) -> None:
    tag = release.get("tag_name")
    if not isinstance(tag, str) or not tag:
        tag = f"v{version}"
    asset_name = f"painel-{tag}-source.tar.gz"
    url = _find_release_asset(release, asset_name)
    if not url:
        # fallback to generic tarball
        asset_name = f"painel-{tag}-linux-generic.tar.gz"
        url = _find_release_asset(release, asset_name)
    if not url:
        raise RuntimeError(f"asset de atualização não encontrado ({asset_name})")

    with tempfile.TemporaryDirectory(prefix="painel-update-") as tmp:
        archive = Path(tmp) / asset_name
        _download_file(url, archive)
        extract_dir = Path(tmp) / "extract"
        extract_dir.mkdir()
        with tarfile.open(archive, "r:gz") as tar:
            tar.extractall(extract_dir, filter="data")
        entries = [p for p in extract_dir.iterdir() if p.is_dir()]
        if not entries:
            raise RuntimeError("pacote de atualização vazio")
        src = entries[0]
        # sanity check
        if not (src / "app").exists() or not (src / "painel.py").exists():
            raise RuntimeError("pacote de atualização inválido")
        _replace_dir_contents(src, root)


def _install_appimage_release(release: dict, version: str) -> Path:
    appimage = _appimage_path()
    if appimage is None:
        raise RuntimeError("caminho do AppImage não encontrado")

    tag = release.get("tag_name")
    if not isinstance(tag, str) or not tag:
        tag = f"v{version}"
    asset_name = f"Painel-{version}-x86_64.AppImage"
    url = _find_release_asset(release, asset_name)
    if not url:
        raise RuntimeError(f"asset AppImage não encontrado ({asset_name})")

    backup = backups_dir() / f"painel-appimage-backup-{_backup_stamp()}"
    backup.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(appimage, backup)

    with tempfile.TemporaryDirectory(prefix="painel-appimage-") as tmp:
        downloaded = Path(tmp) / asset_name
        _download_file(url, downloaded)
        downloaded.chmod(0o755)
        # replace atomically in same dir when possible
        tmp_target = appimage.with_name(appimage.name + ".new")
        shutil.copy2(downloaded, tmp_target)
        tmp_target.chmod(0o755)
        os.replace(tmp_target, appimage)
    return backup


def perform_update(root: Path | None = None) -> UpdateResult:
    root = root or project_root()

    if not is_git_repo(root):
        try:
            release = _fetch_latest_release()
        except (OSError, ValueError, urllib.error.URLError, TimeoutError) as exc:
            return UpdateResult(False, "update_check_failed", error=str(exc))
        latest = str(release.get("tag_name") or "").strip().lstrip("v")
        if not latest:
            return UpdateResult(False, "update_check_failed", error="release não encontrada")
        if _version_tuple(latest) <= _version_tuple(current_version(root)):
            return UpdateResult(True, "update_up_to_date")

        try:
            if _is_appimage():
                backup = _install_appimage_release(release, latest)
                cleanup_old_backups(keep=backup)
                return UpdateResult(True, "update_done", backup_path=str(backup))
            backup = create_backup(root)
            _install_source_release(root, release, latest)
            cleanup_old_backups(keep=backup)
            return UpdateResult(True, "update_done", backup_path=str(backup))
        except (OSError, RuntimeError, tarfile.TarError, urllib.error.URLError, TimeoutError) as exc:
            return UpdateResult(False, "update_failed", error=str(exc))

    remote = _remote_name(root)
    if not remote:
        return UpdateResult(False, "update_no_remote")
    if _dirty(root):
        return UpdateResult(False, "update_dirty")

    try:
        backup = create_backup(root)
    except (OSError, tarfile.TarError, RuntimeError) as exc:
        return UpdateResult(False, "backup_failed", error=str(exc), backup_path="")

    branch = _current_branch(root)
    pull_args = ["pull", "--ff-only", remote]
    if branch:
        pull_args.append(branch)
    proc = _run_git(pull_args, root, timeout=120)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "erro desconhecido").strip()
        # Attempt restore from backup (best effort) to keep installation consistent.
        try:
            restore_backup(backup, root)
            return UpdateResult(False, "update_failed", error=err, backup_path=str(backup))
        except (OSError, tarfile.TarError, RuntimeError) as restore_exc:
            return UpdateResult(
                False,
                "update_failed",
                error=f"{err} (restore failed: {restore_exc})",
                backup_path=str(backup),
            )

    cleanup_old_backups(keep=backup)
    return UpdateResult(True, "update_done", backup_path=str(backup))


def open_backups_folder() -> bool:
    path = backups_dir()
    path.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    return True
