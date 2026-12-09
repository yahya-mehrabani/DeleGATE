"""Runtime supervisor — process lifecycle only (ADR-002 §2.2; I-7/I-8).

Spawn detached (own process group, files for streams — OpenCode probe lesson),
poll with deadline, SIGTERM group → grace → SIGKILL group → orphan scan keyed
on the DELEGATE_RUN_ID marker. Pure mechanics: no policy, no parsing.
"""

from __future__ import annotations

import os
import signal
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

ALLOWED_ENV_KEYS = ("PATH", "HOME", "LANG", "TMPDIR", "DELEGATE_RUN_ID", "PYTHONPATH")


@dataclass
class RunHandle:
    run_id: str
    argv: list[str]
    cwd: str
    stdout_path: Path
    stderr_path: Path
    popen: subprocess.Popen | None = None
    started_at: float = 0.0
    timed_out: bool = False
    exit_code: int | None = None
    orphans_reaped: list[int] = field(default_factory=list)


def build_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Explicit allowlist env — never inherit the full environment (threat T-04)."""
    env = {}
    for key in ALLOWED_ENV_KEYS:
        val = os.environ.get(key)
        if val is not None:
            env[key] = val
    if extra:
        for k, v in extra.items():
            if k.startswith("DELEGATE_") or k in {"PATH", "HOME", "LANG", "TMPDIR"}:
                env[k] = v
    return env


class Supervisor:
    def __init__(self, orphan_scan_root: str = "/proc"):
        self.orphan_scan_root = orphan_scan_root

    def spawn(self, run_id: str, argv: list[str], cwd: str, out_dir: Path,
              env_extra: dict[str, str] | None = None) -> RunHandle:
        out_dir.mkdir(parents=True, exist_ok=True)
        handle = RunHandle(
            run_id=run_id,
            argv=list(argv),
            cwd=cwd,
            stdout_path=out_dir / "stdout.log",
            stderr_path=out_dir / "stderr.log",
        )
        env = build_env({"DELEGATE_RUN_ID": run_id, **(env_extra or {})})
        try:
            handle.popen = subprocess.Popen(
                argv,
                cwd=cwd,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=open(handle.stdout_path, "wb"),
                stderr=open(handle.stderr_path, "wb"),
                start_new_session=True,  # own process group (POSIX setsid)
            )
        except OSError as exc:
            # honest spawn_error surface (failure taxonomy): record + terminal
            handle.stderr_path.write_text(f"spawn error: {exc}\n", encoding="utf-8")
            handle.popen = None
            handle.exit_code = 127
            handle.spawn_error = str(exc)
            return handle
        handle.started_at = time.monotonic()
        return handle

    def poll(self, handle: RunHandle) -> bool:
        if handle.popen is None:
            return True
        return handle.popen.poll() is not None

    def wait(self, handle: RunHandle, timeout_s: float, heartbeat_s: float = 5.0,
             on_heartbeat=None) -> int:
        """Wait up to timeout; on expiry reap and return sentinel exit code -124 (timeout)."""
        if handle.popen is None:
            return handle.exit_code if handle.exit_code is not None else 127
        deadline = handle.started_at + timeout_s
        next_beat = handle.started_at + heartbeat_s
        while True:
            rc = handle.popen.poll()
            if rc is not None:
                handle.exit_code = rc
                return rc
            now = time.monotonic()
            if now >= deadline:
                handle.timed_out = True
                self.reap(handle)
                handle.exit_code = handle.popen.poll()
                return -124
            if on_heartbeat is not None and now >= next_beat:
                on_heartbeat(handle)
                next_beat = now + heartbeat_s
            time.sleep(0.05)

    def reap(self, handle: RunHandle, grace_s: float = 5.0) -> None:
        """SIGTERM group → grace → SIGKILL group → orphan scan (I-7)."""
        if handle.popen is None:
            return
        popen = handle.popen
        if popen.poll() is None:
            try:
                os.killpg(os.getpgid(popen.pid), signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                popen.wait(timeout=grace_s)
            except subprocess.TimeoutExpired:
                pass
        if popen.poll() is None:
            try:
                os.killpg(os.getpgid(popen.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                popen.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
        handle.exit_code = popen.poll()
        handle.orphans_reaped = self.orphan_scan(handle.run_id, kill=True)

    def cancel(self, handle: RunHandle) -> None:
        handle.timed_out = False
        self.reap(handle)

    # ---- orphan scan ----------------------------------------------------
    def orphan_scan(self, run_id: str, kill: bool = True) -> list[int]:
        """Find live processes whose environment carries our run marker; reap them."""
        found: list[int] = []
        for pid_dir in Path(self.orphan_scan_root).iterdir():
            if not pid_dir.name.isdigit():
                continue
            env_file = pid_dir / "environ"
            try:
                data = env_file.read_bytes()
            except (OSError, PermissionError):
                continue
            if f"DELEGATE_RUN_ID={run_id}".encode() in data.split(b"\x00"):
                pid = int(pid_dir.name)
                if pid == os.getpid():
                    continue
                found.append(pid)
                if kill:
                    try:
                        os.kill(pid, signal.SIGKILL)
                    except (ProcessLookupError, PermissionError):
                        pass
        return found
