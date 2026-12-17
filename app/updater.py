from __future__ import annotations

import os
import shutil
import subprocess
import tarfile
import tempfile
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


def create_backup(root: Path | None = None) -> Path:
    root = root or project_root()
    dest_dir = backups_dir()
    dest_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = dest_dir / f"painel-backup-{stamp}.tar.gz"

    def _filter(tarinfo: tarfile.TarInfo) -> tarfile.TarInfo | None:
        name = tarinfo.name.replace("\\", "/")
        parts = name.split("/")
        if "__pycache__" in parts:
            return None
        if name.endswith(".pyc"):
            return None
        return tarinfo

    with tarfile.open(backup_path, "w:gz") as tar:
        tar.add(root, arcname=f"painel-{stamp}", filter=_filter)
    return backup_path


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
        for item in src.iterdir():
            if item.name == ".git":
                continue
            target = root / item.name
            if item.is_dir():
                if target.exists() and not target.is_dir():
                    target.unlink()
                if target.is_dir():
                    shutil.rmtree(target)
                shutil.copytree(item, target)
            else:
                shutil.copy2(item, target)


def _running_as_appimage() -> bool:
    return bool(os.environ.get("APPIMAGE") or os.environ.get("APPDIR"))


def check_for_updates(root: Path | None = None) -> UpdateCheckResult:
    root = root or project_root()
    local_version = current_version(root)
    if not is_git_repo(root):
        if _running_as_appimage():
            return UpdateCheckResult(False, False, local=local_version, message_key="update_appimage")
        return UpdateCheckResult(False, False, local=local_version, message_key="update_no_git")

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


def perform_update(root: Path | None = None) -> UpdateResult:
    root = root or project_root()
    if not is_git_repo(root):
        if _running_as_appimage():
            return UpdateResult(False, "update_appimage")
        return UpdateResult(False, "update_no_git")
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

    return UpdateResult(True, "update_done", backup_path=str(backup))


def open_backups_folder() -> bool:
    path = backups_dir()
    path.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    return True
