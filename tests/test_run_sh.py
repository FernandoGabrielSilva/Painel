from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class RunScriptTest(unittest.TestCase):
    def test_run_sh_launches_python_launcher(self) -> None:
        """Regression: run.sh fell through to cargo, which fails without Rust."""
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
            result = subprocess.run(
                ["bash", str(ROOT / "run.sh"), "--flag"],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("python3: ", result.stdout)
        self.assertIn("painel.py", result.stdout)
        self.assertNotIn("cargo", result.stdout)


if __name__ == "__main__":
    unittest.main()
