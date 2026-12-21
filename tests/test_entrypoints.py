from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run_with_stubs(script: Path, argument: str) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as tmp:
        stub_dir = Path(tmp)
        for name in ("python3", "cargo"):
            stub = stub_dir / name
            stub.write_text(
                f'#!/usr/bin/env bash\nprintf "{name}: %s\\n" "$*"\n',
                encoding="utf-8",
            )
            stub.chmod(0o755)
        env = dict(os.environ)
        env["PATH"] = f"{tmp}{os.pathsep}{env.get('PATH', '')}"
        return subprocess.run(
            ["bash", str(script), argument],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )


class EntrypointTest(unittest.TestCase):
    def _assert_python_launcher(self, script: Path) -> None:
        result = _run_with_stubs(script, "--flag")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("python3: ", result.stdout)
        self.assertIn("painel.py --flag", result.stdout)
        self.assertNotIn("cargo", result.stdout)

    def test_run_sh_launches_python(self) -> None:
        self._assert_python_launcher(ROOT / "run.sh")

    def test_dev_sh_launches_python(self) -> None:
        self._assert_python_launcher(ROOT / "scripts" / "dev.sh")

    def test_rust_files_are_removed(self) -> None:
        for name in ("Cargo.toml", "Cargo.lock", "src"):
            self.assertFalse((ROOT / name).exists(), name)

    def test_install_local_is_python_only(self) -> None:
        source = (ROOT / "scripts" / "install-local.sh").read_text(encoding="utf-8")
        for token in ("painel.py", "app/", "$HOME/.local/bin/painel"):
            self.assertIn(token, source, token)
        for forbidden in ("cargo", "target/release"):
            self.assertNotIn(forbidden, source, forbidden)

    def test_ci_is_python_only(self) -> None:
        source = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        for forbidden in ("cargo check", "Ensure modern Rust"):
            self.assertNotIn(forbidden, source, forbidden)
        for token in ("compileall", "unittest"):
            self.assertIn(token, source, token)


if __name__ == "__main__":
    unittest.main()
