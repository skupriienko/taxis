"""Leak-free line-delimited JSON stdio client for Pure Safe Rust ``taxis-worker --worker``."""

from __future__ import annotations

import atexit
import contextlib
import json
import os
import shutil
import subprocess  # nosec B404
import sys
import threading
import weakref
from pathlib import Path
from typing import Any

_BIN_NAME = "taxis-worker"


def is_rust_disabled() -> bool:
    """Return True when ``TAXIS_DISABLE_RUST`` forces pure-Python execution."""
    val = os.environ.get("TAXIS_DISABLE_RUST", "").strip().lower()
    return val in {"1", "true", "yes", "on"}


def find_worker_binary() -> Path | None:
    """Locate the compiled Pure Safe Rust ``taxis-worker`` binary, unless disabled."""
    if is_rust_disabled():
        return None
    exe = ".exe" if sys.platform == "win32" else ""
    bin_name = f"{_BIN_NAME}{exe}"
    here = Path(__file__).resolve()
    pkg_dir = here.parents[1]
    repo_root = here.parents[3] if len(here.parents) > 3 else pkg_dir.parent
    candidates = [
        pkg_dir / bin_name,
        repo_root / "rust" / "target" / "release" / bin_name,
        repo_root / "rust" / "target" / "debug" / bin_name,
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    found = shutil.which(bin_name)
    return Path(found) if found else None


def _terminate_proc_safely(proc: subprocess.Popen[str] | None, *, force_kill: bool = False) -> None:
    """Close stdio pipes, terminate/kill worker, and wait to prevent FD or zombie leaks."""
    if proc is None:
        return
    for stream in (proc.stdin, proc.stdout):
        if stream is not None:
            with contextlib.suppress(BrokenPipeError, OSError):
                stream.close()
    if proc.poll() is None:
        try:
            if force_kill:
                proc.kill()
            else:
                proc.terminate()
            proc.wait(timeout=2.0)
        except (OSError, subprocess.SubprocessError):
            with contextlib.suppress(OSError, subprocess.SubprocessError):
                proc.kill()
                proc.wait(timeout=1.0)
    else:
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            proc.wait(timeout=2.0)


def _terminate_proc_box(proc_box: list[subprocess.Popen[str] | None]) -> None:
    proc = proc_box[0]
    proc_box[0] = None
    _terminate_proc_safely(proc)


class _RustWorkerClient:
    """Thread-safe persistent line-delimited JSON worker manager using weakref.finalize."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc_box: list[subprocess.Popen[str] | None] = [None]
        self._bin_path: Path | None = None
        # Boxed proc reference ensures self is never strongly pinned by weakref.finalize.
        self._finalizer = weakref.finalize(self, _terminate_proc_box, self._proc_box)

    @property
    def _proc(self) -> subprocess.Popen[str] | None:
        return self._proc_box[0]

    @_proc.setter
    def _proc(self, value: subprocess.Popen[str] | None) -> None:
        self._proc_box[0] = value

    def close(self) -> None:
        """Close the persistent worker process if running."""
        with self._lock:
            _terminate_proc_box(self._proc_box)
            self._bin_path = None

    def _ensure_proc(self) -> subprocess.Popen[str] | None:
        binary = find_worker_binary()
        if binary is None:
            if self._proc is not None:
                _terminate_proc_box(self._proc_box)
            self._bin_path = None
            return None
        if self._proc is not None:
            if self._proc.poll() is None and self._bin_path == binary:
                return self._proc
            _terminate_proc_box(self._proc_box)
        try:
            proc = subprocess.Popen(  # nosec B603
                [str(binary), "--worker"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                shell=False,
            )
        except OSError:
            self._proc = None
            self._bin_path = None
            return None
        self._proc = proc
        self._bin_path = binary
        return proc

    def call(self, op: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        """Execute a single JSON-lines request against the Rust worker."""
        if is_rust_disabled():
            return None
        request_obj = {"op": op, "payload": payload}
        line_in = json.dumps(request_obj, separators=(",", ":"), ensure_ascii=False)
        with self._lock:
            proc = self._ensure_proc()
            if proc is None or proc.stdin is None or proc.stdout is None:
                return None
            try:
                proc.stdin.write(line_in + "\n")
                proc.stdin.flush()
                reply = proc.stdout.readline().strip()
                if not reply:
                    _terminate_proc_box(self._proc_box)
                    return None
                parsed = json.loads(reply)
                if not isinstance(parsed, dict) or parsed.get("ok") is not True:
                    return None
                res = parsed.get("result")
                return dict(res) if isinstance(res, dict) else None
            except (OSError, ValueError, json.JSONDecodeError):
                _terminate_proc_box(self._proc_box)
                return None


_WORKER_CLIENT = _RustWorkerClient()


def _close_rust_worker() -> None:
    _WORKER_CLIENT.close()


atexit.register(_close_rust_worker)


def call_worker(op: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Send ``{"op": op, "payload": payload}`` over stdio to the Rust worker."""
    return _WORKER_CLIENT.call(op, payload)
