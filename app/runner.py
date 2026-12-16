from __future__ import annotations

import codecs
import fcntl
import os
import pty
import signal
import struct
import subprocess
import termios
import threading
from collections.abc import Callable

from .actions import Action


class ScriptRunner:
    """Executa um script dentro de um PTY e transmite a saída por callbacks.

    O PTY permite que o terminal embutido seja interativo: o usuário pode
    digitar a senha do sudo e responder a qualquer pergunta do script.
    """

    def __init__(
        self,
        on_output: Callable[[str], None],
        on_finished: Callable[[int], None],
    ) -> None:
        self._on_output = on_output
        self._on_finished = on_finished
        self._master_fd: int | None = None
        self._process: subprocess.Popen[bytes] | None = None
        self._lock = threading.Lock()

    @property
    def is_running(self) -> bool:
        with self._lock:
            return self._process is not None and self._process.poll() is None

    def run(self, action: Action) -> None:
        if not action.script.is_file():
            self._on_output(f"ERRO: script não encontrado: {action.script}\n")
            self._on_finished(127)
            return
        thread = threading.Thread(target=self._run_action, args=(action,), daemon=True)
        thread.start()

    def send(self, text: str) -> bool:
        """Envia texto (incluindo Enter) para o processo em execução."""
        with self._lock:
            fd = self._master_fd
        if fd is None:
            return False
        try:
            os.write(fd, text.encode("utf-8"))
            return True
        except OSError:
            return False

    def stop(self) -> None:
        with self._lock:
            proc = self._process
        if proc is None or proc.poll() is not None:
            return
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except OSError:
            try:
                proc.terminate()
            except OSError:
                pass

    def resize(self, rows: int, cols: int) -> None:
        with self._lock:
            fd = self._master_fd
        if fd is None or rows <= 0 or cols <= 0:
            return
        try:
            fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        except OSError:
            pass

    @staticmethod
    def _child_setup() -> None:
        # Torna o slave o terminal de controle do processo (necessário para sudo).
        os.setsid()
        try:
            fcntl.ioctl(0, termios.TIOCSCTTY, 0)
        except OSError:
            pass

    def _run_action(self, action: Action) -> None:
        master, slave = pty.openpty()
        try:
            fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", 28, 110, 0, 0))
        except OSError:
            pass

        env = os.environ.copy()
        env["TERM"] = "xterm-256color"

        try:
            proc = subprocess.Popen(
                ["bash", str(action.script)],
                stdin=slave,
                stdout=slave,
                stderr=slave,
                env=env,
                preexec_fn=self._child_setup,  # noqa: PLW1509
                close_fds=True,
            )
        except OSError as exc:
            os.close(master)
            os.close(slave)
            self._on_output(f"ERRO: falha ao iniciar: {exc}\n")
            self._on_finished(127)
            return

        os.close(slave)
        with self._lock:
            self._master_fd = master
            self._process = proc

        decoder = codecs.getincrementaldecoder("utf-8")("replace")
        try:
            while True:
                try:
                    data = os.read(master, 4096)
                except OSError:
                    break
                if not data:
                    break
                text = decoder.decode(data)
                if text:
                    self._on_output(text)
        finally:
            tail = decoder.decode(b"", final=True)
            if tail:
                self._on_output(tail)
            try:
                os.close(master)
            except OSError:
                pass
            with self._lock:
                self._master_fd = None
                self._process = None

        code = proc.wait()
        self._on_finished(code)

    def close(self) -> None:
        self.stop()
